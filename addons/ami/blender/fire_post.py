"""消防団の詰所（#2270。catalog.FIRE_POST_BUILDINGS）の形。1×1 の名所の建物で、正面は -y。町家（machiya.py）の列に混ぜて置く。

    gable = 妻入りの細い 2 階建て。1 階は赤いシャッターと脇の戸、瓦の小庇の上に赤い丸灯、2 階に手すりの付いた引き違い窓
    side = 平入りの低い 2 階建て。車庫 1 台分の赤い折れ戸（3 枚）と脇の戸、通りの角の柱に赤い丸灯
特定の消防団や町の名前・消防章・字は描かない。看板は付けない。
正面が裏へ回る向きの手掛かり: 裏の赤い両開きの戸（資機材の出し入れ口）。gable は裏口の赤い灯、side は角の柱の灯も見える。
夜に光るのは赤い丸灯だけ。窓の灯りと足元の光は付けない。丸灯は交番（半径 0.38）より小さくする。
赤い丸灯の昼と夜の色は koban.glass_globes、座標・描く流れ・シートの並びは wa_parts.py（1 マス = 10）。瓦・正面の地面・窓の高さは町家にそろえる。
建物の脇は地面を描かず、本体の地面を見せる。舗装は車庫の前のたたきだけ。寸法は世界の単位だけで書く。
"""
import koban
import machiya
import shrine
import sheetlib as R
import wa_materials
import wa_parts
from koban import APRON, MORTAR, STEEL, lifted
from sheetlib import depot_model as M
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.depot_model import box, cyl, fbox, flat

EAVE = 0.42                                  # 軒の出（gable の妻の壁の引っ込みと同じ）
RED = (lifted("fp_red", (0.50, 0.030, 0.022), 0.10, 0.6), lifted("fp_red_shade", (0.62, 0.040, 0.030), 0.24, 0.6))            # 扉の赤の (日なた, 日陰)
RED_LINE = (lifted("fp_red_line", (0.27, 0.016, 0.014), 0.08), lifted("fp_red_line_shade", (0.36, 0.022, 0.020), 0.18))       # 扉の筋・合わせ目
WHITE = wa_parts.pair("fp_white", (0.66, 0.645, 0.59), (0.84, 0.82, 0.76), 0.03)          # gable の外壁: 明るいモルタル
SAND = wa_parts.pair("fp_sand", (0.62, 0.535, 0.385), (0.80, 0.69, 0.50), 0.03)           # side の外壁: 黄みのあるモルタル
ALUMI = lifted("fp_alumi", (0.56, 0.57, 0.57), 0.10, 0.6)      # シャッターの箱
RAILING = lifted("fp_railing", (0.40, 0.42, 0.43), 0.10, 0.6)  # 2 階の手すり。濃い灰にすると、雪の庇の上に黒い点が並ぶ
LADDER = lifted("fp_ladder", (0.27, 0.165, 0.085), 0.10, 0.9)   # はしごの木。明るい壁の前で段が読める濃さ
BAG = lifted("fp_bag", (0.42, 0.385, 0.30), 0.10, 0.9)          # 土のう
TRACK = lifted("fp_track", (0.52, 0.53, 0.63), 0.5, 0.9)       # 雪かきの跡。雪と同じ色みで少し暗い


def shutter(k, side, plane, u0, u1, top):
    """赤いシャッター: 横の筋と、上の箱・両脇の溝"""
    s = side == k.shade
    k.add(ALUMI, fbox(side, plane, u0 - 0.16, u1 + 0.16, 0, top + 0.20, 0, 0.08))
    k.add(RED[s], fbox(side, plane, u0, u1, 0.06, top, 0.02, 0.12))
    n = 4
    k.add(RED_LINE[s], *(fbox(side, plane, u0, u1, top * i / n - 0.07, top * i / n + 0.07, 0.03, 0.13) for i in range(1, n)))


