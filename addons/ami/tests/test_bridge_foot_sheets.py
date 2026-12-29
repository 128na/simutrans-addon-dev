"""道路と線路の橋の端の坂の台が、足元の菱形の下の縁まで描かれているか（舗装に挟まれた地面の草がのぞかない。#1885）。

CI はシートを描かないので、コミット済みの src/ の PNG を読む。Pillow が無い環境では飛ばす。256 の src256/ は見ない。
"""
import glob
import os
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CELL = 256
TRANSPARENT = (231, 255, 255)
RAMP_ROWS = (1, 3, 5, 7)   # 端の坂と坂から始まる端（夏と雪）
LEFTOVER = 12              # 1 セルの片側で欠けてよい列（台の角と柱）。直す前は線路 36〜37、道路 31〜32


def short_columns(px, row, col):
    """セルの左右の半分ごとに、下の縁の 1〜3px 上には絵があるのに、菱形の下の縁（cell の y = 128 + d）が抜けている列を数える"""
    short = [0, 0]
    for i in range(128):
        half = i // 64
        d = i // 2 if half == 0 else (127 - i) // 2
        x, base = col * CELL + 64 + i, row * CELL + 128 + d
        if px[x, base] == TRANSPARENT and any(px[x, base - k] != TRANSPARENT for k in (1, 2, 3)) and px[x, base + 1] == TRANSPARENT:
            short[half] += 1
    return short


@unittest.skipIf(Image is None, "Pillow が無い")
class BridgeFootTest(unittest.TestCase):
    def test_ramp_foot_reaches_ground_edge(self):
        sheets = sorted(glob.glob(os.path.join(SRC, "ami_road_*_bridge.png")) + glob.glob(os.path.join(SRC, "ami_rail_*_bridge.png")))
        sheets = [p for p in sheets if "footbridge" not in p]
        self.assertGreaterEqual(len(sheets), 14)
        for path in sheets:
            with Image.open(path) as f:
                im = f.convert("RGB")
            px = im.load()
            for row in RAMP_ROWS:
                for col in range(min(9, im.width // CELL)):
                    with self.subTest(sheet=os.path.basename(path), cell=(row, col)):
                        self.assertLessEqual(max(short_columns(px, row, col)), LEFTOVER)


if __name__ == "__main__":
    unittest.main()
