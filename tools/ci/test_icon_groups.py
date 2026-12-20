"""icons.py の全部の描画を並べるときのシートの組分け（addons/ami/blender/icon_groups.py。#960）。Blender は使わない。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "addons", "ami", "blender"))
import icon_groups as G  # noqa: E402

# 物 → (書くシート (icon, cursor), その物が読む・書くシートの全部)
ITEMS = {
    "way": (("way", "way"), {"way"}),
    "tunnel": (("tunnel", "tunnel"), {"tunnel", "way"}),  # ほかの物が書くシートを読む
    "twin": (("back", "front"), {"back", "front"}),  # icon と cursor のシートが違う
    "other": (("back", "back"), {"back"}),
    "a": (("a", "a"), {"a", "readonly"}),  # 誰も書かないシートは、組をつながない
    "b": (("b", "b"), {"b", "readonly"}),
}


class IconGroups(unittest.TestCase):
    def test_split(self):
        groups = G.split_sheets(ITEMS)
        self.assertEqual(sorted((sorted(s), sorted(n)) for s, n in groups), [
            (["a"], ["a"]), (["b"], ["b"]), (["back", "front"], ["other", "twin"]), (["tunnel", "way"], ["tunnel", "way"])])

    def test_pack(self):
        groups = G.split_sheets(ITEMS)
        for count in (1, 3, 10):
            bins = G.pack_groups(groups, count)
            self.assertEqual(len(bins), min(count, len(groups)))
            for part in (0, 1):  # シートも物も、ちょうど 1 つのまとまりに入る
                self.assertEqual(sorted(x for b in bins for x in b[part]), sorted(x for g in groups for x in g[part]))
            for sheets, names in groups:  # 1 つの組は分かれない
                self.assertEqual(sum(1 for b in bins if sheets <= b[0] and names <= b[1]), 1)

    def test_empty(self):
        self.assertEqual(G.pack_groups(G.split_sheets({}), 3), [])


if __name__ == "__main__":
    unittest.main()
