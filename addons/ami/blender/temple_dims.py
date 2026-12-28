"""寺社の塀（temple_wall.py。#1715）の位置と寸法。山門（temple_gate.py。#1717）も同じ値を読んで、門を塀の線に寄せる。Blender を使わない。

座標は 1 マス = 10（26.4m）、マスの中心が原点。高さは歩道の敷石の上面（sidewalk の SIDEWALK_H + PAVING_TH）から測る。
画面（pak128）で、水平 1 = 横 6.4px・縦 3.2px、高さ 1 = 7.84px。
"""
from collections import namedtuple

WALL_LINE = 0.40      # マスの辺から塀の中心の線まで（内側へ）
END_GAP = 0.06        # 塀の切れる端（門の口）で、マスの辺から笠の端まで
END_BODY = 0.20       # 同じく、マスの辺から塀の本体まで

Wall = namedtuple("Wall", "h eave_z t base_t base_h roof_w")   # 全体の高さ（棟の上）・笠の軒の上の縁の高さ・壁の厚み・石の基礎の厚みと高さ・笠の幅（軒から軒）

# 築地塀（tsuiji）: 画面で約 10px（白い面 約 5.5px）。約 7px では等倍で柵や縁石に見えた
TSUIJI = Wall(h=1.28, eave_z=0.95, t=0.28, base_t=0.36, base_h=0.14, roof_w=0.54)
TSUIJI_H, TSUIJI_EAVE_Z, TSUIJI_T, TSUIJI_BASE_T, TSUIJI_BASE_H, TSUIJI_ROOF_W = TSUIJI

# 板塀（itabei）。高さは築地塀と同じ
ITABEI = Wall(h=1.28, eave_z=1.10, t=0.14, base_t=0.24, base_h=0.13, roof_w=0.36)
ITABEI_H, ITABEI_EAVE_Z, ITABEI_T, ITABEI_BASE_T, ITABEI_BASE_H, ITABEI_ROOF_W = ITABEI
