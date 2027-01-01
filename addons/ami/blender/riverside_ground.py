"""河川敷の土のグラウンド（3×3 の建物。全面が土と、内野だけ土の 2 種）と、高いバックネット（1×1）のシート（#2251）。場面は組まずに numpy で塗る。

- 地面の座標 (X, Y) は升が単位。(0,0) = 菱形の上の頂点、X = 右下（dat の x）、Y = 左下（dat の y）。画面は ((X-Y)*64, (X+Y)*32)
- 形は、本塁の角を (0,0) とするグラウンドの座標 (a, b) で決め、layout ごとに TURNS で地面の座標へ回す。本塁の角は layout 0 = 画面の上、1 = 左、
  2 = 下、3 = 右（本体は地図を回すと layout を 1 つ戻す）。光とむらは画面の座標で決めるので、どの向きでも光は左上から当たる
- グラウンドのシートは列 = x + y*3、行 = layout*2 + 季節（夏・雪）。3×3 を 1 枚で描いてから升に分ける
- ネットのシートは列 = layout、行 = 季節。グラウンドの本塁の升の、斜め外の 1 升に建てる。開いた側が本塁へ向く「く」の字で、後ろの升の菱形の中に立つ
- セルは 256px、菱形の中心は (128, 192)、dat の位置合わせは -64,-96
- 半透明（草の踏み跡・薄れる白線・網）は、1/2 の表示で 2x2 の最初の画素だけが残る。区画の最初の画素を平均の色にし、不透明と同じ区画には置かない（_pack）
"""
import os

import numpy as np

try:
    import sheetlib as R
    from sheetlib import cells as C
except ImportError:                             # 普通の Python（下見）。書き出しだけ Pillow で行う
    R = C = None

CELL, CX, CY, SS = 256, 128, 192, 4
SEED = 2246
# layout → グラウンドの座標の向き (a, b) を、地面の座標の向き (X, Y) にする行列
TURNS = (((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1)), ((0, -1), (1, 0)))

# ---- グラウンドの形（升）
PAD = 8                                         # 3×3 の菱形のまわりの余白（px）
W, H = 384 + 2 * PAD, 192 + 2 * PAD
UNIT = 57                                       # 1 升のおよその px（縁からの距離を px にする）
HOME, BASE = 0.32, 1.12                         # 本塁の位置（a = b）、塁間
MOUND = HOME + BASE * 0.475
REACH = 1.20                                    # マウンドから内野の土の縁まで
ARC_AT, ARC = 0.80, 2.10                        # 外野の縁の円弧の中心（a = b）と半径。升の角 (3,3) より内側を通る
FOUL = (0.03, 0.16)                             # ファウル側の縁の、升の辺からの隙間（本塁の脇、外野の端で増える分）。辺と平行にしない
LINE, LINE_END = 0.75, 2.64                     # 白線の太さ（1 = 画面の縦に 4px）と、終わりの位置
FADE = (1.60, 2.62)                             # 草の上の白線が薄れ始める位置と、消える位置
FIELDERS = ((1.95, 1.91, 0.22), (2.10, 0.80, 0.19), (0.77, 2.12, 0.19), (1.58, 1.55, 0.15))   # 草の上の踏み荒らし（a, b, 広さ）

# ---- 色
INFIELD, OUTFIELD = (166, 137, 102), (186, 164, 126)     # 内野の土、全面が土の外野（砂っぽい）
OLIVE = (116, 116, 68)                          # 草ぎわの土に混ぜる色
CHALK = (240, 236, 222)
SNOW, THAW, SNOW_LINE = (226, 227, 238), (160, 146, 102), (240, 241, 248)
# 半透明の色は RGB343 に乗る値（赤・青は 32、緑は 16 の倍数）
TREAD, TREAD_SNOW = (160, 144, 96), (160, 144, 96)
CHALK_THIN = (224, 224, 192)

