"""洞道のシートの坂（#1672）が、平らな洞道のケーブルと辺でつながるか。

check.sh は Blender の描画をしないので、コミットしたシートを比べる。Pillow が要る。
辺の内側の 1 列で、ケーブル（赤と青の 4 本）の行を、平らな洞道（高い側の辺は段の分だけ上げる）と比べる。ずれは 1px まで。
"""
import os
import unittest

from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CELL = 256
CX, CY, SX, SY, SZ = 128, 192, 6.4, 3.2, 7.838       # blender/power.py の project と同じ
STEP = 16                                            # 高さ 1 段の px
UP = {"n": (0, 1), "w": (-1, 0), "s": (0, -1), "e": (1, 0)}
# ケーブルの色（外側から何本目か）。白はコンクリートと明るさが紛れるので、間の赤と青で測る
COLOURS = {0: lambda r, g, b: r > g + 30 and r > b + 30, 2: lambda r, g, b: b > r + 30}


def rows(cell, x, y, colour):
    """列 x の、y の近くの色が colour の画素の行の平均。無ければ None"""
    hit = [v for v in range(y - 3, y + 4) if colour(*cell.getpixel((x, v)))]
    return sum(hit) / len(hit) if hit else None


class PowerUnderSlopeTest(unittest.TestCase):
    def test_slope_cables_meet_flat_cables(self):
        sheet = Image.open(os.path.join(SRC, "ami_power_275_under.png")).convert("RGB")
        scale = sheet.width // (8 * CELL)

        def cell(r, c):
            im = sheet.crop((c * CELL * scale, r * CELL * scale, (c + 1) * CELL * scale, (r + 1) * CELL * scale))
            return im.resize((CELL, CELL), Image.NEAREST)
        for lev in (1, 2):
            for i, d in enumerate("nwse"):
                slope, flat = cell(2, 4 * (lev - 1) + i), cell(0, 0 if d in "ns" else 1)
                for side in (-1, 1):                  # -1 = 低い側の辺、1 = 高い側の辺
                    ex, ey = (side * 5 * v for v in UP[d])
                    lift = STEP * lev if side == 1 else 0
                    inward = lift - side * STEP * lev / 10 / SX  # 内側の 1 列では、坂はもう少し上がる（下がる）
                    found = 0
                    for phase, colour in COLOURS.items():
                        for k in (-1, 1):
                            a = k * (2.2 - 0.52 * phase)
                            x, y = (a, ey) if d in "ns" else (ex, a)
                            px = CX + (x + y) * SX + (1 if (ex or ey) < 0 else -1)
                            py = CY + (x - y) * SY - 0.42 * SZ
                            px, py = int(px), int(round(py))
                            f, s = rows(flat, px, py, colour), rows(slope, px, py - round(lift), colour)
                            if f is None:
                                continue
                            with self.subTest(d=d, lev=lev, side=side, phase=phase, k=k):
                                self.assertIsNotNone(s)
                                self.assertLessEqual(abs(f - inward - s), 1.0)
                            found += 1
                    with self.subTest(d=d, lev=lev, side=side):
                        self.assertGreaterEqual(found, 3)

    def test_snow_row_is_the_same_as_summer(self):
        sheet = Image.open(os.path.join(SRC, "ami_power_275_under.png")).convert("RGB")
        h = sheet.height // 4
        self.assertEqual(sheet.crop((0, 2 * h, sheet.width, 3 * h)).tobytes(), sheet.crop((0, 3 * h, sheet.width, 4 * h)).tobytes())


if __name__ == "__main__":
    unittest.main()
