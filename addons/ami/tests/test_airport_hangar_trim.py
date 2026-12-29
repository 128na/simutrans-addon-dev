"""3×3 の格納庫（tools/blender/sheetlib/airport_large.py の _hangar_turn・_hangar_solids。かまぼこ屋根。#1222）の作りを、
bpy を差し替えて確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まりで書く: 口を南に置いた (2.5, 0.5) の物は 4 向きで (2,0)・(0,0)・(0,2)・(2,2) の升へ回る（口が南・東・北・西 = 向き 0〜3）、
格納庫は高さ 20m・3×3 の中に収まり、口の升では口の面を高さ 17m まで何もふさがない（飛行機の翼を隠さない）。
"""
import os
import sys
import unittest
from unittest import mock

import numpy  # sheetlib も読む。下の patch.dict が外すと読み直せないので、先に読む
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
TOOLS = os.path.join(ROOT, "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


def load():
    """bpy を差し替えて airport_large.py を読む。読んだ後は sys.modules と sys.path を戻す"""
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n == "sheetlib" or n.startswith("sheetlib.")}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import airport_large
        return airport_large
    finally:
        sys.modules.update(saved)


def load_sheetlib():
    """sheetlib の全体と airport・airport_large を、bpy を差し替えて読む。読んだ後は sys.modules と sys.path を戻す"""
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n == "sheetlib" or n.startswith("sheetlib.")}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            import sheetlib
            from sheetlib import airport, airport_large
        return sheetlib, airport, airport_large
    finally:
        for n in [n for n in sys.modules if n == "sheetlib" or n.startswith("sheetlib.")]:
            del sys.modules[n]
        sys.modules.update(saved)


A = load()


METRE = A.TILE / A.M_PER_TILE


def solids(layout, snow=False):
    """[(材質の名前, 特殊色, 升, 層, u の範囲, v の範囲, z の範囲 m)]。座標は回した後の 3×3 の升"""
    out = []
    for (spec, tile, layer), boxes in A._hangar_solids(layout, snow).solids.items():
        for pts in boxes:
            us = [p[0] / A.TILE + 0.5 for p in pts]
            vs = [0.5 - p[1] / A.TILE for p in pts]
            zs = [p[2] / METRE for p in pts]
            out.append((spec[0], spec[5] if len(spec) > 5 else None, tile, layer, (min(us), max(us)), (min(vs), max(vs)), (min(zs), max(zs))))
    return out


class SheetExportTest(unittest.TestCase):
    """render.py が使うシートの関数が、airport.py・airport_large.py のどちらの物も `sheetlib` から読めること（#1079）"""

    def test_sheet_functions_are_exported_from_sheetlib(self):
        sheetlib, airport, large = load_sheetlib()
        for name in ("airport_stand_sheet", "airport_hangar_sheet", "airport_hangar_bay_sheet"):
            self.assertIs(getattr(sheetlib, name), getattr(large, name), name)
        for name in ("airport_sheet", "airport_building_sheet"):
            self.assertIs(getattr(sheetlib, name), getattr(airport, name), name)


