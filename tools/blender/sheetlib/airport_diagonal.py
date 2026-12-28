"""大型空港の斜めの搭乗棟（AMI。#1768。ADR 0064）: 直線・隅の半分・継ぎ目（右曲がり・左曲がり）・先端。どれも 1 升・4 向きで、奥の絵だけ。

升の角どうしを通る棟（幅 20m。まっすぐの棟と同じ）を、続きの升の分まで作って描き、見えている点の世界座標が自分の升に入る画素だけを残す。
棟が横切る升は 2 種類: 角から角へ抜ける升（直線・継ぎ目・先端）と、その隣の、1 つの隅だけを棟がかすめる升（隅の半分）。

向き 0 の置き方（世界の x = 東・y = 北。向き 1〜3 は、ほかの建物と同じ回し方: 南 → 東 → 北 → 西）:
    直線 = 南西の角 ↔ 北東の角、隅の半分 = 北西の隅、継ぎ目 = 西の辺 → 南東の角、先端 = 南西の角から入る（丸い先が北東）
左曲がりの継ぎ目（#1793）は右曲がりを南北に裏返した形（向き 0 = 西の辺 → 北東の角）。形だけを裏返し、日の向きは変えない。
画面では、向き 0・2 の直線が横の対角、1・3 が縦の対角。直線の屋上は 2 通り（0・1 = 越屋根、2・3 = 空調機の置き場と塔屋）。

升の境で絵が続く決まり: 窓・板・筋・明かり取りの割りは棟の座標（a = 棟に沿う向き、0 が升の中心）で決め、1 升（2 * DL）でくり返し、180 度回しても同じにする。
向きで変える物（屋上の機器・板の濃淡・窓の灯）は、升の内側に収まる物だけにし、隣の升の分は描かない。

影: 縦の対角の棟は日が真横から当たるうえ、画面では横に伸びて見えるので、同じ高さだと影の帯がまっすぐの棟の 2 倍余りの太さに見える。
影を落とす物だけを低くして、画面での帯の太さをまっすぐの棟（南北）とそろえる（SHADE）。
"""
import math

import numpy as np

from . import airport as A, airport_concourse as K, airport_terminal as T, station_building as SB
from .cells import load_rgba8, render_cell, save_rgba
from .core import CELL, clear_models, make_material, mesh_object
from .depot import building_ground
from .depot_model import _prism

M, E, Z1, Z2, ZT, HW = K.M, K.E, K.Z1, K.Z2, K.ZT, K.HW
R2 = math.sqrt(0.5)
DL = E / R2                        # 升の中心から角まで
BAYS = 13                          # 1 升の窓・筋の間の数（まっすぐの棟の間とほぼ同じ幅になる）
BAY = 2 * DL / BAYS
PART = DL / 2                      # 1 階のシャッターと窓の間
FAR = 2 * DL                       # 続きの棟を作る長さ（升の中心から）
BEND = HW * (math.sqrt(2) - 1)     # 継ぎ目の折れ点の、中心からのずれ
SHADE = 1 / math.sqrt(5)           # 縦の対角の棟の、影を落とす高さの倍率（帯の太さは、まっすぐが影の長さの 2/√5・縦の対角が 2 倍に比例する）
ROOMS, ROOMS_B = "wwodwwdwowwdw", "wwodowwdwwwdw"      # 1 升分の窓の間（ROOMS_B は、升の内側の 5 間だけを替えた物）
BRIGHT = (1, 4, 8, 11)             # 明かり取りの、空を映す明るい間（裏返しても同じ並び）
SB.TONES.update({"ad_stain": ("#929da8", 0.0)})        # 屋根の雨の跡


class Strip:
    """棟の座標（原点 o・x 軸が d）で部品を置く Kit。部品の側が move を書き換えても、棟の座標からの動きになる"""

    def __init__(self, kit, o, d):
        self.__dict__.update(kit=kit, at=K.frame(o, d))
        self.move = None

    def __setattr__(self, name, value):
        setattr(self.kit, name, (lambda v: self.at(value(v))) if name == "move" and value else self.at if name == "move" else value)

    def __getattr__(self, name):
        return getattr(self.kit, name)

    def done(self):
        self.kit.move = None


