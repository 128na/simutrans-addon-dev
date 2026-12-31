"""空港の way の地面の印の置き方（tools/blender/sheetlib/airport.py の taxiway_colour・runway_colour・_tile_edge_dist。#934・#944・#1764）と、
面の塗り（_way_face・_noise・_lamps・_shade など。#1216）を、bpy を差し替えて確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まり（T 字・十字の線は、まっすぐと、曲がりの升と同じ弧。エプロンに染みは無い）と、
寸法（誘導路の路肩の舗装 1/3 升、滑走路の路肩の升の滑走路の舗装 9.3/26.4 升、縁線 0.022 升）で直に書く。面の塗りは、升の境でつながることを見る。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np  # (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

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


def paint(kind, side, r, snow):
    """升の面の色（[v][u][RGB]。画面に写す前）"""
    p, f = A.Paint(), A._way_face(kind, side, r)
    with mock.patch.object(A, "_raster", lambda q, cy: q):
        p = A._face_rgb(f, snow, 0)
    out = np.zeros((*p.key.shape, 3))
    for k, table in enumerate(p.tables):
        on = p.key == k
        out[on] = np.array(table, float)[np.rint(p.val[on]).astype(int)]
    return out


class TaxiwaySwitchTest(unittest.TestCase):
    """大型の誘導路の分岐の絵（#1825）。本体の weg.cc の決まりから直に書く: T 字の幹 b は無い向きの反対で、
    1 の絵は幹の先が s1 へ曲がる側の斜めの足が n1、2 の絵はその逆"""

    MID = {"n": (0.5, 0.0), "s": (0.5, 1.0), "w": (0.0, 0.5), "e": (1.0, 0.5)}
    CASES = {"nse1": ("e", "n", "s"), "nse2": ("e", "s", "n"), "nsw1": ("w", "s", "n"), "nsw2": ("w", "n", "s"),
             "new1": ("n", "e", "w"), "new2": ("n", "w", "e"), "sew1": ("s", "w", "e"), "sew2": ("s", "e", "w")}   # キー: (幹, 斜めの足, 弧の先)

    # 枝と斜めの足の角の、斜め向かいの升。後に描かれる升（画面の下か、同じ高さの右）なら手前の絵
    CORNER = {"en": (1, -1), "es": (1, 1), "sw": (-1, 1), "nw": (-1, -1)}
    IN_FRONT = {"nse1", "nse2", "new1", "sew2"}

    def test_lines_and_only_the_corner_outside_the_tile(self):
        for key, (b, leg, branch) in self.CASES.items():
            with self.subTest(key=key), mock.patch.object(A, "_piece", lambda tile, colour, *a, **k: (tile, colour)), \
                    mock.patch.object(A, "_clear_north", lambda piece: piece), \
                    mock.patch.object(A, "_compose", lambda name, pieces, lamps=(): pieces):
                back, front = A._switch_cells("x", "taxiway", key, False)
                corner_tile = self.CORNER["".join(sorted(b + leg))]
                outside = front if key in self.IN_FRONT else back[1:]
                self.assertEqual([tile for tile, _ in outside], [corner_tile])   # 隣の升は、枝と斜めの足の角の三角だけ
                self.assertEqual(front is not None, key in self.IN_FRONT)
                self.assertEqual(len(back), 1 if front else 2)
                junction = back[0][1]

                def mid(c):
                    return tuple((self.MID[b][i] + self.MID[c][i]) / 2 for i in (0, 1))

                corner = [self.MID[b][i] + self.MID[branch][i] - 0.5 for i in (0, 1)]
                arc = [abs(c - 0.5 * 0.5 ** 0.5) for c in corner]   # 弧の中点
                self.assertEqual(junction(*mid(leg)), A.YELLOW)     # 斜めの足の弦
                self.assertEqual(junction(*mid(branch)), A.ASPHALT)
                self.assertEqual(junction(*arc), A.YELLOW)          # もう一方への弧
                self.assertEqual(junction(0.5, 0.5), A.YELLOW)      # まっすぐの線


class ApronLineTurnTest(unittest.TestCase):
    """誘導線付きのエプロンの斜めと分岐の線（#2014）。大型の誘導路と同じ形の黄色を、エプロンの舗装に重ねる"""

    @staticmethod
    def colour(face, u, v):
        return face.mat[int(v * len(face.mat)), int(u * len(face.mat))]

    def test_switch_lines(self):
        mid = TaxiwaySwitchTest.MID
        for key, (b, leg, branch) in TaxiwaySwitchTest.CASES.items():
            with self.subTest(key=key):
                face = A._apron_line_face("switch_", key)

                def between(c):
                    return [(mid[b][i] + mid[c][i]) / 2 for i in (0, 1)]

                corner = [mid[b][i] + mid[branch][i] - 0.5 for i in (0, 1)]
                arc = [abs(c - 0.5 * 0.5 ** 0.5) for c in corner]
                self.assertEqual(self.colour(face, *between(leg)), A.YELLOW)
                self.assertNotEqual(self.colour(face, *between(branch)), A.YELLOW)
                self.assertEqual(self.colour(face, *arc), A.YELLOW)
                self.assertEqual(self.colour(face, 0.5, 0.5), A.YELLOW)

    def test_diagonal_lines(self):
        for key, point in (("ne", (0.75, 0.25)), ("nw", (0.25, 0.25)), ("sw", (0.25, 0.75)), ("se", (0.75, 0.75))):
            with self.subTest(key=key):
                face = A._apron_line_face("diag_", key)
                self.assertEqual(self.colour(face, *point), A.YELLOW)
                self.assertNotIn(self.colour(face, 0.5, 0.5), (A.YELLOW, A.ASPHALT))


