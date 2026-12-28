"""細い用水路の暗渠（#1802）を足しても、水の way と道・線路の踏切が今の絵のままかを、dat の値で確かめる。

本体の dataobj/crossing_logic.cc の compare_crossing・get_crossing の写し（本体 c0e87f65a）で、道・線路の速さと水の速さの全部の組を、
暗渠と運河の踏切の写しを足す前後で比べる。pak128 の水路の踏切は値をここに持つ（refs は CI に無い）。"""
import functools
import glob
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "blender"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "blender"))
import catalog  # noqa: E402

# (名前, waytype[0], speed[0], speed[1])。pak128 の infrastructure/*_water_crossings の dat
PAK128 = [("CrossingRoadWater", "road", 100, 25), ("CrossingTrackWater", "track", 160, 25)]
SPEEDS = list(range(0, 601)) + [65535]
WATERS = [s for s in list(range(0, 201)) + [65535] if s != catalog.DITCH_SPEED]  # ちょうど同じ速さは防げない（docs/objects/ditch.md）


def water_crossings():
    out = list(PAK128)
    for path in glob.glob(os.path.join(HERE, "src", "ami_crossing_*.dat")):
        with open(path, encoding="utf-8") as f:
            d = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line and not line.startswith("#"))
        if d.get("waytype[1]") == "water":
            out.append((d["name"], d["waytype[0]"], int(d["speed[0]"]), int(d["speed[1]"])))
    return out


def compare(a, b):
    return (b[2] - a[2]) or (b[3] - a[3]) or ((a[0] > b[0]) - (a[0] < b[0]))


def select(sorted_crossings, speed, water):
    best = None
    for c in sorted_crossings:
        if best:
            if (c[2] < speed or best[2] < c[2]) and (speed < best[2] or c[2] < best[2]):
                continue
            if (c[3] < water or best[3] < c[3]) and (water < best[3] or c[3] < best[3]):
                continue
        best = c
    return best


def picture(name):
    """その踏切が指す絵の元（写しは借りた踏切の名前）"""
    if name in catalog.CANAL_CROSSING_COPIES:
        return catalog.canal_crossing(catalog.CANAL_CROSSING_COPIES[name][1])
    return name


def changed(crossings):
    """足す前と絵が変わる (waytype, 水の速さ, 道の速さ) の並び"""
    added = set(catalog.DITCH_CROSSINGS) | set(catalog.CANAL_CROSSING_COPIES)
    out = []
    for waytype in ("road", "track"):
        after = sorted((c for c in crossings if c[1] == waytype), key=functools.cmp_to_key(compare))
        before = [c for c in after if c[0] not in added]
        for water in WATERS:
            for speed in SPEEDS:
                if picture(select(before, speed, water)[0]) != picture(select(after, speed, water)[0]):
                    out.append((waytype, water, speed))
    return out


class DitchCrossingTest(unittest.TestCase):
    def test_dats(self):
        names = {c[0] for c in water_crossings()}
        self.assertEqual(set(catalog.DITCH_CROSSINGS) - names, set())
        self.assertEqual(set(catalog.CANAL_CROSSING_COPIES) - names, set())

    def test_existing_crossings_unchanged(self):
        self.assertEqual(changed(water_crossings())[:5], [])

    def test_detects_missing_copies(self):
        """写しを抜くと変わる組が出る（検査が変化を拾えることの確かめ）"""
        self.assertTrue(changed([c for c in water_crossings() if c[0] not in catalog.CANAL_CROSSING_COPIES]))


if __name__ == "__main__":
    unittest.main()
