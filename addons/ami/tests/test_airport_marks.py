"""空港の way の地面の印の置き方（tools/blender/sheetlib/airport.py の _stain_spots・_tile_edge_dist・_near・_finish。#934・#944）を、
bpy を差し替えて確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まり（油の染みはエプロンの角と端の升だけ。直線・T 字・十字には付けない）と、
寸法（誘導路の路肩の舗装 1/3 升、滑走路の路肩の升の滑走路の舗装 9.3/26.4 升、縁線 0.022 升、雪のぼかし 0.05 升）で直に書く。
"""
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
TOOLS = os.path.join(ROOT, "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


def load():
    """bpy を差し替えて airport.py を読む。読んだ後は sys.modules と sys.path を戻す"""
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n == "sheetlib" or n.startswith("sheetlib.")}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import airport
        return airport
    finally:
        sys.modules.update(saved)


A = load()

N, E, S, W = 1, 2, 4, 8
ENDS_AND_CORNERS = {0, N, E, S, W, N | E, E | S, S | W, W | N}  # 単独・行き止まり・カーブ
STRAIGHTS_AND_JUNCTIONS = {N | S, E | W, N | E | S, N | E | W, N | S | W, E | S | W, N | E | S | W}  # 直線・T 字・十字
OIL = {"oil", "oil_halo"}
SLUSH = {"slush2", "slush3"}
SAMPLES = [(i + 0.5) / 80 for i in range(80)]  # 染みの芯の直径（半径 0.035 以上）より細かい格子


def colours(fn, r):
    return {fn(r, u, v) for u in SAMPLES for v in SAMPLES}


def apron_masks(width, height):
    """width × height の升を全部エプロンで埋めたときの、升ごとのつながり方（隣に升があればつながる）"""
    out = {}
    for x in range(width):
        for y in range(height):
            out[(x, y)] = (N if y > 0 else 0) | (S if y < height - 1 else 0) | (W if x > 0 else 0) | (E if x < width - 1 else 0)
    return out


class OilStainTest(unittest.TestCase):
    def test_every_connection_is_covered(self):
        self.assertEqual(ENDS_AND_CORNERS | STRAIGHTS_AND_JUNCTIONS, set(range(16)))
        self.assertFalse(ENDS_AND_CORNERS & STRAIGHTS_AND_JUNCTIONS)

    def test_one_stain_only_on_ends_and_corners(self):
        for r in ENDS_AND_CORNERS:
            with self.subTest(r=r):
                self.assertEqual(len(A._stain_spots(r)), 1)
        for r in STRAIGHTS_AND_JUNCTIONS:
            with self.subTest(r=r):
                self.assertEqual(A._stain_spots(r), [])

    def test_5x5_apron_stains_only_the_four_corners(self):
        stained = {cell for cell, r in apron_masks(5, 5).items() if A._stain_spots(r)}
        self.assertEqual(stained, {(0, 0), (4, 0), (0, 4), (4, 4)})

    def test_corner_stains_are_placed_differently(self):
        # 4 隅が同じ場所だと、並べたときに同じ絵の繰り返しに見える
        spots = [A._stain_spots(r)[0][:2] for r in (N | E, E | S, S | W, W | N)]
        for i, (u0, v0) in enumerate(spots):
            for u1, v1 in spots[i + 1:]:
                self.assertGreater(abs(u0 - u1) + abs(v0 - v1), 0.05)

    def test_drawn_colours(self):
        for kind in ("apron", "apron_line"):
            summer = A._finish(A.KINDS[kind](None), kind, None, False)
            winter = A._finish(A.KINDS[kind](None), kind, None, True)
            for r in range(16):
                with self.subTest(kind=kind, r=r):
                    self.assertEqual(colours(summer, r) & OIL, OIL if r in ENDS_AND_CORNERS else set())  # 芯とにじみの両方
                    self.assertFalse(colours(winter, r) & OIL)  # 雪の絵には描かない

    def test_sheet_cells_cover_every_connection(self):
        self.assertEqual({A._mask_of(name) for name in A._CELLS.values()}, set(range(16)))

    def test_stain_does_not_paint_over_joints_or_lines(self):
        for kind in ("apron", "apron_line"):
            base = A.KINDS[kind](None)
            summer = A._finish(base, kind, None, False)
            with mock.patch.object(A, "_stain_at", lambda r, u, v: "oil"):
                for u in SAMPLES:
                    for v in SAMPLES:
                        c = base(N | E, u, v)
                        self.assertEqual(summer(N | E, u, v), "oil" if c == "concrete" else c)


