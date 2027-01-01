"""草花の植え込み・低木の寄せ植え・木立・杉林（ami_flowerbed_*・ami_shrubbery_*・ami_grove_*・ami_cedar_*・ami_nature_yukigakoi_*・ami_nature_snow_pile_*。#1461・#1462・#1800・#2188）の dat のキーが指すセルの確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートは列が向き 0〜3、行が季節（0 夏・1 秋・2 冬・3 春・4 雪）。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
NAMES = [f"ami_flowerbed_{s}_{c}" for s in ("mix", "block", "tall") for c in ("pink", "yellow")] + ["ami_shrubbery_azalea", "ami_shrubbery_grass"]
NAMES += [f"ami_grove_{k}" for k in ("bright", "deep", "open")]
NAMES += ["ami_nature_grove_sakura"]  # 桜の並木（#2066）
NAMES += ["ami_civic_playground"]  # 児童遊園（#2067）
NAMES += ["ami_cedar_plantation", "ami_cedar_shrine"]  # 杉林（#1800）
NAMES += ["ami_nature_bench_tree_zelkova", "ami_nature_bench_tree_camphor"]  # ベンチを囲む大きな木（#2065）
NAMES += [f"ami_nature_yukigakoi_{k}" for k in ("rope", "frame", "screen", "mix")]  # 雪囲い（#2188）
NAMES += [f"ami_nature_snow_pile_{k}" for k in ("single", "strip")]  # 雪の山（#2188）
PADDY = ["ami_paddy", "ami_paddy_end", "ami_paddy_hasa"]  # 田んぼ（#1761）。シートの並びと dat の形は同じ
PADDY += ["ami_field_leaf", "ami_field_negi", "ami_field_soil", "ami_tea_field"]  # 畑と茶畑（#1786）も同じ形
NAMES += PADDY


class GreeneryDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name in NAMES:
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4])) for m in LINE.findall(text)}
            want = {(la, season): (name, season, la) for la in range(4) for season in range(5)}
            self.assertEqual(got, want, name)
            self.assertIn("dims=1,1,4\n", text)

    def test_paddies_cost_no_upkeep_and_carry_nobody(self):
        for name in PADDY:
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            for key in ("passengers=0", "maintenance=0", "chance=0"):
                self.assertIn(key, lines, name)

    def test_playground_carries_nobody_and_does_not_grow_in_towns(self):
        with open(os.path.join(SRC, "ami_civic_playground.dat"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        for key in ("passengers=0", "chance=0"):  # 維持費は passengers が 0 なら 0 になる
            self.assertIn(key, lines)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in NAMES:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