class RunwaySwitchTest(unittest.TestCase):
    """大型の滑走路の分岐の絵（#1865）: 黄色の線は、斜めの足の側がまっすぐ、反対の側が半径 0.29 升の円弧。舗装・白い破線・タイヤの跡は T 字の絵のまま"""

    MID, CASES = TaxiwaySwitchTest.MID, TaxiwaySwitchTest.CASES
    BIT = {"n": N, "e": E, "s": S, "w": W}

    def at(self, b, leg, along, up):
        """斜めの足の辺から滑走路に沿って along 升、中心線から枝の側へ up 升の点"""
        q, p = self.MID[leg], self.MID[b]
        return tuple(q[i] + (0.5 - q[i]) * 2 * along + (p[i] - 0.5) * 2 * up for i in (0, 1))

    def test_lines(self):
        for key, (b, leg, _) in self.CASES.items():
            mat = A._runway_switch_face(key).mat

            def colour(along, up):
                u, v = self.at(b, leg, along, up)
                return mat[int(v * A.FACE_N), int(u * A.FACE_N)]

            with self.subTest(key=key):
                self.assertEqual(colour(0.10, 0.10), A.YELLOW)      # 斜めの線を、まっすぐ足の辺の真ん中まで
                self.assertEqual(colour(0.40, 0.40), A.YELLOW)
                self.assertEqual(colour(0.707 - 0.293, 0.293), A.YELLOW)   # 円弧（中心は足の辺から 0.707 升・中心線から 0.293 升）の、足の側の端
                self.assertEqual(colour(0.707 - 0.207, 0.293 - 0.207), A.YELLOW)
                self.assertEqual(colour(0.707 + 0.207, 0.293 - 0.207), A.ASPHALT)   # 円の残りは描かない
                self.assertEqual(colour(0.853, 0.147), A.ASPHALT)   # T 字の絵の、もう一方への弧は無い

    def test_only_the_lines_and_the_wheel_marks_differ_from_the_t_junction(self):
        for key, (b, leg, _) in self.CASES.items():
            with self.subTest(key=key):
                r = sum(self.BIT[c] for c in key[:-1])
                tee, face = A._way_face("runway", None, r), A._runway_switch_face(key)
                np.testing.assert_array_equal(face.mat == A.WHITE, tee.mat == A.WHITE)
                self.assertEqual(set(np.unique(face.mat)), {A.WHITE, A.YELLOW, A.ASPHALT})
                self.assertIs(face.runs, tee.runs)
                np.testing.assert_array_equal(np.isinf(face.wheel), np.isinf(tee.wheel))