class TileEdgeDistTest(unittest.TestCase):
    U, V = 0.2, 0.7  # 4 辺からの距離が全部違う点（北 0.7・南 0.3・西 0.2・東 0.8）

    def dist(self, kind, side, r):
        return A._tile_edge_dist(kind, side, r, self.U, self.V)

    def test_straight_shoulder_faces_the_centre_tile(self):
        # back = 北・西の脇の升、front = 南・東の脇の升
        self.assertAlmostEqual(self.dist("shoulder", "back", N | S), 0.8)
        self.assertAlmostEqual(self.dist("shoulder", "front", N | S), 0.2)
        self.assertAlmostEqual(self.dist("shoulder", "back", E | W), 0.3)
        self.assertAlmostEqual(self.dist("shoulder", "front", E | W), 0.7)

    def test_dead_end_and_t_junction_shoulder(self):
        self.assertAlmostEqual(self.dist("shoulder", "back", N), 0.8)  # 南北の行き止まり: 東の辺
        self.assertAlmostEqual(self.dist("shoulder", "back", N | E | W), 0.3)  # 東西が通る T 字: 南の辺

    def test_inner_corner_takes_the_nearer_of_two_edges(self):
        for kind in ("shoulder", "outer"):
            self.assertAlmostEqual(self.dist(kind, "back", N | E), 0.2)  # 南 0.3 と西 0.2 の近い方

    def test_no_pavement_beside(self):
        self.assertEqual(self.dist("shoulder", "back", 0), 1.0)
        self.assertEqual(self.dist("outer", "back", N), 1.0)  # 内の辺は曲がりの外側の路肩に接する
        self.assertEqual(self.dist("rw_shoulder", ("ns", "back"), N | S), 1.0)
        self.assertEqual(self.dist("taxiway", None, N | S), 1.0)

    def test_runway_inner_corner_uses_the_taxiway_edge(self):
        # 南北の滑走路の隅（北と東につながる）の誘導路の側は南の辺、東西の滑走路では西の辺
        self.assertAlmostEqual(self.dist("rw_shoulder", ("ns", "back"), N | E), 0.3)
        self.assertAlmostEqual(self.dist("rw_shoulder", ("ew", "back"), N | E), 0.2)
        self.assertAlmostEqual(self.dist("rw_shoulder", ("ew", "back"), E | S), 0.2)


class NearTest(unittest.TestCase):
    def test_returns_the_nearest_step(self):
        def fn(r, u, v):
            return "asphalt" if u < 0.5 else "shoulder"
        self.assertEqual(A._near(fn, 0, 0.505, 0.5, ("asphalt",), 0.03), 1)
        self.assertEqual(A._near(fn, 0, 0.515, 0.5, ("asphalt",), 0.03), 2)
        self.assertEqual(A._near(fn, 0, 0.525, 0.5, ("asphalt",), 0.03), 3)
        self.assertEqual(A._near(fn, 0, 0.54, 0.5, ("asphalt",), 0.03), 0)

    def test_looks_in_all_four_directions(self):
        sides = {"west": lambda u, v: u < 0.5, "east": lambda u, v: u >= 0.5, "north": lambda u, v: v < 0.5, "south": lambda u, v: v >= 0.5}
        # 境から 0.008: 真っすぐの 1 段目（0.01）は届き、斜めの 1 段目（0.007）は届かない
        at = {"west": (0.508, 0.3), "east": (0.492, 0.3), "north": (0.3, 0.508), "south": (0.3, 0.492)}
        for name, paved in sides.items():
            with self.subTest(side=name):
                fn = lambda r, u, v: "asphalt" if paved(u, v) else "shoulder"
                self.assertEqual(A._near(fn, 0, *at[name], ("asphalt",), 0.03), 1)

    def test_looks_diagonally(self):
        def fn(r, u, v):
            return "asphalt" if u < 0.5 and v < 0.5 else "shoulder"
        self.assertEqual(A._near(fn, 0, 0.51, 0.51, ("asphalt",), 0.03), 2)

    def test_does_not_look_outside_the_tile(self):
        def fn(r, u, v):
            return "shoulder" if 0 <= u < 1 and 0 <= v < 1 else "asphalt"
        for u, v in ((0.005, 0.5), (0.995, 0.5), (0.5, 0.005), (0.5, 0.995)):
            self.assertEqual(A._near(fn, 0, u, v, ("asphalt",), 0.03), 0)


