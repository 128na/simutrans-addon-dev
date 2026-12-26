"""案のシートをゲームと同じ重ね方で並べる部品（#1527）。Pillow と numpy。夜・8 段の色は tools/zoom_preview.py の式を使う。"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
SRC = os.path.join(REPO, "addons", "ami", "src")
sys.path.insert(0, os.path.join(REPO, "tools"))
import zoom_preview as Z  # noqa: E402

FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                         "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc") if os.path.exists(p)), None)
GRASS, SNOW = (104, 128, 72), (206, 216, 230)


def load(path):
    im = np.asarray(Image.open(path).convert("RGBA")).copy()
    im[(im[..., :3] == Z.CLEAR).all(axis=2), 3] = 0
    im[im[..., 3] == 0, :3] = Z.CLEAR
    return im


def cell(sheet, r, c):
    return sheet[r * 256:(r + 1) * 256, c * 256:(c + 1) * 256]


class Canvas:
    """(x, y) のマスに絵を置く。night は夜の段。raw なら 8 段に落とさず PNG の色のまま（光は置かない）"""

    def __init__(self, w, h, origin, snow=False, night=0, raw=False):
        self.o, self.night, self.raw = origin, night, raw
        base = np.array(SNOW if snow else GRASS)
        rng = np.random.RandomState(3)
        n = np.asarray(Image.fromarray((rng.rand(h // 8 + 1, w // 8 + 1) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(float) / 255 - 0.5
        g = np.clip(base + np.round(n[..., None] * 3) * 5, 0, 255)
        self.im = g if raw else Z._to565(*np.moveaxis((g * Z._night_mult(night)).astype(np.int64), 2, 0))

    def put(self, pic, x, y, offset=(-64, -96)):
        """マス (x, y) に、dat の offset で置く"""
        px, py = self.o[0] + (x - y) * 64 + offset[0], self.o[1] + (x + y) * 32 + offset[1]
        h, w = self.im.shape[:2]
        x0, y0, x1, y1 = max(px, 0), max(py, 0), min(px + 256, w), min(py + 256, h)
        if x0 >= x1 or y0 >= y1:
            return
        part, dst = pic[y0 - py:y1 - py, x0 - px:x1 - px], self.im[y0:y1, x0:x1]
        if self.raw:
            on = part[..., 3] == 255
            dst[on] = part[on][:, :3]
        else:
            dst[:] = Z.blend(dst, *Z.screen_colors(Z.encode(part), self.night))

    def image(self):
        a = self.im if self.raw else np.stack([self.im[..., 0] * 8, self.im[..., 1] * 4, self.im[..., 2] * 8], -1)
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def building(cv, sheet, lay, tiles, snow, x, y):
    """案の建物。tiles は 1 か 2。2 マスは、向き 0・2 が東西、1・3 が南北に延びる"""
    for i in range(tiles):
        dx, dy = (0, 0) if tiles == 1 else ((i, 0) if lay % 2 == 0 else (0, i))
        for row in (snow, 2 + snow):
            cv.put(cell(sheet, row, lay * tiles + i), x + dx, y + dy)


def view(sheet, lay, tiles, snow=0, night=0, raw=False):
    w, h = (144, 148) if tiles == 1 else (208, 180)
    # マス (0, 0) の菱形の左上の角: 中心が画面の (o + 64, o + 96)
    ox = w // 2 - 64 if tiles == 1 else (w // 2 - 96 if lay % 2 == 0 else w // 2 - 32)
    cv = Canvas(w, h, (ox, h - 134 - (32 if tiles == 2 else 0)), snow, night, raw)
    building(cv, sheet, lay, tiles, snow, 0, 0)
    return cv.image()


def text(d, xy, s, size=13):
    d.text(xy, s, fill=(235, 235, 235), font=ImageFont.truetype(FONT, size) if FONT else ImageFont.load_default())


def table(rows, scale, out, pad=4, top=20):
    """rows = [[(見出し, 絵), …], …]"""
    rows = [[(t, p.resize((p.width * scale, p.height * scale), Image.NEAREST)) for t, p in r] for r in rows]
    w = max(sum(p.width + pad for _, p in r) for r in rows) + pad
    h = sum(max(p.height for _, p in r) + top + pad for r in rows) + pad
    im = Image.new("RGB", (w, h), (30, 32, 36))
    d = ImageDraw.Draw(im)
    y = pad
    for r in rows:
        x = pad
        for t, p in r:
            text(d, (x + 2, y + 2), t, 12 if scale == 1 else 14)
            im.paste(p, (x, y + top))
            x += p.width + pad
        y += max(p.height for _, p in r) + top + pad
    im.save(out, optimize=True)
