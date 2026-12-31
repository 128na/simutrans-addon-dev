"""地方空港の建物の絵（#1692）で、夜も暗くならない灰（#6B6B6B・#9B9B9B）が地面の面になっていないかを見る（Blender は使わない）。

この灰は、うす暗い部屋の窓にだけ使う（窓 1 つは 64 画素以下）。影の舗装に塗ると、夜に四角い明るい面に見える。
"""
import glob
import os
import unittest

from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
GREYS = {(0x6B, 0x6B, 0x6B), (0x9B, 0x9B, 0x9B)}
LIMIT = 64


def largest_patch(image):
    """上下左右につながった灰の画素の、いちばん大きいかたまりの画素数"""
    w = image.width
    left = {divmod(i, w) for i, c in enumerate(image.convert("RGB").getdata()) if c in GREYS}
    best = 0
    while left:
        stack, n = [left.pop()], 0
        while stack:
            y, x = stack.pop()
            n += 1
            for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if q in left:
                    left.remove(q)
                    stack.append(q)
        best = max(best, n)
    return best


class AirportNightGreyTest(unittest.TestCase):
    def test_no_lit_patch_on_ground(self):
        paths = glob.glob(os.path.join(SRC, "ami_airport_*.png")) + [os.path.join(SRC, "ami_control_tower.png"), os.path.join(SRC, "ami_control_tower_tall.png")]
        self.assertGreaterEqual(len(paths), 8)
        for path in sorted(paths):
            with self.subTest(sheet=os.path.basename(path)), Image.open(path) as image:
                self.assertLessEqual(largest_patch(image), LIMIT)


if __name__ == "__main__":
    unittest.main()
