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


if __name__ == "__main__":
    unittest.main()
