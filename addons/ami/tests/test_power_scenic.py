"""景観用の送電線（#1767）の dat の決まりを確かめる。

    python -X utf8 -m unittest discover -s tests
"""
import os
import sys
import unittest

_BLENDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")
sys.path.insert(0, _BLENDER)
import ami_dat  # noqa: E402
import catalog  # noqa: E402


def dat(text):
    return dict(line.split("=", 1) for line in text.replace("\r", "").split("\n") if "=" in line and not line.startswith("#"))


class PowerScenicDatTest(unittest.TestCase):
    def test_way_is_an_elevated_monorail_that_the_game_never_picks_over_a_real_one(self):
        for name in catalog.POWER_SCENIC:
            d = dat(ami_dat.power_scenic_dat_text(name))
            self.assertEqual((d["waytype"], d["system_type"], d["clip_below"], d["topspeed"]), ("monorail_track", "1", "0", "1"))

    def test_straight_tiles_are_wires_and_diagonals_use_the_corner_towers(self):
        d = dat(ami_dat.power_scenic_dat_text(next(iter(catalog.POWER_SCENIC))))
        cell = lambda key: d[key].split(",")[0].split(".", 1)[1]
        self.assertEqual((cell("image[ns][0]"), cell("image[ew][0]")), ("0.0", "0.1"))
        for corner in ("ne", "nw", "se", "sw"):
            self.assertEqual(cell(f"diagonal[{corner}][0]"), cell(f"image[{corner}][0]"))

    def test_tower_sign_stands_on_one_of_the_two_images_of_a_straight_tile(self):
        for name in catalog.POWER_SCENIC_TOWERS:
            d = dat(ami_dat.power_scenic_tower_dat_text(name))
            self.assertEqual(d["waytype"], "monorail_track")
            self.assertEqual([d[f"image[{i}]"] == "-" for i in range(4)], [False, True, False, True])


if __name__ == "__main__":
    unittest.main()
