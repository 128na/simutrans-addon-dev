"""斜張橋に見せる補助の way（AMI #382）のシート（共通の描画の道具 sheetlib の一部。tools/README.md）。

高架の線路・道路の脇の列に敷く way で、手前（南・東の列）と奥（北・西の列）の 2 物を合わせて 1 本の橋に見せる。絵は主塔・ケーブル・桁の帯で、
本線の側の縁に寄せて描く。1 つの物は 7 マスで、地形の坂の形で描き分ける（平らな向きの絵と坂の絵。SIS の橋と同じ使い方。docs/objects/roadside.md の
「斜張橋の作り」）。

橋は 7 マス分を 1 つの形として作り、タイルごとに、形をそのタイルの中心と土台の段の分だけ動かして描き、そのタイルの持ち分（本線の側へ寄せた位置の
画面の縦の帯。両端のタイルは外側まで）だけを残す。形をタイルの境で切らないので、境に段や切り口が出ない（画面の 1 マスの送りは整数の画素）。

シートは 4 行: 行は 夏の東西・夏の南北・雪の東西・雪の南北、列はタイル（東西は西から東、南北は北から南）。
その右は 1 列空けて、行 0 がアイコン、行 1 がカーソル（icons.py が書く。位置は sheet_rows の STAYED_ICON_CELL・STAYED_CURSOR_CELL）。
"""
import os

import numpy as np
from mathutils import Vector

from sheet_rows import STAYED_BASES, STAYED_ICON_CELL  # タイルごとの土台の段とアイコンのセル。dat を書く側も同じ定義を読む（#438）

from . import sheetlib as _s
from .cells import THIN_ALPHA, cut_alpha, load_rgba8, make_sheet, render_cell, save_rgba
from .core import CELL, H, SCALE, TILE, box, clear_models, material, mesh_object, noisy_material, set_anchor, tiled_concrete_material

# 寸法。横の位置の単位はタイル、高さは pak128 の画面の px。今の形は精細化のラウンド 1（#933、2026-12-19）でユーザーが選んだ組
# （docs/records/2026-12-19_ami-stayed-refine-round1.md）
STAYED_HALF = 3.5      # 橋の長さの半分
STAYED_TOP = 92        # 本線の路面からの主塔の高さ
STAYED_LEG = 32        # 主塔の脚の長さ（路面から地面まで。高架は 2 段）
STAYED_CABLES = 8      # 主塔の片側のケーブルの本数
STAYED_HARP_LOW = 14   # ハープ形: 取り付けの高さの間隔の起点（桁の上面から。いちばん下の取り付けは起点から 1 間隔上の約 23px）。いちばん上は主塔の頭の 3px 下で、その間を 8 等分に散らす
STAYED_CABLE_END = 0.12  # いちばん外のケーブルを橋の端から内へ寄せる量
STAYED_CABLE_R = 0.075   # ケーブルの角柱の半径（Blender の単位）
STAYED_GIRDER_H = (-5, 1)  # 桁の下面と上面
STAYED_DECK_W = 0.09       # 張り出した床版の幅（厚み STAYED_DECK_T。桁の上面から下へ）
STAYED_DECK_T = 2
STAYED_WEB_W = 0.05        # 床版の下の腹（陰になる細い箱）の幅。色は肌の中ほどの色の STAYED_WEB_SHADE 倍
STAYED_WEB_SHADE = 0.62
STAYED_PYLON_W = 0.075     # 主塔の太さ（A 字の脚の角柱は幅の 0.8 倍、頭の箱は 4/3 倍）
STAYED_A_SPREAD = 0.20     # A 字の主塔の脚の根元の開き（橋の向きに ±。脚は主塔の頭の 1px 上で 1 本になる）
STAYED_BEAM = (0.30, 4)    # 桁の下の横梁の長さ（橋の向き）と高さ（桁の下面から下へ）
STAYED_RAIL_PITCH = 1 / 8  # 欄干の支柱の間隔（タイル）。欄干は外側（本線と反対）の床版の縁に立つ
STAYED_RAIL_H = (3.2, 4.4)  # 欄干の支柱の高さと笠木の上端（桁の上面から）
STAYED_RAIL_W = 0.016      # 欄干の支柱・笠木の太さ
STAYED_SNOW_H = 3.0        # 雪の絵の、桁と主塔の頭に積もる雪の厚み
STAYED_SNOW_WIDE = 1.5     # 桁の雪の幅（床版の幅に対する倍率。両脇へ張り出す）
# 橋の横の位置（自分のタイルの中心からの南向き・南北の橋では東向きのずれ）。手前の物は北（西）の縁へ、奥の物は南（東）の縁へ寄せる。
# 道路の高架は床がタイルいっぱいなので自分のタイルの縁。線路の高架は床が中心から約 0.25 タイルまでなので、本線のタイルへはみ出す
STAYED_V = {("road", "front"): -0.50, ("road", "back"): 0.50, ("rail", "front"): -0.75, ("rail", "back"): 0.80}

