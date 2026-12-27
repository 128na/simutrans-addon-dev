"""行灯・障子・提灯の紙を、夜に橙になる色にする（#1580）。

紙の材質は light_white（昼 #E3E3FF・夜 #FFFFE3）で描く。夜がほぼ白で、石灯籠の橙とそろわないので、描き終えたシートの紙の
面（上下左右につながる画素の 1 まとまり）ごとに、中心より少し上の 3 分の 1 を light_white に残し、縁と下側を window_lit1
（昼 #C1B1D1・夜 #D3C380。旅館の横の窓と同じ夜の色）に置き換える。夜は芯が明るく縁が橙の灯った紙に、昼は縁に薄い影のある紙に
見える。画素を交互に混ぜると 2 倍の画面で点々の柄が見えた。呼ぶのは wa_parts・onsen・wa_lamps・wa_railings・onsen_bridge の
シートの保存の直前。これらで描く物に light_white を足すと同じように置き換わる（白いままにしたい灯りは、別の呼び出しで描く）。
材質の段で分けないのは、特別な色の面どうしを画面で接させると境が別の色になるため（docs/reference/pak-image-color.md）。
"""
import numpy as np

from sheetlib import cells as C
from sheetlib.core import SPECIAL

WHITE_SHARE = 1 / 3  # 紙の面のうち light_white のまま残す割合
LIFT = 0.15          # 白の芯を面の中心から上へずらす量（面の高さに対する割合）


def _faces(paper):
    """paper（bool の 2 次元）の上下左右につながるまとまりを、画素 (y, x) の一覧で返す。マスの境はまたがない"""
    left = set(zip(*(v.tolist() for v in np.nonzero(paper))))
    while left:
        start = left.pop()
        face, stack = [start], [start]
        while stack:
            y, x = stack.pop()
            for n in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if n in left and n[0] // C.CELL == y // C.CELL and n[1] // C.CELL == x // C.CELL:
                    left.remove(n)
                    face.append(n)
                    stack.append(n)
        yield face


def _by_light(face):
    """面の画素を、白の芯に近い順に並べる"""
    ys, xs = [p[0] for p in face], [p[1] for p in face]
    h, w = max(ys) - min(ys) + 1, max(xs) - min(xs) + 1
    cy, cx = (max(ys) + min(ys)) / 2 - LIFT * h, (max(xs) + min(xs)) / 2
    return sorted(face, key=lambda p: (((p[1] - cx) / (w / 2 + 0.5)) ** 2 + ((p[0] - cy) / (h / 2 + 0.5)) ** 2, p))


def warm(rgba):
    """シート（高さ, 幅, RGBA）の紙の画素を書き換えて返す。形が同じ面は、どのマスでも同じ模様になる"""
    paper = (rgba[..., :3] == np.array(SPECIAL["light_white"][0])).all(axis=2) & (rgba[..., 3] > 0)
    for face in _faces(paper):
        for y, x in _by_light(face)[int(len(face) * WHITE_SHARE + 0.5):]:
            rgba[y, x, :3] = SPECIAL["window_lit1"][0]
    return rgba
