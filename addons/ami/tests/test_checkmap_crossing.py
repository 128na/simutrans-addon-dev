"""検証マップ（ingame/checkmap.py）が、配る踏切の全部の名前を、実在する道 2 本に分けられることを確かめる（#1835）。"""
import importlib.util
import os
import sys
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

    def test_unknown_name_stops(self):
        with self.assertRaises(ValueError):
            checkmap.crossing_ways({"name": "ami_crossing_rail_ballast_moat"}, self.ctx)


if __name__ == "__main__":
    unittest.main()
