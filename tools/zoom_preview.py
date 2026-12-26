"""シートのセルが、ゲームの画面でどう見えるかを下見する（色の段・夜・縮小。#1218）。

pak256 の tools/zoom_preview.py（128-bit-net/pak256 の b835f316）を下敷きにし、本体の処理（display/simgraph16.cc の rezoom_img・
colorpixcopy・calc_base_pal_from_night_shift、OTRP-KUTAv6）に合わせて、半透明と夜を足した。Pillow と numpy で動き、Blender は要らない。

使い方（リポジトリの直下で。セルは dat と同じ「行,列」）:
    python -X utf8 tools/zoom_preview.py addons/ami/src/ami_rail_ballast.png --back 0,2 -o out.png
    python -X utf8 tools/zoom_preview.py <シート.png> --back 0,0 --front 4,0 --repeat 3x3 --before <前のシート.png> -o out.png
列は、元の色（PNG のまま）・昼・夜（--before があれば、前の昼が先頭に足される）。行は倍率（既定は等倍・1/2・1/4・1/8）で、どれも同じ大きさに拡大する。
--zooms は縮小の分母か分数で渡す（--zooms=1,3/4,5/8,1/2）。分数は本体の倍率の 3/4・5/8・3/8 も下見できる。分数の行の拡大は、
画素の太さがそろうように --scale に近い整数倍にする（行の大きさが少し違う）。
--size と --offset は、セルの大きさと dat の位置合わせ（AMI の pak128 は 256 と -64,-32。pak128 本家の形は --size 128 --offset=0,0）。
--repeat は同じセルを敷き詰める（面のまだらを見る）。--site は、敷地のタイルをシートから x=列・y=行の順に取る（建物）。

再現する物: 不透明の画素の 5 ビットへの切り捨て、特別な色（夜に光る色）、半透明（色は RGB343、濃さは 31 段）、区画に特別な色か半透明があれば
最初の 1 つにする縮小、夜の暗さ（--night は段。4 で最も暗い）。会社の色は、シートに塗ってある色のまま（ゲームでは会社ごとに変わる）。
下に敷くのは 1 色の地面で、水・雪・隣のタイルの絵は入らない。

建物と下の道のように別のシートの絵を重ねるときは、--under（本体の絵の下）と --over（上）を「シート@行,列@x,y」の形で渡す（x,y はその絵の dat の
位置合わせ。何度でも指定でき、書いた順に下から重ねる）。車庫と下の道の例:
    python -X utf8 tools/zoom_preview.py addons/ami/src/ami_rail_depot.png --back 0,0 --front 1,0 --offset=-64,-96 \
        --under addons/ami/src/ami_rail_ballast.png@0,5@-64,-32 -o out.png
雪の版はシートの雪の行を指定し、地面の色は --ground=206,216,230 で渡す。重ねた絵は --before の列にも同じ物が入る。
"""
import argparse
import math
from fractions import Fraction

import numpy as np
from PIL import Image, ImageDraw

CLEAR = (231, 255, 255)   # #E7FFFF（makeobj が透明にする色）
GROUND = (104, 120, 72)   # 下に敷く草の色（目安）
ZOOMS = (1, 2, 4, 8)      # 既定の倍率（縮小の分母。分数は Fraction）

# 本体の縮小の倍率（display/simgraph16.cc の zoom_num・zoom_den の 1 以下）
ENGINE_ZOOMS = tuple(Fraction(n, d) for n, d in ((1, 1), (3, 4), (5, 8), (1, 2), (3, 8), (1, 4), (1, 8)))

