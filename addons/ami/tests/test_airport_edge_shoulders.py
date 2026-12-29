"""斜めの誘導路の路肩の道（#1865。ami_taxiway_shoulder_diag_* など 10 本）の、つながる向きごとの役目と dat と絵を見る（Blender は使わない）。

役目の期待は、docs/objects/airport.md の「斜めの路肩の道」の表から直に書く。絵は src/ の PNG を dat のキーで並べ、誘導路との間に地面が見えないことを見る。
"""
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "blender")]
import catalog  # noqa: E402
from test_airport_marks import A  # noqa: E402

CELL = 256
KEY = (231, 255, 255)
TAXI = "ami_taxiway_large"
BIT = {"n": 1, "e": 2, "s": 4, "w": 8}
OPPOSITE = {"nw": "se", "se": "nw", "ne": "sw", "sw": "ne"}


def mask(text):
    return sum(BIT[c] for c in text)


def roles(kind, side):
    return {r: [p[0] for p in parts] for r, parts in A._edge_role_table(kind, side).items()}


def dat(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf8") as f:
        return dict(line.rstrip("\n").split("=", 1) for line in f if "=" in line and not line.startswith("#"))


def cell(name, key):
    """dat のキーが指すセルの RGB。絵の無いキーは None"""
    m = re.match(r"(\w+)\.(\d+)\.(\d+)", dat(name).get(key, "-"))
    if not m:
        return None
    with Image.open(os.path.join(SRC, m[1] + ".png")) as im:
        a = np.array(im.convert("RGB"))
    r, c = int(m[2]) * CELL, int(m[3]) * CELL
    return a[r:r + CELL, c:c + CELL]


def compose(items, size=1024):
    """[(x, y, 道, キー)] を、奥の絵を全部、手前の絵を全部の順に重ねた絵と、描いた所"""
    out, on = np.zeros((size, size, 3), np.uint8), np.zeros((size, size), bool)
    for part in ("", "front"):
        for x, y, name, key in sorted(items, key=lambda t: (t[0] + t[1], t[0])):
            c = cell(name, part + key)
            if c is None:
                continue
            ys, xs = np.nonzero((c != KEY).any(2))
            yy, xx = ys + size // 2 - 128 + (x + y) * 32, xs + size // 2 - 128 + (x - y) * 64
            ok = (yy >= 0) & (yy < size) & (xx >= 0) & (xx < size)
            out[yy[ok], xx[ok]], on[yy[ok], xx[ok]] = c[ys[ok], xs[ok]], True
    return out, on


class RoleTest(unittest.TestCase):
    def test_names(self):
        self.assertEqual(catalog.AIRPORT_EDGE_SHOULDERS, {
            "ami_taxiway_shoulder_diag_nw": ("diag", "nw"), "ami_taxiway_shoulder_diag_ne": ("diag", "ne"),
            "ami_taxiway_shoulder_diag_se": ("diag", "se"), "ami_taxiway_shoulder_diag_sw": ("diag", "sw"),
            "ami_taxiway_shoulder_acute_back": ("acute", "back"), "ami_taxiway_shoulder_acute_front": ("acute", "front"),
            "ami_runway_shoulder_acute_back": ("rw_acute", "back"), "ami_runway_shoulder_acute_front": ("rw_acute", "front"),
            "ami_runway_shoulder_obtuse_back": ("rw_obtuse", "back"), "ami_runway_shoulder_obtuse_front": ("rw_obtuse", "front")})

    def test_diagonal_sides(self):
        for side, far in OPPOSITE.items():
            with self.subTest(side=side):
                want = {mask(side): ["mid"], mask(far): [], mask("ns"): ["convex"], mask("ew"): ["convex"]}
                want.update({mask(c): ["mid"] for c in side})
                want.update({mask(c): ["obtuse"] for c in far})
                self.assertEqual(roles("diag", side), want)

    def test_one_tile_ends_use_every_single_direction(self):
        for kind in ("acute", "rw_acute", "rw_obtuse"):
            for side in ("back", "front"):
                with self.subTest(kind=kind, side=side):
                    self.assertEqual(roles(kind, side), {mask(c): [kind] for c in "nesw"})


class DatTest(unittest.TestCase):
    def test_values(self):
        speed = {"diag": 11, "acute": 9, "rw_acute": 9, "rw_obtuse": 9}   # 直線の路肩 10 より、斜めは速く、端の 1 升は遅い（敷く順の決まり）
        for name, (kind, _) in catalog.AIRPORT_EDGE_SHOULDERS.items():
            with self.subTest(name=name):
                d = dat(name)
                self.assertEqual((d["obj"], d["waytype"], d["system_type"], d["topspeed"]), ("way", "air", "0", str(speed[kind])))
                self.assertEqual({k for k in d if k.startswith("image[")}, {f"image[{k}][{s}]" for k in (
                    "-", "n", "s", "e", "w", "ns", "ew", "nw", "ne", "sw", "se", "nse", "new", "nsw", "sew", "nsew") for s in (0, 1)})


class PictureTest(unittest.TestCase):
    # 斜めの誘導路の 2 升（つながる向き, x, y）、次の組へのずれ、側 → 内の升
    LINES = [((("se", 0, 0), ("nw", 1, 0)), (1, -1), {"nw": (0, -1), "se": (1, 1)}),
             ((("ne", 0, 0), ("sw", 1, 0)), (1, 1), {"ne": (1, -1), "sw": (0, 1)})]

    def test_no_ground_between_the_taxiway_and_the_shoulders(self):
        for season in (0, 1):
            for pair, (dx, dy), sides in self.LINES:
                items = []
                for k in range(-3, 4):
                    items += [(x + k * dx, y + k * dy, TAXI, f"diagonal[{r}][{season}]") for r, x, y in pair]
                    items += [(x + k * dx, y + k * dy, f"ami_taxiway_shoulder_diag_{s}", f"image[{s}][{season}]") for s, (x, y) in sides.items()]
                on = compose(items)[1]
                on = on if dy < 0 else on.T                      # 画面で横に延びる向きにそろえる
                mid = on[:, 512 - 64:512 + 64]
                widths = set()
                for col in mid.T:
                    ys = np.nonzero(col)[0]
                    widths.add(len(ys))
                    with self.subTest(sides=tuple(sides), season=season):
                        self.assertEqual(len(ys), ys.max() - ys.min() + 1)   # 穴が無い
                # 舗装 26.4m と両側 8.8m = 44m。1 升 26.4m は、斜めに測って画面の縦 45.3px・横 90.5px
                want = 44 / 26.4 * (64 if dy < 0 else 128) / 2 ** 0.5
                self.assertTrue(all(abs(w - want) <= 3 for w in widths), (widths, want))

    def test_one_tile_end_pictures_are_not_empty(self):
        ends = [n for n, (kind, _) in catalog.AIRPORT_EDGE_SHOULDERS.items() if kind != "diag"]
        self.assertEqual(len(ends), 6)
        for name in ends:
            for key in "nesw":
                for season in (0, 1):
                    with self.subTest(name=name, key=key, season=season):
                        cells = (cell(name, f"{part}image[{key}][{season}]") for part in ("", "front"))
                        self.assertTrue(any(c is not None and (c != KEY).any() for c in cells))

    def test_taxiway_alone_has_no_shoulder_grey(self):
        a, on = compose([(k + x, y - k, TAXI, f"diagonal[{r}][0]") for k in range(-3, 4) for r, x, y in self.LINES[0][0]])
        grey = on & (a.max(2) >= 112) & (np.ptp(a.astype(int), 2) < 25)
        self.assertEqual(int(grey.sum()), 0)

    def test_runway_obtuse_corner_is_cut_along_the_edge_line(self):
        """滑走路の縁の内側へ diag の端の升が塗る路肩を、滑走路の路肩の端の手前の絵が舗装と縁の線に戻す（#1865）"""
        def grey(a):     # 路肩の地の色と粒（白線の縁の混ざった灰色は数えない）
            return (a == (150, 148, 146)).all(2) | (a == (142, 140, 138)).all(2)
        name = "ami_runway_shoulder_obtuse_front"
        for key, side, end in (("w", "sw", "s"), ("n", "ne", "e")):
            for season in (0, 1):
                with self.subTest(key=key, season=season):
                    before = compose([(1, 1, f"ami_taxiway_shoulder_diag_{side}", f"image[{end}][{season}]")])[0]
                    after, on = compose([(0, 0, name, f"frontimage[{key}][{season}]")])
                    self.assertTrue((on & grey(before)).any())           # 塗り替える所に路肩がある
                    self.assertFalse((on & grey(after)).any())           # 路肩の色は描かない
                    self.assertTrue((after[on].min(1) >= 200).any())     # 縁の線が続く
                    self.assertLess(int(on.sum()), 100)                  # 飛行機より後に描かれるので、広げない


class RunwaySwitchPictureTest(unittest.TestCase):
    """大型の滑走路の分岐の絵のセルは、夏も雪も、T 字のセルと輪郭が同じで、線が違う（#1865）"""

    def test_same_outline_as_the_t_junction(self):
        for season in (0, 1):
            for key in ("nse", "new", "nsw", "sew"):
                tee = cell("ami_runway_large", f"image[{key}][{season}]")
                for n in (1, 2):
                    with self.subTest(key=key, n=n, season=season):
                        got = cell("ami_runway_large", f"image[{key}{n}][{season}]")
                        np.testing.assert_array_equal((got != KEY).any(2), (tee != KEY).any(2))
                        self.assertTrue((got != tee).any())


if __name__ == "__main__":
    unittest.main()