# ---------------------------------------------------------------- 棟の部品（棟の座標）
def wall(s, side, lo, hi, m0=0.0, m1=0.0, other=False):
    """棟の壁 1 面。side = -1 が a の向きに見て右・1 が左。t は壁に沿う座標（外から見て左から右。0 が升の中心）で、lo・hi は両端、m0・m1 は角の余白"""
    s.move = K.frame((0, side * HW), (-side, 0))
    u0, u1 = lo + m0, hi - m1
    grid = [(i - BAYS / 2) * BAY for i in range(-2 * BAYS, 3 * BAYS + 1)]
    cuts = [u0, *[c for c in grid if u0 + 0.35 < c < u1 - 0.35], u1]
    for a, b in zip(cuts, cuts[1:]):
        i = math.floor(((a + b) / 2 + DL) / BAY)
        T.curtain(s, "s", 0, a, b, Z1 + 0.22, Z2 - 0.34, 1, sky=Z2 - 0.70, rooms=(ROOMS_B if other and 0 <= i < BAYS else ROOMS)[i % BAYS])
    for i in range(-8, 12):
        a, b = (i - 2) * PART, (i - 1) * PART
        if lo + 0.2 < a < hi - 0.2:
            s.face("at_joint", "s", 0, a - 0.06, a + 0.06, 0.2, Z1 - 0.2, 0.015)
        p, q = max(a, lo), min(b, hi)
        if q - p < 1.2:
            continue
        c, w = (p + q) / 2, min(2.0, q - p - 0.7)
        if i % 2 == 0 and w > 1.6:
            T.shutter(s, "s", 0, c, w, 1.16)
        else:
            T.curtain(s, "s", 0, c - w / 2 - 0.2, c + w / 2 + 0.2, 0.55, 1.32, max(1, round(w)), sky=1.10, rooms="dwo")
    s.face("dim", "s", 0, lo + (0.3 if m0 else 0), hi - (0.3 if m1 else 0), Z1 - 0.35, Z1 - 0.2, 0.15)
    s.move = None


def plates(s, poly, other):
    """平らな屋根の板 1 枚ごとの濃淡と、升の内側だけの雨の跡"""
    roles = ("at_roof", "ac_roof_b", "at_roof", "ac_roof_c", "at_roof")
    y0 = HW - 0.2
    for i in range(-2 * BAYS, 3 * BAYS):
        a, b = (i - BAYS / 2) * BAY, (i + 1 - BAYS / 2) * BAY
        for j in range(5):
            c, d = max(-y0, (j - 2.5) * 4 * M), min(y0, (j - 1.5) * 4 * M)
            corners = [(x, y) for x in (a + 0.01, b - 0.01) for y in (c + 0.01, d - 0.01)]
            if not all(K.inside(poly, *p) for p in corners):
                continue
            m, n = min((i % BAYS, j), (BAYS - 1 - i % BAYS, 4 - j))        # 180 度回しても同じ
            own = all(abs(x) + abs(y) < DL for x, y in corners)
            role = roles[(i * 3 + j * 2 + i * j + 1) % 5 if own and other else (m * 7 + n * 3 + m * n) % 5]
            if role != "at_roof":
                s.box(role, a, b, c, d, Z2 - 0.05, Z2 + 0.008)
    for a, n, h in ((-3.1, 1, 1.5), (-0.9, -1, 2.3), (0.7, 1, 1.9), (3.0, -1, 1.7)) if not other else ((-2.5, -1, 1.8), (0.4, -1, 2.2), (1.9, 1, 1.6), (3.3, 1, 1.4)):
        if all(K.inside(poly, a, n * y) for y in (1.0, 1.0 + h)):
            s.box("ad_stain", a - 0.1, a + 0.1, *sorted((n * 1.0, n * (1.0 + h))), Z2, Z2 + 0.014)


def roof(s, pts, other=False):
    """屋根の板と筋（pts の辺 1・3 が続きの側）"""
    if not s.snow:
        plates(s, K.offset(pts, {1, 3}, -0.2), other)
    K.ribs(s, pts, {1, 3}, BAY)


def light(s, i0, i1):
    """中央の明かり取り（間の番号 i0〜i1。升の角は間の境）"""
    K.spine(s, ((i0 - BAYS / 2) * BAY, 0), ((i1 - BAYS / 2) * BAY, 0), i1 - i0, bright=[i - i0 for i in range(i0, i1) if i % BAYS in BRIGHT])


def lantern(s):
    """明かり取りをまたぐ越屋根: 四方が窓。縦の対角の向きでも、手前の窓が見える"""
    x, y, z = 2.0, 1.55, Z2 + 1.22
    s.box("st_white", -x - 0.12, x + 0.12, -y - 0.12, y + 0.12, Z2 - 0.05, Z2 + 0.14)
    s.box("at_wall", -x, x, -y, y, Z2, z - 0.1)
    for side, plane, u, n in (("s", y, x, 4), ("n", y, x, 4), ("e", x, y, 3), ("w", x, y, 3)):
        T.curtain(s, side, plane, -u + 0.08, u - 0.08, Z2 + 0.26, z - 0.24, n, rooms="wdww" if side in "sn" else "wow", w=0.15)
    T.roof(s, -x - 0.18, x + 0.18, -y - 0.18, y + 0.18, z - 0.06, z + 0.06, sides="snew", ribs=4, t=0.17)
    SB.skylights(s, -x + 0.35, x - 0.35, -0.62, 0.62, z + 0.06, 4)


