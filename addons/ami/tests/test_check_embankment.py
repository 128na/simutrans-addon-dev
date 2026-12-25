"""盛土の絵の形の検査（checks/check_embankment.py）が、崩した絵で指摘を出すことの確かめ（#1278）。"""
import os
import sys
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "checks"))
sys.path.insert(0, os.path.join(AMI, "blender"))
import check_embankment as C  # noqa: E402

KEY = "image[ns]"


class EmbankmentCellTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = next(o for o in C.read_dats(C.SRC) if o["name"] == "ami_embankment_front")
        cls.sheet, cls.r, cls.c = C.cell_of(cls.o["keys"][f"{KEY}[0]"])
        cls.rows = C.read_sheet(os.path.join(C.SRC, cls.sheet + ".png"), (cls.r + 1) * C.CELL)

    def errors(self, change):
        rows = self.rows.copy()
        change(rows[self.r * C.CELL:(self.r + 1) * C.CELL, self.c * C.CELL:(self.c + 1) * C.CELL])
        found = []
        self.assertEqual(C.check_cell(self.o, "front", KEY, 0, C.SRC, {self.sheet: rows}, {}, found), 1)
        return found

    def test_the_art_as_it_is_passes(self):
        self.assertEqual(self.errors(lambda cell: None), [])

    def test_broken_art_is_reported(self):
        def shift(cell):
            cell[:] = C.np.roll(cell, 8 * C.SCALE, axis=1)

        def erase_half(cell):
            cell[:, :C.CELL // 2] = C.TRANSPARENT

        def paint_outside(cell):
            cell[:8 * C.SCALE, :8 * C.SCALE] = (90, 90, 90)

        for change in (shift, erase_half, paint_outside):
            with self.subTest(change=change.__name__):
                self.assertIn("合わない", " ".join(self.errors(change)))


def load_sheet(name):
    path = os.path.join(C.SRC, name + ".png")
    return C.read_sheet(path, C.read_rows(path, 1)[1])


def cell_view(rows, r, c):
    return rows[r * C.CELL:(r + 1) * C.CELL, c * C.CELL:(c + 1) * C.CELL]


def painted_mask(cell):
    return (cell != C.np.array(C.TRANSPARENT, C.np.uint8)).any(axis=2)


@unittest.skipUnless(C.SCALE == 1, "継ぎ目と閉じた版の斜めの検査は pak128 だけ")
class EmbankmentRunTest(unittest.TestCase):
    """横向きの斜めを続けた並びの検査（check_run・check_far_curb。#1396）"""

    @classmethod
    def setUpClass(cls):
        cls.front = load_sheet("ami_embankment_front")
        cls.back = load_sheet("ami_embankment_back")

    def run_errors(self, change):
        rows = self.front.copy()
        change(cell_view(rows, 2, C.DIAG_CELLS["nw"]))
        found = []
        C.check_run("ami_embankment_front", "front", False, rows, found)
        return " ".join(found)

    def far_curb_errors(self, change):
        rows = self.front.copy()
        change(rows)
        found = []
        C.check_far_curb(rows, self.back, found)
        return " ".join(found)

    def test_the_art_as_it_is_passes(self):
        self.assertEqual(self.run_errors(lambda cell: None), "")
        self.assertEqual(self.far_curb_errors(lambda rows: None), "")

    def test_edge_shifted_by_one_px_is_reported(self):
        def down(cell):
            cell[:] = C.np.roll(cell, C.SCALE, axis=0)

        self.assertIn("下の縁に", self.run_errors(down))

    def test_line_shifted_by_one_px_is_reported(self):
        def inside(cell):   # 塗った範囲（縁）は変えず、中の絵だけを 1px 下げる
            on = painted_mask(cell)
            moved = C.np.roll(cell, C.SCALE, axis=0)
            on &= C.np.roll(on, C.SCALE, axis=0)
            cell[on] = moved[on]

        found = self.run_errors(inside)
        self.assertIn("横の線", found)
        self.assertNotIn("の縁に", found)

    def test_broken_far_curb_is_reported(self):
        def notch(rows):   # 手前の nw の敷石の先が、奥の縁石の行に掛かる絵（nw は並びで 32px 下・64px 右。#1396 の崩れ）
            cell = cell_view(rows, 2, C.DIAG_CELLS["nw"])
            strip_x = (C.np.arange(C.CELL) + 64) % 128
            cell[C.FAR_CURB_ROW - 32, strip_x < 12] = (20, 20, 20)

        self.assertIn("途切れている", self.far_curb_errors(notch))


@unittest.skipUnless(C.SCALE == 1, "継ぎ目と閉じた版の斜めの検査は pak128 だけ")
class EmbankmentClosedDiagonalTest(unittest.TestCase):
    """閉じた斜め用の版の、版自身の斜めのセル（check_diagonals の variant。#1396）"""

    @classmethod
    def setUpClass(cls):
        objs = {o["name"]: o for o in C.read_dats(C.SRC)}
        cls.objs = {side: objs[f"ami_embankment_{side}_closed"] for side in C.SIDES}
        cls.sheets = {n: load_sheet(n) for n in ("ami_embankment_front", "ami_embankment_front_closed", "ami_embankment_back_closed")}

    def errors(self, side, change):
        name = f"ami_embankment_{side}_closed"
        sheets = dict(self.sheets)
        sheets[name] = sheets[name].copy()
        change(sheets[name])
        found = []
        self.assertEqual(C.check_diagonals(self.objs[side], side, C.SRC, sheets, {}, found, variant=C.CLOSED_SUFFIX), 4)
        return " ".join(found)

    def test_the_art_as_it_is_passes(self):
        for side in C.SIDES:
            self.assertEqual(self.errors(side, lambda rows: None), "")

    def test_broken_shape_is_reported(self):
        def shift(rows):
            cell = cell_view(rows, 2, C.DIAG_CELLS["nw"])
            cell[:] = C.np.roll(cell, 8, axis=1)

        self.assertIn("合わない", self.errors("front", shift))

    def test_broken_color_is_reported(self):
        def green(rows):
            cell = cell_view(rows, 2, C.DIAG_CELLS["se"])
            cell[painted_mask(cell)] = (40, 160, 40)

        self.assertIn("コンクリート", self.errors("front", green))

    def test_snow_row_with_summer_art_is_reported(self):
        def summer(rows):
            for idx in ("nw", "se"):
                cell_view(rows, 2 + C.SNOW_ROWS, C.DIAG_CELLS[idx])[:] = cell_view(rows, 2, C.DIAG_CELLS[idx])

        self.assertIn("#1111", self.errors("front", summer))

    def test_top_edge_without_lift_is_reported(self):
        def trim(rows):   # 列ごとのいちばん上の 1 画素を消す（延ばしの無い絵）
            for idx in ("nw", "se"):
                cell = cell_view(rows, 2, C.DIAG_CELLS[idx])
                on = painted_mask(cell)
                cols = C.np.flatnonzero(on.any(axis=0))
                cell[C.np.argmax(on[:, cols], axis=0), cols] = C.TRANSPARENT

        found = self.errors("front", trim)
        self.assertEqual(found.count("#1049"), 2, found)

    def test_art_on_the_back_is_reported(self):
        def paint(rows):
            cell_view(rows, 2, C.DIAG_CELLS["nw"])[100:110, 100:110] = (90, 90, 90)

        self.assertIn("描く面が無い", self.errors("back", paint))


@unittest.skipUnless(C.SCALE == 1, "枠の向きの検査は pak128 だけ")
class EmbankmentFrameAxisTest(unittest.TestCase):
    """2 段の坂の法枠の向き（check_frame_axis。#1396）"""

    def test_screen_aligned_frame_is_reported(self):
        o = next(o for o in C.read_dats(C.SRC) if o["name"] == "ami_embankment_front")
        rows = load_sheet("ami_embankment_front")
        for key in ("imageup2[12]", "imageup2[9]"):
            with self.subTest(key=key):
                sheet, r, c = C.cell_of(o["keys"][f"{key}[0]"])
                broken = rows.copy()
                cell = cell_view(broken, r, c)
                on = painted_mask(cell)
                grid = C.np.zeros_like(on)
                grid[::8, :] = grid[:, ::8] = True
                cell[on] = (110, 110, 110)
                cell[on & grid] = (140, 140, 140)
                found = []
                C.check_cell(o, "front", key, 0, C.SRC, {sheet: broken}, {}, found)
                self.assertIn("45 度", " ".join(found))


if __name__ == "__main__":
    unittest.main()
