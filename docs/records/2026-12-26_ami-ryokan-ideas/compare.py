"""見比べの画像を作る（#1527）。python3 compare.py <シートの置き場> <出力の置き場>
昼・夜は本体の色の式（tools/zoom_preview.py）で落とした合成で、ゲームの画面ではない。"""
import os
import sys

from compose import SRC, Canvas, building, cell, load, table, view

NAMES = {"a": "A", "b": "B", "c": "C", "d": "D"}
FACE = ("正面が南", "正面が東", "正面が北", "正面が西")


def street(sheets, snow=0, night=0):
    """今ある物（木造の駅舎・木立）と同じ縮尺で並べる"""
    cv = Canvas(900, 520, (290, 96), snow, night)
    old = {n: load(os.path.join(SRC, n + ".png")) for n in ("ami_rail_station", "ami_grove_deep")}
    cv.put(cell(old["ami_rail_station"], snow, 0), 0, 0)
    for k, x in (("a", 1), ("b", 2), ("d", 3), ("c", 4)):
        building(cv, sheets[k], 0, 2 if k == "c" else 1, snow, x, 0)
    cv.put(cell(old["ami_grove_deep"], 4 if snow else 0, 0), 6, 0, (-64, -32))
    cv.put(cell(old["ami_rail_station"], snow, 1), 0, 2)
    for k, x in (("d", 1), ("a", 2), ("b", 3)):
        building(cv, sheets[k], 1, 1, snow, x, 2)
    building(cv, sheets["c"], 2, 2, snow, 4, 2)
    return cv.image()


def main(src, out):
    sheets = {k: load(os.path.join(src, f"ryokan_{k}.png")) for k in NAMES}
    for k, name in NAMES.items():
        s, n = sheets[k], 2 if k == "c" else 1
        rows = [[(f"{name} {t} {FACE[lay]}", view(s, lay, n, snow, night)) for lay in range(4)]
                for t, snow, night in (("夏", 0, 0), ("雪", 1, 0), ("夜", 0, 4), ("雪の夜", 1, 4))]
        for scale in (1, 3):
            table(rows, scale, os.path.join(out, f"turns_{k}_{scale}x.png"))
        table([[(f"{name} 元の色", view(s, lay, n, raw=True)), (f"{name} 8 段の色", view(s, lay, n))] for lay in (0, 1)], 3, os.path.join(out, f"steps_{k}_3x.png"))
    for scale in (1, 2):
        table([[("左から 木造の駅舎・A・B・D・C・木立（奥）／駅舎・D・A・B・C の裏（手前）", street(sheets))], [("雪", street(sheets, 1))], [("夜", street(sheets, 0, 4))]], scale,
              os.path.join(out, f"beside_{scale}x.png"))


if __name__ == "__main__":
    main(*sys.argv[1:3])
