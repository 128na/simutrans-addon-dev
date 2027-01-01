"""clip_below=0（床の下の物を切らない。#1207）は、決めた高架の way の dat だけに入る。"""
import glob
import os
import re
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 対象の名前の形（catalog.NO_CLIP_BELOW_WAYS を使わず、決定の言葉の範囲を名前で書いて突き合わせる）
TARGET = re.compile(r"ami_rail_[a-z]+(_old)?_elev_(single|front|center|back)"
                    r"|ami_rail_construction_elev"  # 造成中の高架の線路（#2154）は、敷き替える完成した高架と同じ
                    r"|ami_(monorail_straddle|monorail_suspended|maglev_beam)_elev_(front|center|back)"
                    r"|ami_guideway_(way|nopillar|bridge)"
                    r"|ami_power_scenic_[0-9]+(?:_high)?")  # 景観用の送電線（#1767）は、道路・線路の上に敷く


def _objects(src):
    for path in glob.glob(os.path.join(HERE, src, "*.dat")):
        with open(path, encoding="utf8") as f:
            for block in re.split(r"(?m)^-{3,}.*$", f.read()):
                name = re.search(r"(?mi)^name=(\S+)", block)
                if name:
                    yield name.group(1).removesuffix("__ex_donor"), block


class ClipBelowDatTest(unittest.TestCase):
    def test_only_on_chosen_elevated_ways(self):
        for src in ("src",):
            found = set()
            for name, block in _objects(src):
                values = re.findall(r"(?mi)^clip_below=(.*)$", block)
                if TARGET.fullmatch(name):
                    self.assertEqual(values, ["0"], f"{src} {name}")
                    found.add(name)
                else:
                    self.assertEqual(values, [], f"{src} {name}")
            # 線路 10 種（新 5・旧 5）× 4 版 と、細い高架 3 種 × 3 版 と、新交通の高架の 2 つ（#1702）と橋（#1954。pak128 だけ）と、景観用の送電線 3 つ（#1767）と、造成中の高架の線路 1 つ（#2154）
            self.assertEqual(len(found), 10 * 4 + 3 * 3 + (3 if src == "src" else 2) + 3 + 1, src)


if __name__ == "__main__":
    unittest.main()