def leaves(k, side, plane, u0, u1, top, n, glass=True):
    """赤い折れ戸・両開きの戸 n 枚。glass なら上に小窓（灯らない）"""
    s, w = side == k.shade, (u1 - u0) / n
    k.add(wa_parts.TIMBER, fbox(side, plane, u0 - 0.16, u1 + 0.16, 0, top + 0.16, 0, 0.07))
    k.add(RED[s], fbox(side, plane, u0, u1, 0.06, top, 0.02, 0.12))
    k.add(RED_LINE[s], *(fbox(side, plane, u0 + w * i - 0.08, u0 + w * i + 0.08, 0.06, top, 0.03, 0.13) for i in range(1, n)))
    if glass:
        k.add(M.SKY, *(fbox(side, plane, u0 + w * i + 0.24, u0 + w * (i + 1) - 0.24, top - 0.58, top - 0.24, 0.03, 0.14) for i in range(n)))


def side_door(k, side, plane, u0, u1, top):
    """人の戸: 木の枠、上はガラス、下は板"""
    k.add(wa_parts.SASH, fbox(side, plane, u0 - 0.14, u1 + 0.14, 0, top + 0.14, 0, 0.07))
    k.add(M.SKY, fbox(side, plane, u0, u1, 0.66, top, 0.02, 0.11))
    k.add(wa_parts.RAIL, fbox(side, plane, u0, u1, 0.10, 0.56, 0.02, 0.11))


def rail(k, side, plane, u0, u1, z):
    """2 階の窓の前の金属の手すり: 横の棒 2 本と両端の束（間の束は 1px の点に散るので入れない）"""
    k.add(RAILING, *(fbox(side, plane, u0, u1, z + o, z + o + 0.14, 0.22, 0.36) for o in (0.06, 0.34)))
    k.add(RAILING, *(fbox(side, plane, u, u + 0.16, z, z + 0.48, 0.22, 0.36) for u in (u0, u1 - 0.16)))
    if k.snow:
        k.add(P.SNOW, fbox(side, plane, u0, u1, z + 0.48, z + 0.57, 0.20, 0.38))


def ladder(k, side, plane, u, top, foot=0.62, w=0.72):
    """壁に立て掛けた木のはしご。u は中心、top は上の端の高さ、foot は足元の壁からの離れ"""
    sign = 1 if side == "e" else -1

    def at(v, z):
        return sign * (plane + 0.10 + foot * (1 - z / top)), v, z
    for v in (u - w / 2, u + w / 2):
        k.add(LADDER, wa_parts.beam(at(v, 0.02), at(v, top), 0.15, -0.07, 0.07))
    n = round(top / 0.46)
    k.add(LADDER, *(wa_parts.beam(at(u - w / 2, top * (i + 0.5) / n), at(u + w / 2, top * (i + 0.5) / n), 0.10, -0.06, 0.06) for i in range(n)))


def walls(k, x, yf, yb, top):
    """外壁・石の土台・1 階と 2 階の境の帯"""
    f = k.body(-x, x, yf, yb, 0, top, posts=False)
    for s, (p, a, b) in f.items():
        k.add(H.STONE, fbox(s, p, a - 0.04, b + 0.04, 0, 0.26, 0, 0.08))
    return f


def grounds(k, x, yf, yb, u0, u1):
    """正面は町家と同じ土と石の縁、車庫の前（u0〜u1）だけたたき。脇と裏は壁ぎわの土だけ"""
    if k.snow:
        k.ground(M.SNOW_OPEN, box(-5, 5, -5, machiya.SNOW_YARD, M.UNDER, 0.0))
        k.ground(TRACK, box(u0 + 0.5, u1 - 0.5, -5, yf, M.UNDER, 0.01))
        return
    k.ground(machiya.EARTH, box(-5, 5, -5, yf, M.UNDER, 0.0), box(-x - 0.6, x + 0.6, yf, yb + 0.6, M.UNDER, 0.0))
    k.ground(machiya.KERB, box(-5, 5, -5, -4.62, M.UNDER, 0.03))
    k.ground(APRON, box(u0 - 0.1, u1 + 0.1, -5, yf, M.UNDER, 0.04))


