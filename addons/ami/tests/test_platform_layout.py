"""プラットホーム（ami_rail_platform。#691）の配置の回し方と手前・奥の割り振りの確かめ（Blender 不要）。

期待値は本体 OTRP の obj/gebaeude.cc の rotate_layout（146〜190 行）の表から手で出した値で、実装の写しではない。

    python -X utf8 -m unittest discover -s tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import platform_layout as pl  # noqa: E402


class RotateLayout(unittest.TestCase):
    def test_orbits(self):
        # 1 回の回転（北 → 東）で、各 layout が次の番号へ移り、4 回で元に戻る
        for orbit in ([16, 40, 25, 33], [18, 44, 29, 35], [0, 1, 8, 9], [2, 5, 12, 11], [4, 3, 10, 13],
                      [48, 65, 72, 57], [64, 49, 56, 73], [80, 97, 104, 89], [96, 81, 88, 105]):
            cur = orbit[0]
            for nxt in orbit[1:] + [orbit[0]]:
                self.assertEqual(pl.rotate_layout(cur), nxt, (orbit, cur))
                cur = nxt

    def test_orbits_cover_all_layouts_once(self):
        orbits = pl.platform_orbits()  # {layout: (基本形, 回す回数)}
        self.assertEqual(sorted(orbits), list(range(112)))
        self.assertEqual(len({base for base, _turn in orbits.values()}), 28)
        self.assertEqual(orbits[40], (16, 1))
        self.assertEqual(orbits[33], (16, 3))

    def test_front_set(self):
        # 手前の絵（frontimage）は平地・坂のビット 3 = 1（平地 8〜15、坂は +48・+64・+80・+96）。斜め（16〜47）は全部奥の絵
        front = {n for n in range(112) if pl.platform_is_front(n)}
        expected = set()
        for base in (0, 48, 64, 80, 96):
            expected |= set(range(base + 8, base + 16))
        self.assertEqual(front, expected)
        self.assertEqual(len(front), 40)
        self.assertFalse(any(pl.platform_is_front(n) for n in range(16, 48)))


if __name__ == "__main__":
    unittest.main()