class ShoulderFinishTest(unittest.TestCase):
    def fn(self, kind, side, snow):
        return A._finish(A.KINDS[kind](side), kind, side, snow)

    def test_dark_edge_beside_the_next_tile(self):
        # 南北の誘導路の back の路肩: 舗装に接する辺は東（u = 1）
        summer = self.fn("shoulder", "back", False)
        self.assertEqual(summer(N | S, 0.979, 0.5), "edge_dark")
        self.assertEqual(summer(N | S, 0.977, 0.5), "shoulder")
        self.assertEqual(self.fn("outer", "back", False)(N | S, 0.99, 0.5), "edge_dark")

    def test_snow_blends_toward_the_next_tile(self):
        winter = self.fn("shoulder", "back", True)
        got = [winter(N | S, u, 0.5) for u in (0.99, 0.97, 0.96, 0.90)]
        self.assertEqual(got, ["edge_dark", "slush2", "slush3", "shoulder"])
        self.assertFalse(colours(self.fn("shoulder", "back", False), N | S) & SLUSH)
        self.assertEqual(self.fn("outer", "back", True)(N | S, 0.97, 0.5), "slush2")

    def test_every_snow_step_appears(self):
        # 決めた段がどれも絵に出る（#963。縁線に全部隠れる段を持たない）
        self.assertEqual(set(A.SLUSH), SLUSH)
        used = set()
        for kind, side in (("shoulder", "back"), ("rw_shoulder", ("ns", "back"))):
            used |= colours(self.fn(kind, side, True), N | S)
        self.assertEqual(used & SLUSH, SLUSH)

    def test_snow_step_colours(self):
        # 路肩の雪と舗装の雪を、舗装に近い段から 0.48・0.24 で混ぜる
        snow = A._RGB[True]
        for name, t in (("slush2", 0.48), ("slush3", 0.24)):
            for got, a, b in zip(snow[name], snow[A.SHOULDER], snow[A.ASPHALT]):
                self.assertAlmostEqual(got, a * (1 - t) + b * t)

    def test_snow_blends_toward_pavement_in_the_same_tile(self):
        winter = self.fn("rw_shoulder", ("ns", "back"), True)
        edge = 1 - 9.3 / 26.4
        got = [winter(N | S, edge - d, 0.5) for d in (0.01, 0.03, 0.04, 0.10)]
        self.assertEqual(got, ["edge_dark", "slush2", "slush3", "shoulder"])

    def test_dark_edge_beside_pavement_in_the_same_tile(self):
        # 滑走路の路肩の升には滑走路の舗装（東の辺から 9.3/26.4 升）が入り、その外の縁に線が付く
        summer = self.fn("rw_shoulder", ("ns", "back"), False)
        edge = 1 - 9.3 / 26.4
        self.assertEqual(summer(N | S, edge - 0.01, 0.5), "edge_dark")
        self.assertEqual(summer(N | S, edge - 0.10, 0.5), "shoulder")

    def test_dark_edge_on_the_taxiway_corner(self):
        # 曲がり（北と東）の誘導路は、外側（南西）の角に路肩が出る。舗装（中心 (1, 0)・半径 1 升の弧）の外に縁線
        summer = A._finish(A.KINDS["taxiway"](None), "taxiway", None, False)
        d = 0.5 ** 0.5  # 南西の向き
        for rho, want in ((0.99, "asphalt"), (1.01, "edge_dark"), (1.10, "shoulder")):
            self.assertEqual(summer(N | E, 1 - rho * d, rho * d), want)

    def test_runway_is_left_alone(self):
        fn = A.KINDS["runway"](None)
        for snow in (False, True):
            self.assertIs(A._finish(fn, "runway", None, snow), fn)


if __name__ == "__main__":
    unittest.main()
