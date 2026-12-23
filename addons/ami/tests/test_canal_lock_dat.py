"""景観の運河の閘門（坂）の手前の絵のキーと、雪の行（#1169）の確かめ。Blender は使わない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まりで書く: 景観の運河の手前の絵は坂（imageup・imageup2）の 4 向き × 夏・雪だけに付き、
手前の行は奥の行 + 4、雪の行は夏の行 + 8（手前の行の分だけ下がる）。
"""
import os
import re
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(front)?(image\w*)\[([^\]]*)\]\[(\d)\]=\w+\.(\d+)\.(\d+),", re.M)
RAMPS = ("12", "9", "3", "6")


def keys(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return {(bool(m[0]), m[1], m[2], int(m[3])): (int(m[4]), int(m[5])) for m in LINE.findall(f.read())}


class CanalLockDat(unittest.TestCase):
    def test_scenic_front_only_on_ramps(self):
        k = keys("ami_canal_scenic")
        front = {x[1:] for x in k if x[0]}
        self.assertEqual(front, {(key, i, s) for key in ("imageup", "imageup2") for i in RAMPS for s in (0, 1)})
        for key, i, s in front:
            row, col = k[False, key, i, s]
            self.assertEqual(k[True, key, i, s], (row + 4, col))
            self.assertEqual(row, k[False, key, i, 0][0] + 8 * s)


if __name__ == "__main__":
    unittest.main()
