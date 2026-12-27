"""行灯・障子・提灯の紙を、夜に橙になる色にする（#1580）。

紙の材質は light_white（昼 #E3E3FF・夜 #FFFFE3）で描く。夜がほぼ白で、石灯籠の橙とそろわないので、描き終えたシートの紙の画素の
3 つに 2 つを window_lit1（昼 #C1B1D1・夜 #D3C380。旅館の横の窓と同じ夜の色）に置き換える。全部を置き換えると昼の紙が藤色の板に
見えるので、1 つは light_white に残す。呼ぶのは wa_parts・onsen・wa_lamps・wa_railings・onsen_bridge のシートの保存の直前。これらで描く物に light_white を足すと
同じように置き換わる（白いままにしたい灯りは、別の呼び出しで描く）。材質の段で混ぜないのは、特別な色の面どうしを画面で接させると境が別の色になるため
（docs/reference/pak-image-color.md）。
"""
import numpy as np

from sheetlib import cells as C
from sheetlib.core import SPECIAL


def warm(rgba):
    """シート（高さ, 幅, RGBA）の紙の画素を書き換えて返す。模様はマスごとの座標で決める（どのマスも同じ模様になる）"""
    paper = (rgba[..., :3] == np.array(SPECIAL["light_white"][0])).all(axis=2) & (rgba[..., 3] > 0)
    y, x = np.indices(paper.shape)
    rgba[paper & (((x % C.CELL) + (y % C.CELL)) % 3 != 0), :3] = SPECIAL["window_lit1"][0]
    return rgba
