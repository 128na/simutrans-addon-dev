"""歩道・広場の小物のシートの夜に光る色が、縮小で白い塊にならない置き方になっているか（#1498）。

縮小では区画に特殊色が 1 画素でもあると区画の全部がその色になる（docs/reference/pak-image-color.md）。白（light_white）は文字盤の中だけ、
現在地の赤は普通の色にする。CI はシートを描かないので、コミット済みの src/ の PNG を読む。Pillow が無い環境では飛ばす。
"""
import os
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LIGHT_WHITE, LIGHT_RED = (227, 227, 255), (255, 33, 29)
FACE_MAX = 18  # 文字盤の白の幅・高さの上限（シートの px。128 の画面の 9px）


@unittest.skipIf(Image is None, "Pillow が無い")
class PlazaSheetColorTest(unittest.TestCase):
    def cells(self, kind):
        with Image.open(os.path.join(SRC, f"ami_sign_plaza_{kind}.png")) as f:
            sheet = f.convert("RGB")
        cell = sheet.width // 5
        return [sheet.crop((c * cell, 0, (c + 1) * cell, cell)) for c in range(4)]

    @staticmethod
    def where(im, color):
        px = im.load()
        return [(x, y) for y in range(im.height) for x in range(im.width) if px[x, y] == color]

    def test_no_red_light(self):
        for kind in ("clock", "board"):
            for c, im in enumerate(self.cells(kind)):
                with self.subTest(kind=kind, cell=c):
                    self.assertEqual(self.where(im, LIGHT_RED), [])

    def test_white_light_stays_in_clock_face(self):
        for c, im in enumerate(self.cells("board")):
            with self.subTest(kind="board", cell=c):
                self.assertEqual(self.where(im, LIGHT_WHITE), [])
        for c, im in enumerate(self.cells("clock")):
            with self.subTest(kind="clock", cell=c):
                px = self.where(im, LIGHT_WHITE)
                self.assertTrue(px)
                for axis in (0, 1):
                    self.assertLessEqual(max(p[axis] for p in px) - min(p[axis] for p in px) + 1, FACE_MAX)


if __name__ == "__main__":
    unittest.main()
