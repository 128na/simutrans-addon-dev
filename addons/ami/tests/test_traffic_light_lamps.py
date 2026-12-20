"""信号機のシートの点いた灯が、本体の夜に光る色（特殊色）になっているか（#891）。

CI はシートを描かないので、コミット済みの src/ami_sign_traffic_light.png と右側通行用の …_rhd.png（#890）を読む。灯の材質の special= かマスクの描画（sheetlib の
roadsign3d._render_special_mask）が壊れた絵を描き直してコミットすると、ここで落ちる。Pillow が無い環境では飛ばす。
"""
import os
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
# シート → 灯がどれも裏を向いて見えない番号（左側通行用は北の腕の柱 1 本、右側通行用は西の腕の柱 1 本）
SHEETS = {"ami_sign_traffic_light.png": 1, "ami_sign_traffic_light_rhd.png": 3}
RED, YELLOW, GREEN = (255, 33, 29), (255, 255, 83), (1, 221, 1)
# 行（状態の組）ごとに点く色。黄の組では歩行者用は赤だけ
ROWS = ({RED, GREEN}, {RED, GREEN}, {RED, YELLOW}, {RED, YELLOW})


@unittest.skipIf(Image is None, "Pillow が無い")
class TrafficLightLampsTest(unittest.TestCase):
    def test_lit_lamps_use_special_colours(self):
        for name, hidden in SHEETS.items():
            with self.subTest(sheet=name):
                self._check(os.path.join(SRC, name), hidden)

    def test_lamp_order_is_mirrored(self):
        # 赤は道の中心の側。番号 0（南の腕）の灯器で、左側通行用は赤が青より右、右側通行用は左
        for name, red_is_right in (("ami_sign_traffic_light.png", True), ("ami_sign_traffic_light_rhd.png", False)):
            with self.subTest(sheet=name):
                with Image.open(os.path.join(SRC, name)) as f:
                    sheet = f.convert("RGB")
                cell = sheet.width // 8
                self.assertEqual(self._head_x(sheet, cell, 0, RED) > self._head_x(sheet, cell, 1, GREEN), red_is_right)

    def _head_x(self, sheet, cell, row, colour):
        """行 row・番号 0 のセルで、colour のいちばん上の画素の x（灯器は歩行者用より上にある）"""
        box = sheet.crop((0, row * cell, cell, (row + 1) * cell))
        return min((y, x) for y in range(cell) for x in range(cell) if box.getpixel((x, y)) == colour)[1]

    def _check(self, path, hidden):
        with Image.open(path) as f:
            sheet = f.convert("RGB")
        cell = sheet.width // 8
        for g, expected in enumerate(ROWS):
            row = set()
            for k in range(8):
                box = sheet.crop((k * cell, g * cell, (k + 1) * cell, (g + 1) * cell))
                found = {c for _, c in box.getcolors(maxcolors=cell * cell)} & {RED, YELLOW, GREEN}
                self.assertEqual(bool(found), k != hidden, f"組 {g}・番号 {k} の点いた灯の特殊色の有無")
                self.assertLessEqual(found, expected, f"組 {g}・番号 {k}")
                row |= found
            self.assertEqual(row, expected, f"組 {g}")


if __name__ == "__main__":
    unittest.main()
