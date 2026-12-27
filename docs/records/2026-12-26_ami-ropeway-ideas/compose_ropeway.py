"""案のシートを重ねて見せる部品（#1532）。Pillow と numpy だけ。ゲームの画面ではない。

マスの並びは本体と同じ（x は画面の右下、y は左下へ増える）。1 マス = (64, 32)px、1 段 = 16px。奥のマスから順に、
地面 → 索（way）→ 支柱の奥・駅の奥 → 車両 → 支柱の手前・駅の手前 を置く（本体の描く順と同じ）。
"""
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "addons", "ami", "src")
C, CX, CY = 256, 128, 159
NIGHT = {(0x57, 0x65, 0x6F): (0xD3, 0xC3, 0x80), (0x4D, 0x4D, 0x4D): (0xD3, 0xC3, 0x80), (0x7F, 0x9B, 0xF1): (0x80, 0xC3, 0xD3),
         (0xC1, 0xB1, 0xD1): (0xD3, 0xC3, 0x80), (0xE3, 0xE3, 0xFF): (0xD3, 0xC3, 0x80)}
DIRS = "n w s e nw sw se ne".split()
STEP = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}
_cache = {}


def load(name):
    if name not in _cache:
        path = name if os.path.sep in name else os.path.join(HERE, name + ".png")
        im = np.asarray(Image.open(path).convert("RGBA")).copy()
        im[(im[..., :3] == (231, 255, 255)).all(axis=2), 3] = 0
        _cache[name] = im
    return _cache[name]


def cell(name, row, col):
    return load(name)[row * C:(row + 1) * C, col * C:(col + 1) * C]


def ami(sheet, key, snow):
    """AMI の dat から絵のセルと位置合わせを引く（key は image[ns] など）"""
    keys = dict(ln.strip().split("=", 1) for ln in open(os.path.join(SRC, sheet + ".dat"), encoding="utf8") if "=" in ln and not ln.startswith("#"))
    v = keys.get(f"{key}[{int(snow)}]") or keys.get(f"{key}[0]") or keys.get(key)
    m = re.match(r"(?:> )?([\w/]+)\.(\d+)\.(\d+)(?:,(-?\d+),(-?\d+))?", v or "")
    return (cell(os.path.join(SRC, m[1] + ".png"), int(m[2]), int(m[3])), int(m[4] or 0), int(m[5] or 0)) if m else None


def over(dst, src, x, y):
    """src を dst の (x, y) に置く。はみ出しは切る"""
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(float)
    a = s[..., 3:] / 255
    d = dst[y0:y1, x0:x1]
    d[..., :3] = np.rint(d[..., :3] * (1 - a) + s[..., :3] * a).astype(np.uint8)
    d[..., 3] = 255