# 特別な色（descriptor/image.cc の rgbtab の並び）。0〜15 は会社の色、16〜30 は光る色
PLAYER = (
    0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF,
    0x7B5803, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xD9CB0A, 0xECE20B, 0xFFF90D,
)
LIGHT_DAY = (
    0x57656F, 0x7F9BF1, 0xFFFF53, 0xFF211D, 0x01DD01, 0x6B6B6B, 0x9B9B9B, 0xB3B3B3,
    0xC9C9C9, 0xDFDFDF, 0xE3E3FF, 0xC1B1D1, 0x4D4D4D, 0xFF017F, 0x0101FF,
)
# 夜の色（display/simgraph16.cc の display_night_lights。並びは LIGHT_DAY と同じ）
LIGHT_NIGHT = (
    0xD3C380, 0x80C3D3, 0xFFFF53, 0xFF211D, 0x01DD01, 0x6B6B6B, 0x9B9B9B, 0xB3B3B3,
    0xC9C9C9, 0xDFDFDF, 0xFFFFE3, 0xD3C380, 0xD3C380, 0xE100E1, 0x0101FF,
)
SPECIAL = PLAYER + LIGHT_DAY   # シートに塗る色（この色に一致した画素が特別な色になる）
# 昼に画面に出る色（display_day_lights）。シートに塗る色と違うのは紫の光だけ（FF017F → E100E1）
LIGHT_SHOWN = tuple(0xE100E1 if c == 0xFF017F else c for c in LIGHT_DAY)

# pak の 1 画素（int64 の 1 つの値）: -1 = 透明。ほかは kind<<40 | level<<32 | 値
NONE = -1
OPAQUE, SPEC, ALPHA, ALPHA_SPEC = 0, 1, 2, 3


def _pack(kind, level, value):
    return (kind << 40) | (level << 32) | value


def encode(rgba):
    """(h, w, 4) の uint8 → pak の画素の配列（image_writer.cc の pixrgb_to_pixval の決まり）。"""
    a = rgba.astype(np.int64)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    rgb = (r << 16) | (g << 8) | b
    out = np.full(r.shape, NONE, np.int64)
    visible = (rgb != 0xE7FFFF) & (al > 7)
    opaque = visible & (al == 255)
    semi = visible & (al < 255)
    level = 30 - (255 - al) // 8
    index = np.full(r.shape, -1, np.int64)
    for i, c in enumerate(SPECIAL):
        index[rgb == c] = i
    special = index >= 0
    out = np.where(opaque & ~special, _pack(OPAQUE, 0, ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)), out)
    out = np.where(opaque & special, _pack(SPEC, 0, 0) + index, out)
    rgb343 = ((r >> 5) << 7) | ((g >> 4) << 3) | (b >> 5)
    out = np.where(semi & ~special, (ALPHA << 40) + (level << 32) + rgb343, out)
    out = np.where(semi & special, (ALPHA_SPEC << 40) + (level << 32) + index, out)
    return out


def _ratio(zoom):
    """倍率（分母の整数 2 か、分数 Fraction(3, 4)）→ (分子, 分母)。"""
    z = Fraction(1, zoom) if isinstance(zoom, int) else Fraction(zoom)
    return z.numerator, z.denominator


def _trunc(a, b):
    """C の整数の割り算（0 の側へ切る）。"""
    return int(a / b)


def _sources(i, num, den, rem, size):
    """縮めた絵の i 番目の画素が読む、元の画素の番号（本体の xreal1〜。範囲の外は除く。分子が 1 でない倍率では同じ番号が何回も入る）。"""
    return [u for u in (_trunc(i * den + k - rem, num) for k in range(den)) if 0 <= u < size]


