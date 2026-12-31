"""大型空港の中央棟の前の道に置く、車寄せの停留所（AMI の ami_airport_curbside_stop。building の type=stop・waytype=road。#2009。ADR 0071）のシート。
名前が airport_curbside で始まるものだけを出す。

道の片側に、奥行き 5.3m の浅い庇・細い柱・縁石の歩道を置く。道路は way の絵なので、ここでは描かない。
モデルは x = 道の向き、y = 道の中心から庇の側への距離（中央棟は y > 5 の側）、z = 上。向きの回しは Kit が頂点に焼く。

庇は中央棟の自前の庇（airport_concourse.py の build_hall）の続きに見せる: 上の面の高さ・灰の屋根・筋の間隔・明かり取りの位置・白い縁・軒の灯の線をそろえ、
中央棟の側には白い縁を付けない（白い帯が 2 本並ぶと、別の屋根に見える）。開いた端は、中央棟の庇の端と同じ所（升の境から 1.35 内）で止める。

シートの並びは tools/blender/sheet_rows.py の airport_curbside_cell。庇は車両の上に重ねるので、どちらの側でも手前の絵。
柱と小物は、奥の側では奥の絵、手前の側では手前の絵。床と影はいつも奥の絵。

夜: 軒の線（dim。中央棟の庇と同じ）・案内の標識の面（lamp）・庇の下の床の、丸い光の溜まり（夜も暗くならない灰。窓の黄より 1 段暗い）。
溜まりは 1 つ 64 画素以下で、互いに離す（帯で塗ると、夜に四角い明るい面に見える。tests/test_airport_night_grey.py）。
"""
import numpy as np

from sheet_rows import AIRPORT_CURBSIDE_COLS, AIRPORT_CURBSIDE_ENDS, AIRPORT_CURBSIDE_ROWS, airport_curbside_cell

from . import airport as A, airport_terminal as T, shelter_stop as S, station_building as SB
from .cells import ROAD_CY, _ground_mask_at, cut_alpha, load_rgba8, make_sheet, render_cell, save_rgba
from .core import CELL, TRANSPARENT, clear_models, make_material, mesh_object, set_anchor
from .depot_model import ex_x, ex_y

M, E, PAD = T.M, T.E, T.PAD
V0, V1 = 3.0, E                        # 庇の道の側の縁と、中央棟の側の縁
SOFFIT, TOP = 4.6 * M, 5.6 * M         # 庇の下面（車道の建築限界 4.5m の上）と、屋根の面（中央棟の庇と同じ高さ）
END = E - 1.35                         # 開いた端の位置（4 升並べると、中央棟の庇の端とそろう）
RIDGE = 0.50                           # 中央棟の側の立ち上がりの高さ（中央棟の庇の白い縁 約 3px を隠す。北・西の開いた端では斜めに下げる）
RIM = 0.16                             # 白い縁の幅（中央棟の庇と同じ）
PITCH = 1.25                           # 屋根の筋の間隔。明かり取りは 4 本に 1 つ（中央棟の庇と同じ位置に来る）
COLUMN_X, COLUMN_Y = (-2.5, 2.5), 4.6  # 柱（約 13.2m 間隔）
BAND = (4.04, 4.88)                    # 庇の下の石の帯（この上に光の溜まりが落ちる）
POOL_X, POOL_R = (-3.75, -1.25, 1.25, 3.75), (0.98, 0.50)      # 光の溜まりの中心（柱の間。升の境をまたいでも同じ間隔）と半径
BAND_RGB = 0x6C                        # 溜まりの外の帯の色。昼は灯の灰 #6B6B6B と見分けがつかず、夜は暗くなる
LAMP_Z, WOOD_Z = SOFFIT + 0.16, SOFFIT + 0.27      # 軒の灯の線・木の見付けの上（画面で 1px ずつ。灯の線は 0.125 だと夜に点々に切れる）
SHADOW_ALPHA = (72, 48)                # 車道に落ちる影の濃さ（夏・雪）。airport_terminal の停留所の影と同じ
VIEWS = {(0, 0): 1, (1, 0): 0, (0, 1): 3, (1, 1): 2}      # (東西の道か, 手前の側か) → モデルを回す回数。向きは shelter_stop の VIEWS と同じ
SB.TONES.update({
    "cb_wood": ("#b98a55", 0.34),      # 軒天の木の見付け
    "cb_tactile": ("#a1936c", 0.20),   # 点字ブロック（道路の線に見えないように、色を落とす）
    "cb_ridge": ("#51565b", 2.9),      # 屋根の立ち上がり（ほぼ自分の光だけで、どの向きでも屋根の面と同じ灰に見せる）
    "cb_case_a": ("#a5473c", 0.2), "cb_case_b": ("#3d6f78", 0.2),      # 旅行かばん
})