def tiles(k):
    """屋根の瓦を町家と同じ色・筋の間隔にする。棟の端の鬼瓦は、屋根の上に角のように突き出るので付けない"""
    k.roof, plane, ridge = machiya.tone(1.0), k.plane, k.ridge

    def plain_ridge(p, q, big=True, ends=False):
        if big and k.snow:                                  # 棟の切り口まで雪で包む（白い屋根の端に黒い点を残さない）
            k.add(k.snow_roof[0], wa_parts.beam(p, q, 0.60, 0, 0.46))
        else:
            ridge(p, q, big, False)
    k.ridge = plain_ridge
    k.plane = lambda poly, z, flow, step=machiya.STEP, w=0.32, grid=0.0, ribs=True: plane(poly, z, flow, step, w, grid, ribs)


def canopy_ends(k, x):
    """正面の庇の左右の端。正面が裏へ回る向きでは縮める（壁の角の外に、浮いた切れ端でのぞく）"""
    return x - 1.0 if k.layout > 1 else x


def wall_lamp(k, side, plane, u, z, r):
    """壁から腕を出した赤い丸灯。z は玉の中心"""
    k.add(STEEL, fbox(side, plane, u - 0.09, u + 0.09, z - r - 0.22, z - r - 0.06, 0, 0.50))
    koban.globe(k, u, (-1 if side == "s" else 1) * (plane + 0.46), z, r)


def post_gable(k):
    """妻入りの細い 2 階建て"""
    x, yf, yb, ze, slope = 2.35, -3.0, 2.3, 3.45, 0.52
    g0, g1 = -2.0, 0.72
    grounds(k, x, yf, yb, g0, g1)
    tiles(k)
    walls(k, x, yf, yb, ze + EAVE * slope - 0.06)
    k.gable(-x - EAVE, x + EAVE, yf - EAVE, yb + EAVE, ze, slope, axis=1, wall=k.wall, inn=EAVE - 0.04, lattice=False)
    # 正面
    shutter(k, "s", -yf, g0, g1, 1.58)
    side_door(k, "s", -yf, 1.20, 1.98, 1.46)
    y0, w = yf - 0.55, canopy_ends(k, x + 0.1)
    k.plane([(-w, y0), (w, y0), (w, yf), (-w, yf)], lambda u, y: 1.74 + (y - y0) * 0.34, 1)
    k.add(wa_parts.TIMBER, box(-w, w, y0, y0 + 0.14, 1.58, 1.76))
    machiya.win(k, "s", -yf, -0.62, 2.0, 2.50, 3.08)
    rail(k, "s", -yf, -1.86, 0.62, 2.14)
    wall_lamp(k, "s", -yf, 1.55, 2.70, LAMP)
    # 両脇
    for s in "ew":
        for u in (-1.5, 0.9):
            koban.sash_window(k, s, x, u, 1.0, 2.44, 3.00, False)
        k.add(STEEL, fbox(s, x, yb - 0.34, yb - 0.17, 0.1, ze - 0.1, 0, 0.16))       # 雨どい
    ladder(k, "e", x, -1.30, 2.05)
    koban.sash_window(k, "w", x, -0.3, 1.5, 0.88, 1.44, False)
    # 裏
    leaves(k, "n", yb, -0.95, 0.95, 1.50, 2, glass=False)
    k.add(P.SNOW if k.snow else MORTAR, box(-1.25, 1.25, yb, yb + 0.50, 1.70, 1.84))
    koban.sash_window(k, "n", yb, 0.95, 1.0, 2.44, 3.00, False)
    wall_lamp(k, "n", yb, -0.85, 2.62, LAMP)
    k.bush(3.35, 1.5, 0.50, 0.95, 41)


