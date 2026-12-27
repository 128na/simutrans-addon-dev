"""岸壁の護岸（ami_quay_*。#1638。ADR 0059）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの列は向き（水が南・東・北・西の順、角は南東・北東・北西・南西）、行は 0 夏・1 雪。
停留所の版は荷を扱わず容量も持たない（enables_* を書かない・capacity=0）。icon・cursor が無いと、置いたときにゲームが落ちる。
"""
import ast
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ADDON, "pack"))

LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)$", re.M)
BUILDINGS = ("ami_quay_straight", "ami_quay_corner", "ami_quay_inner", "ami_quay_wall_corner", "ami_quay_wall_inner")
STOP = "ami_quay_stop"
STOPS = (STOP, "ami_quay_wall_stop", "ami_quay_boat_stop")
CARGO = "ami_quay_cargo_stop"


def read(folder, name):
    with open(os.path.join(ADDON, folder, name + ".dat"), encoding="utf-8") as f:
        return f.read()


class QuayDat(unittest.TestCase):
    def test_images(self):
        for folder, offset in (("src", (-64, -32)), ("src256", (-128, -64))):
            for name in (*BUILDINGS, *STOPS, CARGO):
                got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4]), int(m[5]), int(m[6])) for m in LINE.findall(read(folder, name))}
                self.assertEqual(got, {(d, s): (name, s, d, *offset) for d in range(4) for s in (0, 1)}, f"{folder}/{name}")

    def test_buildings_are_plain_scenery(self):
        for name in BUILDINGS:
            text = read("src", name)
            for line in ("type=cur", "dims=1,1,4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1"):
                self.assertIn(line + "\n", text, name)

    def test_stop_takes_no_cargo_and_has_menu_pictures(self):
        for stop in STOPS:
            self._check_stop(stop)

    def test_cargo_stop_takes_every_cargo_and_leaves_the_price_to_the_level(self):
        text = read("src", CARGO)
        for line in ("type=harbour", "dims=1,1,4", "level=3", "enables_pax=1", "enables_post=1", "enables_ware=1", f"icon=> {CARGO}.0.4"):
            self.assertIn(line + "\n", text)
        for key in ("cost=", "maintenance=", "capacity="):
            self.assertNotIn("\n" + key, text)

    def test_wall_stop_costs_the_same_as_the_plain_stop(self):
        def values(stop):
            keys = ("cost=", "maintenance=", "capacity=", "level=")
            return [line for line in read("src", stop).splitlines() if line.startswith(keys)]
        self.assertEqual(values("ami_quay_wall_stop"), values("ami_quay_stop"))

    def _check_stop(self, stop):
        text = read("src", stop)
        # 維持費は 0: 荷を扱わない飾りで岸に沿って何十マスも並べるので、掛けると岸を囲むだけで赤字の元になる（建物の版には掛からない）
        for line in ("type=harbour", "dims=1,1,4", "level=1", "capacity=0", "maintenance=0", f"icon=> {stop}.0.4"):
            self.assertIn(line + "\n", text)
        self.assertIn(f"\ncursor={stop}.1.4,", text)
        self.assertNotIn("enables_", text)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in (*BUILDINGS, *STOPS, "ami_lighthouse_red", "ami_lighthouse_white"):
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


class QuayLightDat(unittest.TestCase):
    """岸壁の照明（#1659）: 停留所の版は値が岸壁の停留所の版と同じで、手前の絵（夜の灯）を行 2・3 に持つ"""

    STOP = "ami_quay_light_stop"

    def test_stop(self):
        keys = ("type=", "cost=", "maintenance=", "capacity=", "level=", "dims=")
        for folder, offset in (("src", "-64,-32"), ("src256", "-128,-64")):
            text = read(folder, self.STOP)
            self.assertEqual([l for l in text.splitlines() if l.startswith(keys)], [l for l in read(folder, STOP).splitlines() if l.startswith(keys)])
            for layout in range(4):
                for season in (0, 1):
                    self.assertIn(f"backimage[{layout}][0][0][0][0][{season}]={self.STOP}.{season}.{layout},{offset}\n", text)
                    self.assertIn(f"frontimage[{layout}][0][0][0][0][{season}]={self.STOP}.{2 + season}.{layout},{offset}\n", text)

    def test_packed(self):
        import build
        self.assertTrue(build.belongs("ami_scenery.pak", self.STOP))
        self.assertTrue(build.belongs("ami_extra.pak", "ami_sidewalk_light_quay"))


    def test_paved_costs_the_same_as_the_low_sidewalk_light(self):
        keys = ("cost=", "maintenance=", "topspeed=", "intro_year=", "waytype=", "own_waytype=")
        for folder in ("src", "src256"):
            def values(name):
                return [line for line in read(folder, name).splitlines() if line.startswith(keys)]
            self.assertEqual(values("ami_sidewalk_light_quay"), values("ami_sidewalk_light_back"), folder)

    def test_paved_light_stays_in_its_tile(self):
        """舗装の版の光は自分の升の地面の菱形（セルの中心 128,128。半幅 64・半高 32）の中だけで、手前の絵には無い"""
        name = "ami_sidewalk_light_quay"
        for key in ("-", "n", "s", "e", "w", "ns", "ew", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew"):
            x, y = lit_pixels(name, f"backimage[{key}]")
            self.assertGreater(len(x), 0, key)
            self.assertTrue((abs(x + 0.5 - 128) / 64 + abs(y + 0.5 - 128) / 32 <= 1).all(), key)
            self.assertEqual(len(lit_pixels(name, f"frontimage[{key}]")[0]), 0, key)

    def test_stop_light_stays_on_the_quay(self):
        """停留所の版の灯は天端の菱形（16px 持ち上がるので中心 128,112）と、その 6px 上までの車止めだけで、海に出ない"""
        for layout in range(4):
            for season in (0, 1):
                key = f"frontimage[{layout}][0][0][0][0][{season}]"
                x, y = lit_pixels(self.STOP, key)
                self.assertGreater(len(x), 0, key)
                dx = abs(x + 0.5 - 128) / 64
                inside = [dx + abs(y + up + 0.5 - 112) / 32 <= 1.02 for up in range(7)]   # 縁の 1px は菱形の辺の丸め
                self.assertTrue(np.logical_or.reduce(inside).all(), key)


def lit_pixels(name, key):
    """src/ の dat の絵 key（無ければ空）の、半透明の画素の x・y"""
    m = re.search(rf"^{re.escape(key)}={name}\.(\d+)\.(\d+),", read("src", name), re.M)
    if not m:
        return np.zeros(0), np.zeros(0)
    r, c = int(m[1]), int(m[2])
    with Image.open(os.path.join(ADDON, "src", name + ".png")) as im:
        alpha = np.array(im.convert("RGBA").crop((c * 256, r * 256, (c + 1) * 256, (r + 1) * 256)))[..., 3]
    y, x = np.nonzero((alpha > 0) & (alpha < 255))
    return x, y


WAVES = ("ami_wave_stop", "ami_wave_stop_left", "ami_wave_stop_right")


class WaveDat(unittest.TestCase):
    """消波ブロック（#1650）は、費用・容量・向きの並びが岸壁の停留所の版と同じ"""

    def test_same_as_the_quay_stop(self):
        def body(folder, name):
            return [line for line in read(folder, name).splitlines() if not line.startswith("#")]

        for folder in ("src", "src256"):
            for name in WAVES:
                self.assertEqual(body(folder, name), [line.replace(STOP, name) for line in body(folder, STOP)], f"{folder}/{name}")

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in WAVES:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


def quay_rules():
    """quay.py の向きの表と behind() だけを取り出す（quay.py は bpy を読むので import しない）"""
    with open(os.path.join(ADDON, "blender", "quay.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name == "behind")
            or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "SIDES" for t in n.targets))]
    ns = {}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "quay.py", "exec"), ns)
    return ns


