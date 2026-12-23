"""3×3 の格納庫の細部（tools/blender/sheetlib/airport_large.py の _hangar_rot・HANGAR_DOOR_FRAME・HANGAR_ROOF_BOXES。#1057）の向き回しを、
bpy を差し替えて確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まりで書く: 口の枠は口の升の中だけ、口を南に置いた (2.5, 0.5) の物は 4 向きで (2,0)・(0,0)・(0,2)・(2,2) の升へ回る
（口が南・東・北・西 = 向き 0〜3）、屋根の上の換気塔は口の升に入らない。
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


def tiles_of(box):
    """範囲 (a0, a1, b0, b1)（升）が面積を持って重なる升の集合"""
    a0, a1, b0, b1 = box
    return {(x, y) for x in range(3) for y in range(3) if min(a1, x + 1) - max(a0, x) > 1e-6 and min(b1, y + 1) - max(b0, y) > 1e-6}


class SheetExportTest(unittest.TestCase):
    """render.py が使うシートの関数が、airport.py・airport_large.py のどちらの物も `sheetlib` から読めること（#1079）"""

    def test_sheet_functions_are_exported_from_sheetlib(self):
        sheetlib, airport, large = load_sheetlib()
        for name in ("airport_stand_sheet", "airport_hangar_sheet", "airport_hangar_bay_sheet"):
            self.assertIs(getattr(sheetlib, name), getattr(large, name), name)
        for name in ("airport_sheet", "airport_building_sheet"):
            self.assertIs(getattr(sheetlib, name), getattr(airport, name), name)


class StandPaintTest(unittest.TestCase):
    """大型の駐機場の板の色は、隣の way（地面より 1px 下）にそろえて下へ写す（#1222）"""

    def test_stand_sheet_paints_the_plate_one_row_lower(self):
        _, airport, large = load_sheetlib()
        render = mock.MagicMock(return_value="x.png")
        names = ("set_anchor", "clear_models", "_build", "_stand_objects", "load_rgba8", "cut_alpha", "save_rgba",
                 "_empty_cell", "make_sheet", "named_materials", "colour_face")
        with mock.patch.multiple(large, _render_on_pavement=render, ONLY=(), **{n: mock.DEFAULT for n in names}):
            large.airport_stand_sheet("x.png")
        self.assertTrue(render.called)
        for call in render.call_args_list:
            self.assertEqual(call.kwargs["paint_drop"], airport.ROAD_CY - airport.GROUND_CY)


class HangarRotateTest(unittest.TestCase):
    def test_point_in_the_north_east_tile_follows_the_mouth(self):
        # 口を南に置いた座標の (2.5, 0.5)（口が南のとき北東の升）は、口の側が南 → 東 → 北 → 西へ回るのに合わせて、(2,0) → (0,0) → (0,2) → (2,2) へ移る
        want = [(2, 0), (0, 0), (0, 2), (2, 2)]
        for layout, tile in enumerate(want):
            box = A._hangar_rot(layout, 2.4, 2.6, 0.4, 0.6)
            self.assertEqual(tiles_of(box), {tile}, f"向き {layout}")

    def test_mouth_tile_follows_the_mouth_side(self):
        # 口の升は、口の面（南・東・北・西）の真ん中の升
        self.assertEqual([A.HANGAR_MOUTH[i] for i in range(4)], [(1, 2), (2, 1), (1, 0), (0, 1)])

    def test_door_frame_stays_in_the_mouth_tile(self):
        for layout in range(4):
            tiles = set()
            for u0, u1, v0, v1, _z0, _z1 in A.HANGAR_DOOR_FRAME:
                tiles |= tiles_of(A._hangar_rot(layout, u0, u1, v0, v1))
            self.assertEqual(tiles, {A.HANGAR_MOUTH[layout]}, f"向き {layout}")

    def test_roof_boxes_stay_inside_and_the_vent_avoids_the_mouth(self):
        # 屋根の上の物は、4 向きとも 3×3 の中に収まり（升の外へ出ない）、換気塔は口の升に入らない
        for layout in range(4):
            for u0, u1, v0, v1, z0, z1, _summer, _snow in A.HANGAR_ROOF_BOXES:
                a0, a1, b0, b1 = A._hangar_rot(layout, u0, u1, v0, v1)
                self.assertGreaterEqual(min(a0, b0), 0.0, f"向き {layout}")
                self.assertLessEqual(max(a1, b1), 3.0, f"向き {layout}")
                self.assertLess(z0, z1)
                if u1 - u0 < 0.6 and v1 - v0 < 0.6:   # 換気塔（4m 角 = 約 0.15 升）。天窓の帯は細長い
                    self.assertNotIn(A.HANGAR_MOUTH[layout], tiles_of((a0, a1, b0, b1)), f"向き {layout}")


if __name__ == "__main__":
    unittest.main()
