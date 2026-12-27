"""料金所のシート（#1245）の確かめ。Blender は使わず、描き終えた src/ の絵を調べる。

屋根の下の淡い光（#4D4D4D の半透明）は奥の絵だけに置く。手前の絵は車両の後に描かれるので、そこに置くと通る車両の上にも光が重なる。
check.sh が流す。
"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAMES = [f"ami_tollgate_{b}_{lanes}" for b in ("staffed", "etc") for lanes in ("opposite", "same", "same_reverse")]
CELL = 256
POOL = (0x4D, 0x4D, 0x4D)
BACK_ROWS, FRONT_ROWS = (0, 2), (1, 3)  # 夏の奥・手前、雪の奥・手前（列 0・1 が layout）


def glow(a, row):
    """行 row の列 0・1 にある、光の色の半透明の画素数"""
    part = a[row * CELL:(row + 1) * CELL, :2 * CELL]
    return int(((part[..., :3] == POOL).all(-1) & (part[..., 3] > 0) & (part[..., 3] < 255)).sum())


class TollgateLightSheets(unittest.TestCase):
    def test_glow_only_in_back_images(self):
        for name in NAMES:
            with self.subTest(name):
                a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
                for row in BACK_ROWS:
                    self.assertGreater(glow(a, row), 0, f"奥の絵（行 {row}）に光が無い")
                for row in FRONT_ROWS:
                    self.assertEqual(glow(a, row), 0, f"手前の絵（行 {row}）に光がある")

    def test_arrows_are_as_white_in_every_direction(self):
        # 矢印が屋根の影を受ける材質に戻ると、影に入る向きの矢印が暗くなる（#1583）
        for name in NAMES:
            a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"), int)
            for row, white in zip(BACK_ROWS, ((208, 210, 210), (216, 218, 220))):
                for col in (0, 1):
                    with self.subTest(name, row=row, col=col):
                        part = a[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]
                        hit = (np.abs(part[..., :3] - white).max(-1) <= 2) & (part[..., 3] == 255)
                        self.assertGreaterEqual(int(hit.sum()), 100, "矢印 2 本分の白が無い")

    def test_sign_frame_glows_and_etc_keeps_its_height(self):
        # 札の縁の発光色（夜に地の色を見分ける）と、ETC の字の高さ 9px（上の 1 行が欠けたことがある。#1583）
        for name in NAMES:
            a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
            light = (0x01, 0xDD, 0x01) if "staffed" in name else (0x01, 0x01, 0xFF)
            for row in FRONT_ROWS:
                with self.subTest(name, row=row):
                    part = a[row * CELL:(row + 1) * CELL, :2 * CELL]
                    frame = (part[..., :3] == light).all(-1) & (part[..., 3] > 0) & (part[..., 3] < 255)
                    self.assertGreater(int(frame.sum()), 0, "札の縁に発光色が無い")
                    if "etc" in name:
                        text = (part[..., :3] == 0xC9).all(-1) & (part[..., 3] == 255)
                        for col in (0, 1):
                            cell = text[:, col * CELL:(col + 1) * CELL]
                            if cell.any():
                                runs = [max(map(len, "".join("#" if v else " " for v in cell[:, x]).split())) for x in np.nonzero(cell.any(0))[0]]
                                self.assertEqual(max(runs), 9, "ETC の字の高さが違う")

    def test_reverse_differs_from_same(self):
        # 逆向きの反転が抜けると、描き直したときに今の版と同じ絵になる（#1500）
        for booth in ("staffed", "etc"):
            with self.subTest(booth):
                a, b = (np.array(Image.open(os.path.join(SRC, f"ami_tollgate_{booth}_{lanes}.png")).convert("RGBA"))
                        for lanes in ("same", "same_reverse"))
                for row in BACK_ROWS:
                    self.assertFalse(np.array_equal(a[row * CELL:(row + 1) * CELL, :2 * CELL],
                                                    b[row * CELL:(row + 1) * CELL, :2 * CELL]),
                                     f"奥の絵（行 {row}。路面の矢印）が同じ")


if __name__ == "__main__":
    unittest.main()
