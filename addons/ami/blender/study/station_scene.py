"""駅の試し（#1320）の場面の合成。ゲームと同じタイルの位置と dat のオフセットで、今の絵と案の絵を重ねる。本番の描画には使わない。

使い方（python。Blender は要らない）:
    sc = Scene(12, 12)
    sc.way(i, j, "ew")                       # 在来線の道床（src/ami_rail_ballast.dat の image[ew]）
    sc.platform(i, j, layout)                # 今の低いホーム（layout の番号は sheetlib の rail_platform.py の先頭）
    sc.dat(i, j, "ami_xxx.dat", "backimage[ns]", layer="back")   # src/ の dat の任意のキー
    sc.cell(i, j, png, row, col, off=(-64, -96), layer="back")    # 案の絵（#E7FFFF か α=0 が透明）
    sc.vehicle(i, j, "S")                    # pak128 の車両（手元の比べだけ。コミットする画像には使わない）
    sc.render("out.png", zoom=1)
    Scene(12, 12, snow=True) は、線路・道路・今のホームを雪の絵（dat の季節 [1]）に、地面を白にする。Scene(…, night=True) は夜の近似:
    ふつうの色に 0.75^4（赤・緑）と 0.83^4（青）を掛け、夜に光る特殊色は夜の色に替える（docs/reference/pak-image-color.md の 3 章の式。
    画面の 16 ビットへの切り捨ては各色 8 段きざみで代える。半透明の画素も同じに扱う近似）
    ground=True は、地面に pak128 の気候の絵（refs/pak128 の texture-climate.png）を敷く。無ければ 1 色

タイル (i, j) は i が東、j が南。画面の位置は ((i - j) * 64, (i + j) * 32 - z * 16)。layer は way < back < vehicle < front の順で、
タイルは奥（i + j が小さい）から描く。セルは 256px（pak128 のタイルは 128px）。
"""
import functools
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "src"))


def _refs():
    """参照用の refs/（リポジトリの隣）。worktree からでも本体のチェックアウトの隣を指す。別の場所は AMI_REFS で渡す"""
    common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True, cwd=HERE).stdout.strip()
    return os.path.join(os.path.dirname(os.path.dirname(common)), "refs")


REFS = os.environ.get("AMI_REFS") or _refs()
TRANSPARENT = (231, 255, 255)
GRASS = (78, 118, 44, 255)
LAYERS = {"way": 0, "back": 1, "vehicle": 2, "front": 3}


SNOW = (208, 208, 224, 255)
# 夜に光る特殊色 → 夜の色（tools/zoom_preview.py の LIGHT_DAY・LIGHT_NIGHT）
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))
from zoom_preview import LIGHT_DAY, LIGHT_NIGHT  # noqa: E402

NIGHT_MULT = np.array([0.75 ** 4, 0.75 ** 4, 0.83 ** 4])


def nightfall(rgb):
    """昼の色（最後の軸が RGB の uint8）→ 夜の色"""
    out = ((rgb & 0xF8) * NIGHT_MULT).astype(np.uint8)
    key = (rgb[..., 0].astype(int) << 16) | (rgb[..., 1].astype(int) << 8) | rgb[..., 2]
    for day, dark in zip(LIGHT_DAY, LIGHT_NIGHT):
        out[key == day] = (dark >> 16, dark >> 8 & 255, dark & 255)
    return out


@functools.lru_cache(maxsize=None)   # 場面をいくつも作るとき、同じシートを読み直さない
def _open(path, night=False):
    a = np.array(Image.open(path).convert("RGBA"))
    a[(a[..., :3] == TRANSPARENT).all(axis=2)] = 0
    if night:
        a[..., :3] = nightfall(a[..., :3])
    else:
        a[..., :3] &= 0xF8   # pak の各色 5 ビット
    return Image.fromarray(a)


