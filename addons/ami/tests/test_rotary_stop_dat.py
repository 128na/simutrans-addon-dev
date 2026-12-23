"""駅前ロータリーの停留所（#1181）の dat の配置の割り当て。"""
import unittest
from pathlib import Path

import dat_check

SRC = Path(__file__).resolve().parents[1] / "src"


class RotaryStopDatTest(unittest.TestCase):
    def test_layouts_and_values(self):
        for family in ("bus", "taxi"):
            name = f"ami_stop_rotary_{family}"
            with self.subTest(name=name):
                lines = (SRC / f"{name}.dat").read_text(encoding="utf-8").splitlines()
                dat = {k.lower(): v for k, v in (line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))}
                for key, value in (("dims", "1,1,48"), ("level", "2"), ("intro_year", "1950"), ("enables_pax", "1"), ("enables_post", "1")):
                    self.assertEqual(dat[key], value, key)
                for layout in range(48):
                    image = dat[f"backimage[{layout}][0][0][0][0][0]"]
                    if layout >= 16:
                        self.assertEqual(image, "-", layout)
                    else:  # 偶数が南北（列 2）、奇数が東西（列 3）
                        self.assertIn(f"{name}.0.{2 + layout % 2}", image, layout)


if __name__ == "__main__":
    unittest.main()
