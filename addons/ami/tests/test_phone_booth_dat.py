"""丹頂形の電話ボックス（#2203）の dat の値と絵の割り当て。"""
import unittest
from pathlib import Path

ADDON = Path(__file__).resolve().parents[1]


def read(name):
    lines = (ADDON / "src" / f"{name}.dat").read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


class PhoneBoothDatTest(unittest.TestCase):
    def test_walk_changes_sides_and_puts_far_side_in_front_layer(self):
        name = "ami_sign_phone_booth"
        dat = read(name)
        for key, value in (("obj", "roadsign"), ("waytype", "water"), ("intro_year", "1954"), ("free_route", "1"), ("offset_left", "0")):
            self.assertEqual(dat[key], value, key)
        self.assertNotIn("no_foreground", dat)  # あると frontimage が使われない
        # 番号 0・3（西・北の側）は frontimage、1・2（東・南の側）は image
        for i in range(4):
            shown, hidden = (f"frontimage[{i}]", f"image[{i}]") if i in (0, 3) else (f"image[{i}]", f"frontimage[{i}]")
            self.assertEqual(dat[shown].split(",")[0], f"{name}.0.{i}", shown)
            self.assertEqual(dat[hidden], "-", hidden)

    def test_road_has_no_flag_that_changes_traffic(self):
        for side in ("back", "front"):
            name = f"ami_sign_phone_booth_road_{side}"
            with self.subTest(name=name):
                dat = read(name)
                for key, value in (("obj", "roadsign"), ("waytype", "road"), ("intro_year", "1954"), ("no_foreground", "1"),
                                   ("offset_left", "0")):
                    self.assertEqual(dat[key], value, key)
                for key in ("single_way", "free_route", "is_private", "end_of_choose", "min_speed", "is_signal"):
                    self.assertNotIn(key, dat, key)
                # 5 枚以上だと本体が信号機として扱う
                images = {k: v.split(",")[0] for k, v in dat.items() if "image[" in k}
                self.assertEqual(images, {f"image[{i}]": f"{name}.0.{i}" for i in range(4)})


if __name__ == "__main__":
    unittest.main()
