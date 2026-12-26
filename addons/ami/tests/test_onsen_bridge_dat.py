"""温泉街の橋（ami_sidewalk_bridge_*。#1505）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの列は 2 が南北・3 が東西、行は 夏の奥・夏の手前・雪の奥・雪の手前。
値は issue #1505 の決定（反り橋 cost=8000・維持費 160、小橋 6000・120）。道路用の速さは里道の舗装の 30。絵は歩道用と別の、床の広いシート（#1564）。
"""
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(image|frontimage)\[([-nsew]+)\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
RIBI_NS = ("-", "n", "s", "ns", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew")
RIBI_EW = ("e", "w", "ew")
BRIDGES = {"ami_sidewalk_bridge_arch": (8000, 160), "ami_sidewalk_bridge_wood": (6000, 120)}


def read(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return f.read()


def opaque_pixels(name):
    """シートの橋の絵（列 2・3、行 0〜3）のセルごとの、透けていない画素の数"""
    with Image.open(os.path.join(SRC, name + ".png")) as im:
        rgba = im.convert("RGBA")
    size = rgba.width // 4
    out = {}
    for row in range(4):
        for column in (2, 3):
            px = np.asarray(rgba.crop((column * size, row * size, (column + 1) * size, (row + 1) * size)))
            key = (px[..., :3] == (231, 255, 255)).all(-1)
            out[row, column] = int(((px[..., 3] > 0) & ~key).sum())
    return out


class OnsenBridgeDat(unittest.TestCase):
    def test_values_and_images(self):
        for base, (cost, maintenance) in BRIDGES.items():
            for name, waytype, speed in ((base, "water", 1), (base + "_road", "road", 30)):
                text = read(name)
                for line in (f"waytype={waytype}", f"cost={cost}", f"maintenance={maintenance}", f"topspeed={speed}",
                             "system_type=1", f"icon=> {name}.0.0", f"cursor={name}.0.1,-64,-40"):
                    self.assertIn(line + "\n", text, name)
                got = {(m[0], m[1], int(m[2])): (m[3], int(m[4]), int(m[5])) for m in LINE.findall(text)}
                want = {}
                for season in (0, 1):
                    for front, key in enumerate(("image", "frontimage")):
                        for column, ribis in ((2, RIBI_NS), (3, RIBI_EW)):
                            for ribi in ribis:
                                want[key, ribi, season] = (name, 2 * season + front, column)
                self.assertEqual(got, want, name)

    def test_road_deck_is_wider_than_the_walking_one(self):
        """道路用の床と欄干は歩道用より広い（歩行者が欄干の外に見えない。#1564）。細い床の絵に戻ったら落ちる"""
        for base in BRIDGES:
            walk, road = opaque_pixels(base), opaque_pixels(base + "_road")
            for cell, count in walk.items():
                self.assertGreater(road[cell], count * 1.2, (base, cell))

    def test_packed_into_the_extra_pak(self):
        import build
        for base in BRIDGES:
            for name in (base, base + "_road"):
                self.assertTrue(build.belongs("ami_extra.pak", name), name)


if __name__ == "__main__":
    unittest.main()