# 主塔の脚ごとの台（#1882。進捗管理が 3 案から選んだ）。水面でも地面でも同じ絵なので、下端は脚の下端（路面から -STAYED_LEG）にそろえ、
# 上へだけ作る。1 段は (下の半幅, 上の半幅, 下の高さ, 上の高さ)。半幅はタイル（u・v とも同じ）、高さは脚の下端からの px。
# タイルの持ち分（画面の幅 64px）に入るのは、脚の開き + 半幅の 2 倍が 0.5 まで。線路の奥の物には付けない（脚が本線の床に隠れ、台だけが
# 床の縁からかけらになって出る）
STAYED_FOOT = ((0.085, 0.085, 0, 4), (0.085, 0.055, 4, 8))
STAYED_NO_FOOT = (("rail", "back"),)
STAYED_FOOT_WET = 2.2        # 台の裾の、濡れて暗い帯の高さ（px）。水際と地面の境を締める
STAYED_FOOT_WET_SHADE = 0.36  # 帯の色（肌の中ほどの色に対する倍率）
STAYED_FOOT_SIDE_SHADE = 0.70  # 側面の色（同上）。上面と同じ色だと、日の当たる側で上面と側面がつながって塊に見える
STAYED_FOOT_RIM = 0.8        # 上の縁の、上面と同じ明るい色の帯の高さ（px）
STAYED_FOOT_SNOW_H = 1.2     # 台の上面に積もる雪の厚み（px）

_CONCRETE = ((0.585, 0.585, 0.555), 0.12, 2.5)  # 桁・主塔の肌: 中ほどの色に ±12% のまだら（tiled_concrete_material の粒 2.5）
_SNOW = ((0.80, 0.84, 0.90), (0.92, 0.95, 0.99), 30.0)
# 夏のケーブル: 画面で 175〜195 の明るい灰（#1422。白いと、手前と奥の 16 本が重なる所が白い塊になった）。自分の光を主にして、向きによる明るさの差を小さくする
_CABLE_RGB, _CABLE_EMIT = (0.30, 0.30, 0.30), 1.15
_CABLE_SNOW_RGB = (0.24, 0.26, 0.30)  # 雪の絵: 白いケーブルは雪の地面に埋もれるので灰色にする
_RAILING_RGB = (0.46, 0.48, 0.50)     # 鋼の欄干


def _pos(u, v, h, ns):
    """(橋の向きの u, 横の v) と高さ h px → Blender の座標。東西の橋は u が東・v が南、南北の橋は u が南・v が東"""
    east, south = (v, u) if ns else (u, v)
    return Vector((east * TILE, -south * TILE, h * H / 16))


def _box(cu, cv, h0, h1, du, dv, mat, ns):
    c = _pos(cu, cv, (h0 + h1) / 2, ns)
    sx, sy = (dv, du) if ns else (du, dv)
    mesh_object("stayed", *box(c.x, c.y, c.z, sx * TILE, sy * TILE, (h1 - h0) * H / 16), mat)


def _strut(a, b, radius, mat):
    """a から b への細い角柱"""
    d = b - a
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-6:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(d).normalized()
    corners = [(side + up) * radius, (side - up) * radius, (-side - up) * radius, (-side + up) * radius]
    verts = [a + c for c in corners] + [b + c for c in corners]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
    mesh_object("stayed_cable", verts, faces, mat)


