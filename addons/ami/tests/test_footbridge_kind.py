"""跨線橋の配置と絵の形の対応（#1374）"""
import importlib.util
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[3] / "tools" / "blender" / "sheetlib" / "footbridge_kind.py"
spec = importlib.util.spec_from_file_location("footbridge_kind", PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FootbridgeKindTest(unittest.TestCase):
    def kinds(self, way):
        return {k: [i for i in range(16) if module.kind_of(i, way) == k] for k in ("single", "fold", "plain")}

    def test_current_art(self):
        self.assertEqual(self.kinds(1), {"single": [6, 7, 14, 15], "fold": [2, 3, 10, 11],
                                         "plain": [0, 1, 4, 5, 8, 9, 12, 13]})

    def test_mirrored(self):
        self.assertEqual(self.kinds(-1), {"single": [6, 7, 14, 15], "fold": [4, 5, 12, 13],
                                          "plain": [0, 1, 2, 3, 8, 9, 10, 11]})


if __name__ == "__main__":
    unittest.main()
