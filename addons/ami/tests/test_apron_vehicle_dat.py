"""空港の地上の作業車と消防車庫（#1693）の dat と、夜の灯の画素の確かめ。Blender は使わない。

期待は決まりで書く: 1×1・4 向き、シートの列は向き、行は 0 夏・1 雪。作業車は駅の付属の建物で夜の灯は無く、
消防車庫は名所の建物（旅客の値は test_visitor_passengers.py）で、どの向きにも夜の灯がある。
"""
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ADDON, "pack"))

LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)$", re.M)
VEHICLES = ("ami_ground_stairs", "ami_ground_carts", "ami_ground_fuel")
FIRE = "ami_fire_station"
LAMP = (0x57, 0x65, 0x6F)   # 本体が夜に黄に光らせる色（window_dark）


def read(name):
    with open(os.path.join(ADDON, "src", name + ".dat"), encoding="utf-8") as f:
        return f.read()


class ApronVehicleDat(unittest.TestCase):
    def test_images(self):
        for name in (*VEHICLES, FIRE):
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4]), int(m[5]), int(m[6])) for m in LINE.findall(read(name))}
            self.assertEqual(got, {(d, s): (name, s, d, -64, -32) for d in range(4) for s in (0, 1)}, name)

    def test_building_types(self):
        for name in VEHICLES:
            text = read(name)
            for line in ("type=extension", "waytype=air", "dims=1,1,4", "noconstruction=1", "needs_ground=1"):
                self.assertIn(line + "\n", text, name)
            self.assertNotIn("\nicon=", text, name)   # 建てるメニューに出さない（#1795）
            self.assertIn(f"\ncursor={name}.1.4,", text, name)   # cursor まで抜くと、スクリプトで建てた時に本体が落ちる
        text = read(FIRE)
        for line in ("type=cur", "dims=1,1,4", "chance=0", "noconstruction=1", "needs_ground=1"):
            self.assertIn(line + "\n", text, FIRE)

    def test_stops(self):
        """停留所版（#1795）: エプロンの way に建つ 16 向き。奇数は東西の way・偶数は南北の way、8 の位で反対の向き"""
        for name in VEHICLES:
            text = read(name + "_stop")
            for line in ("type=stop", "waytype=air", "dims=1,1,16", "noconstruction=1"):
                self.assertIn(line + "\n", text, name)
            got = {(int(m[0]), int(m[1])): int(m[4]) for m in re.findall(
                r"^backimage\[(\d+)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),", text, re.M)}
            for layout in range(16):
                for season in (0, 1):
                    self.assertIn(got[layout, season], (0, 2) if layout & 1 else (1, 3), f"{name} {layout}")
                    self.assertNotEqual(got[layout, season], got[layout ^ 8, season], f"{name} {layout}")

    def test_night_lamps(self):
        for name in (*VEHICLES, FIRE):
            with Image.open(os.path.join(ADDON, "src", name + ".png")) as f:
                a = np.array(f.convert("RGB"))
            want = {0, 1, 2, 3} if name == FIRE else set()
            for season in (0, 1):
                got = {d for d in range(4) if (a[season * 256:(season + 1) * 256, d * 256:(d + 1) * 256] == LAMP).all(-1).any()}
                self.assertEqual(got, want, f"{name} 季節 {season}")

    def test_ground_is_the_apron(self):
        """足元はエプロンの十字のセル（列 9。夏は行 3・雪は行 7）そのもの。エプロンを描き直したら、この物も描き直す。
        物と影に隠れない分の下限（車は 7 割、建物と消防車が覆う消防車庫は 0.8 割）で見る"""
        with Image.open(os.path.join(ADDON, "src", "ami_apron.png")) as f:
            apron = np.array(f.convert("RGB"))
        for name in (*VEHICLES, FIRE):
            with Image.open(os.path.join(ADDON, "src", name + ".png")) as f:
                a = np.array(f.convert("RGB"))
            for season, row in ((0, 3), (1, 7)):
                ground = apron[row * 256:(row + 1) * 256, 9 * 256:10 * 256]
                on = (ground != (231, 255, 255)).any(-1)
                for d in range(4):
                    same = (a[season * 256:(season + 1) * 256, d * 256:(d + 1) * 256] == ground).all(-1) & on
                    self.assertGreater(same.sum() / on.sum(), 0.08 if name == FIRE else 0.7, f"{name} 向き {d} 季節 {season}")

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in (*VEHICLES, FIRE):
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
