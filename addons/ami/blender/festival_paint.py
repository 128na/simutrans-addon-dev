"""祭りの物（#2278）を画面の画素で塗る共通の部品。提灯の列（festival_lantern.py）と、のぼり旗などが使う。

Blender で描くと 8px の提灯や旗が 1 つずつ違う形になるので、画素で塗る。大きさは pak128 の px。座標はタイル 1 辺 10、x+y が画面の横、x−y が縦、z が上。
"""
import math

import numpy as np
import sidewalk_lights as SL
from sheetlib import cells as C
from sheetlib import core

N = C.CELL
KX, KY, KZ = 6.4, 3.2, 7.84          # 世界の 1 が画面で何 px か（x+y → 横、x−y → 縦、z → 上）
# 夜に光る色の鍵。W = 昼は白・夜は黄みの白、o = 昼は淡い藤色・夜は黄、R = 昼も夜も赤、G = 昼も夜も変わらない明るい灰
LIGHTS = {k: core.SPECIAL[n][0] for k, n in (("W", "light_white"), ("o", "window_lit1"), ("R", "light_red"), ("G", "grey5"))}


class Canvas:
    """1 セルの絵。特殊色は控えておき、ふつうの色の仕上げの後に塗る"""

    def __init__(self, pal):
        self.pal = pal
        self.im, self.marks = np.zeros((N, N, 4), np.uint8), {}

    def put(self, x, y, c):
        """画素 (x, y) を塗る。c は pal か LIGHTS の鍵、または RGB"""
        if not (0 <= x < N and 0 <= y < N):
            return
        self.marks.pop((x, y), None)
        if isinstance(c, str) and c in LIGHTS:
            self.marks[x, y] = LIGHTS[c]
            c = (255, 255, 255)
        self.im[y, x] = (*(self.pal[c] if isinstance(c, str) else c), 255)

    def stamp(self, x, y, rows):
        """文字の絵を塗る。(x, y) は絵の上の辺の中央"""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    self.put(x + i - len(row) // 2, y + j, ch)

    def done(self):
        """仕上げた RGBA"""
        out = self.im.copy()
        out[..., :3], _ = C.finalize(np.dstack([out[..., :3], np.full((N, N), 255, np.uint8)]))
        for (x, y), rgb in self.marks.items():
            out[y, x, :3] = rgb
        return out


def ipx(x, y, z):
    """歩道の敷石の面から高さ z の点の画素"""
    return math.floor(N / 2 + (x + y) * KX), math.floor(C.ROAD_CY + (x - y) * KY - (z + SL.Z0) * KZ)


def over(dst, src):
    """src のほうが不透明な画素だけを dst に写す（先に描いた絵は上に残り、後の絵は下に敷かれる）"""
    on = src[..., 3] > dst[..., 3]
    dst[on] = src[on]