ENDS = tuple(f"ami_quay_{b}_{v}" for b in ("stop", "wall_stop") for v in ("left", "right"))


class QuayEndDat(unittest.TestCase):
    """出角の隣に置く端の版（#1681）は、費用・容量・向きの並びが岸壁の停留所の版と同じ"""

    def test_same_as_the_quay_stop(self):
        def body(folder, name):
            return [line for line in read(folder, name).splitlines() if not line.startswith(("#", "frontimage["))]

        for folder in ("src", "src256"):
            for name in ENDS:
                self.assertEqual(body(folder, name), [line.replace(STOP, name) for line in body(folder, STOP)], f"{folder}/{name}")

    def test_corner_is_drawn_in_front(self):
        # 角の升の分は手前の絵（高さに数えない）。行 2・3 が夏・雪
        for folder, offset in (("src", "-64,-32"), ("src256", "-128,-64")):
            for name in ENDS:
                text = read(folder, name)
                for layout in range(4):
                    for season in (0, 1):
                        self.assertIn(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},{offset}\n", text, folder)

    def test_corner_art_is_on_the_corner_side(self):
        # 陸から海を向いて、版の名前の側にある角へ張り出す。向きは水が南・東・北・西の順
        sides = {"left": ("右下", "右上", "左上", "左下"), "right": ("左上", "左下", "右下", "右上")}
        for name in ENDS:
            sheet = np.asarray(Image.open(os.path.join(ADDON, "src", name + ".png")).convert("RGB"))
            for row in (2, 3):
                for layout, want in enumerate(sides[name.rsplit("_", 1)[1]]):
                    cell = sheet[row * 256:(row + 1) * 256, layout * 256:(layout + 1) * 256]
                    y, x = np.nonzero((cell != (231, 255, 255)).any(axis=2))
                    got = ("右" if x.mean() > 128 else "左") + ("下" if y.mean() > 115 else "上")
                    self.assertEqual(got, want, f"{name} row {row} layout {layout}")

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in ENDS:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


class LighthouseDat(unittest.TestCase):
    def test_plain_scenery_with_night_lamp(self):
        # 名所の建物（乗客の行き先にしない・自動で建たない）。列は向き、行 0・1 が夏・雪の奥の絵、行 2・3 が夏・雪の灯
        for name in ("ami_lighthouse_red", "ami_lighthouse_white"):
            text = read("src", name)
            for line in ("type=cur", "dims=1,1,4", "passengers=0", "chance=0", "needs_ground=1"):
                self.assertIn(line + "\n", text, name)
            for layout in range(4):
                for season in (0, 1):
                    self.assertIn(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season}.{layout},-64,-32\n", text)
                    self.assertIn(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{2 + season}.{layout},-64,-32\n", text)


class QuayLayout(unittest.TestCase):
    def test_back_neighbors(self):
        # layout ごとの奥の辺（W・N）の後ろ: None は水、"" は舗装、ほかは護岸でその水の側
        want = {
            "straight": [("S", ""), ("", "E"), ("N", None), (None, "W")],
            "corner": [("S", "E"), ("N", None), (None, None), (None, "W")],
            "inner": [("", ""), ("", "E"), ("N", "W"), ("S", "")],
        }
        ns = quay_rules()
        for kind, rows in want.items():
            got = [ns["behind"](kind, sides) for sides in ns["SIDES"][kind]]
            self.assertEqual([(g["W"], g["N"]) for g in got], rows, kind)


if __name__ == "__main__":
    unittest.main()
