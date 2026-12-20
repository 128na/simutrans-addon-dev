"""信号機のシートの点いた灯が、本体の夜に光る色（特殊色）になっているか（#891）。

CI はシートを描かないので、コミット済みの src/ami_sign_traffic_light.png を読む。灯の材質の special= かマスクの描画（sheetlib の
roadsign3d._render_special_mask）が壊れた絵を描き直してコミットすると、ここで落ちる。Pillow が無い環境では飛ばす。
"""
import os
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

SHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "ami_sign_traffic_light.png")
RED, YELLOW, GREEN = (255, 33, 29), (255, 255, 83), (1, 221, 1)
# 行（状態の組）ごとに点く色。黄の組では歩行者用は赤だけ
ROWS = ({RED, GREEN}, {RED, GREEN}, {RED, YELLOW}, {RED, YELLOW})


@unittest.skipIf(Image is None, "Pillow が無い")
class TrafficLightLampsTest(unittest.TestCase):
    def test_lit_lamps_use_special_colours(self):
        with Image.open(SHEET) as f:
            sheet = f.convert("RGB")
        cell = sheet.width // 8
        for g, expected in enumerate(ROWS):
            row = set()
            for k in range(8):
                box = sheet.crop((k * cell, g * cell, (k + 1) * cell, (g + 1) * cell))
                found = {c for _, c in box.getcolors(maxcolors=cell * cell)} & {RED, YELLOW, GREEN}
                # 番号 1（北の腕の柱 1 本）は灯器も歩行者用も裏を向くので、灯が見えない
                self.assertEqual(bool(found), k != 1, f"組 {g}・番号 {k} の点いた灯の特殊色の有無")
                self.assertLessEqual(found, expected, f"組 {g}・番号 {k}")
                row |= found
            self.assertEqual(row, expected, f"組 {g}")


if __name__ == "__main__":
    unittest.main()
