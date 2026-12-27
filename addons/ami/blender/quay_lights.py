"""岸壁の照明（#1659）: 鋼管の柱と腕木に投光器 2 灯。舗装に張る way-object（catalog.QUAY_LIGHT）と、柱を載せた岸壁の船の停留所（catalog.QUAY_LIGHT_STOP）。

- 投光器の光る面はどの向きでも画面の手前（南か東）を向く。水が北・西の岸で水の側へ向けると、灯の背中しか見えない
- way-object（sheet）: 並びは歩道の街灯（sidewalk_lights.py）と同じ。どのセルも、マスの真ん中に画素まで同じ 1 本。坂は足元の高さだけ合わせる。
  光だまりは奥の絵で、自分の升の菱形の中で 0 になる大きさにする
- 停留所（stop_sheet）: quay.py の停留所の絵に、柱とその影を重ねる。行は 夏の奥・雪の奥・夏の灯・雪の灯。右の列のアイコンとカーソルは icons.py が書く。
  灯は手前の絵の半透明で、天端と、水際の車止めにだけ置く。下の絵は、昼に灯の色が重なった後で岸壁の色に戻るように、先に直しておく（_under_light）
- 光の色は window_lit1（夜は荷さばき場の灯と同じ黄）。昼は明るい灰なので、明るいコンクリートの上で輪に見えない
"""
import math
import os

import median_lights as ML
import numpy as np
import quay
import sheetlib as R
import sidewalk_lights as SL
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sidewalk as S

FRONT = S.FENCE_FRONT_ROW
HALF = core.TILE / 2
GLASS_RGB = core.SPECIAL["window_lit2"][0]   # 投光器の光る面。昼は暗い灰、夜は黄
POOL_RGB = core.SPECIAL["window_lit1"][0]    # 地面の光

# 柱（単位はタイルの 1 辺 = 10。高さ 1 は pak128 で約 7.8px）
FOOTING_W, FOOTING_H = (0.62, 0.56), 0.24    # コンクリートの基礎の幅（下・上）と高さ
SLEEVE_R, SLEEVE_TOP = 0.19, 0.75            # 根元の太い管
POLE_R, POLE_TOP = 0.14, 3.36
ARM_L, ARM_W, ARM_Z = 2.20, 0.16, 3.24       # 腕木の長さ・太さ・中心の高さ
HEAD_W, HEAD_H, HEAD_D = 1.04, 0.78, 0.34    # 投光器の幅・高さ・奥行き
HEAD_X, HEAD_SHIFT = 0.78125, 0.14           # 2 灯の間隔の半分（画面でちょうど 10px・5px ずれ、2 灯が同じ画素になる）と、柱の真上に見せるずれ
HEAD_Y, HEAD_Z = 0.20, 3.60                  # 光る面の中心の、柱からの前への出と高さ
HEAD_RIM, HOOD_T, HOOD_OUT = 0.12, 0.06, 0.10  # 光る面の枠の幅、上のひさしの厚さ・前への出
TILT = math.radians(14)                      # 投光器の下向きの角度
SNOW_T = 0.15                                # 灯器の上の雪の厚さ（約 1px）

# 光（段は 31 段のうち。荷さばき場の軒下は 10）
POOL_PEAK, POOL_R = 7.9, 4.6                 # way-object: 足元のいちばん明るい所の段と、半径（升の縁は 5）。9 段以上は、昼のコンクリートが薄い紫に寄る
STOP_PEAK, STOP_SNOW = 9.4, 0.7              # 停留所: いちばん明るい所の段と、雪の絵の倍率
STOP_FOOT = 2.6                              # 停留所: 升の中心から陸の側への、柱の足元のずれ
STOP_POOL_AT = 1.0                           # 同: 光の中心のずれ（陸の側へ）
STOP_POOL_ALONG = 4.6                        # 同: 岸に沿う向きの半径（隣の升との境の手前で 0）
STOP_POOL_LAND, STOP_POOL_WATER = 3.7, 12.0  # 同: 陸の側・水の側の半径。水の側は、水際の縁に弱く届いて壁の角で終わる
STOP_RISE = 6                                # 奥の水際の車止めが、天端の菱形より上に出る行数（pak128）
SHADE_K = 0.45                               # 柱の影の長さの倍率（1 だと、陸の側の柱の影が隣の升との境で切れる）
DARK_MAX = 72                                # これより暗い画素（黒い係船柱）には灯を置かない。置くと夜に黄緑に転ぶ
SHADE_MIN = 3                                # 柱の影と見なす、明るさの差の下限