class Scene:
    def __init__(self, w, h, ox, oy, snow=False, heights=None, bg=None):
        self.im = np.zeros((h, w, 4), np.uint8)
        self.im[...] = (*(bg or ((198, 208, 226) if snow else (96, 126, 60))), 255)
        self.ox, self.oy, self.snow, self.hgt = ox, oy, snow, heights or (lambda x, y: 0)
        self.tiles, self.rng = {}, np.random.RandomState(7)
        self.noise = self.rng.randint(-1, 2, (h // 2 + 1, w // 2 + 1)).repeat(2, 0).repeat(2, 1)[:h, :w] * 5

    def pos(self, x, y, z=0):
        return self.ox + (x - y) * 64, self.oy + (x + y) * 32 - round(z * 16)

    def put(self, x, y, kind, *args, **kw):
        self.tiles.setdefault((x, y), []).append((kind, args, kw))

    def corners(self, x, y):
        return [self.hgt(x + a, y + b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]     # 角 北・東・南・西（画面の上・右・下・左）

    def ground(self, x, y):
        cs = self.corners(x, y)
        cx, cy = self.pos(x, y)
        pts = [(cx, cy - 32 - cs[0] * 16), (cx + 64, cy - cs[1] * 16), (cx, cy + 32 - cs[2] * 16), (cx - 64, cy - cs[3] * 16)]
        mask = Image.new("L", (self.im.shape[1], self.im.shape[0]))
        ImageDraw.Draw(mask).polygon(pts, fill=255)
        on = np.asarray(mask) > 0
        gx, gy = cs[1] - cs[0] + cs[2] - cs[3], cs[3] - cs[0] + cs[2] - cs[1]
        k = 1 + 0.06 * (-gx * 0.3 - gy)        # 左上の光: 南西へ下る面が明るい
        base = np.array((222, 226, 240) if self.snow else (98, 128, 60))
        col = np.clip(base * np.clip(k, 0.72, 1.12) + self.noise[..., None] * (0.7 if self.snow else 1), 0, 255)
        self.im[on, :3] = col[on].astype(np.uint8)

    def draw(self):
        for (x, y) in sorted(self.tiles, key=lambda t: (t[0] + t[1], t[0])):
            self.ground(x, y)
        for (x, y), items in sorted(self.tiles.items(), key=lambda t: (t[0][0] + t[0][1], t[0][0])):
            base = min(self.corners(x, y))
            for want in ("back", "car", "front"):
                for kind, a, kw in items:
                    getattr(self, "_" + kind)(x, y, base, want, *a, **kw)
        return self.im

    def _at(self, im, x, y, z, dx=0, dy=0, cx=CX, cy=CY):
        px, py = self.pos(x, y, z)
        over(self.im, im, px - cx + dx, py - cy + dy)

    def _sheet(self, x, y, z, want, name, col, rows=(0, None), up=0, dx=0, dy=0):
        """奥・手前の絵を持つ物。rows は夏の (奥, 手前)。雪は季節の行へずらす"""
        r = rows[0] if want == "back" else rows[1] if want == "front" else None
        if r is not None:
            n = load(name).shape[0] // C
            self._at(cell(name, r + (n // 2 if self.snow and n > 1 else 0), col), x, y, z + up, dx, dy)

    def _ami(self, x, y, z, want, sheet, key, up=0):
        k = {"back": key, "front": key.replace("image", "frontimage") if key.startswith("image") else None}[want] if want != "car" else None
        c = k and ami(sheet, k, self.snow)
        if c:       # pak の 128px のマスの中心は (64, 95)
            self._at(c[0], x, y, z + up, c[1] + 64, c[2] + 64)

    def _depot(self, x, y, z, want, sheet, layout):
        """AMI の車庫（奥・手前の行。位置合わせ -64,-96 なので、マスの中心はセルの (128, 191)）"""
        if want != "car":
            r = (want == "front") + 2 * self.snow
            self._at(cell(os.path.join(SRC, sheet + ".png"), r, layout), x, y, z, 0, 0, 128, 191)

    def _car(self, x, y, z, want, name, d, t, side=1, up=0, u=16):
        """車両。d は進む向き、t は辺から辺への 0〜1、side は進む向きの右（+1）か左（-1）"""
        if want != "car":
            return
        sx, sy = STEP[d]
        cs = self.corners(x, y)
        fx, fy = 0.5 + sx * (t - 0.5), 0.5 + sy * (t - 0.5)
        h = cs[0] * (1 - fx) * (1 - fy) + cs[1] * fx * (1 - fy) + cs[2] * fx * fy + cs[3] * (1 - fx) * fy
        rx, ry = -sy, sx                      # 進む向きの右
        ox = round((fx - 0.5 - fy + 0.5) * 64 + side * u * (rx - ry))
        oy = round((fx + fy - 1) * 32 + side * u / 2 * (rx + ry))
        px, py = self.pos(x, y)
        over(self.im, cell(name, 0, DIRS.index(d)), px - CX + ox, py - CY + oy - round((h + up) * 16))


def night(im, level=4):
    """本体と同じ式（docs/reference/pak-image-color.md の「画面の色を計算で出す」）"""
    out = im.copy()
    q = im[..., :3] // 8 * 8
    dark = q * np.array([0.75 ** level, 0.75 ** level, 0.83 ** level])
    out[..., :3] = dark
    for day, nt in NIGHT.items():
        out[(im[..., :3] == day).all(axis=2), :3] = nt
    return out


def steps8(im):
    out = im.copy()
    out[..., :3] = out[..., :3] // 8 * 8
    return out


def zoom(im, k):
    return im.repeat(k, 0).repeat(k, 1)


def half(im):
    h, w = im.shape[0] // 2 * 2, im.shape[1] // 2 * 2
    return im[:h, :w].reshape(h // 2, 2, w // 2, 2, 4).mean(axis=(1, 3)).astype(np.uint8)


def font(size):
    for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit("日本語の字の形（ipafont-gothic）が無い")


def grid(rows, k=1, size=12, gap=4):
    """rows = [[(題, 絵), …], …] を、題を付けて並べる"""
    head = size + 6
    rows = [[(t, zoom(im, k)) for t, im in row] for row in rows]
    w = max(sum(im.shape[1] + gap for _, im in row) for row in rows) + gap
    h = sum(max(im.shape[0] for _, im in row) + head + gap for row in rows) + gap
    out = Image.new("RGB", (w, h), (32, 34, 38))
    dr, f, y = ImageDraw.Draw(out), font(size), gap
    for row in rows:
        x = gap
        for t, im in row:
            dr.text((x + 2, y + 1), t, font=f, fill=(235, 235, 235))
            out.paste(Image.fromarray(im[..., :3]), (x, y + head))
            x += im.shape[1] + gap
        y += max(im.shape[0] for _, im in row) + head + gap
    return out
