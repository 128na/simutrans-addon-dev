"""洞道のシートの坂の鉄塔が、地上の 275kV の坂の鉄塔と同じ画素か（#1606。片方だけ描き直すと坑口を外した跡が古い絵になる）。

check.sh は Blender の描画をしないので、コミットしたシートを比べる。Pillow が要る。
"""
import os
import unittest

from PIL import Image, ImageChops

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CELL = 256


class PowerPortalSlopeTest(unittest.TestCase):
    def test_under_sheet_slopes_match_line_sheet(self):
        under = Image.open(os.path.join(SRC, "ami_power_275_under.png")).convert("RGB")
        line = Image.open(os.path.join(SRC, "ami_power_275.png")).convert("RGB")
        for snow in (0, 1):
            for k in range(8):
                u = under.crop((k * CELL, (2 + snow) * CELL, (k + 1) * CELL, (3 + snow) * CELL))
                v = line.crop((k * CELL, (3 + 4 * snow) * CELL, (k + 1) * CELL, (4 + 4 * snow) * CELL))
                if k in (4, 5):  # 2 段の上り坂の北・西が高いマスは、地上の線だけ 8px 下げて描く
                    u, v = u.crop((0, 0, CELL, CELL - 8)), v.crop((0, 8, CELL, CELL))
                with self.subTest(snow=snow, k=k):
                    self.assertIsNone(ImageChops.difference(u, v).getbbox())


if __name__ == "__main__":
    unittest.main()
