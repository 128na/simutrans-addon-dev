"""配った版にあった物の名前が、今の dat から黙って消えていないか（#1829）、同じ名前のまま寸法・向きの数・道の種類が変わっていないか（#1844）を確かめる。
名前が消えた物は前の版の保存データから失われ、形が変わった物は崩れる（v1.2 の盛土 2 物。#1839）。
ゲームも makeobj も git も使わず、一覧（checks/released_names.tsv）・src/ の dat・compat.tab の中身だけを読む。

    python -X utf8 checks/check_released_names.py                          # 検査
    python -X utf8 checks/check_released_names.py --update --next v<番号>  # 版を出す前に、一覧を足す（git のタグと gh が要る）

一覧の欄（タブ区切り。# の行は注記）: 種類（dat の obj）・名前・最初の版・区分・消えた版・替わる物・理由・形。
前の 5 欄と形は --update が版のタグから作る（手で直さない）。替わる物と理由は手で書き、--update は残す。行は消さない。
一覧の名前が今の dat に（同じ種類で）無いときは、次のどちらかが要る:
  - compat.tab（blender/landmark_names.py。名所と道の版の外は OTHER_RENAMES）で、今の dat にある同じ種類の物へ読み替える
  - 読み替えずに消してよい物は、替わる物に「無し」、理由に issue か ADR の番号を書く
形は、その名前が最後にあった版の値（key=値 を ; で並べる）。今の dat（名前が消えた物は読み替え先）と比べる:
  - 落とす: 建物の寸法（dims）の変更、建物の向きの数（layouts）の減少、道の種類（waytype・own_waytype・waytype[0]/[1]・system_type）の変更
  - 知らせるだけ: 道の最高速度（topspeed）の変更
  - 向きの数は建物だけ（車両の絵の向きの数は、保存データに入らない）。向きの並べ替わりは分からない:
    dat は絵をシートのセルで指すだけなので、描き直しで向きが入れ替わっても参照は変わらない。
わざと変えたときは、shape_changes.tsv に 1 行足す（種類・名前・項目・前・後・理由。理由に issue か ADR の番号）。
形が同じでも見た目など、ほかの中身が変わった物は分からない。
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(AMI, "blender"))
import check_lib  # noqa: E402
import landmark_names  # noqa: E402

LIST = os.path.join(HERE, "released_names.tsv")
ALLOWED = os.path.join(HERE, "shape_changes.tsv")
COLUMNS = ("種類", "名前", "最初の版", "区分", "消えた版", "替わる物", "理由", "形")
WAY_KINDS = ("waytype", "own_waytype", "waytype[0]", "waytype[1]", "system_type")
SPEED_OBJS = ("way", "bridge", "tunnel", "way-object", "roadsign")
DEFAULTS = {"system_type": "0"}
NONE = "無し"
REASON = re.compile(r"#\d+|ADR \d+")
FORMAL, PRE = "正式版", "プレリリース"


def shape(kv):
    """キーが小文字の {キー: 値} → 形の文字列。dims の読み方は makeobj の building_writer と同じ（向きが 0 なら、正方形は 1、ほかは 2）"""
    obj, out = kv["obj"].lower(), []
    if obj == "building":
        v = [int(x) for x in kv.get("dims", "1").split(",")]
        x, y, layouts = v[0], v[1] if len(v) > 1 else 1, v[2] if len(v) > 2 else 0
        out += [f"dims={x}x{y}", f"layouts={layouts or (1 if x == y else 2)}"]
    for k in WAY_KINDS:
        value = kv.get(k, "").lower()
        if value and value != DEFAULTS.get(k):
            out.append(f"{k}={value}")
    if obj in SPEED_OBJS and kv.get("topspeed"):
        out.append(f"topspeed={kv['topspeed']}")
    return ";".join(out) or "-"


def block_shapes(blocks):
    """dat の塊の並び → {(obj, 名前): 形}"""
    shapes = {}
    for block in blocks:
        kv = {k.strip().lower(): v.strip() for k, v in block}
        if "obj" in kv and "name" in kv:
            shapes[(kv["obj"].lower(), kv["name"])] = shape(kv)
    return shapes


def current_names():
    """src/ の dat の {(obj, 名前): 形}（分岐の追加画像の提供用の dat は除く）"""
    names = {}
    for path in check_lib.dat_files(os.path.join(AMI, "src")):
        names.update(block_shapes(check_lib.dat_blocks(path)))
    return names


def read_list(text):
    """一覧の中身 → 行（8 欄のリスト）の並び。欄の数が違う行・同じ (種類, 名前) の行は ValueError"""
    rows, seen = [], set()
    for line in text.split("\n"):
        if not line or line.startswith("#"):
            continue
        row = line.split("\t")
        if len(row) != len(COLUMNS):
            raise ValueError(f"欄が {len(COLUMNS)} 個でない: {line!r}")
        if (row[0], row[1]) in seen:
            raise ValueError(f"同じ物の行が 2 つ: {row[0]} {row[1]}")
        seen.add((row[0], row[1]))
        rows.append(row)
    return rows


def problems(rows, current, compat):
    """落とす理由の並び。rows は read_list、current は {(obj, 名前)}、compat は {古い名前: 新しい名前}"""
    out = []
    if not rows:
        out.append("一覧が空")
    now = {name for _, name in current}
    out += [f"compat.tab の読み替え先が dat に無い: {old} → {new}" for old, new in compat.items() if new not in now]
    for obj, name, _, _, _, target, reason, _ in rows:
        if (obj, name) in current:
            continue
        if name in compat:
            new = compat[name]
            if (obj, new) not in current:
                out.append(f"{obj} {name}: compat.tab の読み替え先 {new} が、同じ種類（{obj}）の物として dat に無い")
            if target not in ("", new):
                out.append(f"{obj} {name}: 一覧の替わる物 {target} が compat.tab の {new} と違う")
        elif target != NONE or not REASON.search(reason):
            out.append(f"{obj} {name}: 配った名前が dat から消えている。blender/landmark_names.py の OTHER_RENAMES で読み替えるか、"
                       f"{os.path.basename(LIST)} の替わる物に「{NONE}」、理由に issue か ADR の番号を書く")
    return out


def read_allowed(text):
    """shape_changes.tsv の中身 → {(obj, 名前, 項目, 前, 後)}。欄の数が違う行・理由に番号の無い行は ValueError"""
    allowed = set()
    for line in text.split("\n"):
        if not line or line.startswith("#"):
            continue
        row = line.split("\t")
        if len(row) != 6 or not REASON.search(row[5]):
            raise ValueError(f"欄が 6 個で、理由に issue か ADR の番号が要る: {line!r}")
        allowed.add(tuple(row[:5]))
    return allowed


def load_allowed():
    with open(ALLOWED, encoding="utf-8") as f:
        return read_allowed(f.read())


def shape_problems(rows, current, compat, allowed):
    """(落とす理由の並び, 知らせるだけの並び)。current は {(obj, 名前): 形}。消えた名前は、読み替え先の形と比べる"""
    out, notes = [], []
    for row in rows:
        obj, name, before = row[0], row[1], row[7]
        key = (obj, name) if (obj, name) in current else (obj, compat.get(name, ""))
        if key not in current:
            continue  # 消えた名前は problems が扱う
        label = f"{obj} {name}" + ("" if key[1] == name else f" → {key[1]}")
        if not before:
            out.append(f"{label}: 一覧の形が空（--update を流す）")
            continue
        a, b = (dict(p.split("=", 1) for p in s.split(";") if "=" in p) for s in (before, current[key]))
        for k in ("dims", "layouts", *WAY_KINDS, "topspeed"):
            x, y = a.get(k, DEFAULTS.get(k, "-")), b.get(k, DEFAULTS.get(k, "-"))
            if x == y or (k == "layouts" and int(y) > int(x)):
                continue
            if k == "topspeed":
                notes.append(f"{label}: topspeed {x} → {y}")
            elif (obj, name, k, x, y) not in allowed:
                out.append(f"{label}: 配った物の {k} が {x} → {y} に変わった（前の版の保存データで崩れる）。わざと変えたなら "
                           f"{os.path.basename(ALLOWED)} に次の 1 行を足し、末尾に理由と issue か ADR の番号を書く:\n"
                           + "\t".join((obj, name, k, x, y, "")))
    return out, notes


# ---- --update（版のタグから一覧を作り直す） ----
def git(*args, data=None):
    return subprocess.run(["git", "-C", AMI, *args], input=data, capture_output=True, check=True).stdout


def tag_names(tag, folders=("src", "src256")):
    """タグの src/・src256/ の dat の {(obj, 名前): 形}"""
    listed = git("ls-tree", "-r", "--full-tree", tag, *("addons/ami/" + f for f in folders)).decode("utf8").splitlines()
    ids = [l.split()[2] for l in listed if l.endswith(".dat") and not l.endswith("/" + check_lib.DONOR_DAT)]
    out = git("cat-file", "--batch", data="".join(i + "\n" for i in ids).encode())
    names, pos = {}, 0
    for _ in ids:
        head = out.index(b"\n", pos)
        size = int(out[pos:head].split()[2])
        text = out[head + 1:head + 1 + size].decode("utf-8-sig")
        pos = head + 2 + size
        blocks = [[]]
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("-"):
                blocks.append([])
            elif line and not line.startswith("#") and "=" in line:
                blocks[-1].append(tuple(line.split("=", 1)))
        names.update(block_shapes(blocks))
    return names


def releases():
    """公開した AMI の GitHub リリース → {タグ: プレリリースか}"""
    out = subprocess.run(["gh", "api", "--paginate", "repos/128na/simutrans-addon-dev/releases", "--jq",
                          '.[] | select(.draft | not) | select(.tag_name | startswith("ami-")) | [.tag_name, .prerelease] | @json'],
                         capture_output=True, check=True).stdout.decode("utf8")
    return dict(json.loads(line) for line in out.splitlines())


def merge(versions, formal, rows):
    """versions は古い順の (タグ, {(obj, 名前): 形})、formal は正式版のタグの集まり、rows は今の一覧。作り直した行を返す。
    替わる物と理由は今の行から引き継ぎ、形はその名前が最後にあった版の値にする。タグに無い行（--next で足してまだタグの無い物など）はそのまま残す"""
    old = {(r[0], r[1]): r for r in rows}
    new = dict(old)
    for key in set().union(*(n for _, n in versions)):
        has = [i for i, (_, names) in enumerate(versions) if key in names]
        gone = versions[has[-1] + 1][0] if has[-1] + 1 < len(versions) else ""
        kind = FORMAL if any(versions[i][0] in formal for i in has) else PRE
        hand = old[key][5:7] if key in old else ["", ""]
        new[key] = [*key, versions[has[0]][0], kind, gone, *hand, versions[has[-1]][1][key]]
    return [new[k] for k in sorted(new)]


def update(next_version):
    tags = git("tag", "-l", "ami-*").decode().split()
    published = releases()
    missing = sorted(set(published) - set(tags))
    if missing:
        sys.exit(f"手元に無いタグがある（git fetch --tags を流す）: {' '.join(missing)}")
    tags.sort(key=lambda t: int(git("log", "-1", "--format=%ct", t)))
    # 256 px の試し版（ami-256-*）は物の一部だけを配ったので、版の並びに入れない（入れると、ほかの物がそこで消えたことになる）
    versions = [(t, tag_names(t)) for t in tags if not t.startswith("ami-256-")]
    known = set().union(*(n for _, n in versions))
    for t in tags:
        if t.startswith("ami-256-") and (extra := set(tag_names(t, ("src256",))) - known):
            sys.exit(f"{t} にだけある名前がある（--update を直す）: {sorted(extra)}")
    with open(LIST, encoding="utf-8") as f:
        text = f.read()
    if next_version:
        if not re.fullmatch(r"v\d+(\.\d+)+", next_version):
            sys.exit(f"--next は v1.21 の形で渡す: {next_version}")
        tag = "ami-" + next_version
        if tag in tags:
            sys.exit(f"タグ {tag} はもうある（--next は、まだタグの無い次の版に使う）")
        current = current_names()
        # 前の版の形と違うまま足すと、確かめていない変更が次の「前の値」になる
        changed = shape_problems(read_list(text), current, landmark_names.compat_pairs(), load_allowed())[0]
        if changed:
            sys.exit("\n".join(changed))
        versions.append((tag, current))
    rows = merge(versions, {t for t, pre in published.items() if not pre}, read_list(text))
    head = [l for l in text.split("\n") if l.startswith("#")]
    with open(LIST, "w", encoding="utf-8", newline="") as f:
        f.write("".join(l + "\n" for l in head + ["\t".join(r) for r in rows]))
    print(f"[released_names] {len(versions)} の版から {len(rows)} 行を書いた")


def unlisted(rows, current):
    """dat にあって一覧に無い物（版を出すときは、全部が一覧に要る）"""
    return sorted(set(current) - {(r[0], r[1]) for r in rows})


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--update", action="store_true", help="版のタグから一覧を作り直す")
    ap.add_argument("--next", help="まだタグの無い次の版（v1.21 など）として、手元の dat も足す（--update と使う）")
    ap.add_argument("--require-listed", action="store_true", help="dat の名前が全部一覧にあることも確かめる（版のタグの workflow）")
    args = ap.parse_args()
    if args.next and not args.update:
        ap.error("--next は --update と使う")
    if args.update:
        update(args.next)
    with open(LIST, encoding="utf-8") as f:
        rows = read_list(f.read())
    current = current_names()
    compat = landmark_names.compat_pairs()
    changed, notes = shape_problems(rows, current, compat, load_allowed())
    found = problems(rows, current, compat) + changed
    if args.require_listed:
        found += [f"{obj} {name}: 一覧に無い（タグを付ける前に --update --next v<番号> を流してコミットする）"
                  for obj, name in unlisted(rows, current)]
    for line in notes:
        print(f"（知らせ）{line}")
    for line in found:
        print(line)
    print(f"[released_names] 配った名前 {len(rows)} 個、問題 {len(found)} 件")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
