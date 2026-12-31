"""空港の地上の作業車と消防車庫（#1693）の dat と、夜の灯の画素の確かめ。Blender は使わない。

期待は決まりで書く: 1×1・4 向き、シートの列は向き、行は 0 夏・1 雪。作業車は駅の付属の建物で夜の灯は無く、
消防車庫は名所の建物（旅客の値は test_visitor_passengers.py）で、どの向きにも夜の灯がある。
"""
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image, ImageChops

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ADDON, "pack"))

LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)$", re.M)
VEHICLES = ("ami_ground_stairs", "ami_ground_carts", "ami_ground_fuel")
FIRE = "ami_fire_station"
LOADER, ULD = "ami_ground_loader_stop", "ami_ground_uld_stop"   # 貨物地区の停留所（#2021。停留所版だけ）
ULD_END_BITS = (6, 2, 4, 0)   # 置き場の列の端（停留所の向きの 2・4 の位）。この順にシートの行の組（夏・雪）が並ぶ
STOPS = (*(v + "_stop" for v in VEHICLES), "ami_airport_lounge_stop", LOADER, ULD)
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

    # 停留所版（#1795）の 16 向き → シートの列。奇数は東西の way・偶数は南北の way、8 の位は「建物を回転」で反対の向き
    STOP_COLUMNS = (3, 2, 3, 2, 3, 2, 3, 2, 1, 0, 1, 0, 1, 0, 1, 0)

    def test_stops(self):
        for name in STOPS:
            text = read(name)
            for line in ("type=stop", "waytype=air", "dims=1,1,16", "noconstruction=1"):
                self.assertIn(line + "\n", text, name)
            got = {(int(m[0]), int(m[1])): (int(m[3]), int(m[4])) for m in re.findall(
                r"^backimage\[(\d+)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),", text, re.M)}
            want = {(l, s): (2 * ULD_END_BITS.index(l & 6) + s if name == ULD else s, c)
                    for l, c in enumerate(self.STOP_COLUMNS) for s in (0, 1)}
            self.assertEqual(got, want, name)
            if name in (LOADER, ULD):   # 貨物は受け入れない（受け入れるのは貨物上屋）
                self.assertNotIn("enables_", text, name)

    def test_stops_have_no_pavement(self):
        """停留所版の絵は、足元のエプロンのひし形の半分より多くが透明（舗装を描くと、隣の飛行機の機首と翼を切る）"""
        with Image.open(os.path.join(ADDON, "src", "ami_apron.png")) as f:
            apron = np.array(f.convert("RGB"))
        for name in STOPS:
            with Image.open(os.path.join(ADDON, "src", name + ".png")) as f:
                a = np.array(f.convert("RGBA"))
            clear = (a[..., 3] == 0) | (a[..., :3] == (231, 255, 255)).all(-1)
            for season, row in ((0, 3), (1, 7)):
                on = (apron[row * 256:(row + 1) * 256, 9 * 256:10 * 256] != (231, 255, 255)).any(-1)
                for end, d in ((e, d) for e in range(len(ULD_END_BITS) if name == ULD else 1) for d in range(4)):
                    top = (2 * end + season) * 256
                    share = (clear[top:top + 256, d * 256:(d + 1) * 256] & on).sum() / on.sum()
                    self.assertGreater(share, 0.5, f"{name} 列 {d} 季節 {season} 端 {end}")

    def test_cargo_night_lamps(self):
        """積み込み車はどの向きにも小さい灯があり、置き場は暗いまま"""
        for name, rows, want in ((LOADER, 2, True), (ULD, 2 * len(ULD_END_BITS), False)):
            with Image.open(os.path.join(ADDON, "src", name + ".png")) as f:
                a = np.array(f.convert("RGB"))
            for row, d in ((r, d) for r in range(rows) for d in range(4)):
                got = (a[row * 256:(row + 1) * 256, d * 256:(d + 1) * 256] == LAMP).all(-1).any()
                self.assertEqual(bool(got), want, f"{name} 行 {row} 列 {d}")

    def test_uld_yard_end_sides(self):
        # 端の形の向き: 両端を閉じた絵（6）より、片側だけ開いた絵（2 と 4）が画面のどの辺の側へ広がるか。2 と 4 を取り違えると逆になる
        expected = {0: ("LT", "B"), 1: ("TR", "LB"), 2: ("LTR", "RB"), 3: ("T", "LB")}
        with Image.open(os.path.join(ADDON, "src", ULD + ".png")) as f:
            img = f.convert("RGB")
        for col, sides in expected.items():
            box = {}
            for i, bits in enumerate(ULD_END_BITS):
                cell = img.crop((col * 256, i * 512, (col + 1) * 256, i * 512 + 256))
                diff = ImageChops.difference(cell, Image.new("RGB", cell.size, (231, 255, 255)))
                box[bits] = diff.convert("L").point(lambda a: 255 if a else 0).getbbox()
            got = tuple("".join(n for k, n in enumerate("LTRB") if (box[bits][k] - box[6][k]) * (1 if k >= 2 else -1) > 0) for bits in (2, 4))
            self.assertEqual(got, sides, f"col {col}")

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
