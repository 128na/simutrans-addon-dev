"""ベンチの形・寸法・色（ここ 1 か所。#1456）。まっすぐなベンチは bench_parts()。円いベンチは、同じ断面 PLANKS・FRAME を円に沿って回して作れる。

座標は 1 = タイルの 1/10（約 1.15m）。x = ベンチの長さの向き、−y = 座る人の前、z = 敷石の上面から。Blender を使わない。
"""
METAL = (0.040, 0.043, 0.048)      # 金物の色（ベンチの脚・時計の柱・案内板の枠で共通）。広場の灯の黒より少し明るい
WOOD = (0.46, 0.245, 0.105)        # 木の色
LENGTH, DEPTH, SEAT_Z, BACK_Z = 2.40, 0.95, 0.58, 1.34   # 長さ・奥行き・座面の高さ・背の高さ
LEG_W = 0.16                       # 脚・肘掛けの幅
_D = DEPTH / 2
# 断面 (y0, y1, z0, z1)
PLANKS = {"seat": (-_D, _D - 0.20, SEAT_Z - 0.13, SEAT_Z), "back": (_D - 0.22, _D - 0.08, SEAT_Z + 0.20, BACK_Z)}   # 木
FRAME = {"front_leg": (-_D + 0.10, -_D + 0.28, 0, SEAT_Z - 0.10), "back_leg": (_D - 0.22, _D - 0.02, 0, BACK_Z - 0.06)}   # 金物の脚
# 肘掛けつきの脚。両端だけに使う（中央にも付けると、等倍で 2 つの箱に見える）
ARM = {"arm_post": (-_D + 0.10, -_D + 0.28, 0, SEAT_Z + 0.26), "back_leg": FRAME["back_leg"], "arm": (-_D + 0.10, _D - 0.02, SEAT_Z + 0.17, SEAT_Z + 0.28)}


def bench_parts(length=LENGTH):
    """まっすぐなベンチ 1 脚の箱 [(材質 "metal"・"wood", x0, x1, (y0, y1, z0, z1))]"""
    h, w = length / 2, LEG_W / 2
    end = h - 0.09
    out = [("metal", x - w, x + w, sec) for x, frame in ((-end, ARM), (0.0, FRAME), (end, ARM)) for sec in frame.values()]
    return out + [("wood", -h, h, sec) for sec in PLANKS.values()]
