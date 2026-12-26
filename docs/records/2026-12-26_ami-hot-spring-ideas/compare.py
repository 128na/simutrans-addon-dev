"""見比べの画像と GIF を作る（#1528）。python3 compare.py <sheets の置き場> <出力の置き場>

ゲームの画面ではなく合成。夜は普通の色を本体の夜の倍率（赤・緑 0.75^4、青 0.83^4）で暗くし、光る色を夜の色に替える。
「8 段の色」は各色を 8 の倍数へ切り捨てる（夜もそのあとに暗くする）。
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import steam as T

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "addons", "ami", "src")
CELL, CLEAR = 256, np.array(T.CLEAR)
DARK = np.array([0.75 ** 4, 0.75 ** 4, 0.83 ** 4])
NIGHT = {(0x57, 0x65, 0x6F): (0xD3, 0xC3, 0x80), (0x4D, 0x4D, 0x4D): (0xD3, 0xC3, 0x80), (0xE3, 0xE3, 0xFF): (0xFF, 0xFF, 0xE3), (0xC1, 0xB1, 0xD1): (0xD3, 0xC3, 0x80)}
GRASS, SNOW = (98, 128, 62), (224, 224, 238)
JP = {"ashiyu_a": "足湯A 切妻", "ashiyu_b": "足湯B 四阿", "yagura_a": "やぐらA 高い木組み", "yagura_b": "やぐらB 湯小屋ふう",
      "yukemuri_a": "湯けむりA 石組みの湯口", "yukemuri_b": "湯けむりB 側溝"}
FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc") if os.path.exists(p)), None)
VIEWS = (("夏", 0, False, False), ("雪", 1, False, False), ("夜", 0, True, False), ("雪の夜", 1, True, False), ("8 段の色", 0, False, True), ("8 段の色・雪", 1, False, True))
_cache = {}


def load(path):
    if path not in _cache:
        _cache[path] = np.asarray(Image.open(path).convert("RGBA"))
    return _cache[path]


def cell(path, r, c):
    return load(path)[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]


def paste(dst, src, x, y, night=False, eight=False):
    """dst の (x, y) に、セルの左上を合わせて重ねる"""
    h, w = dst.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + src.shape[1], w), min(y + src.shape[0], h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    rgb, a = s[..., :3].astype(float), (s[..., 3:] / 255.0) * (s[..., :3] != CLEAR).any(axis=2)[..., None]
    if eight or night:
        cut = rgb // 8 * 8
        if night:
            cut = cut * DARK
            for day, glow in NIGHT.items():
                cut[(rgb == np.array(day)).all(axis=2)] = glow
        rgb = cut
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + rgb * a


def canvas(w, h, snow, night=False, eight=False):
    c = np.array(SNOW if snow else GRASS, float)
    if eight or night:
        c = c // 8 * 8
    return np.zeros((h, w, 3)) + c * (DARK if night else 1)


class Set:
    def __init__(self, where):
        self.where, self.src = where, {}

    def body(self, name, lay, snow):
        return cell(os.path.join(self.where, name + ".png"), snow, lay)

    def smoke(self, name, lay, snow, n, frames=8, style=None):
        if style is None:
            return cell(os.path.join(self.where, f"{name}_steam{frames}.png"), snow * 4 + lay, n % frames)
        if name not in self.src:
            self.src[name] = T.read(os.path.join(self.where, name + ".steam.npz"))
        rgb, den = T.frame("holes" if style == "alpha" else style, *self.src[name][(snow, lay)], n / frames, snow) if style != "alpha" else T.frame(T.BEST, *self.src[name][(snow, lay)], n / frames, snow)
        a = np.full(den.shape, 255, np.uint8)
        if style == "alpha":
            rgb = np.zeros_like(rgb) + np.uint8(232)
            a = (np.clip((den - 0.18) * 0.95, 0, 0.75) * 255).astype(np.uint8)
        return np.dstack([rgb, a])

    def scene(self, name, lay=0, snow=0, night=False, eight=False, n=2, frames=8, style=None, box=None):
        im = canvas(CELL, CELL, snow, night, eight)
        paste(im, self.body(name, lay, snow), 0, 0, night, eight)
        paste(im, self.smoke(name, lay, snow, n, frames, style), 0, 0, night, eight)
        x0, y0, x1, y1 = box or ((60, 52, 196, 230) if name.startswith("yagura") else (60, 112, 196, 230))
        return im[y0:y1, x0:x1].clip(0, 255).astype(np.uint8)


def text(d, xy, s, size):
    d.text(xy, s, fill=(238, 238, 238), font=ImageFont.truetype(FONT, size) if FONT else None)


def table(rows, heads, scale, pad=4):
    """rows = [(名前, [絵, …])]"""
    w = rows[0][1][0].shape[1] * scale
    top, size = 20, 13
    im = Image.new("RGB", (pad + (w + pad) * max(len(r[1]) for r in rows), sum(top + r[1][0].shape[0] * scale + pad for r in rows) + pad), (30, 32, 36))
    d, y = ImageDraw.Draw(im), pad
    for name, pics in rows:
        for i, p in enumerate(pics):
            x = pad + (w + pad) * i
            text(d, (x + 2, y + 2), f"{heads[i]} {name}".strip() if i < len(heads) else "", size)
            im.paste(Image.fromarray(p).resize((p.shape[1] * scale, p.shape[0] * scale), Image.NEAREST), (x, y + top))
        y += pics[0].shape[0] * scale + top + pad
    return im


def save(im, out, name):
    im.save(os.path.join(out, name), optimize=True)


def gif(frames, ms, path):
    """GIF。全コマで 1 つのパレットを使う（コマごとに色が変わらない）"""
    ref = Image.fromarray(np.vstack([np.asarray(f) for f in frames])).quantize(255, dither=Image.Dither.NONE)
    ims = [f.quantize(palette=ref, dither=Image.Dither.NONE) for f in frames]
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=ms, loop=0, optimize=False)


def town(s, snow, night, n, lay=0, eight=False):
    """今ある AMI の物と同じ縮尺で並べる: 上の段は駅舎・足湯・湯けむり・やぐら、間に道、下の段は植え込み・木立・側溝・湯小屋・足湯"""
    w, h = 620, 380
    im = canvas(w, h, snow, night, eight)
    def at(i, j):       # 升 (i, j) の中心の画面の位置
        return (i + j) * 64 + 60, 170 + (i - j) * 32
    old = lambda f, r, c: cell(os.path.join(SRC, f + ".png"), r, c)
    things = []
    for i in range(-1, 6):
        things.append((i, 1, [("way", old("ami_road_general", *ROAD[snow]))]))
    row0 = [("ami_rail_station", 0), "yagura_a", "ashiyu_a", "yukemuri_a", ("ami_grove_bright", 0)]
    row1 = [("ami_flowerbed_mix_pink", 0), "ashiyu_b", "yukemuri_b", "yagura_b", ("ami_shrubbery_azalea", 1)]
    for j, row, l in ((2, row0, 0), (0, row1, 0)):
        for i, t in enumerate(row):
            if isinstance(t, str):
                things.append((i, j, [("b", s.body(t, l, snow)), ("b", s.smoke(t, l, snow, n))]))
            elif t[0] == "ami_rail_station":
                things.append((i, j, [("b", old(t[0], snow, t[1]))]))
            else:
                things.append((i, j, [("way", old(t[0], 4 if snow else 0, t[1]))]))
    for i, j, ims in sorted(things, key=lambda q: q[0] - q[1]):
        x, y = at(i, j)
        for kind, c in ims:
            paste(im, c, x - 128, y - (159 if kind == "b" else 95), night, eight)
    return Image.fromarray(im.clip(0, 255).astype(np.uint8))


def road_cells():
    out = {}
    for ln in open(os.path.join(SRC, "ami_road_general.dat"), encoding="utf8"):
        for snow in (0, 1):
            if ln.lower().startswith(f"image[ew][{snow}]="):
                out[snow] = tuple(int(v) for v in ln.split("=")[1].strip(" >").split(",")[0].split(".")[1:3])
    return out


ROAD = road_cells()


def main(where, out):
    s = Set(where)
    for kind in ("ashiyu", "yagura", "yukemuri"):
        names = [f"{kind}_{c}" for c in "ab"]
        for scale in (1, 3):
            views = VIEWS[:4]
            save(table([(v, [s.scene(n, 0, sn, ni, ei) for n in names for _ in (0,)] + [s.scene(n, 1, sn, ni, ei) for n in names]) for v, sn, ni, ei in views],
                       [JP[n] + "・向き0" for n in names] + [JP[n] + "・向き1" for n in names], scale), out, f"{kind}_{scale}x.png")
    names = list(JP)
    save(table([(v, [s.scene(n, 0, sn, ni, ei, box=(60, 52, 196, 230)) for n in names]) for v, sn, ni, ei in VIEWS[4:]], [JP[n][:5] for n in names], 2), out, "eight_steps_2x.png")
    for snow, tag in ((0, "summer"), (1, "snow")):
        save(table([(JP[n], [s.scene(n, lay, snow) for lay in range(4)]) for n in names], [f"向き{k}" for k in range(4)], 2), out, f"turns_{tag}_2x.png")
    # 湯気の描き方
    small = (70, 45, 186, 205)
    rows = []
    for v, sn, ni in (("草", 0, False), ("雪", 1, False), ("夜", 0, True)):
        rows.append((v, [s.scene("yagura_a", 0, sn, ni, True, 3, 8, st, small) for st in (*T.STYLES, "alpha")]))
    save(table(rows, [*T.STYLES.values(), "参考: 半透明"], 2), out, "steam_styles_2x.png")
    # コマを横に並べる
    strip = [("8 コマ", [s.scene("yukemuri_a", 0, 0, n=n, box=(70, 90, 186, 205)) for n in range(8)] + [s.scene("yukemuri_a", 0, 0, n=0, box=(70, 90, 186, 205))]),
             ("8 コマ・雪", [s.scene("yukemuri_a", 0, 1, n=n, box=(70, 90, 186, 205)) for n in range(8)] + [s.scene("yukemuri_a", 0, 1, n=0, box=(70, 90, 186, 205))]),
             ("4 コマ", [s.scene("yukemuri_a", 0, 0, n=n, frames=4, box=(70, 90, 186, 205)) for n in range(4)] + [s.scene("yukemuri_a", 0, 0, n=0, frames=4, box=(70, 90, 186, 205))])]
    save(table(strip, [f"{k} 番目・" for k in range(9)], 2), out, "frames_2x.png")
    # GIF: 案ごと（草・雪・夜）と、コマ数・速さの比べ
    for n in names:
        gif([table([("", [s.scene(n, 0, *b, n=k) for b in ((0, False), (1, False), (0, True))])], ["草", "雪", "夜"], 2) for k in range(8)], 200, os.path.join(out, f"{n}.gif"))
    kinds = (("4 コマ 400ms", 4, 400), ("4 コマ 200ms", 4, 200), ("8 コマ 200ms", 8, 200), ("8 コマ 100ms", 8, 100))
    ims = []
    for t in range(0, 1600, 100):
        ims.append(table([("", [s.scene("yukemuri_a", 0, 0, n=t // ms, frames=f, box=(70, 90, 186, 205)) for _, f, ms in kinds])], [k[0] for k in kinds], 2))
    gif(ims, 100, os.path.join(out, "speed.gif"))
    for tag, sn, ni in (("day", 0, False), ("snow", 1, False), ("night", 0, True)):
        save(town(s, sn, ni, 2), out, f"with_ami_{tag}_1x.png")


if __name__ == "__main__":
    main(*sys.argv[1:3])
