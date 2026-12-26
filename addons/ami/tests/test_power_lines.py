"""送電線の dat のキーとシートのマス（blender/power.py の CELLS）の対応を、本体の絵の選び方と突き合わせる（#1523）。

    python -X utf8 -m unittest discover -s tests
"""
import ast
import os
import sys
import unittest

_BLENDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")
sys.path.insert(0, _BLENDER)
import ami_dat  # noqa: E402
import catalog  # noqa: E402

# 本体（obj/leitung2.cc の calc_image）: image は鉄塔のマス、diagonal[nw]・[sw] は直線の電線だけのマス（南北・東西）、
# diagonal[ne]・[se] は道や線路をまたぐマス（南北・東西）。imageup の数字は坂の形
_WIRES = {"diagonal[nw]": ("wires", "ns"), "diagonal[sw]": ("wires", "ew"), "diagonal[ne]": ("over", "ns"), "diagonal[se]": ("over", "ew")}
_SLOPES = {"12": ("ns", "n"), "9": ("ew", "w"), "3": ("ns", "s"), "6": ("ew", "e")}


def cells():
    """power.py は Blender（bpy）が要るので、読み込まずに CELLS の式だけを読む"""
    with open(os.path.join(_BLENDER, "power.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "CELLS":
            return ast.literal_eval(node.value)
    raise AssertionError("power.py に CELLS が無い")


def expected(key):
    if key in _WIRES:
        kind, exits = _WIRES[key]
        return kind, set(exits), None
    name, arg = key[:-1].split("[")
    if name == "image":
        return "mast", set(arg.strip("-")), None
    axis, high = _SLOPES[arg]
    return "mast", set(axis), (high, 2 if name == "imageup2" else 1)


class PowerLineCellTest(unittest.TestCase):
    def test_keys_point_to_the_matching_cells(self):
        table = cells()
        for key, r, c in ami_dat.POWER_LINE_KEYS:
            kind, exits, slope = table[(r, c)]
            self.assertEqual((kind, set(exits), slope), expected(key), key)
        self.assertEqual(len(ami_dat.POWER_LINE_KEYS), len(table))

    def test_topspeed_keeps_the_default_line_of_the_pakset(self):
        # 本体は topspeed の最も小さい送電線を既定にする。pak128 の Powerline（999）より大きく、電圧の順
        speeds = {k: v["topspeed"] for k, v in ami_dat.POWER_LINE_VALUES.items()}
        self.assertEqual(set(speeds), set(catalog.POWER_LINES.values()))
        self.assertTrue(all(s > 999 for s in speeds.values()), speeds)
        self.assertLess(speeds["66"], speeds["275"])
        self.assertLess(speeds["275"], speeds["500"])


if __name__ == "__main__":
    unittest.main()
