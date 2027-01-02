"""ダムの堤体（#2296・#2297）の dat とシートの確かめ。Blender は使わず、書き出し済みの src/ を読む。

期待は決まりで書く: どれも 300 cr・1900 年から・旅客 0。絵は向き 4 つと夏・雪で、位置は -64,-32（車庫の位置にすると面の下に土台の壁が出る）。
崖の土台の壁を隠す薄い壁は、端の内側の面がカメラに向く向き（左の端は 0・3、右の端は 1・2）にだけあり、面だけの絵の外へ張り出す。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
N = 128 * 2
BACKGROUND = (231, 255, 255)
NAMES = ("ami_civic_dam_wall", "ami_civic_dam_end_left", "ami_civic_dam_end_right", "ami_civic_dam_spillway", "ami_civic_dam_penstock")
ABUT_LAYOUTS = {"ami_civic_dam_end_left": (0, 3), "ami_civic_dam_end_right": (1, 2)}


def silhouette(name):
    sheet = np.array(Image.open(os.path.join(SRC, f"{name}.png")).convert("RGB"))
    return (sheet != BACKGROUND).any(axis=-1)


class DamTest(unittest.TestCase):
    def test_dat(self):
        for name in NAMES:
            with open(os.path.join(SRC, f"{name}.dat"), encoding="utf-8") as f:
                text = f.read()
            for line in ("cost=30000", "intro_year=1900", "passengers=0", "dims=1,1,4"):
                self.assertIn(f"\n{line}\n", text, (name, line))
            images = re.findall(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\S+)$", text, re.M)
            self.assertEqual(8, len(images), name)
            for layout, season, value in images:
                self.assertEqual(f"{name}.{season}.{layout},-64,-32", value)

    def test_abutment_faces_camera_only(self):
        wall = silhouette("ami_civic_dam_wall")
        for name, visible in ABUT_LAYOUTS.items():
            outside = silhouette(name) & ~wall
            for season in (0, 1):
                for layout in range(4):
                    count = int(outside[season * N:(season + 1) * N, layout * N:(layout + 1) * N].sum())
                    if layout in visible:
                        self.assertGreater(count, 1500, (name, season, layout))
                    else:
                        self.assertLess(count, 300, (name, season, layout))

    def test_spillway_water_does_not_freeze_and_new_tiles_reach_front(self):
        # 放流の水は雪でも凍らない（青みの画素が夏と雪でほぼ同じ）。放流と鉄管は、面より手前（向き 0 で画面の左下）へ延びる
        spill = np.array(Image.open(os.path.join(SRC, "ami_civic_dam_spillway.png")).convert("RGB")).astype(int)
        blue = [int((((c := spill[s * N:(s + 1) * N, :N])[..., 2] - c[..., 0] > 30) & (c != BACKGROUND).any(-1)).sum()) for s in (0, 1)]
        self.assertGreater(blue[0], 800)
        self.assertGreater(blue[1], blue[0] * 0.85)
        wall = silhouette("ami_civic_dam_wall")[:N, :N]
        for name in ("ami_civic_dam_spillway", "ami_civic_dam_penstock"):
            self.assertGreater(int((silhouette(name)[:N, :N] & ~wall).sum()), 400, name)


if __name__ == "__main__":
    unittest.main()
