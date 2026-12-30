"""検証マップ（ingame/checkmap.py）が、配る踏切の全部の名前を、実在する道 2 本に分けられることを確かめる（#1835）。"""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ami_checkmap", os.path.join(HERE, "ingame", "checkmap.py"))
checkmap = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = checkmap
_spec.loader.exec_module(checkmap)


class CrossingWaysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = checkmap.read_items(os.path.join(HERE, "src"))
        cls.ctx = checkmap.Context(cls.items)

    def test_all_crossings(self):
        """分けた 2 本の道が dat にあり、waytype の組が踏切の dat の waytype[0]・waytype[1] と同じ"""
        crossings = [i for i in self.items if i["obj"] == "crossing"]
        self.assertTrue(crossings)
        ways = {i["name"]: i["waytype"] for i in self.items if i["obj"] == "way"}
        errors = []
        for item in crossings:
            pair = checkmap.crossing_ways(item, self.ctx)
            missing = [w for w in pair if w not in ways]
            if missing:
                errors.append(f"{item['name']}: way の dat が無い: {' '.join(missing)}")
            elif sorted(ways[w] for w in pair) != sorted((item["keys"]["waytype[0]"], item["keys"]["waytype[1]"])):
                errors.append(f"{item['name']}: waytype が踏切の dat と違う: {' '.join(pair)}")
        self.assertEqual(errors, [])

    def chosen(self, items, year):
        ng, shapes = {}, {}
        checkmap.check_chosen(items, checkmap.Context(items), year, ng, shapes)
        return ng, shapes

    def test_only_fast_copies_differ(self):
        """本体の選び方で、置こうとした踏切が出ないのは運河の踏切の写し（_fast）だけ"""
        for year in (0, 2000, 2030):
            ng, shapes = self.chosen(self.items, year)
            self.assertEqual((ng, sorted(shapes)), ({}, sorted(checkmap.fast_copies())), year)
        self.assertEqual(len(checkmap.fast_copies()), 9)  # 線路・道路 7 と狭軌 2（#1952）

    def test_other_difference_fails(self):
        """写しでない踏切が別の物に替わると、置けなかった物にする（用水路の速さを運河と同じにした形）"""
        items = [i if i["name"] != "ami_canal_ditch" else {**i, "keys": {**i["keys"], "topspeed": "60"}} for i in self.items]
        ng, _ = self.chosen(items, 0)
        self.assertIn(("", "ami_crossing_road_local_ditch"), ng)

    def test_era_narrows_crossings(self):
        """時代設定の年が早いと、まだ出ていない踏切の交わりは置けなかった物になる"""
        ng, _ = self.chosen(self.items, 1950)
        self.assertIn(("", "ami_crossing_narrow_ballast_rail_slab"), ng)

    def test_plan_lists_fast_copies(self):
        """main が踏切の選びを見て、写しを index.md の「出ていない形」に載せる"""
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(checkmap.main(["--plan", "--out", d]), 0)
            with open(os.path.join(d, "index.md"), encoding="utf8") as f:
                shapes = f.read().split("## 出ていない形")[1].split("## 置けなかった物")[0]
        for name in checkmap.fast_copies():
            self.assertIn(name, shapes)

    def test_fast_copy_on_fast_water(self):
        """水の速さ 62 なら写しが選ばれ、絵の指定は元の踏切と同じ"""
        table = checkmap.crossing_table(self.items)
        by_name = {i["name"]: i for i in self.items}
        for copy, original in checkmap.fast_copies().items():
            keys, base = by_name[copy]["keys"], by_name[original]["keys"]
            images = lambda k: {name: v for name, v in k.items() if "image" in name}
            self.assertEqual(images(keys), images(base), copy)
            usable = [c for c in table if (c[1], c[6]) == (keys["waytype[0]"], keys["waytype[1]"])]
            got = checkmap.crossing_select.select(usable, int(keys["speed[0]"]), int(keys["speed[1]"]))
            self.assertEqual(got[0], copy)
            side = 0 if keys["waytype[0]"] == "water" else 1  # 狭軌の版（#1952）は水が waytype[0]
            self.assertEqual(int(keys[f"speed[{side}]"]), 62, copy)

    def test_unknown_name_stops(self):
        with self.assertRaises(ValueError):
            checkmap.crossing_ways({"name": "ami_crossing_rail_ballast_moat"}, self.ctx)


if __name__ == "__main__":
    unittest.main()
