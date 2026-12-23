"""信号機のシートの点いた灯が、本体の夜に光る色（特殊色）になっているか（#891）。

CI はシートを描かないので、コミット済みの src/ami_sign_traffic_light.png と右側通行用の …_rhd.png（#890）を読む。灯の材質の special= かマスクの描画（sheetlib の
roadsign3d._render_special_mask）が壊れた絵を描き直してコミットすると、ここで落ちる。Pillow が無い環境では飛ばす。
"""
import os
import unittest

try:
    from PIL import Image, ImageChops
except ImportError:
    Image = None

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
# シート → 灯がどれも裏を向いて見えない番号（左側通行用は北の腕の柱 1 本、右側通行用は西の腕の柱 1 本）
SHEETS = {"ami_sign_traffic_light.png": 1, "ami_sign_traffic_light_rhd.png": 3}
RED, YELLOW, GREEN = (255, 33, 29), (255, 255, 83), (1, 221, 1)
# 行（状態の組）ごとに点く色。黄の組では歩行者用は赤だけ
ROWS = ({RED, GREEN}, {RED, GREEN}, {RED, YELLOW}, {RED, YELLOW})
# 4・6 車線向け（#1144）: シート → 灯のある番号 → 組 0〜3（東西が青・南北が青・東西が黄・南北が黄）で点いて見える色。
# 番号 1 は南北の道、2 は東西の道の灯。nw の 1 は灯器と歩行者用、nw の 2 は歩行者用だけ、se の 2 は灯器だけがこちらを向く（se の 1 はどれも裏）。
# 6 は左折の合流のマス用の 1 本（#1167）で、nw は 2 と同じ柱、se は 1 と同じ柱。
# t_se・t_nw は T 字の突き当たりの柱（#1167。歩行者用なし）。t_se の 6・1 はどれも裏、t_nw の 0 は東を向く灯器（東西の道）、7 は南を向く灯器（南北の道）
MAST_LAMPS = {
    "mast_nw": {1: ({RED, GREEN}, {GREEN, RED}, {RED}, {YELLOW, RED}), 2: ({RED}, {GREEN}, {RED}, {RED}), 6: ({RED}, {GREEN}, {RED}, {RED})},
    "mast_se": {1: (set(),) * 4, 2: ({GREEN}, {RED}, {YELLOW}, {RED}), 6: (set(),) * 4},
    "mast_t_se": {6: (set(),) * 4, 1: (set(),) * 4},
    "mast_t_nw": {0: ({GREEN}, {RED}, {YELLOW}, {RED}), 7: ({RED}, {GREEN}, {RED}, {YELLOW})},
    "stop": {},
}
# T 字の突き当たりの柱: シート → 番号 → 組 0 のセルで描いた範囲（左・上・右・下）
TEE_BOXES = {"mast_t_se": {6: (86, 96, 132, 158), 1: (84, 51, 132, 102)}, "mast_t_nw": {0: (124, 96, 172, 158), 7: (124, 52, 170, 102)}}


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

    def test_multilane_lights(self):
        # 出口の柱の灯は、車より後に描く 1・2・6 だけ（灯器が車に隠れない）。nw は奥の 0・3・7 に柱の根元だけ、柱の無い物は 32 枚とも空
        clear = (231, 255, 255)
        for name, lamps in MAST_LAMPS.items():
            back = {0, 3, 7} if name == "mast_nw" else set()
            with Image.open(os.path.join(SRC, f"ami_sign_traffic_light_{name}.png")) as f:
                sheet = f.convert("RGB")
            cell = sheet.width // 8
            for g in range(len(ROWS)):
                for k in range(8):
                    box = sheet.crop((k * cell, g * cell, (k + 1) * cell, (g + 1) * cell))
                    colours = {c for _, c in box.getcolors(maxcolors=cell * cell)}
                    with self.subTest(sheet=name, g=g, k=k):
                        self.assertEqual(colours != {clear}, k in back | lamps.keys())
                        self.assertEqual(colours & {RED, YELLOW, GREEN}, lamps[k][g] if k in lamps else set())
                        if name in ("mast_nw", "mast_se") and k in (1, 2):  # 本体のずらしを打ち消すので、番号 1 はセルの左、2 は右に寄る
                            left, _, right, _ = ImageChops.difference(box, Image.new("RGB", box.size, clear)).getbbox()
                            self.assertEqual((left + right) / 2 < cell / 2, k == 1, (left, right))

    def test_tee_pole_positions(self):
        # 角とずらしの打ち消しが変わっても点く色は同じ（t_se は灯も見えない）ので、セルの中の描いた範囲で確かめる（#1167 の絵の値。許す幅 4px）
        for name, boxes in TEE_BOXES.items():
            with Image.open(os.path.join(SRC, f"ami_sign_traffic_light_{name}.png")) as f:
                sheet = f.convert("RGB")
            cell = sheet.width // 8
            blank = Image.new("RGB", (cell, cell), (231, 255, 255))
            for k, expected in boxes.items():
                found = ImageChops.difference(sheet.crop((k * cell, 0, (k + 1) * cell, cell)), blank).getbbox()
                with self.subTest(sheet=name, k=k):
                    self.assertTrue(all(abs(a - b) <= 4 for a, b in zip(found, expected)), (found, expected))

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
