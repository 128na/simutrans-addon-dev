"""モノレール・リニアの行き止まりの車止め（group "endstop"。where="end"。AMI #685）。
在来線の車止め（track_parts の buffer_*）と同じく、緩衝器（両脇の支え・受けの梁・緩衝板）と標識灯の柱の組で、色は黒。"""
import math

from .core import Part, box, merge
from .maglev_parts import _to_end_wall
from .track_parts import _end_frame

_M_ENDSTOP = ("endstop_frame", (0.04, 0.04, 0.045), 0.6)
_M_ENDSTOP_WHITE = ("endstop_white", (0.95, 0.93, 0.85), 0.5, 0.0, 0.0, "light_white")


def endstop_parts(z, half, datum="rail", tall=False, hang=False, to_wall=False):
    """z は載せる面の高さ（hang なら吊る面の高さで、下へ作る）。half は緩衝器の半幅（0.6 で頭打ち）。
    tall は持ち分の外へ上下にはみ出す形（桁の上・下）。高さのある部品は select_walls が側壁に数えるので、側壁の版の残し方（walls）が
    "both" でない描き分けでは消える。to_wall は常電導の桁（始点を端の壁の位置まで延ばす。#684）。
    灯の面は light_white の指定だが、重ねた絵では特殊色が落ちるので、今の AMI のシートでは夜に光らない"""
    up = -1.0 if hang else 1.0
    w = min(half, 0.6)
    # (端から線路の側への距離, 横の位置, 下の高さ, 上の高さ, 線路に沿う長さ, 横幅)
    frame = [(0.35, s * (w - 0.1), 0.0, 0.75, 0.55, 0.2) for s in (-1, 1)]          # 両脇の支え
    frame += [(0.55, 0.0, 0.45, 0.85, 0.25, 2 * w), (0.72, 0.0, 0.45, 0.85, 0.1, 2 * w)]  # 受けの梁、緩衝板
    frame += [(0.1, 0.0, 0.0, 1.45, 0.14, 0.14), (0.1, 0.0, 1.45, 1.95, 0.36, 0.5)]     # 標識灯の柱と灯箱
    white = [(0.29, 0.0, 1.55, 1.85, 0.03, 0.34)]                                      # 灯の面

    def place(boxes):
        def shape(path, k):
            if to_wall:
                path = _to_end_wall(path)[0]
            p0, d, n = _end_frame(path)
            geo = []
            for t, u, z0, z1, st, su in boxes:
                c = p0 + d * t + n * u
                geo.append(box(c.x, c.y, z + up * (z0 + z1) / 2, st, su, z1 - z0, rot=math.atan2(d.y, d.x)))
            return merge(geo)
        return shape

    return tuple(Part(mat[0], datum, "gauge", mat, place(boxes), "endstop", "end", tall=tall, thin=tall)
                 for mat, boxes in ((_M_ENDSTOP, frame), (_M_ENDSTOP_WHITE, white)))
