"""丹頂形の電話ボックス（#2203）の dat の値と絵の割り当て。"""
import unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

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
                for key, value in (("obj", "roadsign"), ("waytype", "road"), ("intro_year", "1954"), ("offset_left", "0")):
                    self.assertEqual(dat[key], value, key)
                # 奥の箱は車の下に 1 つ。手前の箱は車の上に出すので no_foreground を付けない（#2222）
                self.assertEqual(dat.get("no_foreground"), "1" if side == "back" else None)
                for key in ("single_way", "free_route", "is_private", "end_of_choose", "min_speed", "is_signal"):
                    self.assertNotIn(key, dat, key)
                # 5 枚以上だと本体が信号機として扱う
                images = {k: v.split(",")[0] for k, v in dat.items() if "image[" in k}
                self.assertEqual(images, {f"image[{i}]": f"{name}.0.{i}" for i in range(4)})

    @unittest.skipIf(Image is None, "Pillow が無い")
    def test_sheet_columns_stand_on_expected_sides(self):
        """列ごとの赤い屋根の位置。西・北は画面の奥（上）、東・南は手前（下）。西・南は左、北・東は右"""
        roof = (216, 40, 32)
        for suffix, sides in (("", "wesn"), ("_road_back", "wwnn"), ("_road_front", "eess")):
            with Image.open(ADDON / "src" / f"ami_sign_phone_booth{suffix}.png") as f:
                sheet = f.convert("RGB")
            n = sheet.width // 5
            for c, side in enumerate(sides):
                with self.subTest(name=suffix, column=c):
                    px = sheet.crop((c * n, 0, (c + 1) * n, n)).load()
                    points = [(x, y) for y in range(n) for x in range(n) if px[x, y] == roof]
                    self.assertTrue(points)
                    x, y = (sum(p[i] for p in points) / len(points) for i in (0, 1))
                    self.assertEqual(x < n / 2, side in "ws", x)
                    self.assertEqual(y < n * 0.47, side in "wn", y)


if __name__ == "__main__":
    unittest.main()
