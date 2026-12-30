"""モノレールの給電レール（way-object）の分岐の絵のキー（#1150）が dat にそろうか、奥の絵が空のセルを指して通常の絵に戻らないか（#1158）。

本体（get_junction_image）は、分岐のキーの絵が空だと、番号の無い通常の形の絵に戻す。通常の奥の絵に何か描いてあると、下の桁の分岐の
絵と合わない所にレールが浮くので、分岐の奥のセルが空でよいのは、通常の奥のセルも空のときだけ（手前の分岐の絵は空にしない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))  # ingame/catalog.py ではなく、こちらの catalog を読む
import catalog  # noqa: E402
from check_lib import CELL, SRC, TRANSPARENT, cell_of, read_dats, read_rows  # noqa: E402

# 本体が読む分岐の絵のキー（obj/way の switched の添字）。4 つの T 字と十字の、2 通りの切り替え。ami_dat.py の SWITCH_IDX は読まない
SWITCHES = tuple((shape, n) for shape in ("nse", "new", "nsw", "sew", "nsew") for n in (1, 2))
BLANK = bytes(TRANSPARENT) * CELL


class MonorailPowerSwitchTest(unittest.TestCase):
    def test_switch_keys_exist_and_do_not_fall_back_to_a_painted_back(self):
        objs = {o["name"]: o for o in read_dats(SRC)}
        for name in [*catalog.MONORAIL_POWERS, *(n for n, power in catalog.MONORAIL_PILLARS.items() if power)]:
            keys = objs[name]["keys"]
            sheets = {}

            def empty(key):
                sheet, row, col = cell_of(keys[key])
                if sheet not in sheets:
                    sheets[sheet] = read_rows(os.path.join(SRC, sheet + ".png"), 1 << 20)[2]
                return all(bytes(line[col * CELL * 3:(col + 1) * CELL * 3]) == BLANK
                           for line in sheets[sheet][row * CELL:(row + 1) * CELL])

            for shape, n in SWITCHES:
                front, back = f"frontimage[{shape}{n}]", f"backimage[{shape}{n}]"
                with self.subTest(way=name, switch=f"{shape}{n}"):
                    self.assertIn(front, keys)
                    self.assertIn(back, keys)
                    self.assertFalse(empty(front), f"{front}={keys[front]} のセルが空")
                    if empty(back):
                        self.assertTrue(empty(f"backimage[{shape}]"),
                                        f"{back}={keys[back]} のセルが空なのに、通常の backimage[{shape}] には絵がある（本体が通常の絵に戻す）")


if __name__ == "__main__":
    unittest.main()