class Scene:
    def __init__(self, w, h, snow=False, night=False, ground=False):
        self.w, self.h, self.items, self._sheets, self._dats = w, h, [], {}, {}
        self.snow, self.night, self.ground = snow, night, ground

    def _sheet(self, path):
        if path not in self._sheets:
            self._sheets[path] = _open(path, self.night)
        return self._sheets[path]

    def cell(self, i, j, png, row, col, off=(-64, -96), layer="back", size=256, z=0):
        box = (col * size, row * size, (col + 1) * size, (row + 1) * size)
        self.items.append((i + j, LAYERS[layer], len(self.items), i, j, z, self._sheet(png).crop(box), off))

    def key(self, datname, key):
        """src/ の dat のキー → (PNG のパス, 行, 列, オフセット)。無ければ None"""
        if datname not in self._dats:
            with open(os.path.join(SRC, datname), encoding="utf-8") as f:
                self._dats[datname] = dict(line.strip().split("=", 1) for line in f if "=" in line and not line.startswith("#"))
        v = self._dats[datname].get(key)
        if v is None:
            return None
        m = re.match(r"(?:>\s*)?(.+?)\.(\d+)\.(\d+)(?:,(-?\d+),(-?\d+))?$", v.strip())
        return os.path.join(SRC, m[1] + ".png"), int(m[2]), int(m[3]), (int(m[4] or 0), int(m[5] or 0))

    def dat(self, i, j, datname, key, layer="back", z=0):
        hit = self.key(datname, key)
        if hit is None:
            raise KeyError(f"{datname}: {key}")
        self.cell(i, j, hit[0], hit[1], hit[2], off=hit[3], layer=layer, z=z)

    def way(self, i, j, ribi="ew", name="ami_rail_ballast"):
        self.dat(i, j, name + ".dat", f"image[{ribi}][{int(self.snow)}]", layer="way")

    def platform(self, i, j, layout):
        kind, layer = ("frontimage", "front") if self.key("ami_rail_platform.dat", f"frontimage[{layout}][0][0][0][0][0]") else ("backimage", "back")
        self.dat(i, j, "ami_rail_platform.dat", f"{kind}[{layout}][0][0][0][0][{int(self.snow)}]", layer=layer)

    def vehicle(self, i, j, direction="S", name="rail-psg+mail/720_railcar_addon", shift=(0, 0)):
        """pak128 の車両（refs/pak128/vehicles/<name>.dat の EmptyImage[向き]）。shift は画面でずらす量（px。東へ半マスは (32, 16)）"""
        base = os.path.join(REFS, "pak128", "vehicles", name)
        with open(base + ".dat", encoding="latin-1") as f:
            text = f.read()
        m = re.search(rf"(?im)^emptyimage\[{direction}\]\s*=\s*(?:\./)?(.+?)\.(\d+)\.(\d+)(?:,(-?\d+),(-?\d+))?\s*$", text)
        png = os.path.join(os.path.dirname(base), m[1] + ".png")
        self.cell(i, j, png, int(m[2]), int(m[3]), off=(int(m[4] or 0) + shift[0], int(m[5] or 0) + shift[1]), layer="vehicle", size=128)

    def _floor(self, size, ox, oy):
        """地面。ground なら気候の絵をタイルの菱形ごとに敷く"""
        path = os.path.join(REFS, "pak128", "landscape", "grounds", "texture-climate.png")
        color = SNOW if self.snow else GRASS
        if self.ground and os.path.exists(path):
            col = 7 if self.snow else 4
            tex = np.array(Image.open(path).convert("RGB").crop((col * 128, 0, col * 128 + 128, 128)))
            reps = (size[1] // 64 + 2, size[0] // 128 + 2, 1)
            a = np.tile(tex[64:], reps)[(-oy) % 64:, (-ox) % 128:][:size[1], :size[0]]
        else:
            a = np.full((size[1], size[0], 3), color[:3], np.uint8)
        a = a & 0xF8
        if self.night:
            a = (a * NIGHT_MULT).astype(np.uint8)
        return Image.fromarray(a.astype(np.uint8)).convert("RGBA")

    def render(self, out, zoom=1, margin=8):
        ox, oy = self.h * 64, 128
        canvas = self._floor(((self.w + self.h) * 64 + 128, (self.w + self.h) * 32 + 224), ox, oy)
        for _, _, _, i, j, z, im, off in sorted(self.items, key=lambda t: t[:3]):
            x, y = (i - j) * 64 - 64 + ox + off[0], (i + j) * 32 - z * 16 + oy + off[1]
            canvas.alpha_composite(im, (x, y)) if x >= 0 and y >= 0 else canvas.paste(im, (x, y), im)
        bbox = None
        if self.items:
            xs = [(t[3] - t[4]) * 64 + ox for t in self.items]
            ys = [(t[3] + t[4]) * 32 + oy for t in self.items]
            bbox = (max(0, min(xs) - 64 - margin), max(0, min(ys) - 64 - margin), min(canvas.width, max(xs) + 64 + margin), min(canvas.height, max(ys) + 128 + margin))
        im = canvas.crop(bbox).convert("RGB")
        if zoom != 1:
            im = im.resize((int(im.width * zoom), int(im.height * zoom)), Image.NEAREST)
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        im.save(out)
        return im


def base_scene(n=7):
    """今の絵の場面: 東西の線路 2 本（j = 3・4）に、外側へ向いた相対式の低いホーム（i = 1〜n-2）と車両。案を足す土台"""
    sc = Scene(n, 8)
    for i in range(n):
        sc.way(i, 3)
        sc.way(i, 4)
    return sc


if __name__ == "__main__":
    import sys

    sc = base_scene()
    # 東西の直線のホーム: ビット 0 = 東西、2 = 東の端が切れる、4 = 西の端が切れる、8 = 手前の面
    for i in range(1, 6):
        ends = (4 if i == 1 else 0) | (2 if i == 5 else 0)
        sc.platform(i, 3, 1 | ends)
        sc.platform(i, 4, 1 | ends | 8)
    sc.vehicle(3, 4, "W")
    sc.render(sys.argv[1], zoom=int(sys.argv[2]) if len(sys.argv) > 2 else 1)
