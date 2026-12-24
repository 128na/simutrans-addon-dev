"""分岐の短い壁の切れを描かない指定（描き分けの wall_stubs_min。#1006）が、線路の壁だけに効くことと、
描画位置ごとの閾値（新 0.75・旧 0.5。#1259）を確かめる。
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

    def test_threshold_differs_by_position(self):
        self.assertEqual({self.walls[name] for name in self.expected(True)}, {(0.5, False)})
        self.assertEqual({self.walls[name] for name in self.expected(False)}, {(0.75, True)})

if __name__ == "__main__":
    unittest.main()