# ---------------------------------------------------------------- 部品
def _far(k):
    """南・東の端がモデルの x のどちら側か（1 か -1）。世界の +x が東、-y が南"""
    wx, wy = k.turn(1, 0)
    return 1 if wx - wy > 0 else -1


def _canopy(k, x0, x1, open0, open1, near):
    """浅い庇。open0・open1 = その端が開いている（白い縁の小口で止める）"""
    k.box("dim", x0 + 0.05 * open0, x1 - 0.05 * open1, V0 + 0.05, V1 - 0.02, SOFFIT, LAMP_Z)
    k.box("cb_wood", x0 + 0.03 * open0, x1 - 0.03 * open1, V0 + 0.03, V1 - 0.01, LAMP_Z, WOOD_Z)
    k.box("st_white", x0, x1, V0, V1, WOOD_Z, TOP - 0.01)
    a, b, y0, snow = x0 + RIM * open0, x1 - RIM * open1, V0 + RIM, k.snow
    top = TOP + (0.08 if snow else 0)
    k.box("st_canopy_snow" if snow else "at_roof", a, b, y0, V1 + 0.002, TOP - 0.06, top)
    if snow:                                           # 雪と白い縁の境の影の線
        w = 0.17
        for on, box in ((True, (a, b, y0, y0 + w)), (open0, (a, a + w, y0, V1)), (open1, (b - w, b, y0, V1))):
            if on:
                k.box("at_rim", *box, TOP, top + 0.02)
    for j in range(8):
        c = -E + PITCH * (j + 0.5)
        if not x0 + 0.5 < c < x1 - 0.5 and not (j in (0, 7) and x0 < c < x1 and not (open0 if j == 0 else open1)):
            continue
        if j % 4 == 0:
            k.box("sk_glass_snow" if snow else "st_sky_l", c - 0.5, c + 0.5, V0 + 0.6, V1 - 0.5, TOP, top + 0.05)
        else:
            k.box("roof_snow_rib" if snow else "at_rib", c - 0.08, c + 0.08, y0 + 0.04, V1 - 0.04, TOP, top + 0.02)
    if not near:                                       # 中央棟の側の立ち上がり: 中央棟の庇の白い縁を隠し、1 枚の屋根に見せる
        # 画面の奥の端（北・西）は切り立てると、とがった欠片に見える。手前の端（南・東）は下げると、中央棟の白い縁が三角にのぞく
        z0, z1, w, far = TOP - 0.02, top + RIDGE, 0.7, _far(k)
        pts = [(a, z0), (b, z0), *([(b, top), (b - w, z1)] if open1 and far < 0 else [(b, z1)]), *([(a + w, z1), (a, top)] if open0 and far > 0 else [(a, z1)])]
        k.add("st_canopy_snow" if snow else "cb_ridge", ex_y(pts, V1 - 0.14, V1))


def _column(k, x):
    """細い白の柱・石の根巻き・道の側の軒を受ける斜めの腕"""
    w, y = 0.13, COLUMN_Y
    k.box("st_white", x - w, x + w, y - w, y + w, 0, SOFFIT + 0.02)
    k.box("st_base", x - w - 0.07, x + w + 0.07, y - w - 0.07, y + w + 0.07, 0, 0.22)
    k.add("st_white", ex_x([(y, 1.10), (y, 1.28), (3.5, SOFFIT + 0.02), (3.5, SOFFIT - 0.10)], x - 0.08, x + 0.08))


def _carts(k, x, y, n):
    """手荷物カートの列（重ねて並べた銀の籠と、端の押し手の青）"""
    for i in range(n):
        a = x + i * 0.32
        k.box("metal_d", a, a + 0.26, y - 0.20, y + 0.20, 0.05, 0.18)
        k.box("cap" if k.snow else "silver", a, a + 0.14, y - 0.20, y + 0.20, 0.18, 0.50)
    k.box("blue", x + n * 0.32 - 0.06, x + n * 0.32 + 0.07, y - 0.22, y + 0.22, 0.05, 0.58)


def _sign(k, x, y, role):
    """乗り場の案内の自立の標識（文字なし。面は夜に光る）"""
    k.box("st_base", x - 0.16, x + 0.16, y - 0.38, y + 0.38, 0, 0.12)
    k.box(role, x - 0.10, x + 0.10, y - 0.31, y + 0.31, 0.12, 1.12)
    k.box("lamp", x - 0.13, x + 0.13, y - 0.19, y + 0.19, 0.66, 0.94)
    k.box("cap" if k.snow else "st_dark", x - 0.12, x + 0.12, y - 0.33, y + 0.33, 1.12, 1.20)