# ---- バックネット（升の中心からの、グラウンドの座標。本塁は (+, +) の側）
CORNER, WING = 0.09, (0.37, -0.04)              # 角の支柱の位置（a = b。大きいほど本塁に近い）、角から腕の先まで。先は升の辺（0.5）の手前
POSTS = (0, 0.5, 1)                             # 腕の上の支柱の位置（0 = 角）
TALL, BEND, LEAN = 56, 18, 0.09                 # 高さ、曲がり始めから上端まで（px）、上端が本塁の側へ張り出す長さ（升）
ROPES = (3, 20, 37, TALL)                       # 横の綱の高さ（px）
STAY, STAY_TOP = 0.23, 32                       # 控えの足の、面からの隔たり（升）と、支柱に付く高さ（px）
VEIL = ((32, 64, 64, 13), (96, 112, 128, 9))   # 網の面（色と濃さ。濃さは 32 段。夏, 雪）
KNOT = ((32, 48, 32, 17), (64, 80, 96, 12))     # 網の目の線
STEEL = (((206, 212, 210), (112, 120, 124)), ((168, 176, 182), (88, 96, 106)))      # 支柱の明るい側・暗い側（夏, 雪）
ROPE = ((96, 112, 96), (64, 80, 96))
BRACE = ((160, 176, 160), (96, 112, 128))
CONCRETE, CONCRETE_DK, CAP = (186, 184, 174), (122, 120, 112), (240, 242, 248)
TRODDEN = 13                                    # ネットの内側の踏み跡の濃さ


# ---------------------------------------------------------------- 共通
def _noise(wave, seed, shape=(H, W), flat=2.0):
    """画面のむら（標準偏差 1）。wave は横の波長 px。flat = 2 で地面の上では丸いむらになる"""
    fy, fx = np.meshgrid(np.fft.fftfreq(shape[0]), np.fft.fftfreq(shape[1]), indexing="ij")
    f = np.hypot(fx, fy / flat)
    band = np.exp(-((f - 1 / wave) / (0.5 / wave)) ** 2)
    band[0, 0] = 0
    a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(SEED + seed).standard_normal(shape)) * band).real
    return a / a.std()


