"""岸壁の護岸（ami_quay_*。#1638。ADR 0059）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの列は向き（水が南・東・北・西の順、角は南東・北東・北西・南西）、行は 0 夏・1 雪。
停留所の版は荷を扱わず容量も持たない（enables_* を書かない・capacity=0）。icon・cursor が無いと、置いたときにゲームが落ちる。
"""
import ast
import os
import re
import sys
import unittest

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ADDON, "pack"))

LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)$", re.M)
BUILDINGS = ("ami_quay_straight", "ami_quay_corner", "ami_quay_inner", "ami_quay_wall_corner", "ami_quay_wall_inner")
STOP = "ami_quay_stop"
STOPS = (STOP, "ami_quay_wall_stop")


def read(folder, name):
    with open(os.path.join(ADDON, folder, name + ".dat"), encoding="utf-8") as f:
        return f.read()


class QuayDat(unittest.TestCase):
    def test_images(self):
        for folder, offset in (("src", (-64, -32)), ("src256", (-128, -64))):
            for name in (*BUILDINGS, *STOPS):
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