def _cases(k, x, y):
    """旅行かばん 2 つ"""
    k.box("cb_case_a", x - 0.15, x + 0.15, y - 0.13, y + 0.13, 0.04, 0.46)
    k.box("cb_case_b", x + 0.26, x + 0.50, y - 0.12, y + 0.12, 0.04, 0.34)


def _things(k, ends, far):
    """端の形ごとの小物。far = 南・東の端がモデルの x のどちら側か（1 か -1）"""
    y = 4.45
    if ends == 0:                                      # 途中の升は長椅子だけ（くり返しが目立たないように）
        SB.bench(k, 0.0, y)
    elif ends == 1:                                    # 南・東の端: 紺の案内の標識と、カートの列
        _sign(k, far * 3.3, y, "indigo")
        _carts(k, far * 0.4 - 0.9, y, 6)
    elif ends == 2:                                    # 北・西の端: 黄の標識（タクシー乗り場の色）・植え込み・かばん
        _sign(k, -far * 3.3, y, "yellow")
        SB.planter(k, *sorted((-far * 1.6, -far * -0.2)), y - 0.25, y + 0.25, 7)
        _cases(k, far * 1.2, y)
    else:                                              # 1 升だけ: 標識・短いカートの列・かばん
        _sign(k, far * 3.3, y, "indigo")
        _carts(k, -0.8, y, 4)
        _cases(k, -far * 1.6 - 0.2, y)


def _floor(layout, snow, x0, x1, paving, snow_material):
    """縁石の歩道（歩道と同じ敷石・雪）と、庇の下の石の帯・点字ブロック。雪の日も、庇の下は敷石が見える"""
    v0, v1 = S.FLOOR_V
    h, y0 = S.FLOOR_H_SNOW if snow else S.FLOOR_H, v0 + S.FLOOR_CURB
    out = []

    def ground(geo, material):
        k = T.Kit(layout, snow)
        k.add("brick", geo)
        for o in k.objects():
            o.data.materials[0] = material()
            out.append(o)
    ground(ex_x([(y0, 0), (v1, 0), (v1 - S.FLOOR_BEVEL, h), (y0, h)], -E, E), snow_material if snow else paving)
    if snow:
        ground(ex_x([(BAND[0] - 0.12, 0), (v1 - 0.12, 0), (v1 - 0.12, h + 0.01), (BAND[0] - 0.12, h + 0.01)], x0, x1), paving)
    k = T.Kit(layout, snow)
    k.box("snow_ground" if snow else "conc_d", -E, E, v0, y0, 0, h)
    z = h + 0.02
    k.box("at_dim", x0, x1, *BAND, 0, z)              # 目地は入れない（1px に満たず、夜に黒い点に見える）
    if not snow:
        k.box("cb_tactile", x0, x1, 3.88, 3.99, 0, z)
    return out + k.objects()


# ---------------------------------------------------------------- 描画
def _pools(turns, x0, x1):
    """床の光の溜まりの画素。中は塗りつぶし、縁は 1 画素おきに散らす（4 近傍でつながらない）"""
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    s, q = (xx + 0.5 - CELL / 2) / SB.UX, (yy + 0.5 - ROAD_CY) / SB.UY      # 世界の x + y、x - y
    x, y = (s + q) / 2, (s - q) / 2
    for _ in range(turns):                             # 世界 → モデル
        x, y = y, -x
    out = np.zeros((CELL, CELL), bool)
    for c in POOL_X:
        if x0 < c < x1:
            d = np.hypot((x - c) / POOL_R[0], (y - sum(BAND) / 2) / POOL_R[1])
            out |= (d < 0.72) | (d < 1.0) & ((xx + yy) % 2 == 0)
    return out


def _show(groups, on):
    for name, obs in groups.items():
        for o in obs:
            o.visible_camera = name in on


def _plate():
    w, z = E + 0.5, A.PLANE_Z
    return mesh_object("airport_plate", [(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z)], [(0, 1, 2, 3)], make_material(A._PLATE_MAT))


def _solid(name, level=True):
    """見えている物の絵（灰色の段をそろえる）と、特殊色の番号の絵"""
    path = render_cell(name)
    im = load_rgba8(path).copy()
    T._crisp_mask(name, path)
    if not level:                                      # 床の灯の帯は、縁の画素も残す（落とすと、夜に帯の縁が欠けて見える）
        return path, im, SB._read_mask(path[:-4] + "_crisp.png")
    SB._level(im, np.zeros(im.shape[:2], bool))
    return path, im, SB._read_mask(path)


def _write(path, im, mask):
    mask[im[..., 3] == 0] = 0
    save_rgba(path[:-4] + "_mask.png", mask)
    save_rgba(path, im)
    return path