class TaxiwayDiagonalTest(unittest.TestCase):
    """大型の誘導路の斜めの絵（#1865）: 草地用は幅 1 升の舗装と黄色の線だけで、路肩は描かない。舗装の先は角の升だけ。エプロン版はエプロンの舗装を敷く"""

    CORNER = {"ne": (1, -1), "sw": (-1, 1), "nw": (-1, -1), "se": (1, 1)}   # つながる 2 辺の角の斜め向かい
    IN_FRONT = {"ne", "se"}                                                 # 角の升の地面が後に描かれ、手前の絵が要る向き

    def cells(self, key, kind="taxiway"):
        with mock.patch.object(A, "_piece", lambda tile, colour, *a, **k: (tile, colour)), \
                mock.patch.object(A, "_clear_north", lambda piece: piece), \
                mock.patch.object(A, "_compose", lambda name, pieces, lamps=(): pieces):
            back, front = A._diagonal_cells("x", kind, key, False)
        return dict(back), dict(front or ())

    def test_pavement_is_one_tile_wide_and_has_no_shoulder(self):
        colour = self.cells("ne")[0][(0, 0)]

        def at(metres):   # 中心線（u - v = 0.5）から直角に metres だけ離れた点
            d = metres / 26.4 / 2 ** 0.5
            return colour(0.75 - d, 0.25 + d)

        self.assertEqual(at(0), A.YELLOW)
        self.assertEqual(at(13.2 - 0.3), A.ASPHALT)
        self.assertIsNone(at(13.2 + 0.3))
        grid = [(i + 0.5) / 40 for i in range(40)]
        for key in self.CORNER:
            back, front = self.cells(key)
            for tile, colour in {**back, **front}.items():
                with self.subTest(key=key, tile=tile):
                    self.assertNotIn(A.SHOULDER, {colour(tile[0] + a, tile[1] + b) for a in grid for b in grid})

    def test_only_the_small_corner_leaves_the_tile(self):
        grid = [(i + 0.5) / 40 for i in range(40)]
        for key, tile in self.CORNER.items():
            with self.subTest(key=key):
                back, front = self.cells(key)
                self.assertEqual(set(back) | set(front), {(0, 0), tile})
                self.assertEqual(set(front), {tile} if key in self.IN_FRONT else set())
                colours = [{**back, **front}[tile](tile[0] + a, tile[1] + b) for a in grid for b in grid]
                self.assertEqual(set(colours), {None, A.ASPHALT})
                self.assertLess(sum(c is not None for c in colours) / len(colours), 0.05)   # 1 辺 0.21 升の三角

    def test_apron_kind_has_no_corner(self):
        for key in self.CORNER:
            back, front = self.cells(key, "taxiway_apron")
            with self.subTest(key=key):
                self.assertNotIn(self.CORNER[key], {**back, **front})
                self.assertEqual(bool(front), key != "se")


class ApronTaxiwayTest(unittest.TestCase):
    """エプロン版の誘導路（#1792）: 升に地面の見える所が無く、曲がり以外は大型の誘導路と同じ形"""

    def test_fills_the_tile_and_differs_only_on_curves(self):
        points = [(i + 0.5) / 40 for i in range(40)]
        for r in range(16):
            with self.subTest(r=r):
                apron = [A.KINDS["taxiway_apron"](None)(r, u, v) for u in points for v in points]
                plain = [A.taxiway_colour(r, u, v) for u in points for v in points]
                self.assertNotIn(None, apron)
                self.assertNotIn(A.SHOULDER, apron)
                if not A.is_corner(r):
                    self.assertEqual(apron, plain)
                    continue
                for a, p in zip(apron, plain):
                    if p in (None, A.SHOULDER):   # 舗装の外と縁の帯は、エプロンの舗装だけ
                        self.assertIn(a, (A.CONCRETE, A.JOINT))
                    else:
                        self.assertEqual(a, p)

    def test_lamps_and_bands_match_the_taxiway(self):
        for r in range(16):
            with self.subTest(r=r):
                self.assertEqual(A._lamps("taxiway_apron", None, r), A._lamps("taxiway", None, r))
                runs, wheel = A._bands("taxiway_apron", None, r)
                plain_runs, plain_wheel = A._bands("taxiway", None, r)
                self.assertEqual(runs, plain_runs)
                np.testing.assert_array_equal(wheel, plain_wheel)


