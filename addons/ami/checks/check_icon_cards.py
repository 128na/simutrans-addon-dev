"""アイコン・カーソルの札の中身（色の種類と字）が、控えと同じかの検査（#767）。check.sh が呼ぶ。Python の標準ライブラリだけで動く。

    python -X utf8 checks/check_icon_cards.py
    python -X utf8 checks/check_icon_cards.py --self-test
    python -X utf8 checks/check_icon_cards.py --update   # 控えを書き直す

src/ の dat の全部の物（icon を持つ物。icons.py と同じ）について、blender/icon_info.py（icons.py が絵にする中身と同じ関数）で札の中身を引き、
check_icon_cards.txt と比べる。catalog.NAME_KINDS の色や字の誤り、物の足し忘れ・消し忘れは、Blender を流さずにここで落ちる。
色の種類が icon_info.WAY_BG に無い物と、icon_font.bdf に無い字を使う物も失敗にする（icons.py はそこで止まる）。
意図して変えた・物を足したときは --update で控えを書き直し、差分を読んでコミットする。256（src256/）は dat の名前が同じ（check_scaled.py）なので見ない。
控えにあるのは札の中身と絵の種類（icons.py の kind）だけ。下の絵・字の形・置く位置は見ない。控えを書き直しただけではアイコンは変わらないので、
icons.py も流し直して PNG とセルの控え（*.icon_cells.txt。check_icons.py が見る）をコミットする。
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
sys.path.append(os.path.join(HERE, "blender"))
import icon_info  # noqa: E402  tools/blender も sys.path に足す
from donor_dat import DONOR_DAT  # noqa: E402

CARDS_FILE = os.path.join(HERE, "checks", "check_icon_cards.txt")
HEADER = """# アイコン・カーソルの札の中身の控え（#767。checks/check_icon_cards.py --update が書き、比べる）。空欄は -
# 地の色の行: 色 <種類> <左上の RGB> <右下の RGB>
# 物の行: <物> <色の種類> <絵の種類> <左上の字> <右上> <左下の記号> <右下の字> <カーソルの札>
"""


def card(d):
    """dat 1 つの控えの行と、icons.py が止まる理由の並び"""
    info = icon_info.describe(d)
    p = icon_info.icon_parts(info)
    plate = icon_info.plate_label(info)
    top_right = "+".join(n for n, on in (("稲妻", p["bolt"]), (icon_info.OLD_MARK, p["old"])) if on)
    bottom_left = "+".join(x for x in (p["struct"], p["curve"]) if x)
    errors = []
    if info["way"] not in icon_info.WAY_BG:
        errors.append(f"色の種類 {info['way']} が icon_info.WAY_BG に無い")
    words = (p["head"], p["mark"], plate, icon_info.OLD_MARK if p["old"] else None)
    missing = sorted({run for w in words if w for run in re.findall(icon_info.WORD_RUNS, w)
                      if len(run) == 1 and run not in icon_info.glyphs()})
    if missing:
        errors.append(f"icon_font.bdf に字が無い: {' '.join(missing)}（docs/objects/icons.md の「字を足す」）")
    cursor = "+".join(x for x in ("稲妻" if p["bolt"] else None, plate) if x)
    fields = (d["name"], info["way"], info["kind"], p["head"], top_right, bottom_left, p["mark"], cursor)
    return " ".join(x or "-" for x in fields), errors


def cards(dats):
    """控えの本文の行（色の行と物の行）と、失敗の並び"""
    lines = ["色 %s %d,%d,%d %d,%d,%d" % (way, *c0, *c1) for way, (c0, c1) in sorted(icon_info.WAY_BG.items())]
    objects, errors = [], []
    for d in dats:
        if "icon" not in d:
            continue  # 踏切はアイコンを持たない
        try:
            line, bad = card(d)
        except (KeyError, ValueError) as e:
            errors.append(f"{d.get('name')}: 札の中身を決められない: {e!r}")
            continue
        objects.append(line)
        errors += [f"{d['name']}: {m}" for m in bad]
    return lines + sorted(objects), errors


def diff(want, have):
    """控え（want）と今（have）の違いの文。行の頭（色の行は 2 語、物の行は物の名前）で突き合わせる"""
    def keyed(lines):
        return {" ".join(x.split(" ")[:2 if x.startswith("色 ") else 1]): x for x in lines}

    w, h = keyed(want), keyed(have)
    return ([f"控えと違う: {w[k]} → {h[k]}" for k in sorted(w.keys() & h.keys()) if w[k] != h[k]]
            + [f"控えに無い: {h[k]}" for k in sorted(h.keys() - w.keys())]
            + [f"控えにあるが今は無い: {w[k]}" for k in sorted(w.keys() - h.keys())])


def self_test():
    d = dict(name="ami_rail_ballast_old", obj="way", icon="x.0.0", topspeed="160")
    lines, errors = cards([d])
    assert not errors and "ami_rail_ballast_old rail way 160 旧 - - 160" in lines, (lines, errors)
    assert diff(lines, lines) == []
    assert len(diff(lines, cards([dict(d, topspeed="130")])[0])) == 1
    assert len(diff(lines, cards([])[0])) == 1
    assert cards([dict(d, name="ami_nothing")])[1], "知らない名前を通した"
    saved = dict(icon_info.WAY_BG), dict(icon_info.glyphs())
    try:
        del icon_info.WAY_BG["rail"], icon_info.glyphs()["旧"]
        assert len(cards([d])[1]) == 2, "無い色の種類か無い字を通した"
    finally:
        icon_info.WAY_BG.update(saved[0])
        icon_info.glyphs().update(saved[1])
    print("check_icon_cards: self-test OK")


def main(update=False):
    # check_lib.read_dats でなく icons.py と同じ読み方にする（絵にする中身と同じ物を見る）
    dats = [icon_info.read_dat(p) for p in sorted(glob.glob(os.path.join(HERE, "src", "*.dat")))
            if os.path.basename(p) != DONOR_DAT]
    have, errors = cards(dats)
    if not errors and update:
        with open(CARDS_FILE, "w", encoding="utf8", newline="\n") as f:
            f.write(HEADER + "".join(x + "\n" for x in have))
        print(f"check_icon_cards: {CARDS_FILE} を書いた（{len(have)} 行）")
        return 0
    if not update:
        with open(CARDS_FILE, encoding="utf8") as f:
            want = [x for x in f.read().splitlines() if x and not x.startswith("#")]
        changed = diff(want, have)
        if changed:
            errors += changed + ["意図した変更なら python -X utf8 checks/check_icon_cards.py --update で控えを書き直し、差分を読んでコミットする。"
                                 "アイコンが変わるので icons.py も流し直し、PNG と控えもコミットする"]
    if update and errors:
        errors.append("控えは書いていない（上の失敗を直してから --update）")
    for e in errors:
        print(f"check_icon_cards: {e}", file=sys.stderr)
    if not errors:
        print(f"check_icon_cards: OK（{len(have)} 行）")
    return 1 if errors else 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        sys.exit(main(update="--update" in sys.argv))