def _over(top, base):
    """base（透けない所は 255）の上に top を重ねる。base の無い所は、縁を立てる"""
    a = top[..., 3:] / 255.0
    mix = np.dstack([np.rint(top[..., :3] * a + base[..., :3] * (1 - a)), base[..., 3]]).astype(np.uint8)
    out = top.copy()
    cut_alpha(out, 128)
    return np.where(base[..., 3:] == 255, mix, out)


def _draw(name, turns, near, ends, snow, paving, snow_material):
    """1 つの配置・季節の (奥の絵, 手前の絵) のパス"""
    clear_models()
    kit = lambda: T.Kit(turns, snow)  # noqa: E731
    k, props = kit(), kit()
    far = _far(k)
    opened = {far: bool(ends & 1), -far: bool(ends & 2)}
    x0, x1 = (s * (END if opened[s] else E + PAD) for s in (-1, 1))
    _canopy(k, x0, x1, opened[-1], opened[1], near)
    for x in COLUMN_X:
        _column(props, x)
    _things(props, ends, far)
    g = {"floor": _floor(turns, snow, max(x0, -E), min(x1, E), paving, snow_material), "main": k.objects(), "props": props.objects(), "plate": [_plate()]}
    for o in g["main"]:
        if o.name.startswith("station_cb_ridge"):      # 立ち上がりの影が屋根に落ちると、暗い線に見える
            o.visible_shadow = False
    ghosts = []
    for s in (-1, 1):                                  # 隣へ続く庇の影だけを落とす物
        if not opened[s]:
            q = kit()
            _canopy(q, *sorted((s * (E + PAD), s * 3 * E)), False, False, near)
            ghosts += q.objects()
    for o in ghosts:
        o.visible_camera = False

    _show(g, ("plate",))
    lum = load_rgba8(render_cell(name + "_plate")).astype(float)
    on, lum = lum[..., 3] > 128, lum[..., :3].mean(-1)
    dark = on & (lum < 0.80 * np.percentile(lum[on], 99.5))
    g["plate"][0].hide_render = True

    _show(g, ("floor",))
    _, bed, lit = _solid(name + "_floor", level=False)
    cut_alpha(bed, 128)
    band = lit[..., 3] >= 128
    shade = dark & (bed[..., 3] == 255)                # 庇の下の床は、軒天の照り返しで明るめにする
    bed[shade, :3] = np.minimum(bed[shade, :3] * (1.08 if snow else 1.25), 255).astype(np.uint8)
    bed[band, :3] = BAND_RGB
    lit[~_pools(turns, x0, x1)] = 0
    for o in ghosts:
        o.hide_render = True

    if near:
        path, im, mask = render_cell(name + "_b"), bed, lit
    else:
        _show(g, ("props",))
        path, top, mask = _solid(name + "_b")
        im = _over(top, bed)
        free = (top[..., 3] < 60) & (lit[..., 3] >= 128)     # 小物の無い所の床の灯
        mask[free] = lit[free]
    im[dark & _ground_mask_at(None, None, ROAD_CY) & (im[..., 3] == 0)] = (0, 0, 0, 255)      # 車道の上の影。濃さはシートにしてから付ける
    back = _write(path, im, mask)
    _show(g, ("main", "props") if near else ("main",))
    path, top, mask = _solid(name + "_f")
    cut_alpha(top, 128)
    return back, _write(path, top, mask)


def airport_curbside_sheet(path, paving, snow):
    """paving・snow は床の敷石と雪の材質を作る関数（歩道と同じ物を渡す）"""
    set_anchor(ROAD_CY)                                # 道路と同じ
    cells = {}
    for ends in range(AIRPORT_CURBSIDE_ENDS):
        for season in (0, 1):
            for (ew, near), turns in VIEWS.items():
                layout = ew | ends << 1 | near << 3
                drawn = _draw(f"airport_curbside_{layout}_{season}", turns, bool(near), ends, bool(season), paving, snow)
                for front in (0, 1):
                    cells[airport_curbside_cell(layout, season, front)] = drawn[front]
    make_sheet(cells, AIRPORT_CURBSIDE_ROWS, AIRPORT_CURBSIDE_COLS, path)
    im = load_rgba8(path).copy()
    im[(im[..., :3] == np.array(TRANSPARENT, np.uint8)).all(2), 3] = 0
    black = (im[..., :3] == 0).all(-1) & (im[..., 3] > 0)
    season = (np.arange(im.shape[0]) // CELL // 2 % 2)[:, None]
    im[..., 3] = np.where(black, np.where(season, SHADOW_ALPHA[1], SHADOW_ALPHA[0]), im[..., 3])
    save_rgba(path, im)