def _frustum(cu, cv, lower, upper, h0, h1, mat, ns):
    """上下の半幅が違ってよい四角の柱（台の 1 段）"""
    def ring(half, h):
        pts = [(-half, -half), (half, -half), (half, half), (-half, half)]
        # _pos は、東西の橋では (u, v) の回る向きを裏返す。面が外を向くように、上から見て反時計回りにそろえる
        return [_pos(cu + u, cv + v, h, ns) for u, v in (pts if ns else pts[::-1])]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    mesh_object("stayed_foot", ring(lower, h0) + ring(upper, h1), faces, mat)


def _foot(du, v, dz, ns, concrete, white):
    """主塔の脚ごとの台。white は雪の材質（夏は None）"""
    wet = material("ami_stayed_foot_wet", tuple(x * STAYED_FOOT_WET_SHADE for x in _CONCRETE[0]), rough=0.9)
    sides = tiled_concrete_material("ami_stayed_foot_side", tuple(x * STAYED_FOOT_SIDE_SHADE for x in _CONCRETE[0]), _CONCRETE[1], _CONCRETE[2])
    base = dz - STAYED_LEG
    for lower, upper, h0, h1 in STAYED_FOOT:
        for cu in (du - STAYED_A_SPREAD, du + STAYED_A_SPREAD):
            foot = h0
            if h0 == 0:  # いちばん下の段の裾は暗い帯
                foot = STAYED_FOOT_WET
                _frustum(cu, v, lower, lower, base, base + foot, wet, ns)
            _frustum(cu, v, lower, upper, base + foot, base + h1 - STAYED_FOOT_RIM, sides, ns)
            _frustum(cu, v, upper, upper, base + h1 - STAYED_FOOT_RIM, base + h1, concrete, ns)
            if white:
                _frustum(cu, v, upper, upper, base + h1, base + h1 + STAYED_FOOT_SNOW_H, white, ns)


def _leg_u(sign, h):
    """A 字の主塔の、sign の側（-1 は u の負の側）の脚の、高さ h px での u（主塔の中心から）"""
    return sign * STAYED_A_SPREAD * (STAYED_TOP + 1 - h) / (STAYED_TOP + 1 + STAYED_LEG)


def _reorigin(origin):
    """いまある部品の原点を origin（橋の基準）に置き直す（形は動かさない）。肌のまだらは Object の座標で決まるので、
    タイルごとに橋を動かして作り直しても、橋の同じ所に同じ模様が出る（タイルの境で模様がずれない）"""
    import bpy
    from mathutils import Matrix
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.name.startswith("clip"):
            continue
        ob.data.transform(Matrix.Translation(-origin))
        ob.location = origin