def _smooth(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _mix(a, b, t):
    return a * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def _over(rgb, alpha, color, t):
    """濃さ alpha（0〜1）の色 rgb の上に、color を濃さ t で重ねる"""
    out = t + alpha * (1 - t)
    mixed = (np.asarray(color, float) * t[..., None] + rgb * (alpha * (1 - t))[..., None]) / np.maximum(out, 1e-6)[..., None]
    return np.where(out[..., None] > 0, mixed, rgb), out


def _blocks(a):
    """画素の配列 → 2x2 の区画ごとの 4 画素（最後の軸）"""
    h, w = a.shape[:2]
    return np.moveaxis(a.reshape(h // 2, 2, w // 2, 2, *a.shape[2:]), 2, 1).reshape(h // 2, w // 2, 4, *a.shape[2:])


def _pack(rgb, alpha, solid):
    """色・濃さ（0〜1）・不透明の所 → RGBA。半透明は pak で色の変わらない値にし、1/2 の表示でも切れないようにする"""
    block = _blocks(alpha * ~solid)
    total = block.sum(-1)
    mean = (_blocks(rgb) * block[..., None]).sum(2) / np.maximum(total, 1e-6)[..., None]
    rgb, alpha = rgb.copy(), alpha.copy()
    keep = solid[::2, ::2] | (alpha[::2, ::2] > 0.9)                            # 濃い線の画素はそのまま
    rgb[::2, ::2] = np.where(keep[..., None], rgb[::2, ::2], mean)              # 区画の最初の画素 = 区画の平均
    alpha[::2, ::2] = np.where(keep, alpha[::2, ::2], total / 4)
    alpha[_blocks(solid).any(-1).repeat(2, 0).repeat(2, 1) & ~solid] = 0
    step = np.minimum(np.floor(alpha * 32 + 0.5).astype(int), 31)
    step = np.where((step % 8 == 0) & (step > 0), step + 1, step)   # 8・16・24 段は本体の計算が粗い
    thin = np.minimum(np.floor(rgb / (32, 16, 32) + 0.5), (7, 15, 7)) * (32, 16, 32)
    a = np.where(solid, 255, np.where(step < 4, 0, 7 + 8 * step))
    return np.dstack([np.where(solid[..., None], np.clip(rgb + 0.5, 0, 255), thin), a]).astype(np.uint8)


def _save(name, sheet):
    """src/<name>.png に書く。特殊色と同じ色をずらし、透明を #E7FFFF にして、半透明はアルファのまま残す"""
    if C:
        rgb, path = C.finalize(sheet)[0], R.sheet_path(name + ".png")
    else:
        import sys
        here = os.path.dirname(os.path.abspath(__file__))
        sys.path.append(os.path.join(here, "..", "..", "..", "tools"))
        import zoom_preview as Z
        path = os.path.join(here, "..", "src", name + ".png")
        rgb = sheet[..., :3].astype(np.int32)
        rgb[np.isin(rgb @ (65536, 256, 1), Z.SPECIAL)] += 1
        rgb[sheet[..., 3] == 0] = Z.CLEAR
        rgb = np.minimum(rgb, 255).astype(np.uint8)
    rgba = np.dstack([rgb, np.where(sheet[..., 3] == 0, 255, sheet[..., 3]).astype(np.uint8)])
    if C:
        C.save_rgba(path, rgba)
    else:
        from PIL import Image
        Image.fromarray(rgba).save(path)


# ---------------------------------------------------------------- グラウンド
def _tidy(on):
    """1 画素だけの粒と穴を消す"""
    n = sum(np.roll(on, (i, j), (0, 1)).astype(int) for i in (-1, 0, 1) for j in (-1, 0, 1)) - on
    return np.where(on, n > 2, n > 5)


def _to_ground(px, py):
    u, v = (px - W / 2) / 64, (py - PAD) / 32
    return (u + v) / 2, (v - u) / 2


def _to_field(px, py, layout):
    """画素 → グラウンドの座標"""
    x, y = (v - 1.5 for v in _to_ground(px, py))
    (ax, bx), (ay, by) = TURNS[layout]
    return ax * x + ay * y + 1.5, bx * x + by * y + 1.5


def _to_pixel(a, b, layout):
    """グラウンドの座標 → 画素"""
    (ax, bx), (ay, by) = TURNS[layout]
    a, b = a - 1.5, b - 1.5
    x, y = ax * a + bx * b + 1.5, ay * a + by * b + 1.5
    return W / 2 + (x - y) * 64, PAD + (x + y) * 32


def _segment(x, y, a, b):
    """線分までの距離（升）"""
    d = np.subtract(b, a)
    t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1])


def _fillet(d, e, r):
    """2 つの縁からの距離を、半径 r の丸い角でつなぐ"""
    low = np.minimum(d, e)
    return np.where(low < r, r - np.hypot(np.maximum(r - d, 0), np.maximum(r - e, 0)), low)


def _limit(a, b):
    """グラウンドの縁からの距離（升。内側が正）: ファウル側の 2 辺と、外野の円弧"""
    side = _fillet(a - FOUL[0] - FOUL[1] * (b / 2.8) ** 2, b - FOUL[0] - FOUL[1] * (a / 2.8) ** 2, 0.08)
    return _fillet(side, ARC - np.hypot(a - ARC_AT, b - ARC_AT), 0.26)


def _chalk(layout):
    """白線と塁の割合（0〜1）。細かく描いて縮めるので、斜めの線の太さが列ごとに変わらない"""
    yy, xx = (np.mgrid[0:H * SS, 0:W * SS] + 0.5) / SS
    a, b = _to_field(xx, yy, layout)
    t, start = LINE / 32, HOME + 0.20                                           # 打席の中には引かない
    on = (np.abs(b - HOME) < t) & (a > start) & (a < LINE_END) | (np.abs(a - HOME) < t) & (b > start) & (b < LINE_END)
    hx, hy = (int(round(v / 2)) * 2 for v in _to_pixel(HOME, HOME, layout))
    # 打席: 2px の枠を本塁の両脇に置く。偶数の画素にそろえて 1/2 でも線のまま残す。本塁から投手への向きが画面の縦（0・2）か横（1・3）か
    across = layout % 2 == 0
    for side in (-1, 1):
        mx, my, rx, ry = (hx + side * 13, hy, 7, 6) if across else (hx, hy + side * 8, 12, 4)
        dx, dy = np.abs(xx - mx), np.abs(yy - my)
        on |= (dx < rx) & (dy < ry) & ~((dx < rx - 2) & (dy < ry - 2))
    far = HOME + BASE
    for p, q, size in ((HOME, HOME, 0.036), (far, HOME + 0.03, 0.045), (far, far, 0.045), (HOME + 0.03, far, 0.045)):
        on |= np.maximum(np.abs(a - p), np.abs(b - q)) < size
    mx, my = (int(round(v / 2)) * 2 for v in _to_pixel(MOUND, MOUND, layout))   # 投手板
    rx, ry = (4, 1) if across else (1, 2)
    on |= (np.abs(xx - mx) < rx) & (np.abs(yy - my) < ry)
    return on.reshape(H, SS, W, SS).mean((1, 3))


def _soil(a, b, xx, yy, layout, n):
    """土の明るさの倍率と、マウンドの盛り上がり。n はむら（wide, mid, tuft, fine, comb）"""
    wide, mid, tuft, fine, comb = n
    r, far = np.hypot(a - MOUND, b - MOUND), HOME + BASE
    k = 1 + 0.030 * wide + 0.022 * mid + 0.014 * tuft + 0.022 * fine
    rake = np.sin(2 * np.pi * r * UNIT / 5.2 + 0.9 * mid) * np.clip(0.6 + 0.5 * comb, 0, 1.3)
    k += 0.024 * rake * _smooth(r, 0.24, 0.34)                                  # とんぼの跡（マウンドを回る筋）
    bases = (HOME, HOME), (far, HOME), (far, far), (HOME, far)
    path = np.minimum.reduce([_segment(a, b, bases[i], bases[(i + 1) % 4]) for i in range(4)])
    k -= 0.085 * np.exp(-(path / 0.055) ** 2) * (1 + 0.35 * mid)                # 走路
    k -= 0.11 * np.exp(-(np.hypot(a - HOME, b - HOME) / 0.17) ** 2)             # 本塁のまわりの掘れ
    for p, q in bases[1:]:
        k += 0.06 * np.exp(-(np.hypot(a - p, b - q) / 0.10) ** 2)
    for p, q in ((1.15, 0.45), (1.17, 0.81), (0.81, 1.17), (0.45, 1.15)):       # 守る所の踏み荒らし（本塁から）
        k += 0.050 * np.exp(-(np.hypot(a - HOME - p, b - HOME - q) / 0.11) ** 2) * (1 + 0.5 * tuft)
    mx, my = _to_pixel(MOUND, MOUND, layout)
    m = r / 0.23                                                                # マウンド: 左上が明るく、右下が暗い
    bump = np.exp(-m ** 4)
    k += bump * (0.085 - 0.17 * np.clip((xx - mx) / 19.2 + (yy - my) / 28, -1, 1) * np.clip(m, 0, 1))
    k -= 0.08 * np.exp(-((m - 1.12) / 0.16) ** 2) * (xx > mx)
    return k, bump


def _ground(full, layout, snow):
    """3×3 の 1 枚（RGBA）。full = 全面が土"""
    yy, xx = np.mgrid[0:H, 0:W] + 0.5
    a, b = _to_field(xx, yy, layout)
    n = wide, mid, tuft, fine, _ = _noise(70, 1), _noise(24, 2), _noise(7, 3), _noise(3.0, 4, flat=1.2), _noise(40, 5)
    line = _chalk(layout)
    home, r = np.hypot(a - HOME, b - HOME), np.hypot(a - MOUND, b - MOUND)
    edge = np.minimum(np.minimum(a, b), np.minimum(3 - a, 3 - b)) * UNIT        # 升の辺からの px
    limit = _limit(a, b) * UNIT
    infield = np.minimum((REACH - r) * UNIT + 2.5 * wide + 2.5 * mid, limit)
    # ---- 土のある所: inside（px）が正。縁は大小のむらで入り組ませ、草の株の形に抜く
    outer = _smooth(-limit, -26, -4)
    if full:
        inside = limit - 2.0 + 2.2 * mid
        weeds = tuft + 0.5 * mid > 3.5 - 0.9 * outer * _smooth(r, 1.1, 1.7)
    else:
        inside = np.minimum(infield, limit - 1) + 1.0 * mid
        weeds = tuft + 0.5 * mid > 3.5 - 0.9 * outer
        for p, q, size in FIELDERS:                                             # 外野手の立つ所のすり切れ
            inside = np.maximum(inside, (1 - np.hypot(a - p, b - q) / size) * 9 - 5.6 + 1.4 * mid)
    inside = np.maximum(inside, np.minimum((0.30 - home) * UNIT, edge - 1))     # 本塁のまわりは縁を食い込ませない
    weeds |= tuft + 0.9 * fine > 1.05 + 0.14 * np.clip(inside, 0, 30)           # 縁から 10px ほどは、草の株がまばらに残る
    rough = inside + 2.8 * tuft + 1.3 * fine
    on = _tidy((rough > 0) & ~weeds) & (edge > 2)
    fade = 1 - _smooth(np.maximum(a, b) + 0.04 * mid, *FADE)
    if full:
        on |= line > 0.25                                                       # 白線を草の株で切らない
    else:
        line = np.where(np.maximum(a, b) > 1.6, line * fade, line)
        on |= (line > 0.1) & _blocks(on).any(-1).repeat(2, 0).repeat(2, 1)      # 土の縁と同じ区画の白線（半透明だと抜ける）
    soft = _smooth(-(inside + 2.0 * tuft), -11, 0)                              # 草ぎわの度合い
    k, bump = _soil(a, b, xx, yy, layout, n)
    if snow:
        # 薄い雪: 低い所ほど積もり、踏まれた所・筋・縁で土がのぞく
        show = 0.23 + 0.07 * mid + 0.045 * tuft + 0.035 * fine + 0.05 * wide - 1.1 * (k - 1) * (1 - 0.3 * bump)
        show = np.clip(show, 0.06, 0.60) * (1 - 0.8 * soft)
        rgb = _mix(np.broadcast_to(np.array(SNOW, float), (H, W, 3)), THAW, show)
        halo = np.clip(sum(np.roll(line, s, 0) for s in (-2, 2)), 0, 1) * (line < 0.3)
        rgb = _mix(rgb, THAW, 0.16 * halo)
        rgb = _mix(rgb, SNOW_LINE, 0.62 * np.clip(line * 1.2, 0, 1))
    else:
        dirt = np.broadcast_to(np.array(INFIELD, float), (H, W, 3))
        if full:
            dirt = _mix(dirt, OUTFIELD, _smooth(-infield - 1.5 * tuft, -3, 5))
        rgb = _mix(dirt * k[..., None], OLIVE, 0.42 * soft ** 1.5)
        rgb[np.roll(~on, 1, 0) & on] *= 0.86                                    # 草の株の根元の影
        rng = np.random.default_rng(SEED + 9)                                   # 小石
        for colour, count in (((214, 196, 164), 190), ((118, 92, 66), 190)):
            j, i = rng.integers(0, H, count), rng.integers(0, W, count)
            rgb[j, i] = rgb[j, i] * 0.55 + np.array(colour) * 0.45
        wear = np.clip(0.88 + 0.06 * mid + 0.04 * fine, 0.72, 0.97)             # かすれても切らさない
        rgb = _mix(rgb, CHALK, np.clip(line * 1.15, 0, 1) * wear)
    # ---- 草の上: 土の縁のにじみ、踏み跡、薄れていく白線（半透明）
    tread = 11 * _smooth(rough, -8, 1)
    if not full:
        worn = 5.0 + 2.2 * mid + 1.6 * wide + 1.3 * tuft + 0.7 * fine           # 外野の全体の薄い色むら
        for p, q, size in FIELDERS:
            worn = worn + 7 * np.exp(-(np.hypot(a - p, b - q) / size / 1.3) ** 2)
        worn = worn + 3 * np.exp(-(np.minimum(np.abs(a - HOME), np.abs(b - HOME)) / 0.09) ** 2)
        tread = np.maximum(tread, np.clip(worn, 0, 12) * _smooth(limit + 2 * mid, 0, 22))
    thin, alpha = _over(np.zeros((H, W, 3)), np.zeros((H, W)), TREAD_SNOW if snow else TREAD, tread * (0.4 if snow else 1) / 32)
    thin, alpha = _over(thin, alpha, CHALK_THIN, np.clip(line * 1.15, 0, 1) * (0.5 if snow else 0.88))
    alpha[edge < 1] = 0
    return _pack(np.where(on[..., None], rgb, thin), np.where(on, 1, alpha), on)


def _split(image):
    """3×3 の 1 枚 → {(x, y): セル}。2x2 の区画を升の境で分けない（半透明が 1/2 で二重になる）。区画は手前の升が持つ（奥の升の画素は手前の地面に隠れる）"""
    yy, xx = np.mgrid[0:H, 0:W]
    x, y = (np.clip(np.floor(v), 0, 2).astype(int) for v in _to_ground(xx + 0.5, yy + 0.5))
    pick = _blocks(x + y).argmax(-1)[..., None]
    x, y = (np.take_along_axis(_blocks(v), pick, -1)[..., 0].repeat(2, 0).repeat(2, 1) for v in (x, y))
    cells = {}
    for i in range(3):
        for j in range(3):
            cell = np.zeros((CELL, CELL, 4), np.uint8)
            at = (x == i) & (y == j) & (image[..., 3] > 0)
            cell[yy[at] - PAD - (i + j + 1) * 32 + CY, xx[at] - W // 2 - (i - j) * 64 + CX] = image[at]
            cells[i, j] = cell
    return cells


def sheet_ground(name, full):
    """グラウンドのシート src/<name>.png。full = 全面が土"""
    out = np.zeros((8 * CELL, 9 * CELL, 4), np.uint8)
    for layout in range(4):
        for snow in (0, 1):
            for (x, y), cell in _split(_ground(full, layout, snow)).items():
                if not cell[..., 3].any():                                      # 全部が透明の升は建てられない
                    raise SystemExit(f"[riverside_ground] 空の升: {name} layout {layout} ({x},{y}) 季節 {snow}")
                r, c = layout * 2 + snow, x + y * 3
                out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = cell
    _save(name, out)


# ---------------------------------------------------------------- バックネット
class _Canvas:
    """奥から順に重ねる 1 セル。solid = 不透明で出す画素（ほかは半透明）"""

    def __init__(self):
        self.rgb, self.alpha = np.zeros((CELL, CELL, 3)), np.zeros((CELL, CELL))
        self.solid = np.zeros((CELL, CELL), bool)

    def lay(self, t, color):
        """濃さ t（0〜1 の配列）の色を重ねる"""
        self.rgb, self.alpha = _over(self.rgb, self.alpha, color, t)

    def dot(self, x, y, color, strength=None):
        """画素を置く。strength（0〜1）を渡すと半透明で、下の網の区画を抜かない"""
        m = np.zeros((CELL, CELL))
        m[np.floor(np.asarray(y) + 0.5).astype(int), np.floor(np.asarray(x) + 0.5).astype(int)] = strength or 1
        self.lay(m, color)
        if not strength:
            self.solid |= m > 0


def _screen(a, b, h, layout):
    """升の中心からのグラウンドの座標と高さ → 画素"""
    (ax, bx), (ay, by) = TURNS[layout]
    x, y = ax * a + bx * b, ay * a + by * b
    return CX + (x - y) * 64, CY + (x + y) * 32 - h


class _Wing:
    """「く」の字の片方の腕。side = 0・1 は a・b の向きへ延びる腕"""

    def __init__(self, side, layout):
        self.layout = layout
        flip = (lambda v: v) if side == 0 else (lambda v: v[::-1])
        self.along = np.array(flip(WING))
        inward = np.array(flip((-WING[1], WING[0])))
        self.inward = inward / np.hypot(*inward)                                # 本塁の側へ向く、面と直角の向き
        self.depth = sum(_screen(*(self.along / 2), 0, layout)[1:])             # 画面で手前ほど大きい
        self.stay_behind = _screen(*-self.inward, 0, layout)[1] < CY            # 控え（外側）が網より奥か

    def at(self, f, h):
        """腕の上の位置 f（0〜1）・高さ h の画素。上の方は本塁の側へ曲がる"""
        f, h = np.broadcast_arrays(np.asarray(f, float), np.asarray(h, float))
        t = np.clip((h - (TALL - BEND)) / BEND, 0, 1) ** 2 * LEAN
        turn = np.clip(f * 2, 0, 1)                                             # 角の支柱は 2 つの面の間の向きへ曲がる
        a, b = (CORNER + self.along[i] * f + t * (np.sqrt(0.5) * (1 - turn) + self.inward[i] * turn) for i in (0, 1))
        return _screen(a, b, h, self.layout)


def _trodden(c, layout, snow):
    """ネットの内側（捕手の後ろ）の踏み跡。升の中で消える"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    u, v = (xx - CX) / 64, (yy - CY) / 32
    x, y = (u + v) / 2, (v - u) / 2
    (ax, bx), (ay, by) = TURNS[layout]
    a, b = ax * x + ay * y, bx * x + by * y
    far, across = (a + b) / 2 - 0.31, (a - b) / 2
    spot = 1 - np.hypot(far / 0.20, across / 0.22)
    grain = 0.10 * _noise(7, 3, (CELL, CELL)) + 0.07 * _noise(3.0, 4, (CELL, CELL), 1.2)
    t = _smooth(spot + grain, 0, 0.55) * (np.maximum(np.abs(x), np.abs(y)) < 0.49)
    c.lay(t * TRODDEN * (0.35 if snow else 1) / 32, TREAD_SNOW if snow else TREAD)


def _stays(c, wing, snow):
    """控え: 面の外側へ下りる斜材。網の区画を抜かないように半透明で塗る"""
    for f in POSTS[1:]:
        x0, y0 = wing.at(f, STAY_TOP)
        x1, y1 = _screen(*(CORNER + wing.along * f - wing.inward * STAY), 0, wing.layout)
        t = np.linspace(0, 1, 90)
        c.dot(np.array([x1 - 1, x1, x1 + 1]), np.full(3, y1 + 1), CAP if snow else CONCRETE)
        c.dot(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, BRACE[snow], 0.72 if wing.stay_behind else 0.94)


def _mesh(c, wing, snow):
    """網の面と綱。面は 2x2 の単位で塗り、網の目の線は区画の最初の画素を通らない"""
    x, y = wing.at(*np.meshgrid(np.linspace(0, 1, 160), np.linspace(3, TALL, 260)))
    cover = np.zeros((CELL // 2, CELL // 2), bool)
    cover[(y // 2).astype(int), (x // 2).astype(int)] = True
    cover = cover.repeat(2, 0).repeat(2, 1)
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    knot = ((xx + yy) % 4 == 1) | ((xx - yy) % 4 == 1)
    for part, (*color, t) in ((cover & ~knot, VEIL[snow]), (cover & knot, KNOT[snow])):
        c.lay(part * t / 32, color)
    for h in ROPES:
        c.dot(*wing.at(np.linspace(0, 1, 120), h), ROPE[snow], 0.85)


def _posts(c, wing, snow, corner):
    """支柱（2px。偶数の列から始めて、2x2 の区画にちょうど入れる）。曲がりは区画に入らないので半透明の濃い色にする"""
    lit, dark = STEEL[snow]
    order = sorted(POSTS[0 if corner else 1:], key=lambda f: wing.at(f, 0)[1])
    for f in order:
        foot, base = wing.at(f, 0)
        shift = np.floor(foot / 2) * 2 - foot
        h = np.linspace(0, TALL + 1, 240)
        x, y = wing.at(f, h)
        x = x + shift
        low, high = h <= TALL - BEND, h > TALL - BEND
        for dx, color in ((1, dark), (0, lit)):
            c.dot(x[high] + dx, y[high], np.add(color, lit) / 2, 0.97)          # 明暗の差を縮め、1/2 で点にしない
            c.solid[np.floor(y[high] + 0.5).astype(int), np.floor(x[high] + dx + 0.5).astype(int)] = False
            c.dot(x[low] + dx, y[low], color)
        fx = foot + shift
        for d in range(-1, 3):
            c.dot(fx + d, base, CAP if snow else CONCRETE)
            c.dot(fx + d, base + 1, CONCRETE_DK)
        if snow:                                                                # 上端の雪と、片側に付いた筋
            for d in (0, 1):
                c.dot(x[-1] + d, y[-1] - 1, CAP, 0.97)
            streak = (h > 21) & (h < 25) | (h > 4) & (h < 8)
            c.dot(x[streak], y[streak], CAP)


def _net(layout, snow):
    """バックネットの 1 セル（RGBA）"""
    c = _Canvas()
    _trodden(c, layout, snow)
    wings = sorted((_Wing(side, layout) for side in (0, 1)), key=lambda w: w.depth)
    for i, wing in enumerate(wings):                                            # 奥の腕から
        if wing.stay_behind:
            _stays(c, wing, snow)
        _mesh(c, wing, snow)
        _posts(c, wing, snow, i == 1)
        if not wing.stay_behind:
            _stays(c, wing, snow)
    # 不透明の画素と網が同じ区画に入る所（支柱の根元・曲がり・重なり）は、区画ごと半透明にして、網に穴をあけない
    mixed = (_blocks((c.alpha > 0.3) & ~c.solid) & _blocks(c.solid).any(-1)[..., None]).any(-1).repeat(2, 0).repeat(2, 1)
    return _pack(c.rgb, c.alpha, c.solid & ~mixed)


def sheet_net(name):
    """バックネットのシート src/<name>.png"""
    out = np.zeros((2 * CELL, 4 * CELL, 4), np.uint8)
    for layout in range(4):
        for snow in (0, 1):
            out[snow * CELL:(snow + 1) * CELL, layout * CELL:(layout + 1) * CELL] = _net(layout, snow)
    _save(name, out)
