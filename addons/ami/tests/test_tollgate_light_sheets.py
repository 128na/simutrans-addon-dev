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
PAVE = (96, 144, 224)  # ETC の青い帯の色（sheetlib/tollgate.py の PAVE_RGB）
CYAN = (0x7F, 0x9B, 0xF1)  # 夜に水色に光る window_light。帯には使わない
LAMP = (0x01, 0xDD, 0x01)  # 信号灯の特殊色 light_green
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

    def test_etc_stripes_only_under_vehicles(self):
        # ETC の車線の両わきの青い帯（#2230）: 奥の絵だけに置く。車線の真ん中は淡い光のままにして、夜に水色の床にしない
        for name in NAMES:
            a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
            semi = (a[..., 3] > 0) & (a[..., 3] < 255)
            for row in range(4):
                for col in (0, 1):
                    with self.subTest(name, row=row, col=col):
                        cell = (slice(row * CELL, (row + 1) * CELL), slice(col * CELL, (col + 1) * CELL))
                        pave, cyan = (int(((a[cell][..., :3] == rgb).all(-1) & semi[cell]).sum()) for rgb in (PAVE, CYAN))
                        self.assertEqual(cyan, 0, "帯に水色に光る色がある")
                        if "etc" in name and row in BACK_ROWS:
                            self.assertGreater(pave, 0, "帯が無い")
                            self.assertGreater(glow(a, row), 0, "淡い光が無い")
                        else:
                            self.assertEqual(pave, 0, "帯が、ETC の奥の絵の外にある")
                        if row in FRONT_ROWS:
                            self.assertEqual(int(semi[cell].sum()), 0, "手前の絵に半透明がある")

    def test_staffed_and_etc_differ_in_equipment(self):
        # 字を無くしたので、設備の分岐が壊れると見分けられなくなる（#2230）。信号灯は有人だけ。雪の外側の帯は、雪を残すぶん内側へ寄る
        for name in NAMES:
            with self.subTest(name):
                a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
                lamp = int(((a[CELL:2 * CELL, :2 * CELL, :3] == LAMP).all(-1) & (a[CELL:2 * CELL, :2 * CELL, 3] == 255)).sum())
                if "staffed" in name:
                    self.assertGreater(lamp, 0, "有人に信号灯が無い")
                else:
                    self.assertEqual(lamp, 0, "ETC に信号灯がある")
                    summer, snow = ((a[r * CELL:(r + 1) * CELL, :2 * CELL, :3] == PAVE).all(-1) for r in BACK_ROWS)
                    self.assertFalse(np.array_equal(summer, snow), "雪の帯が夏と同じ位置")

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