M = core.material
FOOTING = lambda: M("quay_light_footing", (0.46, 0.455, 0.44), rough=0.95)
STEEL = lambda: M("quay_light_steel", (0.42, 0.45, 0.47), rough=0.5)
BODY = lambda: M("quay_light_body", (0.085, 0.095, 0.105), rough=0.55)
FRAME = lambda: M("quay_light_frame", (0.44, 0.46, 0.48), rough=0.5)
X, Y, UP = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
QUADS = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


# ---------------------------------------------------------------- 形
def _footing(w0, w1, z0, z1):
    return [Vector((sx * w / 2, sy * w / 2, z)) for z, w in ((z0, w0), (z1, w1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], QUADS


def _head(c, snow):
    """南を向く投光器の部品。c = 光る面の中心"""
    n, u = Vector((0, -math.cos(TILT), -math.sin(TILT))), Vector((0, -math.sin(TILT), math.cos(TILT)))

    def slab(back, front, up=0.0):           # (幅, 高さ, 前後の位置) の 2 枚をつなぐ
        return [c + n * q + X * (sx * w / 2) + u * (sz * h / 2 + up) for w, h, q in (back, front)
                for sx, sz in ((-1, -1), (-1, 1), (1, 1), (1, -1))], QUADS
    w, h = HEAD_W, HEAD_H
    glass = (w - 2 * HEAD_RIM, h - 2 * HEAD_RIM)
    out = [(BODY, slab((w * 0.72, h * 0.66, -HEAD_D), (w * 0.98, h * 0.98, -0.08))),
           (FRAME, slab((w, h, -0.10), (w, h, 0.0))),
           (ML.LENS, slab((*glass, -0.02), (*glass, 0.025))),
           (FRAME, slab((w, HOOD_T, -0.10), (w, HOOD_T, HOOD_OUT), h / 2))]
    if snow:
        out.append((snow, slab((w * 0.86, SNOW_T, -HEAD_D * 0.8), (w * 0.98, SNOW_T, HOOD_OUT), (h + HOOD_T + SNOW_T) / 2)))
    return out


def lamp(p, east=False, snow=None):
    """足元 p に立つ照明の部品 [(材質, 形)]。east なら、画面で左右を返した形（光る面が東を向く）。snow は雪の材質を返す関数"""
    parts = [(FOOTING, _footing(*FOOTING_W, 0, FOOTING_H)),
             (STEEL, ML._tube([UP * (FOOTING_H - 0.04), UP * SLEEVE_TOP], SLEEVE_R)),
             (STEEL, ML._tube([UP * (SLEEVE_TOP - 0.05), UP * POLE_TOP], POLE_R)),
             (STEEL, core.box(0, 0, ARM_Z, ARM_L, ARM_W, ARM_W))]
    for s in (-1, 1):
        parts += _head(UP * HEAD_Z - Y * HEAD_Y + X * (s * HEAD_X + HEAD_SHIFT), snow)
    turn = (lambda v: Vector((-v[1], -v[0], v[2]))) if east else Vector
    return [(mat, ([p + turn(v) for v in verts], faces)) for mat, (verts, faces) in parts]


def _draw(name, parts):
    """照明の絵（RGBA。アルファは 0 か 255）"""
    im, glass = ML.draw_parts(name, parts)
    im[glass, :3] = GLASS_RGB
    im[im[..., 3] == 0] = 0
    return im


# ---------------------------------------------------------------- 舗装に張る way-object
def sheet(name):
    """way-object のシート name を描く。アイコンとカーソルのセルは icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    p = Vector((0.0, 0.0, SL.Z0))
    im = _draw(name, lamp(p))
    out = np.zeros((2 * FRONT * n, 10 * n, 4), np.uint8)
    for (r, c), (_cname, _exits, slope) in S._jobs().items():
        pool = SL._pool((p.x, p.y), slope, POOL_PEAK, POOL_R)
        pool[pool[..., 3] > 0, :3] = POOL_RGB
        out[r * n:(r + 1) * n, c * n:(c + 1) * n] = pool
        lift = round(slope(p.x, p.y) * ML.KZ) if slope else 0
        out[(r + FRONT) * n:(r + FRONT + 1) * n, c * n:(c + 1) * n] = np.roll(im, -lift, axis=0)
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")


# ---------------------------------------------------------------- 岸壁の停留所
def _stop_light(water, dia, solid):
    """停留所の灯の濃さ（段。端数つき）。天端の菱形 dia と、その上に出る奥の車止め（solid の画素）にだけ置く"""
    yy, xx = np.mgrid[0:C.CELL, 0:C.CELL] + 0.5
    s, q = (xx - C.CELL / 2) / ML.KX, (yy - quay.CY + quay.LIFT) / ML.KY     # x + y・x − y（天端の面の上）
    x, y = (s + q) / 2, (s - q) / 2
    ox, oy = quay.OUT[water]
    along = x if oy else y
    d = np.minimum(x * ox + y * oy, HALF) + STOP_POOL_AT                    # 光の中心から水の側へ
    r = np.hypot(along / STOP_POOL_ALONG, d / np.where(d > 0, STOP_POOL_WATER, STOP_POOL_LAND))
    v = np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * r), 0)
    rise = C.spread_rows(dia, up=STOP_RISE * core.SCALE) & ~dia & solid
    return np.where(dia | rise, v, 0)


def _under_light(rgb, alpha):
    """灯の下に置く色と、灯の濃さ。昼に灯の色 POOL_RGB が重なった後で rgb に戻る色を、本体の混ぜ方（画面は赤 5・緑 6・青 5 ビット、
    pak の不透明の画素は各色 5 ビット）で逆に引く。戻しきれない画素は灯を弱める"""
    fine = (1, 2, 1)                                                        # 画面の 1 段の細かさ（緑は 5 ビットの半分）
    light = np.array(POOL_RGB) >> (3, 2, 3)
    want, out = (rgb >> 3).astype(int), rgb.copy()
    level = np.where(alpha > 0, 31 - (255 - alpha.astype(int)) // 8, 0)
    done = np.zeros_like(level)
    d, w = np.arange(32), np.arange(32)[:, None]
    for n in range(int(level.max()), 0, -1):
        if n % 8 == 0:                                                      # 8・16・24 段は本体の計算が粗い（C.dither_alpha）
            continue
        now, pick = (level >= n) & (done == 0), np.zeros_like(want)
        for c, f in enumerate(fine):
            gap = np.abs(d * f + ((light[c] - d * f) * n >> 5) - w * f)
            best = gap.argmin(1)
            pick[..., c] = best[want[..., c]]
            now &= (gap.min(1) < f)[want[..., c]]
        out[now], done[now] = pick[now] * 8, n
    return out, np.where(done > 0, 255 - 8 * (31 - done), 0).astype(np.uint8)


def _shaded(cell, img, parts):
    """岸壁の絵 img に柱の影を足す。draw_cell が残した場面に、カメラに映らない柱を置いて描き、明るさの差だけを引く"""
    for i, (_mat, (verts, faces)) in enumerate(parts):
        ob = core.mesh_object(f"shade{i}", [(v.x, v.y, quay.H + (v.z - quay.H) * SHADE_K) for v in verts], faces, STEEL())
        core.recalc_normals(ob)
        ob.visible_camera = False
    path = C.render_cell(cell + "_shade")
    plain = C.load_rgba8(os.path.join(os.path.dirname(path), cell + "_ext.png")).astype(int)
    dark = plain[..., :3] - C.load_rgba8(path)[..., :3]
    on = (dark.max(-1) >= SHADE_MIN) & (img[..., 3] == 255)
    img[on, :3] = np.clip(img[on, :3] - dark[on], 0, 255).astype(np.uint8)


def stop_sheet(name, snow):
    """停留所のシート name を描く。snow は雪の材質を返す関数"""
    core.set_anchor(quay.CY)
    n, waters = C.CELL, quay.SIDES["stop"]
    out = np.zeros((4 * n, (len(waters) + 1) * n, 4), np.uint8)
    out[:] = (*core.TRANSPARENT, 255)
    dia = C._ground_mask(None, None, quay.CY - quay.LIFT)
    for season in (0, 1):
        for layout, water in enumerate(waters):
            cell = f"{name}_{layout}{'_snow' if season else ''}"
            img = quay.draw_cell(name, "stop", layout, season, snow)
            ox, oy = quay.OUT[water]
            foot = ML._snap(Vector((-ox * STOP_FOOT, -oy * STOP_FOOT, quay.H)), X if oy else Y)
            parts = lamp(foot, water in "EW", snow if season else None)
            _shaded(cell, img, parts)
            rgb, _ = C.finalize(img)
            post = _draw(cell + "_lamp", parts)
            on = post[..., 3] == 255
            v = _stop_light(water, dia, img[..., 3] == 255) * ~(on | (rgb.max(-1) < DARK_MAX)) * STOP_PEAK * (STOP_SNOW if season else 1)
            alpha = C.dither_alpha(v)
            under, alpha = _under_light(rgb, alpha)
            under[on] = post[on, :3]
            back, front = (out[r * n:(r + 1) * n, layout * n:(layout + 1) * n] for r in (season, season + 2))
            back[..., :3] = under
            lit = alpha > 0
            front[lit, :3], front[lit, 3] = POOL_RGB, alpha[lit]
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
