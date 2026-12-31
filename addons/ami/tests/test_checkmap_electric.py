"""検証マップ（ingame/checkmap.py）が、電化する way-object の敷いた全部のマスで電化を読むことを確かめる（#2051）。"""
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ami_checkmap", os.path.join(HERE, "ingame", "checkmap.py"))
checkmap = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = checkmap
_spec.loader.exec_module(checkmap)


class ElectricChecksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = checkmap.read_items(os.path.join(HERE, "src"))
        cls.ctx = checkmap.Context(cls.items)

    def test_every_laid_tile_is_read(self):
        """電化する物は way-object を読むマスの全部で電化を読み、ほかの物は 1 マスで電化しないことを読む"""
        electric = other = 0
        for item in self.items:
            if item["obj"] != "way-object":
                continue
            checks = checkmap.figure_of(item, self.ctx).checks
            laid = {(c[1], c[2]) for c in checks if c[0] == "obj"}
            read = [c for c in checks if c[0] == "electric"]
            with self.subTest(item["name"]):
                if item["own"] == "electrified_track":
                    electric += 1
                    self.assertGreater(len(laid), 1)
                    self.assertEqual({(c[1], c[2]) for c in read}, laid)
                    self.assertTrue(all(c[-1] is True for c in read))
                else:
                    other += 1
                    self.assertEqual(len(read), 1)
                    self.assertIs(read[0][-1], False)
        self.assertTrue(electric and other)

    def test_every_tile_of_group_cells_is_read(self):
        """奥・中・手前を組にした升も、電化する物は way-object を読むマスの全部で電化を読む"""
        groups = [g for g in checkmap.groups_of(self.items) if checkmap.electrifies(g[0])]
        self.assertTrue(groups)
        for members in groups:
            with self.subTest([m["name"] for m in members]):
                checks = checkmap.group_figure(members, self.ctx).checks
                laid = {(c[1], c[2], c[3]) for c in checks if c[0] == "obj"}
                self.assertTrue(laid)
                self.assertEqual({(c[1], c[2], c[3]) for c in checks if c[0] == "electric" and c[-1] is True}, laid)

    def test_reasons_of_two_cells_are_joined(self):
        ng = {}
        checkmap.judge([(0, "a#electric", 3, 4, "x (1,2)"), (1, "a#electric", 3, 4, "x (5,6)")], ng, {}, "温暖")
        self.assertEqual(ng, {("温暖", "a"): "x (1,2)、x (5,6)"})
        pier = {}
        checkmap.judge([(0, "p#pier", 3, 4, "first"), (1, "p#pier", 3, 4, "second")], pier, {}, "温暖")
        self.assertEqual(pier, {("温暖", "p"): "first"})  # 電化でない理由はつながない


if __name__ == "__main__":
    unittest.main()
