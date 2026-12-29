"""ゲームを使わずに pak を読み、末尾の欠けと、参照先の無い名前を見つける（#1843）。

    python -X utf8 tools/ci/check_pak_refs.py --external <一覧> <pak>...
    python -X utf8 tools/ci/check_pak_refs.py --external <一覧> --self-test <壊す元の pak>

- pak はノードの木（種類 4・子の数 2・大きさ 2。大きさが 0xFFFF なら続く 4 バイト）。木がファイルの終わりでちょうど終わらなければ失敗する
  （本体は、末尾が数バイト欠けた pak や半分で切れた pak を、何も出さずに読むことがある）。
- 参照は XREF ノード（相手の種類 4・fatal 1・名前）。名前が空でない参照の相手が、渡した pak にも --external の一覧にも無ければ失敗する
  （fatal が 0 の参照は、相手が無くても本体は何も出さない）。渡した pak は、ゲームで一緒に置く組にする。
- --external の一覧は、pak の外（pakset）にある参照先。`<種類><タブ><名前><タブ><理由>`（種類はノードの 4 文字。例 GOOD）。
  --external-complete は、渡した pak で参照が全部そろう呼び出し。一覧の行がどこからも参照されていなければ失敗する。
"""
import argparse
import os
import struct
import sys
import tempfile


# 本体が内蔵で持つ参照先（pak にも pakset にも無い）。車両の constraint の any（本体の descriptor/reader/obj_reader.cc）
BUILT_IN = {("VHCL", "any")}


class Broken(Exception):
    """pak の木が壊れている"""


def walk(data):
    """pak の中身を ROOT のノード (種類, 本体, 子の一覧) にする。欠けていれば Broken"""
    def node(o):
        if o + 8 > len(data):
            raise Broken(f"ノードの先頭がファイルの終わりを越える（{o} バイト目）")
        kind = data[o:o + 4]
        children, size = struct.unpack_from("<HH", data, o + 4)
        head = 8
        if size == 0xFFFF:
            if o + 12 > len(data):
                raise Broken(f"ノードの大きさがファイルの終わりを越える（{o} バイト目）")
            size = struct.unpack_from("<I", data, o + 8)[0]
            head = 12
        end = o + head + size
        if end > len(data):
            raise Broken(f"ノード {kind!r} の中身がファイルの終わりを越える（{o} バイト目。足りない {end - len(data)} バイト）")
        kids = []
        p = end
        for _ in range(children):
            kid, p = node(p)
            kids.append(kid)
        return (kind, data[o + head:end], kids), p

    mark = data.find(b"\x1a")
    if not data.startswith(b"Simutrans object file") or mark < 0:
        raise Broken("pak の先頭の行が無い")
    root, end = node(mark + 1 + 4)  # 0x1A の後に版（uint32）
    if root[0] != b"ROOT":
        raise Broken(f"最初のノードが ROOT でない: {root[0]!r}")
    if end != len(data):
        raise Broken(f"ノードの木の後に {len(data) - end} バイト余る")
    return root


def text(raw):
    return raw.split(b"\0")[0].decode("utf8", "replace")


def collect(root):
    """(定義した物 {(種類, 名前)}, 参照 {(相手の種類, 名前): 参照する物の名前})。名前は物の最初の子の TEXT"""
    defined, refs = set(), {}
    for obj in root[2]:
        kids = obj[2]
        name = text(kids[0][1]) if kids and kids[0][0] == b"TEXT" else ""
        defined.add((text(obj[0]), name))
        stack = [obj]
        while stack:
            kind, body, sub = stack.pop()
            if kind == b"XREF" and text(body[5:]):
                refs.setdefault((text(body[:4]), text(body[5:])), name)
            stack += sub
    return defined, refs


def read_external(path):
    """--external の一覧を {(種類, 名前): 理由} で返す"""
    out = {}
    with open(path, encoding="utf8") as f:
        for i, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.split("\t")
            if len(cols) != 3 or not all(c.strip() for c in cols) or (cols[0], cols[1]) in out:
                sys.exit(f"[pak-refs] --external の {i} 行目が読めない（<種類><タブ><名前><タブ><理由>。重複も不可）: {line}")
            out[(cols[0], cols[1])] = cols[2]
    return out


