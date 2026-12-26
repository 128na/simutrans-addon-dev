"""歩道・広場の小物（#1456）の dat の値と絵の割り当て。"""
import unittest
from pathlib import Path

ADDON = Path(__file__).resolve().parents[1]
COSTS = {"clock": "20", "bench": "10", "board": "10"}


def read(folder, name):
    lines = (ADDON / folder / f"{name}.dat").read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


class PlazaItemDatTest(unittest.TestCase):
    def test_values(self):
        for folder in ("src", "src256"):
            for kind, cost in COSTS.items():
                name = f"ami_sign_plaza_{kind}"
                with self.subTest(folder=folder, name=name):
                    dat = read(folder, name)
                    for key, value in (("obj", "roadsign"), ("waytype", "water"), ("cost", cost), ("intro_year", "1900"),
                                       ("free_route", "1"), ("no_foreground", "1"), ("offset_left", "0")):
                        self.assertEqual(dat[key], value, key)
                    # 絵は道の向き n・s・w・e の 4 枚だけ（5 枚以上だと本体が信号機として扱う）
                    images = {k: v.split(",")[0] for k, v in dat.items() if k.startswith("image[")}
                    self.assertEqual(images, {f"image[{i}]": f"{name}.0.{i}" for i in range(4)})


if __name__ == "__main__":
    unittest.main()
