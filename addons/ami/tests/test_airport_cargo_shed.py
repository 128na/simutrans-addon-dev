"""貨物上屋（#2020）の dat の値: 貨物だけを受け付け、level 4・向き 4。ほかの地方空港の建物は旅客と郵便のまま。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import ami_dat  # noqa: E402
import catalog  # noqa: E402

SHED = "ami_airport_cargo_shed"


def keys(name):
    return dict(line.split("=", 1) for line in ami_dat.airport_terminal_dat_text(name).splitlines() if "=" in line and not line.startswith(("#", "backimage")))


class CargoShedDatTest(unittest.TestCase):
    def test_shed_takes_freight_only(self):
        d = keys(SHED)
        self.assertEqual((d.get("type"), d.get("waytype"), d.get("level"), d.get("dims"), d.get("enables_ware")), ("extension", "air", "4", "1,1,4", "1"))
        self.assertNotIn("enables_pax", d)
        self.assertNotIn("enables_post", d)

    def test_other_airport_buildings_take_no_freight(self):
        for name in catalog.AIRPORT_TERMINALS:
            if name == SHED:
                continue
            with self.subTest(name=name):
                d = keys(name)
                self.assertEqual((d.get("enables_pax"), d.get("enables_post")), ("1", "1"))
                self.assertNotIn("enables_ware", d)


if __name__ == "__main__":
    unittest.main()
