"""分岐の短い壁の切れを描かない指定（描き分けの wall_stubs_min。#1006）が、線路の壁だけに効くことと、
描画位置ごとの閾値（新 0.75・旧 0.5。#1259）を確かめる。
切れを消した壁は、消す前の中心（near_centre）で手前と奥に分けることも確かめる（#1259）。
bpy を差し替えて render.py を読み、R.TRACK_PROFILES を調べる（Blender は使わない）。

指定は基盤の版の描き分けに足すので、そこから写して作る描き分け（架線つきの壁・トンネルの内壁）に漏れる。内壁に写っても
描画は止まらず、内壁の絵が黙って変わる（#1006 の最初の版）。高架・橋の描き分けにも写るが、壁のシートを書かないので絵は変わらない。
"""
import sys
import unittest
from unittest import mock

from test_edge_beds import PATHS, STUBS, load


def load_core():
    with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", PATHS + sys.path):
        from sheetlib import core
    return core


class Vec(tuple):
    """near_camera が使う分の mathutils.Vector"""

    def __sub__(self, other):
        return Vec(a - b for a, b in zip(self, other))

    def to_2d(self):
        return Vec(self[:2])

    def dot(self, other):
        return sum(a * b for a, b in zip(self, other))


class NearCentreTest(unittest.TestCase):
    def test_near_centre_overrides_extent_centre(self):
        core = load_core()
        frame = (Vec((1, 0, 0)), Vec((0, 0, 0)))
        wall = {"tall": True, "near_centre": [2, 0, 0]}
        # 範囲の中心（切れを消した後）は奥の側でも、消す前の中心が手前なら手前
        with mock.patch.object(core, "Vector", Vec), mock.patch.object(core, "_extent_centre", lambda ob: Vec((-2, 0, 0))):
            self.assertEqual(core.near_camera([wall], frame), [wall])
            self.assertEqual(core.near_camera([{"tall": True}], frame), [])


class WallStubsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()
        profiles = cls.render.R.TRACK_PROFILES
        # 壁の way-object のシートを書く描き分け → 指定（閾値と、手前と奥を削る前の中心で分けるか。指定が無ければ None）
        cls.walls = {p["wall_sheet"]: (p["wall_stubs_min"], p["wall_stubs_keep_side"]) if "wall_stubs_min" in p else None
                     for p in profiles.values() if p.get("wall_sheet") and p.get("write_walls", True)}

    def expected(self, old):
        names = {self.catalog.wall_rail(v, old) + suffix for v in self.catalog.VARIANTS for suffix in ("", "_catenary")}
        prefix = "ami_wall_rail_old_twin_catenary_" if old else "ami_wall_rail_twin_catenary_"
        return names | {prefix + v for v in self.render.TWIN_FROM}

    def test_only_line_walls_drop_stubs(self):
        self.assertTrue(self.catalog.WALL_TRACK_OLD)
        self.assertEqual({name for name, drops in self.walls.items() if drops}, self.expected(True) | self.expected(False))

    def test_tunnel_walls_do_not_lower_the_foot(self):
        """手前の壁の裾の下げ（wall_foot。#1287）は地上の線路の壁だけ。内壁の描き分けには写さない"""
        profiles = self.render.R.TRACK_PROFILES
        self.assertEqual([n for n, p in profiles.items() if n.startswith("ami_tunnel_") and "wall_foot" in p], [])
        self.assertEqual({p.get("wall_foot") for p in profiles.values() if p.get("wall_sheet") in self.expected(False) | self.expected(True)}, {1})

    def test_only_catenary_tunnel_walls_shorten_the_beam(self):
        """内壁の架線つきの斜めの梁は基盤の縁で止める（#1431）。地上の架線つきの壁（twin を除く）は長いまま"""
        profiles = self.render.R.TRACK_PROFILES
        tunnel = {n: "cat_beam" in p.get("replace", {}) for n, p in profiles.items() if n.startswith("ami_tunnel_")}
        self.assertTrue(tunnel)
        self.assertEqual(tunnel, {n: n.endswith("_catenary") for n in tunnel})
        ground = [p for n, p in profiles.items() if str(p.get("wall_sheet", "")).endswith("_catenary")
                  and "twin" not in n and not n.startswith("ami_tunnel_")]
        self.assertTrue(ground)
        self.assertFalse([p["wall_sheet"] for p in ground if "cat_beam" in p.get("replace", {})])

    def test_only_line_walls_drop_corners(self):
        """画面で縦向きの角の壁を描かない指定（wall_corners_drop。#1297）は地上の線路の壁だけ。トンネルの内壁には写さない"""
        profiles = self.render.R.TRACK_PROFILES
        self.assertEqual({p["wall_sheet"] for p in profiles.values()
                          if p.get("wall_sheet") and p.get("write_walls", True) and p.get("wall_corners_drop")},
                         self.expected(True) | self.expected(False))

    def test_road_foot_is_lowered_only_on_road_walls(self):
        profiles = self.render.R.ROAD_PROFILES
        self.assertEqual([n for n, p in profiles.items() if n.startswith("ami_tunnel_") and "wall_foot" in p], [])
        walls = {p.get("wall_foot") for n, p in profiles.items() if n.startswith("wall_road_") and "median" not in n}
        self.assertEqual(walls, {2})

    def test_drop_corner_walls(self):
        """消すのは、片側の壁の版の、北と東・南と西をつなぐ経路の側壁だけ（#1297）"""
        class P:
            def __init__(self, x, y):
                self.x, self.y = x, y
                self.length = (x * x + y * y) ** 0.5

            def __sub__(self, other):
                return P(self.x - other.x, self.y - other.y)

        class Ob(dict):
            pass

        n, e, s, w = P(0, 1), P(1, 0), P(0, -1), P(-1, 0)
        paths = [[n, e], [s, w], [n, w], [s, e], [n, s], [w, e]]
        for side, gone in (("back", {0, 1}), ("front", {0, 1}), ("both", set()), (None, set())):
            with self.subTest(side=side):
                obs = [Ob(pname=name, pi=i) for i in range(len(paths)) for name in ("wallL", "wallR", "bed")]
                kept = list(obs)
                self.render.R.drop_corner_walls(obs, kept, paths, side)
                for left in (obs, kept):
                    self.assertEqual({(o["pi"], o["pname"]) for o in left},
                                     {(i, name) for i in range(len(paths)) for name in ("wallL", "wallR", "bed")
                                      if name == "bed" or i not in gone})

    def test_threshold_differs_by_position(self):
        self.assertEqual({self.walls[name] for name in self.expected(True)}, {(0.5, False)})
        self.assertEqual({self.walls[name] for name in self.expected(False)}, {(0.75, True)})

if __name__ == "__main__":
    unittest.main()