def _build(tile, v, ns, snow, foot):
    """橋の全体を、タイル tile の中心（土台の段の高さ）を原点にして作る"""
    concrete = tiled_concrete_material("ami_stayed_mottle", _CONCRETE[0], _CONCRETE[1], _CONCRETE[2])
    web = material("ami_stayed_web", tuple(x * STAYED_WEB_SHADE for x in _CONCRETE[0]), rough=0.9)
    white = noisy_material("ami_stayed_snow", _SNOW[0], _SNOW[1], scale=_SNOW[2], rough=0.9)
    cable = material("ami_stayed_cable_snow", _CABLE_SNOW_RGB) if snow else material("ami_stayed_cable", _CABLE_RGB, emit=_CABLE_EMIT)
    du = -(tile - 3)          # このタイルの中心が原点になるように、橋を u の向きに動かす
    dz = -16 * STAYED_BASES[tile]  # このタイルの土台の段の分だけ下げる（本体は絵をタイルの土台の高さに置く）
    lo, hi = STAYED_GIRDER_H
    L, TOP, PW = 2 * STAYED_HALF, STAYED_TOP, STAYED_PYLON_W
    out = -1.0 if v > 0 else 1.0  # 外側（本線と反対）の v の向き。手前の物（v<0）は +v、奥の物は -v
    # 桁: 張り出した床版と、その下の陰になった細い腹
    _box(du, v, hi - STAYED_DECK_T + dz, hi + dz, L, STAYED_DECK_W, concrete, ns)
    _box(du, v, lo + dz, hi - STAYED_DECK_T + dz, L, STAYED_WEB_W, web, ns)
    # 鋼の欄干（外側の床版の縁に、笠木と支柱）
    steel = material("ami_stayed_railing", _RAILING_RGB, rough=0.5)
    rh, rt = STAYED_RAIL_H
    ve = v + out * (STAYED_DECK_W / 2 - STAYED_RAIL_W / 2)
    _box(du, ve, hi + rh + dz, hi + rt + dz, L, STAYED_RAIL_W, steel, ns)
    for i in range(int(round(L / STAYED_RAIL_PITCH)) + 1):
        _box(du - L / 2 + i * STAYED_RAIL_PITCH, ve, hi + dz, hi + rh + dz, STAYED_RAIL_W, STAYED_RAIL_W, steel, ns)
    # A 字の主塔（橋の向きに開く 2 本の脚）と、桁の下の横梁、頭の箱
    for sign in (-1, 1):
        _strut(_pos(du + _leg_u(sign, -STAYED_LEG), v, -STAYED_LEG + dz, ns), _pos(du, v, TOP + 1 + dz, ns), PW * TILE / 2 * 0.8, concrete)
    if foot:
        _foot(du, v, dz, ns, concrete, white if snow else None)
    _box(du, v, lo - STAYED_BEAM[1] + dz, lo + dz, STAYED_BEAM[0], PW, concrete, ns)
    cap = PW * 4 / 3
    _box(du, v, TOP + dz, TOP + 3 + dz, cap, cap, concrete, ns)
    if snow:
        _box(du, v, hi + dz, hi + STAYED_SNOW_H + dz, L, STAYED_DECK_W * STAYED_SNOW_WIDE, white, ns)
        _box(du, v, TOP + 3 + dz, TOP + 3 + STAYED_SNOW_H + dz, cap, cap, white, ns)
    # ハープ形のケーブル: 取り付けを主塔の高さに均等に散らし、同じ側の脚に付ける
    for sign in (-1, 1):
        for i in range(1, STAYED_CABLES + 1):
            end = sign * (STAYED_HALF - STAYED_CABLE_END) * i / STAYED_CABLES
            top = hi + STAYED_HARP_LOW + (TOP - 3 - hi - STAYED_HARP_LOW) * i / STAYED_CABLES
            _strut(_pos(du + _leg_u(sign, top), v, top + dz, ns), _pos(du + end, v, hi + dz, ns), STAYED_CABLE_R, cable)
    _reorigin(_pos(du, v, dz, ns))


def _own_columns(tile, v, ns):
    """このタイルが持つセルの列（True）。橋を寄せた位置の線の、画面の横 1 マス分（半分の幅は 32px）。両端のタイルは外側まで"""
    x = np.arange(CELL) + 0.5
    centre = CELL / 2 + (v if ns else -v) * 64 * SCALE
    left, right = x >= centre - 32 * SCALE, x < centre + 32 * SCALE
    first, last = tile == 0, tile == len(STAYED_BASES) - 1
    # 東西の橋は西（0 番）が画面の左、南北の橋は北（0 番）が画面の右
    if ns:
        first, last = last, first
    return (left | first) & (right | last)


def stayed_sheet(sheet, host, side):
    """斜張橋に見せる way のシート。host は "rail" か "road"（本線）、side は "front"（南・東の列）か "back"（北・西の列）"""
    set_anchor(128 * SCALE)  # タイルの中心（高架の床の高さ）をセルの真ん中に（dat のオフセット -64,-32）
    v = STAYED_V[(host, side)]
    cells = {}
    for snow in (False, True):
        for ns in (False, True):
            row = (2 if snow else 0) + (1 if ns else 0)
            for tile in range(len(STAYED_BASES)):
                clear_models()
                _build(tile, v, ns, snow, (host, side) not in STAYED_NO_FOOT)
                name = f"{sheet}_{row}_{tile}"
                img = load_rgba8(render_cell(name)).copy()
                # 細い線は半透明になるので、THIN_ALPHA 以上覆われた画素を不透明にし、ほかは透明にする
                own = _own_columns(tile, v, ns)[None, :]
                cut_alpha(img, THIN_ALPHA, own)
                path = os.path.join(_s.WORK, name + "_cut.png")
                save_rgba(path, img)
                cells[(row, tile)] = path
    make_sheet(cells, 4, STAYED_ICON_CELL[1] + 1, os.path.join(_s.SRC, sheet + ".png"))