# ---------------------------------------------------------------- 4 物
def ground_shadow(k, s, pts, diagonal=True):
    """地面へ影を落とす床の形（s の座標）。diagonal は斜めの部分"""
    at = s.at if s else (lambda v: v)
    k.ghosts.append(([tuple(at((x, y, 0))) for x, y in pts], diagonal))


def run(k, o, d, lo, hi, other=False):
    """続きの棟（両端が続く）。o は棟の通る升の中心"""
    s = Strip(k, o, d)
    p = [(lo, -HW), (hi, -HW), (hi, HW), (lo, HW)]
    ground_shadow(k, s, p)
    K.shell(s, p, {1, 3})
    roof(s, p, other)
    wall(s, -1, lo, hi, other=other)
    wall(s, 1, -hi, -lo, other=other)
    light(s, math.ceil(lo / BAY + BAYS / 2), math.floor(hi / BAY + BAYS / 2))
    return s


def build_diagonal(k):
    other = k.layout >= 2
    s = run(k, (0, 0), (R2, R2), -FAR, FAR, other)
    if other:
        T.louvre_yard(s, -2.6, 0.5, 1.35, 3.0, Z2)
        T.penthouse(s, 0.4, 2.0, -2.9, -1.5, Z2, 0.95)
        K.gear(s, ((-1.9, -2.2, 1.6, 1.0, 0.5),), ((2.4, 2.0), (3.3, 1.9)))
    else:
        lantern(s)
        K.gear(s, ((2.6, -2.55, 1.6, 1.0, 0.5),), ((1.2, 2.6), (2.1, 2.6)))
    s.done()


def build_fill(k):
    s = run(k, (-2 * E, 0), (R2, R2), -DL, DL + FAR)
    if k.layout < 2:                                   # 両側に置くと、棟の縁に機器が等間隔に並んで見える
        K.gear(s, vents=((DL - 0.7, -2.6), (DL + 0.4, -2.6)))
    s.done()


def build_joint(k):
    b, pad = BEND, {5}
    s = Strip(k, (0, 0), (R2, -R2))
    far = [tuple(s.at((FAR, y, 0)))[:2] for y in (-HW, HW)]
    p = [(-E, -HW), (-b, -HW), *far, (b, HW), (-E, HW)]
    s.done()
    ground_shadow(k, None, [(-3 * E, -HW), (-b, -HW), (b, HW), (-3 * E, HW)], False)
    K.shell(k, p, {2, *pad})
    west = [(-E, -HW), (-b, -HW), (b, HW), (-E, HW)]
    if not k.snow:
        K.sheets(k, K.offset(west, {1, 3}, -0.2), 0)
    K.ribs(k, west, {1, 3})
    K.facade(k, p[0], p[1], 0, 0.24, "side", 0)
    K.facade(k, p[4], p[5], 0.24, 0, "side", 2)
    K.open_end(k, p[5], p[0])
    K.spine(k, (-E - K.PAD, 0), (0, 0), 5)
    k.move, size = K.edge_frame((-b * 0.94, -HW * 0.94), (b * 0.94, HW * 0.94))      # 折れ目の筋
    k.box("roof_snow_rib" if k.snow else "at_rib", 0, size, -0.09, 0.09, Z2, Z2 + (0.12 if k.snow else 0.03))
    k.move = None
    s = Strip(k, (0, 0), (R2, -R2))
    east = [(b, -HW), (FAR, -HW), (FAR, HW), (-b, HW)]
    ground_shadow(k, s, east)
    roof(s, east)
    wall(s, -1, b, FAR, m0=0.24)
    wall(s, 1, -FAR, b, m1=0.24)
    light(s, 6, 19)
    K.gear(s, ((2.5, 2.4, 1.6, 1.0, 0.5),), ((2.6, -2.4), (3.4, -2.3)))
    s.done()
    T._octa(k, "st_white", 1.25, Z2 - 0.05, 1.25, Z2 + 0.3)
    T._octa(k, "sk_glass_snow" if k.snow else "st_sky_l", 1.1, Z2 + 0.3, 0.1, Z2 + 1.05)
    K.gear(k, ((-3.0, 2.3, 1.7, 1.1, 0.5),), ((-3.6, -2.3), (-2.7, -2.3)))


