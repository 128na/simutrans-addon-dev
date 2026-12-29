"""送電線の dat のキーとシートのマス（blender/power.py の CELLS）の対応を、本体の絵の選び方と突き合わせる（#1523）。

    python -X utf8 -m unittest discover -s tests
"""
import ast
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  下の patch.dict が後から読んだ numpy を消すと、読み直しで落ちる

_BLENDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")
sys.path.insert(0, _BLENDER)
import ami_dat  # noqa: E402
import catalog  # noqa: E402

# 本体（obj/leitung2.cc の calc_image）: image は鉄塔のマス、diagonal[nw]・[sw] は直線の電線だけのマス（南北・東西）、
# diagonal[ne]・[se] は道や線路をまたぐマス（南北・東西）。imageup の数字は坂の形
_WIRES = {"diagonal[nw]": ("wires", "ns"), "diagonal[sw]": ("wires", "ew"), "diagonal[ne]": ("over", "ns"), "diagonal[se]": ("over", "ew")}
_SLOPES = {"12": ("ns", "n"), "9": ("ew", "w"), "3": ("ns", "s"), "6": ("ew", "e")}


def cells(module="power.py", name="CELLS"):
    """描く側は Blender（bpy）が要るので、読み込まずに表の式だけを読む"""
    with open(os.path.join(_BLENDER, module), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise AssertionError(f"{module} に {name} が無い")


def expected(key):
    if key in _WIRES:
        kind, exits = _WIRES[key]
        return kind, set(exits), None
    name, arg = key[:-1].split("[")
    if name == "image":
        return "bend" if arg in ("ne", "nw") else "mast", set(arg.strip("-")), None
    axis, high = _SLOPES[arg]
    return "mast", set(axis), (high, 2 if name == "imageup2" else 1)


class PowerLineCellTest(unittest.TestCase):
    def test_keys_point_to_the_matching_cells(self):
        table = cells()
        for key, r, c in ami_dat.POWER_LINE_KEYS:
            kind, exits, slope = table[(r, c)]
            self.assertEqual((kind, set(exits), slope), expected(key), key)
        self.assertEqual(len(ami_dat.POWER_LINE_KEYS), len(table))

    def test_bend_cells_are_drawn_without_a_mast(self):
        # 描画は numpy で直に描くので、sheetlib を差し替えて読む。基礎のコンクリートの色があれば鉄塔がある（#1857）
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in ("sheetlib", "sheetlib.cells")}):
            sys.modules.pop("power", None)
            import power
            has_foot = lambda kind: bool((power.cell_image(power.K66, kind, "ne", None, False) == power.CONC[0]).all(-1).any())
            self.assertEqual((has_foot("mast"), has_foot("bend")), (True, False))

    def test_topspeed_keeps_the_default_line_of_the_pakset(self):
        # 本体は topspeed の最も小さい送電線を既定にする。pak128 の Powerline（999）より大きく、電圧の順
        speeds = {k: v["topspeed"] for k, v in ami_dat.POWER_LINE_VALUES.items()}
        self.assertEqual(set(speeds), set(catalog.POWER_LINES.values()))
        self.assertTrue(all(s > 999 for s in speeds.values()), speeds)
        self.assertLess(speeds["66"], speeds["275"])
        self.assertLess(speeds["275"], speeds["500"])


def dat(text):
    return dict(line.split("=", 1) for line in text.replace("\r", "").split("\n") if "=" in line and not line.startswith("#"))


