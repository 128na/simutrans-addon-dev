"""すずらん灯の奥の絵は、不透明の画素と光の輪（半透明）を同じ 2x2 に置かない。
本体の 1/2 の表示は 2x2 に半透明があるとその画素だけを出し、柱が根元から離れて見える（#2240）。"""
import unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

SHEET = Path(__file__).resolve().parents[1] / "src" / "ami_wall_road_suzuran_lamp.png"
KEY = (231, 255, 255)          # 透明色


@unittest.skipIf(Image is None, "Pillow が無い")
class SuzuranHalfZoomTest(unittest.TestCase):
    def test_no_glow_in_the_same_block_as_solid_pixels(self):
        with Image.open(SHEET) as f:
            sheet = f.convert("RGBA")
        px = sheet.load()
        w, h = sheet.size
        glow = 0
        bad = []
        for y in range(0, h, 2):   # セルは偶数の大きさなので、シートの偶数の座標がセルの偶数の座標
            for x in range(0, w, 2):
                block = [px[x + i, y + j] for i in (0, 1) for j in (0, 1)]
                semi = any(0 < p[3] < 255 for p in block)
                glow += semi
                if semi and any(p[3] == 255 and p[:3] != KEY for p in block):
                    bad.append((x, y))
        self.assertGreater(glow, 0)
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
