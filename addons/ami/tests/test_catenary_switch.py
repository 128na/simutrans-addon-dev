"""架線の way-object の分岐の絵（1・2）は、T字・十字の絵から線路の無い向きの線を除いた物か（#1565）。

本体（get_junction_image）は、線路が分岐の絵を出すと架線も同じ番号の絵を出す。分岐のキーが T字・十字のマスを指すか、
分岐のマスの線が T字の形のままだと、線路の無い向きの上に架線が残る。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import glob
import os
import re
import sys
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
from check_lib import CELL, SRC, TRANSPARENT, cell_of, read_dats, read_rows  # noqa: E402

# 分岐のキーを持つ架線。ami_dat.py の EX_WAYOBJS は読まない（直しが戻ったときに、期待の側も一緒に変わらないように）
NAMES = tuple(f"ami_tunnel_{k}_rail{o}_catenary" for k in ("box", "shield") for o in ("", "_old")) + tuple(
    f"ami_wall_rail_{k}_catenary" for k in (
        "single", "back", "center", "front", "old_single", "old_back", "old_center", "old_front",
        "pole_back", "pole_front", "gate_back", "gate_center", "gate_front", "wire")) + ("ami_tram_catenary",)
SHAPES = ("nse", "new", "nsw", "sew", "nsew")
BLANK = bytes(TRANSPARENT)
# 分岐の絵のセルの線を全部の経路に張ったままのシート（render.py の switch_wires_all。#1614）。dat が指すと、線路の無い向きに架線が出る
KEEP_ALL_WIRES = re.compile(r"ami_wall_rail_(?:(?:old_)?twin_catenary_(?:back|front)|truss_catenary)\.[2367]\.1[0-4](?![0-9])")


class CatenarySwitchTest(unittest.TestCase):
    def test_no_dat_points_at_all_wire_switch_cells(self):
        self.assertTrue(KEEP_ALL_WIRES.search("=ami_wall_rail_truss_catenary.6.10,-64,-32"))
        found = []
        for path in glob.glob(os.path.join(AMI, "src*", "*.dat")):
            with open(path, encoding="utf-8") as f:
                found += [f"{os.path.basename(path)}: {m.group()}" for m in KEEP_ALL_WIRES.finditer(f.read())]
        self.assertEqual(found, [])

    def test_switch_images_only_drop_wires(self):
        objs = {o["name"]: o for o in read_dats(SRC)}
        sheets = {}

        def cell(ref):
            sheet, row, col = cell_of(ref)
            if sheet not in sheets:
                sheets[sheet] = read_rows(os.path.join(SRC, sheet + ".png"), 1 << 20)[2]
            return [bytes(line[x * 3:x * 3 + 3]) for line in sheets[sheet][row * CELL:(row + 1) * CELL]
                    for x in range(col * CELL, (col + 1) * CELL)]

        for name in NAMES:
            keys = objs[name]["keys"]
            for shape in SHAPES:
                plain_front = cell(keys[f"frontimage[{shape}]"])
                for n in (1, 2):
                    with self.subTest(way=name, switch=f"{shape}{n}"):
                        front = cell(keys[f"frontimage[{shape}{n}]"])
                        added = sum(a != BLANK and b == BLANK for a, b in zip(front, plain_front))
                        dropped = sum(a == BLANK and b != BLANK for a, b in zip(front, plain_front))
                        self.assertEqual(added, 0, "T字・十字の絵に無い画素がある")
                        self.assertGreater(dropped, 0, "T字・十字の絵と同じ形（線路の無い向きの線が残る）")
                        self.assertEqual(cell(keys[f"backimage[{shape}{n}]"]), cell(keys[f"backimage[{shape}]"]),
                                         "奥の絵（柱・壁）が T字・十字と違う")


if __name__ == "__main__":
    unittest.main()
