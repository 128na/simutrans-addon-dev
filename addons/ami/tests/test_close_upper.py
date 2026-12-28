"""close_upper.SHEETS の物の src の PNG が、奥の 2 辺を延ばした後の絵か（#1780）。

掛けた後は何画素も写らない。0 でなければ、描き直した PNG に render.py の後処理が掛かっていない。
大型空港の搭乗棟と中央棟は test_airport_upper_edge.py が見る。
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import close_upper  # noqa: E402


class CloseUpper(unittest.TestCase):
    def test_sheets_are_closed(self):
        self.assertTrue(close_upper.SHEETS)
        bad = []
        for name in close_upper.SHEETS:
            with Image.open(os.path.join(close_upper.SRC, name + ".png")) as im:
                left = close_upper.apply(np.array(im), close_upper.refs_of(name))
            if left:
                bad.append(f"{name}: {left} 画素")
        self.assertEqual(bad, [], "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