def sandbags(k, x, y):
    """脇に積んだ土のう（3・2 段）"""
    for z, us in ((0.0, (-0.62, 0.0, 0.62)), (0.24, (-0.31, 0.31))):
        k.add(BAG, *(box(x - 0.24, x + 0.24, y + u - 0.27, y + u + 0.27, z, z + 0.22) for u in us))
    if k.snow:
        k.add(P.SNOW, box(x - 0.22, x + 0.22, y - 0.58, y + 0.58, 0.46, 0.56))


def post_side(k):
    """平入りの低い 2 階建て"""
    x, yf, yb, ze, slope = 2.75, -2.9, 1.5, 3.05, 0.46
    g0, g1 = -2.30, 0.42
    grounds(k, x, yf, yb, g0, g1)
    tiles(k)
    walls(k, x, yf, yb, ze + EAVE * slope - 0.06)
    k.gable(-x - EAVE, x + EAVE, yf - EAVE, yb + EAVE, ze, slope, axis=0, wall=k.wall, inn=EAVE - 0.04, lattice=False)
    # 正面
    leaves(k, "s", -yf, g0, g1, 1.56, 3)
    side_door(k, "s", -yf, 1.20, 1.96, 1.44)
    w = canopy_ends(k, x)
    k.add(MORTAR, box(-w, w, yf - 0.34, yf, 1.74, 1.87))
    if k.snow:
        k.add(P.SNOW, box(-w + 0.02, w - 0.02, yf - 0.32, yf, 1.87, 1.98))
    for u in (-1.45, 1.25):
        machiya.win(k, "s", -yf, u, 1.5, 2.18, 2.66)
    # 通りの角の柱
    px, py = -3.75, -3.75
    k.add(H.STONE, box(px - 0.26, px + 0.26, py - 0.26, py + 0.26, 0, 0.18))
    k.add(STEEL, cyl(px, py, 0.13, 0.1, 3.36, n=8))
    koban.globe(k, px, py, 3.89, POLE_LAMP)      # 裏からも、柱の上の端ごと棟の上に見える高さ
    # 両脇
    for s in "ew":
        machiya.win(k, s, x, -0.7, 1.1, 2.18, 2.72)
        k.add(STEEL, fbox(s, x, yb - 0.34, yb - 0.17, 0.1, ze - 0.1, 0, 0.16))
    ladder(k, "e", x, -2.10, 2.50)
    koban.sash_window(k, "w", x, -1.5, 1.1, 0.86, 1.36, False)
    sandbags(k, -x - 0.36, 0.35)
    # 裏
    leaves(k, "n", yb, -2.2, 0.0, 1.46, 2, glass=False)
    k.add(P.SNOW if k.snow else MORTAR, box(-2.5, 0.3, yb, yb + 0.44, 1.66, 1.80))
    koban.sash_window(k, "n", yb, 1.45, 1.2, 0.86, 1.36, False)
    for u in (-1.1, 1.45):
        machiya.win(k, "n", yb, u, 1.1, 2.18, 2.66)
    k.bush(2.5, yb + 0.62, 0.45, 0.85, 43)


KINDS = {"gable": (post_gable, WHITE), "side": (post_side, SAND)}
LAMP, POLE_LAMP = 0.32, 0.37                 # 赤い丸灯の半径（壁、柱）。柱の灯を 0.32 にすると 4px の四角に見える
LOOK = wa_materials.Look(tile=0.7, wall=1.0)      # 隣の町家と同じ濃さ


def _build(kind):
    def build(m, layout):
        k = wa_parts.Builder(m, layout, wa_parts.KAWARA, KINDS[kind][1])
        KINDS[kind][0](k)
        return k
    return build


def sheet(name, kind):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の足元の光・雪の足元の光、列 = 向き（正面が南・東・北・西）"""
    wa_parts.sheet(name, (1, 1), _build(kind), LOOK)
    shrine._finish(R.sheet_path(name + ".png"))
    koban.glass_globes(R.sheet_path(name + ".png"))
