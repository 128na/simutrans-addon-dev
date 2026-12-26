"""車庫（building の depot）など、1 タイルの建物のシートで共通に使う物（AMI。#112）。車庫の形は depot_model.py・depot_kinds.py。

本体は車庫を、道が 1 方向だけに出る平らな行き止まりのタイルに建てる。layout は道の出る向きで、0 = 南・1 = 東・2 = 北・3 = 西
（simtool.cc の tool_build_depot_t::tool_depot_aux）。building の絵のキーは [layout][y][x][高さ][動き][季節]
（descriptor/writer/building_writer.cc）。手前の絵（frontimage）は乗り物の後に描かれ、高さは 1 段だけ。
入口が手前の向き（layout 0・1）の奥の絵には、壁の内側の地面（コンクリート。船の車庫は水面）を、影を付けない平らな色で足す（#500）。
足さないと、戸口の奥に下の地面（草）が見える。下の way の行き止まりの絵が塗っている画素は抜くので、way は戸口の奥まで見える。
抜く形は、車庫の種類ごとに決めた way のシートから取る（AMI は pak128 のシートで、256 は 2 倍に拡大。_depot_way_pixels）。way のシートを描き直したら、車庫も描き直す。
入口が奥の向き（layout 2・3）の床は手前の絵に隠れて見えないので、描かない。

形は入口を南（Blender の -y）に置いて作り、layout ごとに Z 軸のまわりに 90 度ずつ回す（南 → 東 → 北 → 西）。
回した後に画面の手前に来る 2 面（南・東）の壁と屋根を手前の絵、奥の 2 面（北・西）の壁を奥の絵にする。
入口が手前（layout 0・1）なら、乗り物は手前の壁の開口から見え、屋根と壁に隠れる。入口が奥（layout 2・3）なら、手前は閉じた壁になる。

絵の位置: タイルの中心をセルの (CELL / 2, GROUND_CY + BUILDING_DROP) に置き、dat のオフセットは BUILDING_OFFSET（pak128 は -64,-96。256 は倍）。
pak128 のタイルの中心は (64, 95)（線路・踏切の絵と同じ。cells の GROUND_CY = 127 にオフセット -32）なので、上へ 191px の余白がある（256 は倍）。
BUILDING_OFFSET は tools/blender/sheet_rows.py の定義で、dat を書く側（addons/ami/blender/ami_dat.py の DEPOT_OFFSET）も同じ物を読む。ここでは、道路の車庫の下の縁の隙間を塞ぐ座標と、床から抜く way の絵を車庫のセルの座標に置くのに使う。
"""
import math

import numpy as np
from mathutils import Vector

from sheet_dims import dim
# dat の offset（画素）。dat を書く側も同じ定義を読む（#302）
from sheet_rows import BUILDING_OFFSET

from .cells import GROUND_CY, _column_mask, _ground_mask_at, cut_alpha, load_rgba8, render_cell, save_rgba
from .core import CELL, H, SCALE, SNOW_RGB, TRANSPARENT, material

BUILDING_DROP = 64 * SCALE          # 建物の絵のタイルの中心を、線路の絵（GROUND_CY）より何 px 下に置くか（上に余白を作る。画素の値なので pak の大きさに比例。#261 の D）
DEPOT_FRONT_SIDES = ("s", "e")            # 画面の手前に来る面（南・東）。この向きの壁は手前の絵にする
_DEPOT_SIDES = ("s", "e", "n", "w")
ALPHA_KEEP = 250                    # この不透明度より薄い輪郭の画素は捨てる（render_layers の _layer と同じ。縁に暗い点が出るため）

DOOR_PX = 26               # 入口の高さ（px）。pak128 の車両の車体はいちばん高いもので 25px（#112 の記録）
# 車庫の屋根の雪の材質。このリポジトリの中では使わないが、pak256 の道具が _depot_mat とこれを借りて坑口の屋根を塗る（消さない）
_M_DEPOT_ROOF_SNOW = ("depot_roof_snow", SNOW_RGB, 0.9)
DEPOT_FLOOR_RGB = (146, 146, 140)                              # 床の色（腰壁に近い明るい灰。影を付けない）
DEPOT_FLOOR_NOISE = (-6, -3, 0, 0, 3, 6)                       # 地面の肌（画素ごとの明るさの揺れ）


