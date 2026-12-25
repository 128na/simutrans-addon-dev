"""空港の way の地面の印の置き方（tools/blender/sheetlib/airport.py の _stain_spots・_tile_edge_dist。#934・#944）と、面の塗り
（_way_face・_noise・_lamps・_shade など。#1216）を、
bpy を差し替えて確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まり（油の染みはエプロンの角と端の升だけ。直線・T 字・十字には付けない）と、
寸法（誘導路の路肩の舗装 1/3 升、滑走路の路肩の升の滑走路の舗装 9.3/26.4 升、縁線 0.022 升）で直に書く。面の塗りは、升の境でつながることと、雪の絵に油の染みが無いことを見る。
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
ENDS_AND_CORNERS = {0, N, E, S, W, N | E, E | S, S | W, W | N}  # 単独・行き止まり・カーブ
STRAIGHTS_AND_JUNCTIONS = {N | S, E | W, N | E | S, N | E | W, N | S | W, E | S | W, N | E | S | W}  # 直線・T 字・十字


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

    def test_stain_is_drawn_only_in_summer(self):
        # 芯とにじみの両方が夏の絵にあり、雪の絵には無い（除雪した舗装の上の黒い点に見えた。#1216）
        core, halo = A.PAVE["stain"]
        for r in range(16):
            with self.subTest(r=r):
                stain = A._way_face("apron", None, r).stain
                self.assertEqual(set() if stain is None else set(np.unique(stain)) - {0}, {1, 2} if r in ENDS_AND_CORNERS else set())
        summer, winter = (paint("apron", None, N | E, snow) for snow in (False, True))
        self.assertTrue((summer == core).all(-1).any())
        self.assertFalse((winter == core).all(-1).any())

    def test_sheet_cells_cover_every_connection(self):
        self.assertEqual({A._mask_of(name) for name in A._CELLS.values()}, set(range(16)))

    def test_stain_does_not_paint_over_joints_or_lines(self):
        # 升のどこでも油の芯になるようにしても、目地と誘導線は塗らない
        self.addCleanup(A._way_face.cache_clear)
        for kind in ("apron", "apron_line"):
            with self.subTest(kind=kind), mock.patch.object(A, "_stain_at", lambda r, u, v: A.OIL):
                A._way_face.cache_clear()
                f = A._way_face(kind, None, N | E)
                self.assertEqual(set(f.mat.flat), {"concrete", "joint"} | ({"yellow"} if kind == "apron_line" else set()))
                self.assertTrue(((f.stain == 2) == (f.mat == "concrete")).all())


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


if __name__ == "__main__":
    unittest.main()