class TaxiwayBendTest(unittest.TestCase):
    """誘導路の曲がりの外側（#1420）: 曲がりの升は細い縁だけを持ち、残りの三角は 2 つの路肩の端の升が半分ずつ描く"""

    def test_bend_keeps_a_thin_edge(self):
        _, airport, _ = load_sheetlib()
        r = airport.S | airport.W   # 内側の角は (0, 1)
        self.assertLess(airport.TX_RIM, 0.1)   # 細い縁。太いと灰色の三角に見える
        far = 1 + airport.TX_RIM
        d = 0.5 ** 0.5
        self.assertEqual(airport.taxiway_colour(r, (far - 0.01) * d, 1 - (far - 0.01) * d), airport.SHOULDER)
        self.assertIsNone(airport.taxiway_colour(r, (far + 0.01) * d, 1 - (far + 0.01) * d))
        self.assertEqual(airport.taxiway_colour(r, (far + 0.01) * d, 1 - (far + 0.01) * d, airport.TX_W), airport.SHOULDER)

    def test_two_ends_fill_the_outside_of_the_bend(self):
        """曲がりの升の外側の両隣の 2 升が描く画素を曲がりの升へ戻すと、重ならず半分ずつで、弧の外の三角を埋める（Blender の描画は差し替える）"""
        _, airport, _ = load_sheetlib()
        n, e, s, w = airport.N, airport.E, airport.S, airport.W
        cell = airport.CELL
        step = {n: (0, -1), s: (0, 1), w: (-1, 0), e: (1, 0)}   # 隣の升への (u, v)
        full = numpy.full((cell, cell, 4), 255, numpy.uint8)
        u, v = airport._screen_uv(airport.ROAD_CY)
        with mock.patch.multiple(airport, clear_models=mock.DEFAULT, _build=mock.DEFAULT, _paint_cell=mock.DEFAULT, _way_face=mock.DEFAULT,
                                 render_cell=mock.DEFAULT, load_rgba8=mock.Mock(return_value=full)):
            for r in (n | e, n | w, s | e, s | w):
                halves = []
                for a in airport.arms(r):
                    b = r ^ a
                    du, dv = step[airport.OPP[b]]   # 腕 a に沿う端の升は、曲がりの升から見て、もう一方の腕の反対側
                    side = "back" if airport.OPP[b] in (n, w) else "front"
                    yy, xx = numpy.nonzero(airport._bend_fill(side, a, False, "t")[..., 3])
                    at = numpy.zeros((cell, cell), bool)
                    at[yy + (du + dv) * cell // 8, xx + (du - dv) * cell // 4] = True
                    halves.append(at)
                cu, cv = (1.0 if r & e else 0.0), (0.0 if r & n else 1.0)
                outside = (numpy.minimum(u, v) > 0.02) & (numpy.maximum(u, v) < 0.98) & (numpy.hypot(u - cu, v - cv) > 1.02)
                with self.subTest(r=r):
                    self.assertFalse((halves[0] & halves[1]).any())
                    self.assertTrue(((halves[0] | halves[1]) >= outside).all())
                    self.assertGreater(int(outside.sum()), 100)
                    a0, a1 = int((halves[0] & outside).sum()), int((halves[1] & outside).sum())   # 塗る画素の外の端は描いた絵の透けで決まるので、三角の中だけを比べる
                    self.assertAlmostEqual(a0, a1, delta=0.05 * a0)

    def test_shoulder_wedge_offsets(self):
        """T 字の手前の絵は、外側の路肩では升の幅の半分ずらして描き、offset で戻す（#1865）"""
        with mock.patch.object(sys, "path", [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")] + sys.path):
            import ami_dat
        for side, arm, col, x in (("back", "new", 1, -128), ("back", "nsw", 2, 0), ("front", "nse", 0, -128), ("front", "sew", 3, 0)):
            with mock.patch.object(ami_dat.sheet_settings, "SCALE", 1):
                text = ami_dat.airport_dat_text(f"ami_taxiway_shoulder_outer_{side}", "x")
            self.assertIn(f"frontimage[{arm}][0]=x.3.{col},{x},-32", text)

    def test_only_the_back_end_has_bend_front_images(self):
        with mock.patch.object(sys, "path", [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")] + sys.path):
            import ami_dat
        back = ami_dat.airport_dat_text("ami_taxiway_shoulder_outer_back", "x")
        for season, row in ((0, 1), (1, 5)):
            for arm, col in (("s", 5), ("w", 6), ("n", 7), ("e", 8)):
                self.assertIn(f"frontimage[{arm}][{season}]=x.{row}.{col},", back)
            self.assertIn(f"frontimage[nsew][{season}]=-", back)
        front = ami_dat.airport_dat_text("ami_taxiway_shoulder_outer_front", "x")   # 手前の絵は T 字だけ（#1865）。曲がりには無い
        for arm in ("s", "w", "n", "e"):
            self.assertIn(f"frontimage[{arm}][0]=-", front)


class StandPaintTest(unittest.TestCase):
    """大型の駐機場の板の色は、隣の way（地面より 1px 下）にそろえて下へ写す（#1222）"""

    def test_stand_sheet_paints_the_plate_one_row_lower(self):
        _, airport, large = load_sheetlib()
        render = mock.MagicMock(return_value="x.png")
        names = ("set_anchor", "clear_models", "_build", "_stand_objects", "load_rgba8", "cut_alpha", "save_rgba",
                 "_empty_cell", "make_sheet", "named_materials", "colour_face", "_fill_stand_ground")
        with mock.patch.multiple(large, _render_on_pavement=render, ONLY=(), LAYOUT=False, **{n: mock.DEFAULT for n in names}) as mocks:
            large.airport_stand_sheet("x.png")
        # 地面の穴を塞ぐ処理は、描き直すまで絵の検査に出ないので、呼び出しをここで見る（#1281）
        self.assertEqual([call.args[2:] for call in mocks["_fill_stand_ground"].call_args_list],
                         [(side, snow) for snow in (False, True) for side in large.STAND_SIDES])
        self.assertTrue(render.called)
        for call in render.call_args_list:
            self.assertEqual(call.kwargs["paint_drop"], airport.ROAD_CY - airport.GROUND_CY)


class StandMarkTest(unittest.TestCase):
    """停止線はどの向きも升の真ん中で、誘導の線はつながる辺から停止線まで（#1397）"""

    # (つながる辺からの距離, 辺に沿う位置) → 升の座標 (u, v)。v は南が 1、u は東が 1
    PLACE = {"s": lambda a, c: (c, 1 - a), "n": lambda a, c: (c, a), "e": lambda a, c: (1 - a, c), "w": lambda a, c: (a, c)}

    def test_stop_line_is_at_the_centre_in_every_direction(self):
        _, airport, large = load_sheetlib()
        yellow = [(0.5, 0.4), (0.5, 0.6), (0.02, 0.5), (0.3, 0.5)]    # 停止線の両端の側と、誘導の線
        plain = [(0.98, 0.5), (0.7, 0.5), (0.98, 0.6), (0.02, 0.6)]   # 停止線の先と、奥の辺・手前の辺の横の印の跡
        for side, place in self.PLACE.items():
            colour = large.stand_colour(side)
            for points, want in ((yellow, True), (plain, False)):
                for a, c in points:
                    with self.subTest(side=side, along=a, across=c):
                        self.assertEqual(colour(0, *place(a, c)) == airport.YELLOW, want)


class SideBridgeTest(unittest.TestCase):
    """横から固定橋を出す駐機場の橋の側は、駐機場に入る飛行機の進む向きに見た右・左（#1783）"""

    # つながる辺から入ると、機首はその反対を向く。向きごとの右の辺
    RIGHT_OF_ENTRY = {"s": "e", "e": "n", "n": "w", "w": "s"}
    OPPOSITE = {"s": "n", "n": "s", "e": "w", "w": "e"}

    def test_bridge_edge_and_zone_mark_are_on_the_named_side(self):
        _, _, large = load_sheetlib()
        for side, right in self.RIGHT_OF_ENTRY.items():
            for hand, edge in (("right", right), ("left", self.OPPOSITE[right])):
                with self.subTest(side=side, hand=hand):
                    self.assertEqual(large.SIDE_BRIDGE_EDGE[hand][side], edge)
                    colour = large.stand_colour(side, hand)
                    white = [(u / 100, v / 100) for u in range(101) for v in range(101) if colour(0, u / 100, v / 100) == large.WHITE]
                    self.assertTrue(white)
                    # 扇形の白い輪郭は、橋の出る辺の側の半分にある
                    self.assertTrue(all(large._along_across(edge, u, v)[0] < 0.5 for u, v in white))


class StandSheetTest(unittest.TestCase):
    """描き終えた大型の駐機場のシート（向き 0〜3 × 夏・雪）。升は、セルの (64, 96) から 128×128（dat のオフセット -64,-96）"""

    @staticmethod
    def tiles():
        a = numpy.array(Image.open(os.path.join(ROOT, "addons", "ami", "src", "ami_air_stop_large.png")).convert("RGBA")).astype(int)
        for season in (0, 1):
            for layout in range(4):
                yield season, layout, a[season * 256 + 96:season * 256 + 224, layout * 256 + 64:layout * 256 + 192]

    def test_whole_ground_is_opaque(self):
        """升の地面の画素は全部不透明（透明だと、下の誘導路が暗い縁と点線に見える。#1281）。pak128 の平らな地面は、
        列 x の一番下が左半分で 96 + x // 2、右半分で 127 - (x - 64) // 2、一番上は 192 - 一番下"""
        for season, layout, t in self.tiles():
            with self.subTest(season=season, layout=layout):
                holes = []
                for x in range(128):
                    low = 96 + x // 2 if x < 64 else 127 - (x - 64) // 2
                    holes += [(x, y) for y in range(192 - low, low + 1) if t[y, x, 3] < 255 or tuple(t[y, x, :3]) == (231, 255, 255)]
                self.assertEqual(holes, [])

    def test_west_joint_pixel_above_the_ground_is_opaque(self):
        """西向き（向き 3）の目地の (42,74) は升の地面の 1px 上で、地面の板がほぼ不透明（STAND_PLATE_KEEP）なので塗る（#1281）"""
        for season, layout, t in self.tiles():
            if layout == 3:
                with self.subTest(season=season):
                    self.assertEqual(t[74, 42, 3], 255)
                    self.assertNotEqual(tuple(t[74, 42, :3]), (231, 255, 255))

    def test_marks_do_not_reach_the_last_row(self):
        """縁を塞いだ画素は舗装の色で、止まる所の印を太らせない: つながる辺が奥の向き（北・西 = 2・3）では、地面の一番下の行に黄色が無い。
        手前の向き（南・東）では、誘導の黄線が一番下の行まで届く（隣の誘導路の線と切れない）"""
        for season, layout, t in self.tiles():
            with self.subTest(season=season, layout=layout):
                low = [t[96 + x // 2 if x < 64 else 127 - (x - 64) // 2, x] for x in range(128)]
                yellow = [x for x, p in enumerate(low) if p[0] - p[2] > 60]
                self.assertEqual(bool(yellow), layout < 2, yellow)


class HangarTest(unittest.TestCase):
    def test_point_in_the_north_east_tile_follows_the_mouth(self):
        # 口を南に置いた座標の (2.5, 0.5)（口が南のとき北東の升）は、口の側が南 → 東 → 北 → 西へ回るのに合わせて、(2,0) → (0,0) → (0,2) → (2,2) へ移る
        for layout, (x, y) in enumerate([(2, 0), (0, 0), (0, 2), (2, 2)]):
            u, v = A._hangar_turn(layout, 2.5, 0.5)
            self.assertAlmostEqual(u, x + 0.5, msg=f"向き {layout}")
            self.assertAlmostEqual(v, y + 0.5, msg=f"向き {layout}")

    def test_mouth_tile_follows_the_mouth_side(self):
        # 口の升は、口の面（南・東・北・西）の真ん中の升
        self.assertEqual([A.HANGAR_MOUTH[i] for i in range(4)], [(1, 2), (2, 1), (1, 0), (0, 1)])

    def test_stays_inside_the_site_and_under_20_metres(self):
        for layout in range(4):
            for snow in (False, True):
                for name, _sp, _tile, _layer, us, vs, zs in solids(layout, snow):
                    at = f"向き {layout} 雪 {snow} {name}"
                    self.assertGreaterEqual(min(us + vs), -0.01, at)    # 壁に張る飾りの厚み（0.01 升 = 1px 未満）まで
                    self.assertLessEqual(max(us + vs), 3.01, at)
                    self.assertGreaterEqual(zs[0], 0.0, at)
                    self.assertLessEqual(zs[1], 20.0, at)

    def test_each_part_belongs_to_the_tile_it_stands_on(self):
        # 升ごとに描くので、隣の升へ出てよいのは継ぎ目をふさぐ約 1px（HANGAR_PAD）だけ
        pad = A.HANGAR_PAD / A.TILE + 1e-6
        for layout in range(4):
            for name, _sp, (x, y), _layer, us, vs, _zs in solids(layout):
                for k, span in ((x, us), (y, vs)):
                    if k > 0:
                        self.assertGreaterEqual(span[0], k - pad, f"向き {layout} {name}")
                    if k < 2:
                        self.assertLessEqual(span[1], k + 1 + pad, f"向き {layout} {name}")

    def test_shared_roof_reaches_into_the_next_tile(self):
        # 升の境で終わる屋根は隣の升にも約 1px 延ばす（延ばさないと境に点線が出る）。口が南の向きで見る
        pad = A.HANGAR_PAD / A.TILE * 0.5
        roofs = [(x, us) for name, _sp, (x, _y), _layer, us, _vs, _zs in solids(0) if name == "airport_hangar_roof" and x < 2]
        self.assertTrue(any(us[1] > x + 1 + pad for x, us in roofs))

    def test_nothing_blocks_the_mouth_below_17_metres(self):
        # 口の升にある物は、床の灯り（高さ 0.1m 未満）のほかは高さ 17m から上だけ。前は口の枠の梁と柱が翼の先とエンジンを隠していた
        for layout in range(4):
            low = {name for name, _sp, tile, _layer, _us, _vs, zs in solids(layout) if tile == A.HANGAR_MOUTH[layout] and 0.1 < zs[1] and zs[0] < 17.0}
            # 口が北・西の向きでも、口の升にあるのは屋根の側の物だけ
            self.assertEqual(low, set(), f"向き {layout}")

    def test_lights_and_company_colour(self):
        for layout in range(4):
            parts = solids(layout)
            special = {name: sp for name, sp, *_ in parts if sp}
            self.assertEqual(special["airport_hangar_glass"], "window_dark")       # 壁と扉の窓は夜に黄色く光る
            self.assertEqual(special["airport_hangar_skylight"], "grey1")          # 天窓は面が広いので、黄色く光らせず 1 段暗い灰
            self.assertEqual(special["airport_hangar_lamp"], "light_white")
            self.assertEqual(special["airport_hangar_service"], "player1")
            # 大扉は口が手前（南・東）の向きだけ見える
            self.assertEqual("airport_hangar_door" in special, layout in (0, 1), f"向き {layout}")
            self.assertEqual(special.get("airport_hangar_door_light") == "player1", layout in (0, 1), f"向き {layout}")
            self.assertEqual(special.get("airport_hangar_floor_light"), "window_lit2", f"向き {layout}")
            for name, _sp, _tile, _layer, _us, _vs, zs in parts:
                if name == "airport_hangar_skylight":
                    self.assertGreater(zs[0], A.HANGAR_EAVES_M)
                if name == "airport_hangar_glass":
                    self.assertLess(zs[1], A.HANGAR_DOOR_M)

    def test_snow_lies_on_the_roof_only(self):
        summer, snow = ({n for n, *_ in solids(0, s)} for s in (False, True))
        self.assertEqual(summer - snow, {"airport_hangar_roof", "airport_hangar_rib"})
        self.assertEqual(snow - summer, {"airport_snow_hangar_roof", "airport_snow_hangar_rib"})


if __name__ == "__main__":
    unittest.main()