class GuideLineTest(unittest.TestCase):
    """黄色の線の形（#1764）: T 字・十字は、向かい合う辺をまっすぐ、隣り合う辺の組を曲がりの升と同じ弧でつなぐ"""
    EDGES = {N: (0.5, 0.001), E: (0.999, 0.5), S: (0.5, 0.999), W: (0.001, 0.5)}
    D = 0.5 / 2 ** 0.5   # 弧（角を中心に半径 0.5 升）の真ん中の点の、角からの u・v の距離
    TURNS = {N | E: (1 - D, D), E | S: (1 - D, 1 - D), S | W: (D, 1 - D), W | N: (D, D)}

    def yellow(self, r, u, v):
        return A.taxiway_colour(r, u, v) == "yellow"

    def test_junctions_turn_on_the_same_arc_as_the_curve_tile(self):
        for r in (N | E | S, N | E | W, N | S | W, E | S | W, N | E | S | W):
            for turn, (u, v) in self.TURNS.items():
                with self.subTest(r=r, turn=turn):
                    self.assertEqual(self.yellow(r, u, v), r & turn == turn)
                    if r & turn == turn:
                        self.assertTrue(self.yellow(turn, u, v))

    def test_junctions_reach_every_connected_edge(self):
        for r in range(16):
            for side, (u, v) in self.EDGES.items():
                with self.subTest(r=r, side=side):
                    self.assertEqual(self.yellow(r, u, v), bool(r & side))

    def test_straight_through_only_between_opposite_edges(self):
        self.assertTrue(self.yellow(N | E | S, 0.5, 0.5))
        self.assertFalse(self.yellow(N | E | S, 0.7, 0.5))   # 枝には直線が無い
        self.assertTrue(self.yellow(15, 0.7, 0.5))

    def test_runway_exit_turns_and_the_dash_stays_on_top(self):
        r = E | W | N   # 東西の滑走路から北へ出る
        self.assertEqual(A.runway_colour(r, *self.TURNS[N | E]), "yellow")
        self.assertEqual(A.runway_colour(r, *self.TURNS[W | N]), "yellow")
        self.assertEqual(A.runway_colour(r, 0.5, 0.25), "asphalt")   # 前の直線の枝は無い
        for u in np.linspace(0.201, 0.799, 40):   # 中心の破線は、弧が重なっても白のまま
            self.assertEqual(A.runway_colour(r, u, 0.5), "white")
        self.assertTrue(A._on_turn(r, 0.79, 0.47))   # 弧と破線が重なる点
        self.assertEqual(A.runway_colour(r, 0.79, 0.47), "white")
        for turn, (u, v) in self.TURNS.items():   # 十字も 4 つの弧
            self.assertEqual(A.runway_colour(15, u, v), "yellow", turn)

    def test_apron_line_keeps_the_yellow_lines_on_the_pavement(self):
        for r in (N | E | S, 15):
            u, v = self.TURNS[N | E]
            self.assertEqual(A.apron_line_colour(r, u, v), "yellow")
            self.assertNotEqual(A.apron_line_colour(r, 0.25, 0.25), "yellow")
            colours = {tuple(c) for c in paint("apron_line", None, r, False).reshape(-1, 3)}
            self.assertIn(A.YELLOW_PAINT, colours)
            self.assertTrue(colours & {tuple(c) for c in A.PAVE["concrete"]})

    def test_apron_has_no_stains(self):
        greys = {tuple(c) for c in A.PAVE["concrete"]}
        for r in range(16):
            for snow in (False, True):
                with self.subTest(r=r, snow=snow):
                    face = paint("apron", None, r, snow)
                    other = {tuple(c) for c in face.reshape(-1, 3)} - greys
                    self.assertEqual(other - {tuple(c) for c in A.SNOW}, set())

    def test_sheet_cells_cover_every_connection(self):
        self.assertEqual({A._mask_of(name) for name in A._CELLS.values()}, set(range(16)))

    def test_junction_lamps_sit_on_the_lines(self):
        self.assertEqual(len(A._lamps("taxiway", None, N | E | S)), 4)   # まっすぐの 2 辺に 1 つずつ、弧に 2 つ
        for r in range(1, 16):
            for name, u, v, w, h in A._lamps("taxiway", None, r):
                with self.subTest(r=r, u=u, v=v):
                    self.assertTrue(self.yellow(r, u, v))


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