def build_end(k):
    c = 1.7                                            # まっすぐの先端と同じ丸み。升の角の内側に収まる
    s = Strip(k, (0, 0), (R2, R2))
    p = [(-FAR, -HW), *((c + 2.95 * math.sin(t), -HW * math.cos(t)) for t in (math.pi * i / 6 for i in range(7))), (-FAR, HW)]
    n = len(p)
    ground_shadow(k, s, p)
    K.shell(s, p, {n - 1})
    if not s.snow:
        plates(s, K.offset(p, {n - 1}, -0.2), False)
    K.ribs(s, p, {n - 1}, BAY)
    wall(s, -1, -FAR, c, m1=0.24)
    wall(s, 1, -c, FAR, m0=0.24)
    for i in range(1, 7):
        K.facade(s, p[i], p[i + 1], 0.24, 0.24, "full", i)
    light(s, -6, 7)
    K.rotunda(s, (c, 0), 2.2)
    K.gear(s, ((-2.7, 2.4, 1.6, 1.0, 0.5),), ((-3.3, -2.3), (-2.4, -2.3)))
    s.done()


def build_joint_left(k):
    """左曲がりの継ぎ目: 右曲がりを、向きを回す前に南北（y）で裏返す"""
    turn = k.turn
    k.turn = lambda x, y: turn(x, -y)
    k.flipped = True                                   # 裏返すと面の表裏が逆になるので、draw で戻す
    build_joint(k)


KINDS = {"concourse_diagonal": build_diagonal, "concourse_diagonal_fill": build_fill, "concourse_diagonal_joint": build_joint,
         "concourse_diagonal_joint_left": build_joint_left, "concourse_diagonal_end": build_end}
T.BUILDERS.update(KINDS)


# ---------------------------------------------------------------- 描く
def draw(name, kind, layout, snow):
    """1 つの向き・季節の絵。airport_terminal の _draw と同じ決まりで、自分の升の画素だけを残す"""
    clear_models()
    k = T.Kit(layout, snow)
    KINDS[kind](k)
    solids = k.objects()
    if getattr(k, "flipped", False):
        for ob in solids:
            ob.data.flip_normals()
    w = E + 0.5
    plate = mesh_object("airport_plate", [(-w, -w, A.PLANE_Z), (w, -w, A.PLANE_Z), (w, w, A.PLANE_Z), (-w, w, A.PLANE_Z)], [(0, 1, 2, 3)], make_material(A._PLATE_MAT))
    across = (layout + (kind == "concourse_diagonal_joint")) % 2       # 斜めの部分が画面の縦の対角（左曲がりは斜めの向きが 90 度違うので、ここには含めない）
    ghosts = []
    for q, diagonal in k.ghosts:
        base = [(*k.turn(v[0], v[1]), 0.0) for v in q]
        ghosts.append(mesh_object("airport_ghost", *_prism(base, [(x, y, ZT * (SHADE if diagonal and across else 1)) for x, y, _ in base]), make_material(A._PLATE_MAT)))
    for ob in solids:                                  # 地面の影は ghosts だけが落とす
        ob.hide_render = True
    rgb, _ = T._ground(name, [plate], ghosts, layout, snow, False, lit=99.5)
    for ob in solids:
        ob.hide_render = False
    for ob in (plate, *ghosts):
        ob.hide_render = True
    path = render_cell(name)
    top = load_rgba8(path).copy()
    T._crisp_mask(name, path)
    SB._level(top, np.zeros(top.shape[:2], bool))
    mask = SB._read_mask(path)
    solid = top[..., 3] >= 128
    which = K.owners(name, solids, (3, 3), solid)      # 自分の升を真ん中にした 3×3 升の番号
    mine = which == 4
    if kind.startswith("concourse_diagonal_joint"):     # まっすぐの棟へ続く端は、ほかの棟と同じく、隣の升へ PAD だけ出す
        x, y = k.turn(-1, 0)
        mine |= which == (y + 1) * 3 + x + 1
    mine &= solid
    a = np.where((solid & ~mine)[..., None], 0.0, top[..., 3:] / 255.0)
    im = np.dstack([np.rint(top[..., :3] * a + rgb * (1 - a)), np.full((CELL, CELL), 255)]).astype(np.uint8)
    ground = building_ground()
    im[~ground] = 0
    over = mine & ~ground
    im[over, :3], im[over, 3] = top[over, :3], 255
    T.close_upper(im)
    im[:, :CELL // 2 - 64] = 0                         # 升の幅の外は出さない
    im[:, CELL // 2 + 64:] = 0
    mask[~mine | (im[..., 3] == 0)] = 0
    save_rgba(path[:-4] + "_mask.png", mask)
    save_rgba(path, im)
    return path


T.DRAWERS.update(dict.fromkeys(KINDS, draw))