class DepotShape:
    """車庫の寸法。door_w は入口の幅、door_h は入口の高さ。water なら中は床でなく水面（色は下の水路の絵から取る）"""

    def __init__(self, door_w, door_h, water=False):
        self.water = water
        self.door_w = door_w
        self.door_h = door_h


def _depot_mat(spec, special=None):
    """材質の組 (名前, 色, 粗さ) か、(名前, 材質を返す関数)（まだらなど）"""
    if len(spec) == 2 and callable(spec[1]):
        return spec[1]()
    name, rgb, rough = spec
    return material(name, rgb, rough=rough, special=special)


def _depot_box(x0, x1, y0, y1, z0, z1):
    """軸に平行な箱（範囲で渡す）"""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return [Vector(p) for p in v], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def _depot_world_side(side, layout):
    return _DEPOT_SIDES[(_DEPOT_SIDES.index(side) + layout) % 4]


def _depot_layer(tag, layout):
    """どの絵に入れるか（"front"・"back"・None = 描かない）。屋根は手前、壁は回した後の面が南・東なら手前で、北・西なら奥。
    中の面は、奥の壁の内側（入口から見える）だけを奥の絵に入れる。手前の壁の内側はカメラに背を向けているので描かない
    （描くと、薄い板の表の面が建物の床の範囲を覆い、入口から下の way が見えなくなった）。
    床は、入口が手前の向きだけ奥の絵に入れる（#500。床からは下の way の絵の形を抜く）"""
    if tag == "floor":
        return "back" if _depot_world_side("s", layout) in DEPOT_FRONT_SIDES else None
    if tag == "roof":
        return "front"
    if tag.startswith("inner_"):
        return None if _depot_world_side(tag[6:], layout) in DEPOT_FRONT_SIDES else "back"
    return "front" if _depot_world_side(tag, layout) in DEPOT_FRONT_SIDES else "back"


def _depot_cover_lower_edge(im):
    """手前の絵の、タイルの下の 2 辺で六角形の内側に残る 1px の隙間を、真上の画素（腰壁）で塞ぐ（pak128。#499）。
    道路の絵（タイル全体を塗り、地面より 1px 下に描く）が、腰壁の下に 1 列おきの点線で見えていた。
    塗るのは各列の六角形の中の一番下の画素だけで、六角形（addons/ami/checks/check_depot.py の HEX。画素の中心で判定）の外は、
    閉じた辺だけ _depot_cover_closed_edge が塗る。真上が透明な列（入口の開口）は塗らない"""
    dx, dy = BUILDING_OFFSET
    for x in range(128):  # タイルの 128px の座標。セルの座標は offset を引いた所
        edge = 96 + (x + 0.5) / 2 if x < 64 else 128 - (x + 0.5 - 64) / 2  # 下の 2 辺の、画素の中心の x での高さ
        cx, cy = x - dx, math.floor(edge - 0.5) - dy
        if im[cy, cx, 3] == 0 and im[cy - 1, cx, 3] == 255:
            im[cy, cx] = im[cy - 1, cx]


def building_ground(slope=None):
    """建物のセルの中で、本体の平らな地面が占める画素（bool）。菱形の中心は 128px の座標で y = 96.5（描画の菱形より 1.5px 下）。
    slope(x, y) は地面の四隅の高さ（世界の座標。坂の建物。無ければ平ら）。描画のまま（菱形の中心は y = 95）だと、下の辺の 1〜3 行が透けて、手前の隣の舗装との間に地面の線が出る（#1305）。256 は列ごとの菱形を 3px 下げる"""
    cy = GROUND_CY + BUILDING_DROP
    return (_ground_mask_at(slope, None, cy + 1.5) if SCALE == 1 else _column_mask(slope, None, cy + 3)) > 0