def rezoom(pix, zoom, offset=(0, 0)):
    """pak の画素を倍率 zoom（分母の整数か Fraction）に縮める。戻り値は (画素の配列, 左上の位置)。位置はセルの原点からの画面の画素（dat の位置合わせを含まない）。

    本体と同じく、透明でない範囲を絵の範囲とし、幅と高さを den の倍数に切り上げて num/den を掛ける。区画の切り方は、本体の中の位置
    （範囲の左上 + offset）に num を掛けて den で割った余りの分だけずれる。区画に特別な色か半透明があれば最初の 1 つ、無ければ 5 ビットの平均（透明でない画素だけ）。"""
    num, den = _ratio(zoom)
    ys, xs = np.nonzero(pix != NONE)
    if len(ys) == 0:
        return np.full((0, 0), NONE, np.int64), (0, 0)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    if den == 1:
        return pix[y0:y1, x0:x1].copy(), (int(x0), int(y0))
    if (x1 - x0) * num // den == 0 or (y1 - y0) * num // den == 0:  # 本体は、切り捨てた幅か高さが 0 の絵を描かない
        return np.full((0, 0), NONE, np.int64), (0, 0)
    bx, by = int(x0) + offset[0], int(y0) + offset[1]
    xr, yr = int(np.fmod(bx * num, den)), int(np.fmod(by * num, den))  # C の余り（負なら負）
    w = -(-(x1 - x0) // den) * num
    h = -(-(y1 - y0) // den) * num
    crop = pix[y0:y1, x0:x1]
    out = np.full((h, w), NONE, np.int64)
    for y in range(h):
        for x in range(w):
            u = _sources(x, num, den, xr, x1 - x0)
            v = _sources(y, num, den, yr, y1 - y0)
            block = crop[np.ix_(v, u)].ravel()
            block = block[block != NONE]
            if len(block) == 0:
                continue
            special = block[(block >> 40) != OPAQUE]
            if len(special):
                out[y, x] = special[0]
            else:
                c = [int((((block >> s) & 31).sum()) // len(block)) for s in (10, 5, 0)]
                out[y, x] = (c[0] << 10) | (c[1] << 5) | c[2]
    left = _trunc(bx * num, den) - _trunc(offset[0] * num, den)
    top = _trunc(by * num, den) - _trunc(offset[1] * num, den)
    return out, (left, top)


def _to565(r, g, b):
    return np.stack([r >> 3, g >> 2, b >> 3], -1)


def _channels(v):
    return np.array([(v >> 16) & 255, (v >> 8) & 255, v & 255], np.int64)


def _night_mult(night):
    return np.array([0.75 ** night, 0.75 ** night, 0.83 ** night])


def screen_colors(pix, night):
    """pak の画素 → 画面の 16 ビット（565 の成分）と濃さ（0〜32）。night は夜の段（0〜4）。"""
    color = np.zeros(pix.shape + (3,), np.int64)
    weight = np.zeros(pix.shape, np.int64)
    mult = _night_mult(night)
    day, night2 = 4 - min(night, 4), min(night, 4)
    special = []
    for i, c in enumerate(SPECIAL):
        if i < len(PLAYER):
            special.append((_channels(c) * mult).astype(np.int64))
        else:
            j = i - len(PLAYER)
            special.append((_channels(LIGHT_SHOWN[j]) * day + _channels(LIGHT_NIGHT[j]) * night2) >> 2)
    special = _to565(*np.array(special).T)
    valid = pix != NONE
    kind = np.where(valid, pix >> 40, -1)
    level = (pix >> 32) & 0xFF
    val = pix & 0xFFFFFFFF
    for k in (OPAQUE, ALPHA):
        sel = kind == k
        v = val[sel]
        if k == OPAQUE:
            rgb = np.stack([(v >> 10) << 3, ((v >> 5) & 31) << 3, (v & 31) << 3], -1)
        else:
            rgb = np.stack([(v >> 7) << 5, ((v >> 3) & 15) << 4, (v & 7) << 5], -1)
        rgb = (rgb * mult).astype(np.int64)
        color[sel] = _to565(rgb[:, 0], rgb[:, 1], rgb[:, 2])
    for k in (SPEC, ALPHA_SPEC):
        sel = kind == k
        color[sel] = special[val[sel]]
    weight[(kind == OPAQUE) | (kind == SPEC)] = 32
    semi = (kind == ALPHA) | (kind == ALPHA_SPEC)
    weight[semi] = level[semi] + 1
    return color, weight


def blend(dest, color, weight):
    """565 の下地に重ねる（colorpixcopy。8・16・24 段は 4 分の 1 きざみの速い道）。"""
    out = dest.copy()
    full = weight == 32
    out[full] = color[full]
    fast = (weight > 0) & ~full & (weight % 8 == 0)
    a = (weight[fast] // 8)[:, None]
    out[fast] = a * (color[fast] >> 2) + (4 - a) * (dest[fast] >> 2)
    other = (weight > 0) & ~full & ~fast
    out[other] = dest[other] + (((color[other] - dest[other]) * weight[other][:, None]) >> 5)
    return out


def to_rgb(c565):
    return (c565 * np.array([8, 4, 8])).astype(np.uint8)


def view(tiles, zoom, night=0, offset=(0, 0), raw=False, raster=128, ground=GROUND, under=(), over=()):
    """tiles = [(x, y, back, front)]（back・front はセルの RGBA の配列）の敷地を、ある倍率で描く。

    画面の位置は、x が右下、y が左下へ、1 タイルで横 raster/2・縦 raster/4（等倍）。raw は元の色（色の段・夜を掛けない）。
    under・over は、どのタイルにも back の下・front の上に重ねる別の絵 [(セルの RGBA, その絵の offset)]。"""
    num, den = _ratio(zoom)
    size = tiles[0][2].shape[1]
    wx, wy = max(t[0] for t in tiles), max(t[1] for t in tiles)
    # 位置合わせの違う絵がセルの外へ出る分だけ、画面を広げる
    (lead_x, lead_y), (tail_x, tail_y) = _margins(offset, under, over)
    pad_x, pad_y = -(-lead_x * num // den), -(-lead_y * num // den)
    w = -(-(size + (wx + wy) * (raster // 2) + tail_x) * num // den) + 8 + pad_x
    h = -(-(size + (wx + wy) * (raster // 4) + tail_y) * num // den) + 8 + pad_y
    ground = np.array(ground, np.int64)
    if raw:
        canvas = np.broadcast_to(ground, (h, w, 3)).copy()
    else:
        g = (ground * _night_mult(night)).astype(np.int64)
        canvas = np.broadcast_to(_to565(g[0], g[1], g[2]), (h, w, 3)).copy()
    for tx, ty, back, front in sorted(tiles, key=lambda t: (t[0] + t[1], t[1])):
        ox = (tx - ty + wy) * (raster // 2) * num // den
        oy = (tx + ty) * (raster // 4) * num // den
        for layer, lo in _layers(back, front, offset, under, over):
            # 位置合わせの違う絵は、縮小後の offset の差だけずらす（rezoom の戻り値は、その絵の offset を含まない位置）
            ax = pad_x + ox + _trunc(lo[0] * num, den) - _trunc(offset[0] * num, den)
            ay = pad_y + oy + _trunc(lo[1] * num, den) - _trunc(offset[1] * num, den)
            if raw:
                # 元の色: 縮小はしても、色は 8 ビットのまま（透明色と α 0 を抜いた平均）
                part, (left, top) = _raw_rezoom(layer, zoom, lo)
                _paste(canvas, part[..., :3], part[..., 3].astype(np.int64), ax + left, ay + top, raw=True)
            else:
                part, (left, top) = rezoom(encode(layer), zoom, lo)
                color, weight = screen_colors(part, night)
                _paste(canvas, color, weight, ax + left, ay + top)
    return canvas.astype(np.uint8) if raw else to_rgb(canvas)


def _margins(offset, under, over):
    """重ねる絵が本体の絵のセルより前（左・上）と後ろ（右・下）へずれる、等倍の画素の最大。((x, y), (x, y))。"""
    shifts = [(lo[0] - offset[0], lo[1] - offset[1]) for _, lo in list(under) + list(over)]
    step = max(ZOOMS)  # 左・上の余白は 8 の倍数にする（どの分母でも割り切れ、grid の切り抜きが画面の外に出ない）
    lead = tuple(-(-max([0] + [-d[i] for d in shifts]) // step) * step for i in (0, 1))
    return lead, tuple(max([0] + [d[i] for d in shifts]) for i in (0, 1))


def _layers(back, front, offset, under, over):
    """1 タイルに下から重ねる [(セル, offset)]。"""
    main_layers = [(c, offset) for c in (back, front) if c is not None]
    return list(under) + main_layers + list(over)


def _raw_rezoom(rgba, zoom, offset):
    num, den = _ratio(zoom)
    a = rgba.astype(np.int64).copy()
    a[((a[..., 0] == CLEAR[0]) & (a[..., 1] == CLEAR[1]) & (a[..., 2] == CLEAR[2])), 3] = 0
    pix = np.where(a[..., 3] > 7, 1, NONE)
    ys, xs = np.nonzero(pix != NONE)
    if len(ys) == 0:
        return np.zeros((0, 0, 4), np.int64), (0, 0)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    if (x1 - x0) * num // den == 0 or (y1 - y0) * num // den == 0:
        return np.zeros((0, 0, 4), np.int64), (0, 0)
    crop = a[y0:y1, x0:x1]
    bx, by = int(x0) + offset[0], int(y0) + offset[1]
    xr, yr = int(np.fmod(bx * num, den)), int(np.fmod(by * num, den))
    w, h = -(-(x1 - x0) // den) * num, -(-(y1 - y0) // den) * num
    out = np.zeros((h, w, 4), np.int64)
    for y in range(h):
        for x in range(w):
            block = crop[np.ix_(_sources(y, num, den, yr, y1 - y0), _sources(x, num, den, xr, x1 - x0))].reshape(-1, 4)
            block = block[block[:, 3] > 7]
            if len(block):
                out[y, x] = block.sum(0) // len(block)
    return out, (_trunc(bx * num, den) - _trunc(offset[0] * num, den), _trunc(by * num, den) - _trunc(offset[1] * num, den))


def _paste(canvas, color, weight, left, top, raw=False):
    h, w = canvas.shape[:2]
    ph, pw = weight.shape[:2]
    x0, y0 = max(left, 0), max(top, 0)
    x1, y1 = min(left + pw, w), min(top + ph, h)
    if x1 <= x0 or y1 <= y0:
        return
    c = color[y0 - top:y1 - top, x0 - left:x1 - left]
    a = weight[y0 - top:y1 - top, x0 - left:x1 - left]
    dest = canvas[y0:y1, x0:x1]
    if raw:
        al = a[..., None]
        canvas[y0:y1, x0:x1] = dest + ((c - dest) * al) // 255
    else:
        canvas[y0:y1, x0:x1] = blend(dest, c, a)


def _extent(tiles, raster, offset=(0, 0), under=(), over=()):
    """敷地の絵の外接（等倍の view の座標）。"""
    wy = max(t[1] for t in tiles)
    boxes = []
    for tx, ty, back, front in tiles:
        for layer, lo in _layers(back, front, offset, under, over):
            ys, xs = np.nonzero(encode(layer) != NONE)
            if len(ys):
                ox = (tx - ty + wy) * (raster // 2) + lo[0] - offset[0]
                oy = (tx + ty) * (raster // 4) + lo[1] - offset[1]
                boxes.append((ox + xs.min(), oy + ys.min(), ox + xs.max() + 1, oy + ys.max() + 1))
    if not boxes:
        raise SystemExit("指定したセルが全部透明です")
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def grid(tiles, before=None, night=4, offset=(0, 0), zooms=ZOOMS, scale=3, raster=128, ground=GROUND, under=(), over=()):
    """倍率を行、見え方を列に並べた 1 枚（列の名前を上に書く）。"""
    columns = [("before day", before, 0, False)] if before else []
    columns += [("source", tiles, 0, True), ("day", tiles, 0, False), ("night %d" % night, tiles, night, False)]
    # 切り抜く範囲は本体の絵（before があれば後の絵）と重ねる絵の外接
    x0, y0, x1, y1 = _extent(tiles, raster, offset, under, over)
    step = math.lcm(*(_ratio(z)[1] for z in zooms))  # どの倍率でも端が切れないように、範囲を分母の公倍数に広げる
    x0, y0, x1, y1 = x0 // step * step, y0 // step * step, -(-x1 // step) * step, -(-y1 // step) * step
    head, gap = 16, 8
    # 行ごとの拡大は整数倍にする（5/8 などを --scale の大きさに合わせると、画素の太さが混ざる）
    sizes = []
    for zoom in zooms:
        num, den = _ratio(zoom)
        k = max(1, round(scale * den / num))
        sizes.append(((x1 - x0) * num // den * k, (y1 - y0) * num // den * k))
    w = max(s[0] for s in sizes)
    out = Image.new("RGB", ((w + gap) * len(columns), head + sum(s[1] + gap for s in sizes)), (255, 255, 255))
    draw = ImageDraw.Draw(out)
    for i, (name, part, level, raw) in enumerate(columns):
        draw.text(((w + gap) * i + 2, 2), name, fill=(0, 0, 0))
        top = head
        for zoom, size in zip(zooms, sizes):
            num, den = _ratio(zoom)
            img = Image.fromarray(view(part, zoom, level, offset, raw, raster, ground, under, over))
            lead_x, lead_y = _margins(offset, under, over)[0]
            pad = (-(-lead_x * num // den), -(-lead_y * num // den))  # view が左・上に足した分
            box = tuple(int(v * num // den) + pad[i % 2] for i, v in enumerate((x0, y0, x1, y1)))
            out.paste(img.crop(box).resize(size, Image.NEAREST), ((w + gap) * i, top))
            top += size[1] + gap
    return out


def load_cell(img, row, col, size):
    if (col + 1) * size > img.width or (row + 1) * size > img.height:
        raise SystemExit("セル %d,%d はシート（%d×%d px、%d px のセル）の外です" % (row, col, img.width, img.height, size))
    return np.array(img.convert("RGBA").crop((col * size, row * size, (col + 1) * size, (row + 1) * size)))


def site_tiles(img, back, front, size, site, repeat):
    nx, ny = repeat or site or (1, 1)
    tiles = []
    for y in range(ny):
        for x in range(nx):
            dx, dy = (0, 0) if repeat else (x, y)
            b = load_cell(img, back[0] + dy, back[1] + dx, size)
            f = load_cell(img, front[0] + dy, front[1] + dx, size) if front else None
            tiles.append((x, y, b, f))
    return tiles


def parse_layer(text, size):
    """「シート@行,列@x,y」→ (セルの RGBA, offset)。"""
    parts = text.rsplit("@", 2)
    if len(parts) != 3:
        raise SystemExit("重ねる絵は「シート@行,列@x,y」で指定する（%r）" % text)
    path, cell, offset = parts
    return load_cell(Image.open(path), *_pair(cell), size), _pair(offset)


def parse_zoom(text):
    """「4」→ 分母 4、「3/4」→ 3/4 倍。本体の縮小の倍率（1 以下、分母 8 まで）だけを受ける。"""
    try:
        value = Fraction(text) if "/" in text else Fraction(1, int(text))
    except (ValueError, ZeroDivisionError):
        value = None
    if value not in ENGINE_ZOOMS:
        raise SystemExit("倍率は本体の縮小（1, 3/4, 5/8, 1/2, 3/8, 1/4, 1/8）で指定する（%r）" % text)
    return value


def _pair(text, sep=","):
    a, b = (int(v) for v in text.split(sep))
    return a, b


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sheet")
    ap.add_argument("--back", default="0,0", help="奥の絵のセル（行,列）")
    ap.add_argument("--front", help="手前の絵のセル（行,列）。省くと重ねない")
    ap.add_argument("--before", help="比べる前のシート（同じセルを使う）")
    ap.add_argument("--under", action="append", default=[], help="下に重ねる絵 シート@行,列@x,y（何度でも）")
    ap.add_argument("--over", action="append", default=[], help="上に重ねる絵 シート@行,列@x,y（何度でも）")
    ap.add_argument("--size", type=int, default=256, help="セルの px")
    ap.add_argument("--offset", default="-64,-32", help="dat の位置合わせ（--offset=0,0 の形で渡す）")
    ap.add_argument("--raster", type=int, default=128, help="タイルの幅（pak の大きさ）")
    ap.add_argument("--repeat", help="同じセルを敷き詰める 幅x高さ")
    ap.add_argument("--site", help="敷地のタイルをシートから取る 幅x高さ")
    ap.add_argument("--night", type=int, default=4, help="夜の段（0〜4）")
    ap.add_argument("--zooms", default="1,2,4,8", help="縮小の分母か分数（1,3/4,5/8,1/2）")
    ap.add_argument("--scale", type=int, default=3, help="出力の拡大")
    ap.add_argument("--ground", default="%d,%d,%d" % GROUND, help="下に敷く色 R,G,B")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args(argv)
    if a.repeat and a.site:
        ap.error("--repeat と --site は一緒に使えない")
    img = Image.open(a.sheet)
    back = _pair(a.back)
    front = _pair(a.front) if a.front else None
    repeat = _pair(a.repeat, "x") if a.repeat else None
    site = _pair(a.site, "x") if a.site else None
    tiles = site_tiles(img, back, front, a.size, site, repeat)
    before = site_tiles(Image.open(a.before), back, front, a.size, site, repeat) if a.before else None
    grid(tiles, before, a.night, _pair(a.offset), tuple(parse_zoom(v) for v in a.zooms.split(",")), a.scale, a.raster,
         tuple(int(v) for v in a.ground.split(",")),
         [parse_layer(t, a.size) for t in a.under], [parse_layer(t, a.size) for t in a.over]).save(a.out)


if __name__ == "__main__":
    main()
