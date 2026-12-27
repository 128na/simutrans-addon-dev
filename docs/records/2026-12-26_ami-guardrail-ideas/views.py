"""シートのセルを組んで、見比べの画像を作る（#1530）。Pillow と numpy。色・夜・半透明は tools/zoom_preview.py の本体の写しを使う。

    python3 -X utf8 views.py <作業用のフォルダ> <出力の置き場>
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [HERE, os.path.join(REPO, "tools")]
import lines as L  # noqa: E402
import zoom_preview as Z  # noqa: E402

SRC = os.path.join(REPO, "addons", "ami", "src")
POS = {n: k for k, n in L.CELLS.items()}
_sheets, _tiles = {}, {}


def load(path):
    if path not in _sheets:
        _sheets[path] = np.asarray(Image.open(path).convert("RGBA"))
    return _sheets[path]


def tile(path, r, c):
    k = (path, r, c)
    if k not in _tiles:
        _tiles[k] = load(path)[r * 256:(r + 1) * 256, c * 256:(c + 1) * 256]
    return _tiles[k]


def ground(name, snow):
    """地面の菱形（坂は傾き、面の向きで明るさを変える）。1px の粒は入れない"""
    h = L.height(name)
    pts = [L.project(x, y, h(x, y)) for x, y in ((-5, -5), (5, -5), (5, 5), (-5, 5))]
    im = Image.new("RGBA", (256, 256), (*Z.CLEAR, 255))
    base = np.array((206, 216, 230) if snow else (98, 128, 62))
    k = {"up12": 1.10, "up9": 0.86, "up3": 0.82, "up6": 1.12}.get(name, 1.0) if not snow else {"up12": 1.04, "up9": 0.94, "up3": 0.92, "up6": 1.05}.get(name, 1.0)
    d = ImageDraw.Draw(im)
    d.polygon([(x, y) for x, y in pts], fill=(*np.minimum(base * k, 255).astype(int), 255))
    return np.asarray(im)


class Scene:
    """tiles = {(東, 北): (高さ, 地面の形, 道路のセル か None, [(シートのパス, セルの名前)])}"""

    def __init__(self, tiles, sheets, road="ami_road_general"):
        self.tiles, self.sheets, self.road = tiles, sheets, road

    def draw(self, snow=False, night=0, pad=(6, 26, 6, 8), raw=False):
        """raw なら色を落とさず、シートの色のまま重ねる（8 段の色に落とした絵との見比べ用）"""
        # 道路のあるマスだけに合わせて切り取る
        xs = [(i + j) * 64 for (i, j), v in self.tiles.items() if v[2]]
        ys = [(i - j) * 32 - v[0] * 16 for (i, j), v in self.tiles.items() if v[2]]
        x0, y0 = min(xs) - 64 - pad[0], min(ys) - 32 - pad[1]
        w, h = max(xs) + 64 + pad[2] - x0, max(ys) + 34 + pad[3] - y0
        cv = np.zeros((h + 256, w + 256, 3), np.int64)
        cv[:] = (30, 32, 36) if raw else Z._to565(*(np.array((30, 32, 36))))

        def put(pix, cx, cy):
            x, y = cx - x0, cy - y0
            if not (0 <= x <= w and 0 <= y <= h):
                return
            if raw:
                a = pix[..., 3:].astype(np.int64) * (pix[..., :3] != Z.CLEAR).any(axis=2)[..., None]
                cv[y:y + 256, x:x + 256] = (cv[y:y + 256, x:x + 256] * (255 - a) + pix[..., :3] * a) // 255
            else:
                cv[y:y + 256, x:x + 256] = Z.blend(cv[y:y + 256, x:x + 256], *Z.screen_colors(Z.encode(pix), night))
        order = sorted(self.tiles.items(), key=lambda kv: (kv[0][0] - kv[0][1], kv[0][0]))
        at = lambda i, j, z: ((i + j) * 64, (i - j) * 32 - z * 16)
        flat = [t for t in order]
        for (i, j), (z, shape, road, objs) in flat:
            put(ground(shape, snow), *at(i, j, z))
            if road:
                r, c = POS[road]
                if road.startswith("ell"):
                    c -= 5
                path = os.path.join(SRC, (self.road if not road.startswith("ell") else "ami_road_local") + ".png")
                put(tile(path, r + (4 if snow else 0), c), *at(i, j, z))
            for dr in (0, 4):
                for path, name in objs:
                    r, c = POS[name]
                    if path.startswith(SRC) and name.startswith("ell"):
                        c -= 5
                    put(tile(path, r + dr, c), *at(i, j, z))
        cv = cv[128:128 + h, 128:128 + w]
        if raw:
            return Image.fromarray(cv.astype(np.uint8))
        rgb = np.stack([cv[..., 0] << 3, cv[..., 1] << 2, cv[..., 2] << 3], -1)
        return Image.fromarray(rgb.astype(np.uint8))


FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                         "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf") if os.path.exists(p)), None)


def label(im, text, size=14):
    out = Image.new("RGB", (im.width, im.height + size + 8), (30, 32, 36))
    out.paste(im, (0, size + 8))
    f = ImageFont.truetype(FONT, size) if FONT else ImageFont.load_default()
    ImageDraw.Draw(out).text((4, 3), text, fill=(235, 235, 235), font=f)
    return out


def big(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def grid(rows, gap=6):
    w = max(sum(i.width + gap for i in r) for r in rows) + gap
    out = Image.new("RGB", (w, sum(max(i.height for i in r) + gap for r in rows) + gap), (30, 32, 36))
    y = gap
    for r in rows:
        x = gap
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += max(i.height for i in r) + gap
    return out


def around(t):
    """道路のまわりの 2 マスに、同じ高さの地面を足す（柵の向こうに透ける物を見るため）"""
    for (i, j), v in list(t.items()):
        for di in range(-2, 3):
            for dj in range(-2, 3):
                t.setdefault((i + di, j + dj), (v[0], "flat", None, []))
    return t


def strip(names, path, start=(0, 0), road="ami_road_general"):
    """つながった道。names = セルの名前の並び、最初は start。ns・ew・曲がり・斜めの出る向きへ 1 マスずつ進む"""
    t, (i, j), came = {}, start, None
    ex = {"ns": "ns", "ew": "ew"}
    step = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
    opp = dict(n="s", s="n", e="w", w="e")
    for k, n in enumerate(names):
        d = ex.get(n) or n.split("_")[1]
        t[(i, j)] = (0, "flat", n, [(path, n)])
        out = d[0] if came is None and k + 1 < len(names) and d[0] in "en" else d[1] if came is None else [e for e in d if e != came][0]
        i, j, came = i + step[out][0], j + step[out][1], opp[out]
    return Scene(around(t), None, road)


def road_line(sheet_path, n=2):
    """東西と南北の直線を n マスずつ（別々の絵）"""
    ew = Scene(around({(i, 0): (0, "flat", "ew", [(sheet_path, "ew")]) for i in range(n)}), None)
    ns = Scene(around({(0, j): (0, "flat", "ns", [(sheet_path, "ns")]) for j in range(n)}), None)
    return ew, ns


def hairpin(turn, straight, rows=3, width=4, curve="arc"):
    """つづら折り: 東西の直線 → 曲がり → 北へ上がる坂 → 曲がり → 西へ …。奥（北）ほど高い。
    turn = 曲がりと坂の柵、straight = 東西の直線の柵（どちらもシートのパス）"""
    t = {(i, j): (0, "flat", None, []) for i in range(-4, width + 4) for j in range(-4, 0)}
    for k in range(rows):
        for i in range(-4, width + 4):
            t[(i, 2 * k)] = (k, "flat", None, [])
            if k < rows - 1:
                t[(i, 2 * k + 1)] = (k, "up12", None, [])
    t.update({(i, j): (rows - 1, "flat", None, []) for i in range(-4, width + 4) for j in range(2 * rows - 1, 2 * rows + 4)})
    for k in range(rows):
        y, right = 2 * k, k % 2 == 0
        for i in range(width):
            t[(i, y)] = (k, "flat", "ew", [(straight, "ew")])
        if k < rows - 1:            # 上への曲がりと坂
            x = width - 1 if right else 0
            c = f"{curve}_{'nw' if right else 'ne'}"
            t[(x, y)] = (k, "flat", c, [(turn, c)])
            t[(x, y + 1)] = (k, "up12", "up12", [(turn, "up12")])
        if k:                       # 下からの曲がり
            x = 0 if right else width - 1
            c = f"{curve}_{'se' if right else 'sw'}"
            t[(x, y)] = (k, "flat", c, [(turn, c)])
    return Scene(t, None, "ami_road_general" if curve == "arc" else "ami_road_local")
