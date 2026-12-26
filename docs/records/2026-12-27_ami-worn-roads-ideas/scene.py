"""シートのセルを並べて場面を作る（Blender の外で動く。Pillow・numpy）。ゲームの画面ではない。

マス (x, y) の中心は画面の ((x - y) * 64, (x + y) * 32)。x は東（右下）、y は南（左下）へ増える。
layers は下から順の [(シート, 行, 列), ...]。シートは 256px のセルで、マスの中心がセルの中心に来る（dat の offset -64,-32）。
"""
import os
import sys
from fractions import Fraction
from functools import lru_cache

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import zoom_preview as Z  # noqa: E402  本体の色の段・夜・縮小の計算

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "addons", "ami", "src")
C = 256
KEY = (231, 255, 255)
CELLS = {"ns": (0, 2), "ew": (0, 3), "s": (0, 5), "w": (0, 6), "n": (0, 7), "e": (0, 8), "-": (0, 9),
         "sw": (2, 5), "nw": (2, 6), "ne": (2, 7), "se": (2, 8), "nse": (3, 5), "new": (3, 6), "nsw": (3, 7), "sew": (3, 8), "nsew": (3, 9),
         "dsw": (2, 0), "dnw": (2, 1), "dne": (2, 2), "dse": (2, 3)}
THREE_QUARTER, HALF = Fraction(3, 4), 2
GRASS, SNOW = (113, 152, 56), (227, 227, 240)       # ゲームの画面（pak128）の地面の平均


@lru_cache(None)
def shrunk(name, r, c, zoom, night):
    """本体の計算で縮めたセル: (色, 濃さ, 左, 上)。色は 5・6・5 ビット"""
    a = ground(*name) if isinstance(name, tuple) else cell(name, r, c)
    part, (left, top) = Z.rezoom(Z.encode(a), zoom, (-64, -32))
    return (*Z.screen_colors(part, night), left, top)


@lru_cache(None)
def load(name):
    path = name if os.path.isabs(name) else next(p for p in (os.path.join(HERE, "sheets", name + ".png"), os.path.join(SRC, name + ".png")) if os.path.exists(p))
    a = np.array(Image.open(path).convert("RGBA"))
    a[(a[..., :3] == KEY).all(-1)] = 0
    return a


def cell(name, r, c):
    a = load(name)[r * C:(r + 1) * C, c * C:(c + 1) * C]
    return a if a.shape[:2] == (C, C) else np.zeros((C, C, 4), np.uint8)     # シートに無い行（手前の絵の無い草）


@lru_cache(None)
def ground(snow, seed=3):
    """まわりの地面の代わりの、弱いむらのある草か雪"""
    a = np.empty((C, C, 4), np.uint8)
    rng = np.random.default_rng(seed)
    n = np.array(Image.fromarray((rng.random((C // 2, C // 2)) * 255).astype(np.uint8)).resize((C, C), Image.BILINEAR), float) / 255 - 0.5
    a[..., :3] = np.clip(np.array(SNOW if snow else GRASS)[None, None] + (n * (5 if snow else 14))[..., None], 0, 255)
    y, x = np.mgrid[:C, :C] + 0.5
    a[..., 3] = 255 * (np.abs(x - 128) / 64 + np.abs(y - 128) / 32 <= 1.02)
    return a


class Scene:
    def __init__(self, snow=False):
        self.ways, self.objs, self.snow = {}, {}, snow

    def way(self, x, y, name, key, snow_rows=True):
        r, c = CELLS[key] if isinstance(key, str) else key
        self.ways.setdefault((x, y), []).append((name, r + 4 * (self.snow and snow_rows), c))

    def obj(self, x, y, name, key):
        """way-object（奥の絵は行 0〜3、手前の絵は行 4〜7。雪の絵は無い）"""
        r, c = CELLS[key] if isinstance(key, str) else key
        self.objs.setdefault((x, y), []).append((name, r, c))

    def draws(self, area):
        """描く順の [(マス, シートか地面, 行, 列)]。地面 → 道 → 物の奥の絵 → 物の手前の絵"""
        order = sorted(area, key=lambda t: (t[0] + t[1], t[0]))
        out = [(k, (self.snow, (k[0] * 7 + k[1] * 13) % 9), 0, 0) for k in order]
        out += [(k, *q) for k in order for q in self.ways.get(k, ())]
        return out + [(k, n, r + part, c) for part in (0, 4) for k in order for n, r, c in self.objs.get(k, ())]

    def render(self, zoom=1, night=0, pad=(0, 0)):
        """画面の色（8 段きざみ・夜・縮小を、本体と同じ計算でする）で描く"""
        num, den = Z._ratio(zoom)
        tiles = set(self.ways) | set(self.objs)
        xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
        area = [(x, y) for x in range(min(xs) - pad[0], max(xs) + pad[0] + 1) for y in range(min(ys) - pad[1], max(ys) + pad[1] + 1)]
        ps = [((x - y) * 64, (x + y) * 32) for x, y in area]
        l, t0 = (min(p[0] for p in ps) - 64) // 8 * 8, (min(p[1] for p in ps) - 48) // 8 * 8
        w, h = (max(p[0] for p in ps) + 64 - l) * num // den, (max(p[1] for p in ps) + 36 - t0) * num // den
        g = (np.array(SNOW if self.snow else GRASS) // 8 * 8 * Z._night_mult(night)).astype(np.int64)
        canvas = np.broadcast_to(Z._to565(*g), (h, w, 3)).copy()
        for (x, y), name, r, c in self.draws(area):
            color, weight, left, top = shrunk(name, r, c, zoom, night)
            if len(weight):
                Z._paste(canvas, color, weight, ((x - y) * 64 - l - 128) * num // den + left, ((x + y) * 32 - t0 - 128) * num // den + top)
        return Image.fromarray(Z.to_rgb(canvas))
