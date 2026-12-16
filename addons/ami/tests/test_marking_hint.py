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
import marking_kinds  # noqa: E402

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
            for line in text.splitlines():
                m = LINE.match(line)
                if not m:
                    continue
                seen += 1
                key, idx, season, row, col = m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5))
                shift = 4 if season and v.snow else 0
                self.assertNotEqual((row - shift, col), (0, 4), f"{kind} {line}: 空のセルを指している")
                if key == "diagonal":
                    self.assertNotEqual((row - shift, col), marking_kinds.HINT, f"{kind} {line}: 斜めのキーが図を指している")
                if (row - shift, col) == marking_kinds.HINT:
                    self.assertEqual(row, 3 + shift, f"{kind} {line}: 雪の行のずらしが合わない")
                else:
                    self.assertIn((row - shift, col), pictured, f"{kind} {line}")
            self.assertGreater(seen, 0, kind)

    def test_empty_shapes_get_the_hint(self):
        # junction2（直線の物）は ns・ew・坂・斜めの形に絵が無く、図を指す。雪の絵を持たないので [1] も (3,0)
        text = ami_dat.marking_dat_text("ami_mark_x", "junction2")
        for want in ("image[ns][0]=ami_mark_x.3.0,", "image[ew][1]=ami_mark_x.3.0,", "imageup[12][0]=ami_mark_x.3.0,", "imageup2[6][1]=ami_mark_x.3.0,"):
            self.assertIn(want, text)
        # 雪の絵を持つ junction4_in の雪の [1] は 4 行下 (7,0)、夏の [0] は (3,0)
        text = ami_dat.marking_dat_text("ami_mark_x", "junction4_in")
        self.assertIn("image[ns][0]=ami_mark_x.3.0,", text)
        self.assertIn("image[ns][1]=ami_mark_x.7.0,", text)

    def test_elevated_ramp_front_pictures(self):
        """高架版のランプの表示は、手前の絵（#706。ランプ側の側壁）を奥の絵の 4 行下に持つ。雪の行は 8 行下"""
        for name in ("ami_mark_diverge_ramp_elev", "ami_mark_merge_ramp_elev"):
            text = ami_dat.marking_dat_text(name, name[len("ami_mark_"):-len("_elev")])
            back = dict(re.findall(r"^(image\S*?)=\S+?\.(\d+\.\d+),", text, re.M))
            front = dict(re.findall(r"^front(image\S*?)=\S+?\.(\d+\.\d+),", text, re.M))
            self.assertIn("image[s][1]", front)
            for key, cell in front.items():
                row, col = map(int, cell.split("."))
                self.assertEqual(back[key], f"{row - 4}.{col}", key)
            self.assertEqual(front["image[s][1]"].split(".")[0], str(int(front["image[s][0]"].split(".")[0]) + 8))

    def test_closed_roundabout_dead_end_is_blank(self):
        # 「腕なし」は外の 1 マス（行き止まりの形）が残るので、そこだけ図を出さず空にする（#716）。ほかの形と、ほかの種類は空にしない
        blank = {f"image[{d}][{s}]=-" for d in "nsew" for s in (0, 1)}
        for kind in marking_kinds.KINDS:
            lines = ami_dat.marking_dat_text("ami_mark_x", kind).splitlines()
            got = {line for line in lines if line.startswith(("image", "diagonal")) and line.endswith("=-")}
            self.assertEqual(got, blank if kind == "roundabout_closed" else set(), kind)


if __name__ == "__main__":
    unittest.main()
