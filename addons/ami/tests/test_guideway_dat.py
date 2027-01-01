"""新交通（ami_guideway_*。#1702）が専用の pak で配布に入ることと、高架駅（#1703）の前提を確かめる"""
import ast
import os
import sys
import unittest
from unittest import mock

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pack"))
sys.path.insert(0, os.path.join(ROOT, "blender"))

import build  # noqa: E402
import release  # noqa: E402
import release_check  # noqa: E402

NAMES = ("ami_guideway_way", "ami_guideway_nopillar", "ami_guideway_ground", "ami_guideway_bridge", "ami_guideway_tunnel", "ami_guideway_car", "ami_guideway_station",
         "ami_guideway_signal", "ami_guideway_footbridge", "ami_guideway_footbridge_stairs_right", "ami_guideway_footbridge_stairs_left")


class GuidewayDatTest(unittest.TestCase):
    def test_only_its_own_pak(self):
        for name in NAMES:
            self.assertEqual([p for p in build.KINDS if build.belongs(p, name)], ["ami_guideway.pak"], name)
            self.assertFalse(build.belongs("ami.pak", name), name)

    def test_release_takes_it(self):
        self.assertNotIn("ami_guideway.pak", build.UNRELEASED)
        self.assertIn("ami_guideway", release.KINDS)
        self.assertIn("ami_guideway", release_check.MAIN)

    def test_release_stops_on_unreleased_pak(self):
        # UNRELEASED に入れた pak を --paks に並べると止まる（次の新しい pak を外すときの仕組み）
        with mock.patch.object(release, "UNRELEASED", ("ami_guideway.pak",)), self.assertRaises(SystemExit) as e:
            release.main(["--version", "selftest", "--paks", "ami_guideway"])
        self.assertIn("配らない pak", str(e.exception.code))

    def test_straight_and_end_have_no_front(self):
        for name in (*NAMES[:2], "ami_guideway_ground"):  # 軌道の 3 物
            with open(os.path.join(ROOT, "src", name + ".dat"), encoding="utf8") as f:
                keys = [line.split("=")[0] for line in f if line.startswith("front")]
            self.assertTrue(keys, name)
            for key in ("[ns]", "[ew]", "[s]", "[e]", "[n]", "[w]"):
                self.assertFalse([k for k in keys if k.startswith("frontimage" + key)], (name, key))

    def test_snow_keys_match_summer(self):
        for folder, names in (("src", (*NAMES[:2], "ami_guideway_ground")),):
            for name in names:
                with open(os.path.join(ROOT, folder, name + ".dat"), encoding="utf8") as f:
                    pairs = dict(line.strip().split("=", 1) for line in f if "][" in line and "=" in line)
                summer = {k[:-3]: v for k, v in pairs.items() if k.endswith("[0]")}
                snow = {k[:-3]: v for k, v in pairs.items() if k.endswith("[1]")}
                self.assertTrue(summer, (folder, name))
                self.assertEqual(set(summer), set(snow), (folder, name))
                for key, value in summer.items():
                    sheet, row, rest = value.split(".", 2)
                    self.assertEqual(snow[key], f"{sheet}.{int(row) + 2}.{rest}", (folder, name, key))

    def test_signal_dat(self):
        # image[向き + 状態 * 4]（向きは北・南・西・東、状態 0 が停止）= シートの行が状態、列が向き
        with open(os.path.join(ROOT, "src", "ami_guideway_signal.dat"), encoding="utf8") as f:
            lines = f.read().splitlines()
        for line in ("obj=roadsign", "waytype=monorail_track", "is_signal=1", "offset_left=0"):
            self.assertIn(line, lines)
        want = [f"image[{s * 4 + d}]=ami_guideway_signal.{s}.{d},-64,-64" for s in range(2) for d in range(4)]
        self.assertEqual([x for x in lines if x.startswith("image[")], want)
        # 階段状の斜めは diagonal[状態 * 8 + 曲がり * 2 + 向き]。シートの 4・5 行目（frontdiagonal は 6・7 行目）
        for key, row, cols in (("frontimage", 2, 4), ("diagonal", 4, 8), ("frontdiagonal", 6, 8)):
            want = [f"{key}[{s * cols + d}]=ami_guideway_signal.{s + row}.{d},-64,-64" for s in range(2) for d in range(cols)]
            self.assertEqual([x for x in lines if x.startswith(key + "[")], want)

    def test_signal_sheet(self):
        # image・diagonal はどの向きも柱の絵（両方向の信号は frontimage を使わない。#2159）。
        # frontimage・frontdiagonal は、手前の向きだけ柱の絵で、奥の向きは 1 画素
        sheet = Image.open(os.path.join(ROOT, "src", "ami_guideway_signal.png")).convert("RGB")
        size = sheet.width // 8
        clear = sheet.getpixel((size - 1, size - 1))

        def dots(row, col):
            cell = sheet.crop((col * size, row * size, (col + 1) * size, (row + 1) * size))
            return sum(n for n, colour in cell.getcolors(size * size) if colour != clear)

        for state in range(2):
            for back, front, cols, near in ((0, 2, 4, (1, 2)), (4, 6, 8, (3, 5))):
                for col in range(cols):
                    self.assertGreater(dots(state + back, col), 20, (state + back, col))
                    want = dots(state + back, col) if col in near else 1
                    self.assertEqual(dots(state + front, col), want, (state + front, col))

    def test_switch_images(self):
        # 分岐の絵の番号（docs/reference/way-switch-images.md の 9.2）。列は「1」が 25〜29、「2」が 30〜34（並びは nse・new・nsw・sew・nsew）
        want = {f"[{n}{k}]": 20 + 5 * k + i for k in (1, 2) for i, n in enumerate(("nse", "new", "nsw", "sew", "nsew"))}
        for name in (*NAMES[:2], "ami_guideway_ground"):
            with open(os.path.join(ROOT, "src", name + ".dat"), encoding="utf8") as f:
                values = dict(line.rstrip("\n").split("=", 1) for line in f if "=" in line)
            for key, col in want.items():
                self.assertEqual(values[f"image{key}[0]"].split(",")[0], f"{name}.0.{col}", (name, key))

    def test_switch_columns_draw_their_side(self):
        # 列ごとの (元の T 字・十字の列, 斜めに入る側・組)。向きを入れ替えると、列車が通る側と逆の絵になる
        with open(os.path.join(ROOT, "blender", "guideway.py"), encoding="utf8") as f:
            node = next(n for n in ast.parse(f.read()).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SWITCH_COLS")
        self.assertEqual(ast.literal_eval(node.value),
                         {25: (18, "e"), 26: (20, "w"), 27: (19, "e"), 28: (21, "w"), 29: (22, 1),
                          30: (18, "w"), 31: (20, "e"), 32: (19, "w"), 33: (21, "e"), 34: (22, 2)})

    def test_station_cells(self):
        # 行 = 2 × 季節 + 奥か手前、列 = layout（guideway_station.py のシート）
        with open(os.path.join(ROOT, "src", "ami_guideway_station.dat"), encoding="utf8") as f:
            values = dict(line.rstrip("\n").split("=", 1) for line in f if "=" in line)
        self.assertEqual(values["dims"], "1,1,8")
        for key, cell in (("backimage[3][0][0][0][0][0]", ".0.3,"), ("frontimage[3][0][0][0][0][0]", ".1.3,"),
                          ("backimage[3][0][0][0][0][1]", ".2.3,"), ("frontimage[3][0][0][0][0][1]", ".3.3,")):
            self.assertIn(cell, values[key], key)

    def test_footbridge_cells(self):
        # 行 = 2 × 季節 + 奥か手前。橋も階段も、列 = 道の向き（layout の bit0）+ 2 × 側（bit3。橋は寄せる向き）
        for name, layout, column in (("", 0, 0), ("", 1, 1), ("", 8, 2), ("", 9, 3), ("_stairs_right", 0, 0), ("_stairs_right", 1, 1),
                                     ("_stairs_right", 8, 2), ("_stairs_left", 9, 3)):
            with open(os.path.join(ROOT, "src", f"ami_guideway_footbridge{name}.dat"), encoding="utf8") as f:
                values = dict(line.rstrip("\n").split("=", 1) for line in f if "=" in line)
            self.assertEqual(values["dims"], "1,1,16")
            for key, season, row in (("backimage", 0, 0), ("frontimage", 0, 1), ("backimage", 1, 2), ("frontimage", 1, 3)):
                self.assertIn(f".{row}.{column},", values[f"{key}[{layout}][0][0][0][0][{season}]"], (name, layout, key))

    def test_footbridge_side_matches_stairs(self):
        # 地面の陰（黒の半透明）の重心が道に沿う向きのどちら側かで見る。橋は側（列 c と c^2）で反対へ寄る
        # 階段の陰は踊り場の下が主に見える。右も左も、階段の列 c は側が反対の橋（列 c^2）の端に踊り場が当たる（建てた直後の階段の側は橋の反対。#1818）
        import numpy as np
        from PIL import Image

        def sides(name, across=False):
            sheet = np.array(Image.open(os.path.join(ROOT, "src", f"{name}.png")).convert("RGBA"))
            out = []
            for column in range(4):
                cell = sheet[0:256, column * 256:(column + 1) * 256]
                # 陰は縁をぼかすので、黒で半透明の画素の全部を数える
                rows, cols = np.nonzero((cell[..., :3] == 0).all(axis=2) & (cell[..., 3] > 0) & (cell[..., 3] < 255))
                dx, dy = cols.mean() + 0.5 - 128, rows.mean() + 0.5 - 159
                along = -(dx + 2 * dy) if column % 2 else dx - 2 * dy
                out.append(np.sign((dx - 2 * dy if column % 2 else dx + 2 * dy) if across else along))
            return out

        deck, right, left = (sides(name) for name in NAMES[-3:])
        self.assertEqual([deck[c ^ 2] for c in range(4)], [-x for x in deck])
        self.assertEqual(right, [deck[c ^ 2] for c in range(4)])
        self.assertEqual(left, right)
        # 道に直角の向き（道のどちらの側へ寄るか）は右と左で逆。そろって反転すると、置く歩道の表（player-guide.md）が丸ごと逆になる
        self.assertEqual(sides(NAMES[-2], across=True), [-1, 1, 1, -1])
        self.assertEqual(sides(NAMES[-1], across=True), [1, -1, -1, 1])

    def test_footbridge_blocks_elevated_ways(self):
        # 建物の高さは奥の絵の上端で決まる。3 段（上端がセルの y16 以下）より低いと、2 段の高架を橋の中に通せる
        from PIL import Image
        for name in NAMES[-3:]:
            sheet = Image.open(os.path.join(ROOT, "src", f"{name}.png")).convert("RGBA")
            tops = []
            for column in range(4):
                cell = sheet.crop((column * 256, 0, (column + 1) * 256, 256))
                tops.append(min(y for y in range(256) for x in range(256) if cell.getpixel((x, y))[3] > 0))
            self.assertLessEqual(min(tops) - 64, 16, name)


if __name__ == "__main__":
    unittest.main()