class FaceTest(unittest.TestCase):
    def test_noise_is_continuous_across_the_tile_border(self):
        # 1 升で一周する模様: 端と端の差が、中の隣どうしの差より大きくならない
        for args in ((21, 0.6, 0.6), (31, 0.9, 0.035, "ew"), (5, 0.30, 0.30)):
            n = A._noise(*args)
            for axis in (0, 1):
                inner = np.abs(np.diff(n, axis=axis)).max()
                wrap = np.abs(np.take(n, 0, axis) - np.take(n, -1, axis)).max()
                self.assertLessEqual(wrap, inner * 1.01, args)

    def test_dark_edge_line(self):
        # 路肩の、舗装に接する 0.022 升: 隣の升の舗装（南北の back の路肩は東の辺）と、同じ升の中の舗装（滑走路の路肩・曲がり）
        line, plain = A.PAVE["slab"][1], A.PAVE["shoulder"][0]
        n = A.FACE_N
        face = paint("shoulder", "back", N | S, False)
        self.assertEqual(tuple(face[n // 2, int(0.985 * n)]), line)
        self.assertEqual(tuple(face[n // 2, int(0.95 * n)]), plain)
        edge = 1 - 9.3 / 26.4
        face = paint("rw_shoulder", ("ns", "back"), N | S, False)
        self.assertEqual(tuple(face[n // 2, int((edge - 0.01) * n)]), line)
        self.assertEqual(tuple(face[n // 2, int((edge - 0.10) * n)]), plain)

    def test_snow_bank_continues_across_tiles(self):
        # 雪の縁の、舗装からの距離: 曲がりの外側の端の升は、腕の先で路肩の升とつながる
        n = A.FACE_N
        outer = A._way_face("outer", "back", S)
        straight = A._way_face("shoulder", "back", N | S)
        band = outer.mat[-1] == "shoulder"
        self.assertTrue(band.any())
        self.assertLess(np.abs(outer.paved[-1] - straight.paved[0])[band].max(), 2 / n)

    def test_snow_leaves_pavement_beside_the_runway(self):
        # 雪は路肩の外寄りだけ: 舗装の際は雪が無く、路肩の外の辺は雪
        n = A.FACE_N
        face = paint("shoulder", "back", N | S, True)
        snow = {tuple(c) for c in A.SNOW}
        for j in range(0, n, 20):
            self.assertNotIn(tuple(face[j, int(0.96 * n)]), snow)
            self.assertIn(tuple(face[j, int(0.70 * n)]), snow)

    def test_lamps(self):
        def names(kind, side, r):
            return [x[0] for x in A._lamps(kind, side, r)]
        self.assertEqual(names("rw_shoulder", ("ew", "back"), E | W), ["light_white"] * 2)
        self.assertEqual(names("taxiway", None, E | W), ["window_lit2"] * 2)
        self.assertEqual(names("taxiway", None, N | E), ["window_lit2"] * 2)
        for kind, side in (("apron", None), ("runway", None), ("shoulder", "back")):
            self.assertEqual(names(kind, side, E | W), [])

    def test_runway_bands_continue_across_tiles(self):
        # 滑走路の暗い帯（タイヤの跡・舗装の継ぎ目）は、曲がり・十字・T 字の升の、滑走路が続く辺で直線の升とつながる（#1216）
        def dark(r, side, kind="runway"):
            face = (paint(kind, None, r, False) == A.PAVE["asphalt"][1]).all(-1)
            return {N: face[0], S: face[-1], W: face[:, 0], E: face[:, -1]}[side]

        def assert_joined(r, side, kind="runway"):
            axis = N | S if side in (N, S) else E | W
            here, there = dark(r, side), dark(axis, A.OPP[side], kind)
            self.assertGreater(here.sum(), 0.1 * A.FACE_N, (r, side))
            # 線と破線の白・黄は升の端に無い。食い違いは帯の縁の 1 目ほどまで
            self.assertLess((here != there).sum(), 0.03 * A.FACE_N, (r, side))

        for r in (N | E, E | S, S | W, W | N, 15):
            for side in A.arms(r):
                assert_joined(r, side)
        for branch in (N, E, S, W):   # T 字: 通る向きは滑走路、枝は誘導路の車輪の帯
            r = 15 - A.OPP[branch]
            for side in A.arms(r):
                assert_joined(r, side, "taxiway" if side == branch else "runway")

    def test_runway_curve_has_one_dash_along_the_arc(self):
        # 曲がりの中心の破線は弧に沿う。直線の 2 本を重ねた白い「×」にしない（#1222）
        for r, (cu, cv) in ((N | E, (1, 0)), (E | S, (1, 1)), (S | W, (0, 1)), (W | N, (0, 0))):
            self.assertEqual(A.runway_colour(r, 0.5, 0.5), "asphalt", r)
            d = 0.5 / 2 ** 0.5
            self.assertEqual(A.runway_colour(r, abs(cu - d), abs(cv - d)), "white", r)

    def test_threshold_stripes_are_evenly_spaced_across_the_tiles(self):
        # 末端の横断帯: 舗装 45m の幅（路肩の升・中央の升・路肩の升）をまたいで、幅 1.8m の 12 本が 1.8m おき、まん中だけ 3.6m（#1351）
        m, side_w, step = 26.4, (45 - 26.4) / 2 / 26.4, 0.001
        for axis, bit in (("ew", E), ("ns", S)):
            with self.subTest(axis=axis):
                def colour(x):
                    c, t = (x if 0 <= x < 1 else x % 1), 0.3
                    u, v = (t, c) if axis == "ew" else (c, t)
                    if 0 <= x < 1:
                        return A.runway_colour(bit, u, v)
                    return A.rw_shoulder_colour(axis, "back" if x < 0 else "front", bit, u, v)

                white = [colour(-side_w + (i + 0.5) * step) == "white" for i in range(int((1 + 2 * side_w) / step))]
                edges = [i for i in range(1, len(white)) if white[i] != white[i - 1]]
                self.assertEqual(len(edges), 24)  # 12 本の始めと終わり
                lengths = np.diff(edges) * step * m
                want = [1.8] * 23
                want[11] = 3.6
                np.testing.assert_allclose(lengths, want, atol=2 * step * m)
                self.assertAlmostEqual(edges[0] * step * m, 0.9, delta=2 * step * m)

    def test_overrun_covers_the_row_the_way_leaves_open(self):
        # 過走帯の升は、手前の way が空ける行まで塗る（空けると境に地面の点線が出た。#1216）。舗装の無い升は広げない
        cy = A.GROUND_CY + A.BUILDING_DROP
        own = np.roll(A._ground_mask(None, None, A.ROAD_CY), A.BUILDING_DROP, 0) > 0
        empty = np.zeros((A.CELL, A.CELL))
        for name, want in (("asphalt", own), ("", np.zeros_like(own))):
            face = A.Face(np.full((A.FACE_N, A.FACE_N), name, dtype=object))
            self.assertTrue(((A._fill_way_edge(empty, face, cy) == 255) == want).all(), name)

    def test_shade_keeps_greys_on_the_safe_steps(self):
        greys = np.array([A.PAVE["concrete"]], float)
        for x in A._shade(greys)[0]:
            self.assertIn(int(x[1]) // 8, A.GREY_STEPS)

    def test_chevrons_have_no_loose_tips(self):
        # 過走帯の山形は、末端の近く（a < 0.2）では両脇（c > 0.6）に切れ端を残さない（#1216）
        for i in range(20):
            for k in range(60, 80):
                self.assertNotEqual(A.overrun_colour(0.15 + 0.05 * i / 20, k / 100), "yellow")


class SheetPathTest(unittest.TestCase):
    """本番の描く経路（airport_sheet・airport_building_sheet）が、灯りのマスクと、縁の 1 行の広げを絵に入れる。描画と読み書きだけを差し替える"""

    def draw(self, cy, only, fn, *args, solids=False, **patch):
        """fn を流して {ファイル名: 絵}。描画は、タイルの中心が cy 行目の地面の菱形だけが不透明な絵。面の色は見ないので塗らない（遅い）"""
        files = {}
        blank = np.zeros((A.CELL, A.CELL, 4), np.uint8)
        blank[np.roll(A._ground_mask(None, None, A.GROUND_CY), cy - A.GROUND_CY, 0) > 0] = (100, 100, 100, 255)

        def render(name):
            files[name + ".png"] = blank.copy()
            return name + ".png"

        A.bpy.context.scene.objects = [mock.MagicMock(type="MESH")] if solids else []
        patch.update({n: mock.DEFAULT for n in ("clear_models", "set_anchor", "named_materials", "make_sheet", "_own", "_build_light_objects")})
        with mock.patch.multiple(A, ONLY=only, render_cell=render, load_rgba8=files.__getitem__, save_rgba=files.__setitem__,
                                 save_empty_cell=lambda d, base: base + "_empty.png",
                                 _build=lambda fn, r: [mock.MagicMock()], _s=mock.MagicMock(WORK="w", SRC="s"),
                                 _face_rgb=lambda *a: np.zeros((A.CELL, A.CELL, 3)), **patch), \
                mock.patch.object(A.os.path, "exists", files.__contains__):
            fn(*args)
        return files

    def lamp_codes(self, image):
        return set(np.unique(image[..., 0][image[..., 3] > 0]))

    def code(self, name):
        return A._code(A.SPECIAL_NAMES.index(name))

    def test_way_sheet_has_lamps(self):
        for kind, side, name in (("taxiway", None, "window_lit2"), ("rw_shoulder", ("ew", "back"), "light_white")):
            files = self.draw(A.ROAD_CY, ("ew",), A.airport_sheet, "x", kind, side)
            for cell in ("x_ew", "x_snow_ew"):
                self.assertEqual(self.lamp_codes(files[cell + "_mask.png"]), {self.code(name)}, cell)

    def test_overrun_sheet_has_red_lamps_and_the_wide_edge(self):
        own = np.roll(A._ground_mask(None, None, A.ROAD_CY), A.BUILDING_DROP, 0) > 0
        o = A.AIRPORT_BUILDINGS["overrun"]
        face = A._building_face(o, A._frames(o["width"], o["length"])[0][2], 1, 3)   # 見る升の面だけを使い回す（1 面が遅い）
        for solids in (False, True):   # 板だけの升と、進入灯の立体がある升は、別の枝を通る
            with self.subTest(solids=solids):
                files = self.draw(A.GROUND_CY + A.BUILDING_DROP, ("r0",), A.airport_building_sheet, "x.png", "overrun",
                                  solids=solids, _building_face=lambda *a: face)
                for cell in ("x_r0_1_3", "x_snow_r0_1_3"):   # 滑走路に接する真ん中の升
                    self.assertEqual(self.lamp_codes(files[cell + "_mask.png"]), {self.code("light_red")}, cell)
                    self.assertTrue((files[cell + ".png"][..., 3][own] == 255).all(), cell)


class SidesShoulderTest(unittest.TestCase):
    """間が 1 升の列の両脇の路肩（#1953）"""

    def test_both_sides_and_mouth(self):
        ns, mid = N | S, 0.5
        self.assertEqual(A.sides_colour(ns, 0.05, mid), A.SHOULDER)
        self.assertEqual(A.sides_colour(ns, 0.95, mid), A.SHOULDER)
        self.assertIsNone(A.sides_colour(ns, mid, mid))
        # 口の端は、行き止まりの向きの反対の辺（つながりが北なら南の辺）の中央にも舗装と路肩の境がある
        self.assertIsNone(A.sides_colour(N, mid, 0.95))
        self.assertIsNone(A.sides_colour(N, mid, 0.8))
        self.assertEqual(A.sides_mouth_colour(N, mid, 0.8), A.SHOULDER)
        self.assertEqual(A.sides_mouth_colour(N, mid, 0.95), A.SHOULDER)
        self.assertIsNone(A.sides_mouth_colour(N, mid, 0.55))
        self.assertIsNone(A.sides_mouth_colour(N, mid, 0.05))


class FilletTest(unittest.TestCase):
    """路肩の内の角の弧と鋭い角の丸み（#1953）。期待は半径の決まりから手で計算した点（a・b は 2 つの辺からの距離。升）"""

    def test_right_angle_corner(self):
        for a, b, want in ((0.1, 0.1, A.ASPHALT), (0.2, 0.2, A.SHOULDER), (0.39, 0.39, A.SHOULDER), (0.42, 0.42, None)):
            self.assertEqual(A.shoulder_colour("back", N | E, b, 1 - a), want, (a, b))

    def test_runway_mouth(self):
        rw_in = 9.3 / 26.4
        for a, b, want in ((rw_in + 0.1, 0.1, A.ASPHALT), (rw_in + 0.2, 0.2, A.SHOULDER),
                           (0.666, 0.363, A.SHOULDER), (0.736, 0.433, None)):
            self.assertEqual(A.rw_shoulder_colour("ew", "back", N | E, b, 1 - a), want, (a, b))

    def test_acute_corner(self):
        for role, points in (("acute", ((-1, -0.562, 0.904, A.ASPHALT), (0, 0.289, 0.552, A.SHOULDER))),
                             ("rw_acute", ((-1, -0.302, 0.591, A.ASPHALT), (0, 0.499, 0.288, A.SHOULDER)))):
            parts = {real: colour for real, colour, _, _ in A._edge_parts(role, (0, 0, 0))}
            for tile, u, v, want in points:
                self.assertEqual(parts[(tile, 0)](u, v), want, (role, tile))


if __name__ == "__main__":
    unittest.main()
