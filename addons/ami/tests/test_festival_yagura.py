"""盆踊りのやぐら（#2285）のシートの確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 夜の舞台の明かりは手前の絵の半透明の光で、夏・雪の 4 向きすべてで、舞台の高さに足元の光だけ（約 1800 画素）より広く載る。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
N = 128 * 2
STAGE_TOP = 150          # 升の中の行。これより下が舞台（軒と屋根は上）


class FestivalYaguraTest(unittest.TestCase):
    def test_night_light_on_stage(self):
        with open(os.path.join(SRC, "ami_civic_bon_yagura.dat"), encoding="utf-8") as f:
            front = re.findall(r"^frontimage\S*=\w+\.(\d+)\.(\d+)", f.read(), re.M)
        self.assertEqual(8, len(front))
        sheet = np.array(Image.open(os.path.join(SRC, "ami_civic_bon_yagura.png")).convert("RGBA"))
        for r, c in ((int(r), int(c)) for r, c in front):
            a = sheet[r * N + STAGE_TOP:(r + 1) * N, c * N:(c + 1) * N, 3]
            self.assertGreater(int(((a > 0) & (a < 255)).sum()), 2300, (r, c))


if __name__ == "__main__":
    unittest.main()
