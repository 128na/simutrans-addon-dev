"""車庫から車を出す見本の nut が、出庫できたかを確かめているか（#1126。ゲームは起動しない）。

シングルプレイでは、出庫しなくても `depot.start_convoy` は true を返す。直後に `cnv.is_in_depot()` が偽かを見る
（docs/reference/script-api.md）。`.start_convoy(` の行か次の行に `is_in_depot` が無ければ落ちる。見ない物は EXEMPT に理由を書く。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import glob
import os
import re
import unittest

INGAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ingame")
# ファイル名 -> 確かめない理由
EXEMPT = {
    "lane_shapes_check.nut": "消すかどうかを #1128 で決めるので、直していない",
}


def unchecked_calls(text):
    """出庫を確かめていない `.start_convoy(` の行番号（1 から）"""
    lines = [re.sub(r"//.*", "", x) for x in text.splitlines()]
    return [i + 1 for i, x in enumerate(lines)
            if ".start_convoy(" in x and "is_in_depot" not in "\n".join(lines[i:i + 2])]


class DepotStartTest(unittest.TestCase):
    def test_detector(self):
        self.assertEqual(unchecked_calls("d.start_convoy(pl, c);\n"), [1])
        self.assertEqual(unchecked_calls("d.start_convoy(pl, c);  // is_in_depot\n"), [1])
        self.assertEqual(unchecked_calls("local ok = d.start_convoy(pl, c);\nif (!ok || c.is_in_depot()) x();\n"), [])
        self.assertEqual(unchecked_calls("function start_convoy(a) {}\n// d.start_convoy(pl, c);\n"), [])

    def test_scripts_check_departure(self):
        found = {}
        for path in sorted(glob.glob(os.path.join(INGAME, "*.nut"))):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            if ".start_convoy(" in text:
                found[os.path.basename(path)] = unchecked_calls(text)
        self.assertTrue(found, "start_convoy を呼ぶ nut が 1 本も見つからない")
        for name, lines in found.items():
            with self.subTest(name=name):
                if name in EXEMPT:
                    self.assertTrue(lines, "確かめるようになったので EXEMPT から外す")
                else:
                    self.assertEqual(lines, [], "出庫を確かめていない行がある")
        for name in EXEMPT:
            with self.subTest(exempt=name):
                self.assertIn(name, found, "nut が無いので EXEMPT から外す")


if __name__ == "__main__":
    unittest.main()
