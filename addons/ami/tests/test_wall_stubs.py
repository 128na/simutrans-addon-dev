"""分岐の短い壁の切れを描かない指定（描き分けの wall_stubs_min。#1006）が、旧描画位置の線路の壁だけに効くことを確かめる。
bpy を差し替えて render.py を読み、R.TRACK_PROFILES を調べる（Blender は使わない）。

指定は旧の基盤の版の描き分けに足すので、そこから写して作る描き分け（架線つきの壁・トンネルの内壁）に漏れる。内壁に写っても
描画は止まらず、内壁の絵が黙って変わる（#1006 の最初の版）。高架・橋の描き分けにも写るが、壁のシートを書かないので絵は変わらない。
"""
import unittest

from test_edge_beds import load


class WallStubsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()
        profiles = cls.render.R.TRACK_PROFILES
        # 壁の way-object のシートを書く描き分け → 指定の有無
        cls.walls = {p["wall_sheet"]: "wall_stubs_min" in p for p in profiles.values()
                     if p.get("wall_sheet") and p.get("write_walls", True)}

    def test_only_old_line_walls_drop_stubs(self):
        old = self.catalog.WALL_TRACK_OLD
        expected = {self.catalog.wall_rail(v, True) + suffix for v in self.catalog.VARIANTS for suffix in ("", "_catenary")}
        expected |= {f"ami_wall_rail_old_twin_catenary_{v}" for v in self.render.TWIN_FROM}
        self.assertTrue(old)
        self.assertEqual({name for name, drops in self.walls.items() if drops}, expected)


if __name__ == "__main__":
    unittest.main()