def check(paks, external, complete=False):
    """失敗の理由の一覧（空なら通った）"""
    bad, defined, refs = [], set(), {}
    for p in paks:
        with open(p, "rb") as f:
            data = f.read()
        try:
            d, r = collect(walk(data))
        except Broken as e:
            bad.append(f"pak が欠けている・壊れている: {os.path.basename(p)}: {e}")
            continue
        defined |= d
        for k, v in r.items():
            refs.setdefault(k, f"{os.path.basename(p)} の {v}")
    if bad:
        return bad  # 読めない pak があると、参照先が足りないのか区別できない
    for k in sorted(set(refs) - defined - set(external) - BUILT_IN):
        bad.append(f"参照先の無い名前: {k[0]} {k[1]}（{refs[k]} が参照）")
    for k in sorted(set(external) & defined):
        bad.append(f"外にある物の一覧が古い（pak の中にある）: {k[0]} {k[1]}")
    if complete:
        for k in sorted(set(external) - set(refs)):
            bad.append(f"外にある物の一覧が古い（どこからも参照されない）: {k[0]} {k[1]}")
    return bad


def rename_ref(data):
    """名前が空でない最初の参照の、相手の名前の最後の 1 文字を変える"""
    i = data.find(b"XREF")
    while i >= 0:
        size = struct.unpack_from("<H", data, i + 6)[0]
        if size > 6:  # 種類 4・fatal 1・名前 1 文字以上・0
            end = i + 8 + size - 1
            b = bytearray(data)
            b[end - 1] = ord("#") if data[end - 1] != ord("#") else ord("$")
            return bytes(b)
        i = data.find(b"XREF", i + 4)
    raise AssertionError("元の pak に名前のある XREF が無い")


def self_test(src, external):
    """元の pak は通り、壊した pak は期待の理由で失敗することを確かめる"""
    with open(src, "rb") as f:
        raw = f.read()
    cases = [("元の pak（通るはず）", raw, None),
             ("末尾の 1 バイトが欠ける", raw[:-1], "欠けている"),
             ("半分で切れる", raw[:len(raw) // 2], "欠けている"),
             ("空のファイル", b"", "欠けている"),
             ("後ろに 1 バイト余る", raw + b"\0", "余る"),
             ("参照先の名前が違う", rename_ref(raw), "参照先の無い名前")]
    good = True
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, os.path.basename(src))
        for name, data, want in cases:
            with open(path, "wb") as f:
                f.write(data)
            bad = check([path], external)
            ok = not bad if want is None else any(want in b for b in bad)
            print(f"== {name}: {'期待どおり' if ok else '期待と違う'}" + "".join(f"\n  NG {b}" for b in bad[:3]))
            good = good and ok
    return good


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--external", required=True, help="pak の外にある参照先の一覧（<種類><タブ><名前><タブ><理由>）")
    ap.add_argument("--external-complete", action="store_true", help="一覧の行がどこからも参照されなければ失敗")
    ap.add_argument("--self-test", action="store_true", help="壊した pak で失敗することを確かめる（pak は 1 本）")
    ap.add_argument("paks", nargs="+")
    a = ap.parse_args()
    for p in a.paks:
        if not os.path.isfile(p):
            sys.exit(f"[pak-refs] pak が無い: {p}")
    external = read_external(a.external)
    if a.self_test:
        if len(a.paks) != 1:
            sys.exit("[pak-refs] --self-test は pak を 1 本だけ渡す")
        sys.exit(0 if self_test(a.paks[0], external) else 1)
    bad = check(a.paks, external, a.external_complete)
    print(f"[pak-refs] {len(a.paks)} pak を読んだ。失敗 {len(bad)} 件")
    for b in bad[:30]:
        print("  NG " + b)
    if len(bad) > 30:
        print(f"  … ほか {len(bad) - 30} 件")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
