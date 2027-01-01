"""海水浴場の区画（#2219）の dat。4 向きで、夏だけ夏の絵（行 0）、秋・冬・春は行 1、雪は行 2 を指すことと、費用・登場年が決めた値のままであることを見る。"""
import os
import re
import unittest

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
COST = {"parasol": 1000, "tower": 3000, "hut": 5000}


class BeachPlotDatTest(unittest.TestCase):
    def test_dat(self):
        for kind, cost in COST.items():
            name = f"ami_beach_{kind}"
            with self.subTest(name=name):
                with open(os.path.join(ADDON, "src", f"{name}.dat"), encoding="utf-8") as f:
                    text = f.read()
                self.assertIn(f"\ncost={cost}\n", text)
                self.assertIn("\nintro_year=1930\n", text)
                images = re.findall(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=\w+\.(\d)\.(\d)", text, re.M)
                expected = [(str(d), str(s), str(row), str(d)) for d in range(4) for s, row in enumerate((0, 1, 1, 1, 2))]
                self.assertEqual(images, expected)


if __name__ == "__main__":
    unittest.main()
