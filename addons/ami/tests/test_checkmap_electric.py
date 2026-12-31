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


if __name__ == "__main__":
    unittest.main()