def _depot_cover_closed_edge(im, mask, layout):
    """閉じた辺（下の 2 辺のうち、道が出ない辺）で、敷地の下の端に透けて残る地面の画素を、真上の車庫の色で塞ぐ（#1281。256 は #1436）。
    描画の下の端は地面の菱形より 1px 上で切れ、下の way の縁が点線で見えていた。どれもこの升の地面の画素で、隣の升へは出ない。
    pak128 は六角形のすぐ外の 1 列おき（1 辺 32 個）で、左右の角は真上がこの升の地面でないので、内側の隣の色にする。
    pak128 より大きいときは、列ごとの地面の菱形（building_ground）の下の端の 1 画素（左右の角の列は内側の隣の色）。mask は特殊色の番号の絵で、同じ画素を写す。口の辺は、道がつながるので塗らない"""
    dx, dy = BUILDING_OFFSET
    if SCALE != 1:
        ground = building_ground()
        for side, tx in zip(DEPOT_FRONT_SIDES, (range(64 * SCALE), range(64 * SCALE, 128 * SCALE))):
            if side == _DEPOT_SIDES[layout]:
                continue
            corner = tx[0] if side == DEPOT_FRONT_SIDES[0] else tx[-1]  # タイルの左右の角の列。真上がこの升の地面でないので、内側の隣の色
            for t in sorted(tx, key=lambda t: t == corner):  # 角は、内側の隣を塗った後
                x = t - dx
                rows = np.nonzero(ground[:, x])[0]
                if not len(rows):
                    continue
                to = rows[-1], x
                frm = (to[0], x + (1 if t == 0 else -1)) if t == corner else (to[0] - 1, x)
                if im[to][3] == 0 and im[frm][3] == 255:
                    im[to], mask[to] = im[frm], mask[frm]
        return
    for side, xs in zip(DEPOT_FRONT_SIDES, (range(0, 64, 2), range(65, 128, 2))):  # 南 = 左下の辺、東 = 右下の辺
        if side == _DEPOT_SIDES[layout]:
            continue
        for x in xs:
            to = (96 + x // 2 if x < 64 else 127 - (x - 64) // 2) - dy, x - dx
            frm = {0: (to[0], to[1] + 1), 127: (to[0], to[1] - 1)}.get(x, (to[0] - 1, to[1]))
            if im[to][3] == 0 and im[frm][3] == 255:
                im[to], mask[to] = im[frm], mask[frm]


def _depot_way_pixels(ref):
    """下の way の絵（シートの 1 セル）を、車庫のセルの座標に置いた (画素の色, 塗っているか, 拡大して使ったか)。
    ref は (シートのパス, 行, 列, offset の x, y[, セルの画素数])。セルの画素数は省くと pak128 の 256 で、offset はそのシートの dat の値。
    描く大きさより小さい絵は拡大して使う（AMI の 256 は 128 の絵を使う。src256 の PNG はコミットしないので、描く順に依らないように）"""
    path, row, col, ox, oy = ref[:5]
    size = ref[5] if len(ref) > 5 else 256
    if size < 256 or size % 256 or CELL % size:
        raise ValueError(f"下の way のセルの画素数 {size} は、256 から {CELL} までの {CELL} の約数にする")
    cell = load_rgba8(path)[row * size:(row + 1) * size, col * size:(col + 1) * size]
    if cell.shape[:2] != (size, size):
        raise ValueError(f"{path} に {size}px のセル {row}.{col} が無い")
    painted = (cell[..., 3] > 0) & np.any(cell[..., :3] != np.array(TRANSPARENT, np.uint8), axis=2)
    ys, xs = np.nonzero(painted)
    up = CELL // size  # 読んだ絵を描く大きさにする倍率
    cx, cy = xs + ox - BUILDING_OFFSET[0] // up, ys + oy - BUILDING_OFFSET[1] // up  # タイルの座標を経て、車庫のセルの座標（読んだ絵の大きさ）
    rgb = np.zeros((size, size, 3), np.uint8)
    mask = np.zeros((size, size), bool)
    keep = (cx >= 0) & (cx < size) & (cy >= 0) & (cy < size)
    rgb[cy[keep], cx[keep]] = cell[ys[keep], xs[keep], :3]
    mask[cy[keep], cx[keep]] = True
    return (rgb.repeat(up, 0).repeat(up, 1), mask.repeat(up, 0).repeat(up, 1), up > 1)


def _depot_paint_floor(im, bare, way, water):
    """床の板だけで塗られた画素（bare = 板なしの絵では透明）を、平らな色に塗り替える。下の way が塗っている画素は抜く。
    水面の色は、下の水路の絵の色の中央値"""
    rgb, mask, upscaled = way
    floor = (im[..., 3] == 255) & (bare[..., 3] == 0)
    if upscaled and not water:
        # 256 の抜く形は 128 の絵の拡大で、256 の way の縁はそれより細かい。そのまま抜くと、縁に沿って下の地面が点々と透けた
        # （跨座式の桁。AMI #535）。抜く形を 1px 縮め（上下左右の隣も塗られた画素だけ残す）、床を way の縁に重ねる
        inner = mask.copy()
        for axis in (0, 1):
            for step in (1, -1):
                inner &= np.roll(mask, step, axis)
        mask = inner
    base = np.median(rgb[mask], axis=0) if water else np.array(DEPOT_FLOOR_RGB)
    noise = np.random.RandomState(500).randint(0, len(DEPOT_FLOOR_NOISE), (CELL // SCALE, CELL // SCALE))
    noise = np.array(DEPOT_FLOOR_NOISE)[noise].repeat(SCALE, 0).repeat(SCALE, 1)
    paint = floor & ~mask
    im[..., :3][paint] = np.clip(base + noise[..., None], 0, 255).astype(np.uint8)[paint]
    im[floor & mask] = bare[floor & mask]


def _depot_render_layer(name, obs, show, post=None):
    """show の物だけをカメラに映して描く（ほかの物は影だけ落とす。奥の壁の内側は屋根の影で暗くなる）。輪郭の薄い画素は捨てて、描いた絵に書き戻す
    （特殊色のマスク name_mask.png は render_cell が同じ映り方で描き、make_sheet が絵のパスから引く）。post は書き戻す前に絵を直す関数"""
    for ob in obs:
        ob.visible_camera = ob in show
    path = render_cell(name)
    im = load_rgba8(path).copy()
    cut_alpha(im, ALPHA_KEEP)
    if post:
        post(im)
    save_rgba(path, im)
    for ob in obs:
        ob.visible_camera = True
    return path


# 車庫の種類ごとの入口の幅。入口の高さも既定は同じ（DOOR_PX）。道路はバス・トラックが入る幅の広い入口
_DOOR_WIDTHS = {
    "rail": 3.4,
    "tram": 3.2,
    "road": 4.6,
    "monorail": 3.4,  # 跨座式モノレール（#113）。入口は線路と同じ（車体の幅は線路の車両と同じくらい）
    "maglev": 3.4,  # リニア（#371）。入口は線路と同じ
    "canal": 7.0,  # 船（#114）。pak128 の船は幅がタイルの大半あるので、入口を運河の水面に近い幅にする
    "narrow": 3.0,  # 狭軌（AMI #370）。狭い軌間に合わせて入口を少し狭める（見た目の選び方。線路の車両の幅でも出られた）
}
# 寸法の設定（depot.<種類>.door_w・door_h）はここで読む（dim は関数の中で呼ばない）
DEPOT_SHAPES = {
    kind: DepotShape(door_w=dim(f"depot.{kind}.door_w", w), door_h=dim(f"depot.{kind}.door_h", DOOR_PX * H / 16), water=kind == "canal")
    for kind, w in _DOOR_WIDTHS.items()
}