class PowerSpanTest(unittest.TestCase):
    """橋・坑口・洞道（#1523）。本体が見る値と、絵のキーの揃い方"""
    def setUp(self):
        self.bridge, self.tunnel, self.under = (dat(f()) for f in (ami_dat.power_bridge_dat_text, ami_dat.power_tunnel_dat_text, ami_dat.power_under_dat_text))

    def test_values_follow_the_adr(self):
        for d, cost, upkeep in ((self.bridge, "60000", "30"), (self.tunnel, "90000", "710"), (self.under, "90000", "710")):
            self.assertEqual((d["waytype"], d["cost"], d["maintenance"], d["intro_year"]), ("power", cost, upkeep, "1952"), d["name"])

    def test_underground_does_not_replace_the_pakset_tunnel(self):
        # 地下の変電所の道具は、維持費の最も低い送電線のトンネルを選ぶ。pak128 の PowerTunnel（700）より大きくする
        self.assertGreater(int(self.tunnel["maintenance"]), 700)

    def test_bridge_ends_become_the_275kv_line(self):
        # 線の無い所へ架けたとき、本体は topspeed がこの値以下で一番速い線を端に敷く。275kV の線になる値にする
        limit = int(self.bridge["topspeed"])
        speeds = {n: ami_dat.POWER_LINE_VALUES[k]["topspeed"] for n, k in catalog.POWER_LINES.items()}
        self.assertEqual(max((s, n) for n, s in speeds.items() if s <= limit)[1], "ami_power_275")

    def test_bridge_back_keys_repeat_the_front(self):
        # 本体は 2 段の坂の絵を持つかを奥の絵の有無で決める。奥が空だと、2 段の坂で脚が地面に届かない 1 段の絵になる
        fronts = {k[len("front"):]: v for k, v in self.bridge.items() if k.startswith("front") and not k.startswith(("frontpillar", "frontimage2"))}
        self.assertEqual(fronts, {k[len("back"):]: v for k, v in self.bridge.items() if k.startswith("back")})
        ends = {f"{kind}{two}[{d}][{s}]" for kind in ("start", "ramp") for two in ("", "2") for d in "nsew" for s in (0, 1)}
        self.assertEqual(set(fronts), ends | {f"image[{a}][{s}]" for a in ("ns", "ew") for s in (0, 1)})
        self.assertEqual(len({fronts[k] for k in ends}), len(ends))

    def test_under_way_is_not_offered_as_a_tool(self):
        self.assertEqual(self.tunnel["way"], self.under["name"])
        self.assertEqual(self.under["system_type"], str(catalog.UNDERGROUND_SYSTEM_TYPE))
        self.assertTrue({"icon", "cursor"} <= set(self.under))  # 無いと本体の一覧に登録されない

    def test_under_has_every_direction_and_slope(self):
        dirs = {"-", *"nsew", "ns", "ew", "ne", "nw", "se", "sw", "nse", "nsw", "new", "sew", "nsew"}
        self.assertEqual({k for k in self.under if k.startswith("image[") and k.endswith("[0]")}, {f"image[{d}][0]" for d in dirs})
        self.assertEqual({k for k in self.under if k.startswith("imageup")}, {f"imageup{t}[{n}][{s}]" for t in ("", "2") for n in _SLOPES for s in (0, 1)})

    def test_under_keys_point_to_cells_with_the_same_exits(self):
        table = cells("power_portal.py", "UNDER_CELLS")
        for key, r, c in ami_dat.POWER_UNDER_KEYS:
            kind, exits = key[:-1].split("[")
            # 本体の diagonal[nw]・[ne] は南北、[sw]・[se] は東西の直線。端と無しは、向きの軸の直線の絵を使う
            want = ("ns" if exits in ("nw", "ne") else "ew") if kind == "diagonal" else exits.strip("-") or "ns"
            if len(want) == 1:
                want = "ns" if want in "ns" else "ew"
            self.assertEqual(set(table[r, c]), set(want), key)

    def test_portal_and_bridge_keys_point_to_their_cells(self):
        for snow in (0, 1):
            for c, d in enumerate("nwse"):  # 坑口のシートは列 = 坂の高い側、行 = 夏・雪（tunnel_sheet）
                self.assertEqual(self.tunnel[f"frontimage[{d}][{snow}]"].split(",")[0], f"ami_power_275_tunnel.{snow}.{c}")
            for row, kind in enumerate(("start", "ramp")):  # 橋のシートは行 0 = 坂の端・1 = 平地の端、雪は +2（bridge_sheet）
                for lev, two in enumerate(("", "2")):
                    for i, d in enumerate("nsew"):
                        self.assertEqual(self.bridge[f"front{kind}{two}[{d}][{snow}]"].split(",")[0],
                                         f"ami_power_275_bridge.{2 * snow + row}.{2 + 4 * lev + i}")


class PowerYardTest(unittest.TestCase):
    """見た目だけの変電設備（#1523）。シートの列は 向き × マス（y・x の小さい順）、行は 夏・雪の奥、夏・雪の光"""
    def test_values_keep_it_a_decoration(self):
        for name, size, cost in (("ami_power_substation_1x1", 1, 40000), ("ami_power_substation_2x2", 2, 40000)):
            d = dat(ami_dat.power_yard_dat_text(name))
            want = {"type": "cur", "chance": "0", "passengers": "0", "noconstruction": "1", "cost": str(cost), "dims": f"{size},{size},4"}
            self.assertEqual({k: d.get(k) for k in want}, want, name)
            self.assertNotIn("waytype", d)

    def test_drawing_side_matches_the_catalog_size(self):
        with open(os.path.join(_BLENDER, "power_yard.py"), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        kinds = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "KINDS")
        sides = {k.value: v.elts[1].value for k, v in zip(kinds.keys, kinds.values)}
        self.assertEqual({kind: n for kind, n, _cost in ami_dat.catalog.POWER_YARDS.values()}, sides)

    def test_keys_point_to_direction_tile_column_and_season_row(self):
        for name, n in (("ami_power_substation_1x1", 1), ("ami_power_substation_2x2", 2)):
            d = dat(ami_dat.power_yard_dat_text(name))
            want = {f"{kind}[{t}][{y}][{x}][0][0][{snow}]": f"{name}.{row + snow}.{t * n * n + y * n + x},-64,-96"
                    for kind, row in (("backimage", 0), ("frontimage", 2)) for t in range(4) for y in range(n) for x in range(n) for snow in (0, 1)}
            self.assertEqual({k: v for k, v in d.items() if "image[" in k}, want, name)


if __name__ == "__main__":
    unittest.main()
