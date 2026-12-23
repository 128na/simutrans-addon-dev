"""路面表示（ami_mark_*）の dat が、絵の無い形・坂を「ここには置かない」の図（marking_kinds.HINT）へ向けることを守る（#677）。Blender は使わない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は ami_dat の実装から導かず、セルの行・列で直に書く（夏 (3,0)、雪のある種類の [1] は 4 行下の (7,0)）。
"""
import os
import re
import sys
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
import ami_dat  # noqa: E402
import catalog  # noqa: E402
import marking_kinds  # noqa: E402

# 斜めの道にも図を出す種類（#1181）。HINT_DIAGONAL_KINDS から引かずに直で書く
HINT_DIAGONAL = ("rotary_corner", "rotary_bus", "rotary_taxi")

LINE = re.compile(r"^(image|imageup|imageup2|diagonal)(\[[^\]]+\])\[(\d)\]=\S+\.(\d+)\.(\d+),")


class MarkingHintTest(unittest.TestCase):
    def test_hint_cell_is_free(self):
        self.assertEqual(marking_kinds.HINT, (3, 0))
        used = {(row, col) for _k, _i, row, col in ami_dat.IMAGES}
        self.assertNotIn(marking_kinds.HINT, used)  # 形のセルと重ならない
        for kind, v in marking_kinds.KINDS.items():
            self.assertNotIn(v.cursor, (marking_kinds.HINT, (0, 0)), kind)

    def test_every_key_points_at_a_picture_or_the_hint(self):
        for kind, v in marking_kinds.KINDS.items():
            pictured = set(v.cells) - {marking_kinds.HINT}
            text = ami_dat.marking_dat_text("ami_mark_x", kind)
            seen = 0
            diagonals = 0
            for line in text.splitlines():
                m = LINE.match(line)
                if not m:
                    continue
                seen += 1
                key, idx, season, row, col = m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5))
                shift = 4 if season and v.snow else 0
                self.assertNotEqual((row - shift, col), (0, 4), f"{kind} {line}: 空のセルを指している")
                if key == "diagonal":
                    diagonals += 1
                    if kind in HINT_DIAGONAL:
                        self.assertEqual((row - shift, col), marking_kinds.HINT, f"{kind} {line}: 斜めのキーが図を指していない")
                    else:
                        self.assertNotEqual((row - shift, col), marking_kinds.HINT, f"{kind} {line}: 斜めのキーが図を指している")
                if (row - shift, col) == marking_kinds.HINT:
                    self.assertEqual(row, 3 + shift, f"{kind} {line}: 雪の行のずらしが合わない")
                else:
                    self.assertIn((row - shift, col), pictured, f"{kind} {line}")
            self.assertGreater(seen, 0, kind)
            if kind in HINT_DIAGONAL:
                self.assertEqual(diagonals, 12, f"{kind}: diagonal の行が足りない（無いと本体が曲がりの絵を使う）")

    def test_empty_shapes_get_the_hint(self):
        # junction2（直線の物）は ns・ew・坂・斜めの形に絵が無く、図を指す。雪の絵を持たないので [1] も (3,0)
        text = ami_dat.marking_dat_text("ami_mark_x", "junction2")
        for want in ("image[ns][0]=ami_mark_x.3.0,", "image[ew][1]=ami_mark_x.3.0,", "imageup[12][0]=ami_mark_x.3.0,", "imageup2[6][1]=ami_mark_x.3.0,"):
            self.assertIn(want, text)
        # 雪の絵を持つ junction4_in の雪の [1] は 4 行下 (7,0)、夏の [0] は (3,0)
        text = ami_dat.marking_dat_text("ami_mark_x", "junction4_in")
        self.assertIn("image[ns][0]=ami_mark_x.3.0,", text)
        self.assertIn("image[ns][1]=ami_mark_x.7.0,", text)

    def test_junction6_in_out_snow_rows_use_summer_cells(self):
        # junction6_in・out は雪の絵を別に持たない（#916）。雪の [1] は夏と同じセルを指す
        for kind in ("junction6_in", "junction6_out"):
            text = ami_dat.marking_dat_text("ami_mark_x", kind)
            self.assertIn("image[ns][1]=ami_mark_x.3.0,", text)
            self.assertIn("image[s][1]=ami_mark_x.0.5,", text)

    def test_elevated_ramp_front_pictures(self):
        """高架版のランプの表示は、手前の絵（#706。ランプ側の側壁）を奥の絵の 4 行下に持つ。雪の行は 8 行下"""
        for name in catalog.MARKINGS_ELEV:
            text = ami_dat.marking_dat_text(name, name[len("ami_mark_"):])
            back = dict(re.findall(r"^(image\S*?)=\S+?\.(\d+\.\d+),", text, re.M))
            front = dict(re.findall(r"^front(image\S*?)=\S+?\.(\d+\.\d+),", text, re.M))
            self.assertTrue(front, name)
            for key, cell in front.items():
                row, col = map(int, cell.split("."))
                self.assertEqual(back[key], f"{row - 4}.{col}", key)
            for key, cell in front.items():  # 雪の絵（[1]）は夏の絵（[0]）の 8 行下
                if key.endswith("[1]") and key[:-3] + "[0]" in front:
                    self.assertEqual(int(cell.split(".")[0]), int(front[key[:-3] + "[0]"].split(".")[0]) + 8, key)

    def test_no_kind_leaves_a_picture_blank(self):
        # 絵の無い形は全種類が図（HINT）を指す。空（-）にする種類は無い（#716 の「腕なし」の行き止まりの空は、#794 で腕なしの物ごと無くした）
        for kind in marking_kinds.KINDS:
            lines = ami_dat.marking_dat_text("ami_mark_x", kind).splitlines()
            self.assertEqual([x for x in lines if x.startswith(("image", "diagonal")) and x.endswith("=-")], [], kind)

if __name__ == "__main__":
    unittest.main()
