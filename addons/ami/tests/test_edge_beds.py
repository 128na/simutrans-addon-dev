"""壁のある版（基盤・高架）の行き止まりの道床を、端の壁で止める表（blender/render.py の _edge_beds）の書き忘れ（#991）。
bpy を差し替えて render.py を読み、描くときに使う表（R.TRACK_PROFILES）を調べる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
軌道の種類を足して _edge_beds に書き忘れても描画は止まらず、行き止まりで道床が端の壁の外へはみ出す（#927 の木まくらぎ）。
基盤・高架の版を描く軌道は catalog.ALL_TRACKS（render.py の版を作るループと同じ）。
"""
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
PATHS = [os.path.join(ROOT, "addons", "ami", "blender"), os.path.join(ROOT, "tools", "blender")]
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")

# _edge_beds に載せなくてよい軌道の種類 → その理由。今は無い
NO_EDGE_BED = {}


def load():
    """bpy を差し替えて render.py と catalog.py を読む。読んだ後は sys.modules と sys.path を戻す。
    catalog は ingame/catalog.py と名前が同じなので、ほかのテストが読んだ物は先に外す"""
    names = ("render", "catalog", "sheetlib")
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n.split(".")[0] in names}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", PATHS + sys.path):
            import catalog
            import render
        return render, catalog
    finally:
        sys.modules.update(saved)


class EdgeBedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()

    def test_every_track_has_an_edge_bed(self):
        keys = [t.key for t in self.catalog.ALL_TRACKS]
        missing = [k for k in keys if k not in NO_EDGE_BED and not self.render._EDGE_BED.get(k)]
        self.assertEqual(missing, [], "render.py の _edge_beds に書き忘れた軌道の種類（行き止まりで道床がはみ出す）")

    def test_base_and_elevated_use_the_edge_bed(self):
        R = self.render.R
        for t in self.catalog.ALL_TRACKS:
            if t.key in NO_EDGE_BED:
                continue
            beds = self.render._EDGE_BED.get(t.key, {})
            for variant in self.catalog.VARIANTS:
                for name in (t.base(variant), t.elev(variant)):
                    with self.subTest(way=name):
                        replace = R.TRACK_PROFILES[self.render._p(name)]["replace"]
                        # 道床の部品（幅が bed で本体の群）が全部表にある（conc_slope だけの書き忘れや、部品名の誤りも落ちる）
                        parts = R.track_sheet_parts(R.TRACK_PROFILES[self.render._p(name)])
                        self.assertEqual({p.name for p in parts if p.width == "bed" and p.group == "body"}, set(beds))
                        for part, edge in beds.items():
                            self.assertIs(replace.get(part), edge, f"{name} の {part} が行き止まりで止める部品でない")


class NearBedTest(unittest.TestCase):
    """手前の道床（#1141）。CI は描き直さないので、向きの決まりと、どの軌道に当てるかをここで確かめる"""

    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()

    def sides(self, dx, dy):
        start, end = mock.Mock(x=0.0, y=0.0), mock.Mock(x=float(dx), y=float(dy))
        return {side: (widen, lit) for side, widen, lit in self.render._near_sides([start, end])}

    def test_sides_by_direction(self):
        w = self.render.NEAR_WIDEN
        # (経路の向き, 左右の (広げる量, 明るくする強さ) を大きい順にした物): 南北 / 東西 / 画面で横向きの斜め / 縦向きの斜め
        cases = (((0, 1), [(w, 1.0), (0.0, 0.0)]), ((1, 0), [(w, 0.0), (0.0, 0.0)]),
                 ((1, 1), [(w, 0.5), (0.0, 0.0)]), ((1, -1), [(w, 1.0), (w, 0.0)]))
        for (dx, dy), expected in cases:
            with self.subTest(direction=(dx, dy)):
                for got, want in zip(sorted(self.sides(dx, dy).values(), reverse=True), expected):
                    self.assertAlmostEqual(got[0], want[0])
                    self.assertAlmostEqual(got[1], want[1])
        # 狭軌・複線は、縦向きの斜めだけを半分にする（直線と横向きの斜めは変わらない）
        half = self.render._NEAR_DIAG_HALF
        for (dx, dy), factor in (((0, 1), 1.0), ((1, 0), 1.0), ((1, 1), 1.0), ((1, -1), half)):
            with self.subTest(half=(dx, dy)):
                start, end = mock.Mock(x=0.0, y=0.0), mock.Mock(x=float(dx), y=float(dy))
                self.assertAlmostEqual(max(s[1] for s in self.render._near_sides([start, end], half)), w * factor)
        for dx, dy in ((0, 1), (1, 0), (1, 1), (1, -1)):
            with self.subTest(reversed=(dx, dy)):
                # 経路の向きを逆にすると side の符号が入れ替わり、同じ側の値は変わらない
                a, b = self.sides(dx, dy), self.sides(-dx, -dy)
                for side in (1, -1):
                    for got, want in zip(a[side], b[-side]):
                        self.assertAlmostEqual(got, want)

    def test_only_narrow_near_side_tracks(self):
        R, c = self.render.R, self.catalog
        near = [t.key for t in (c.RAIL_BALLAST, c.RAIL_WOOD, c.RAIL_CONCRETE, c.RAIL_LADDER)]
        near += [self.render._p(n) for n in (c.NARROW_WOOD, c.NARROW_BALLAST, c.RAIL_DOUBLE, c.FFU)]
        # 旧描画位置は道床を広げないが、手前ののり面の色は重ねる（#1951）。スラブは新旧とも重ねない
        near += [t.key for t in c.OLD_TRACKS if t.key != c.RAIL_SLAB.key + c.OLD]
        far = [c.RAIL_SLAB.key, c.RAIL_SLAB.key + c.OLD]
        for key, expected in [(k, True) for k in near] + [(k, False) for k in far]:
            with self.subTest(way=key):
                prof = R.TRACK_PROFILES[key]
                names = {p.name for p in R.track_sheet_parts(prof)}
                self.assertEqual(set(self.render._NEAR_LITS) <= names, expected)
                if expected:
                    for n in self.render._NEAR_LITS:
                        self.assertIs(prof["snow_skin"][n], self.render._snow_bed, "雪では明るくしない")

    def test_old_position_colours_without_widening(self):
        R, c = self.render.R, self.catalog
        path = [mock.Mock(x=0.0, y=0.0), mock.Mock(x=0.0, y=1.0)]  # 南北の線。手前（東）の側に near_lit が出る

        def outer(key, name="near_lit"):
            prof = R.TRACK_PROFILES[key]
            part = prof.get("replace", {}).get(name) or next(p for p in R.track_sheet_parts(prof) if p.name == name)
            seen = []
            # 行き止まりで止める版の形は読み込みの時に作ってあるので、bed_to_edge ではなく、その中の sweep で断面を拾う
            with mock.patch.dict(R.bed_to_edge.__globals__, {"sweep": lambda p, section: seen.append(section)}), \
                    mock.patch.object(R, "merge", lambda geos: None):
                part.shape(path, 1.0)
            return max(abs(u) for section in seen for u, _ in section)

        old = {t.key: t for t in c.OLD_TRACKS}
        for t in (c.RAIL_BALLAST, c.RAIL_WOOD, c.RAIL_CONCRETE, c.RAIL_LADDER):
            o = old[t.key + c.OLD]
            # 地上・基盤・高架。重ねる部品は広げる前の道床（新より NEAR_WIDEN 内側）で、道床の本体も広げない
            pairs = [(t.key, o.key)] + [(self.render._p(f(v)), self.render._p(g(v)))
                                        for f, g in ((t.base, o.base), (t.elev, o.elev)) for v in self.render.BASE_VARIANTS]
            for new_key, old_key in pairs:
                with self.subTest(way=old_key):
                    self.assertAlmostEqual(outer(new_key) - outer(old_key), self.render.NEAR_WIDEN)
                    body = "ballast" if t in (c.RAIL_BALLAST, c.RAIL_WOOD) else "conc_slope"
                    self.assertLess(outer(old_key, body), outer(new_key, body) - self.render.NEAR_WIDEN / 2)

    def test_diagonal_factor_per_track(self):
        R, c = self.render.R, self.catalog
        full = [t.key for t in (c.RAIL_BALLAST, c.RAIL_WOOD, c.RAIL_CONCRETE, c.RAIL_LADDER)] + [self.render._p(c.FFU)]
        half = [self.render._p(n) for n in (c.NARROW_WOOD, c.NARROW_BALLAST, c.RAIL_DOUBLE)]
        path = [mock.Mock(x=0.0, y=0.0), mock.Mock(x=1.0, y=-1.0)]
        for key, factor in [(k, 1.0) for k in full] + [(k, 0.5) for k in half]:
            with self.subTest(way=key):
                seen = []
                record = lambda p, diag=1.0: seen.append(diag) or [(1, 0.0, 0.0), (-1, 0.0, 0.0)]
                with mock.patch.object(self.render, "_near_sides", record), mock.patch.object(R, "bed_to_edge", mock.MagicMock()), \
                        mock.patch.object(self.render, "_double_path", lambda p, i: p):
                    R.TRACK_PROFILES[key]["replace"]["ballast"].shape(path, 1.0)
                self.assertEqual(seen, [factor])

    def test_sunlit_side_has_its_own_grain_only_on_the_near_side(self):
        R = self.render.R
        prof = R.TRACK_PROFILES[self.catalog.RAIL_BALLAST.key]
        self.assertNotEqual(self.render.NEAR_SUN_GRAIN, self.render.BALLAST_GRAIN)
        grains = {}
        setting = {"replace": {}, "parts": (), "skin": {}, "snow_skin": {}}
        with mock.patch.object(R, "track_noise", lambda name, lo, hi, grain: grains.setdefault(name, grain)):
            # 部品は見ないので空で渡す（_near_beds は読み込みの後に呼べない: render._old を後の処理が使い回す）
            self.render._with_near_bed(setting, *self.render._NEAR_STONE, {n: None for n in self.render._NEAR_LITS})
        self.assertEqual(grains["ami_near_sun_stone"], self.render.NEAR_SUN_GRAIN)
        self.assertEqual(grains["ami_near_lit_stone"], self.render.BALLAST_GRAIN)
        part = next(p for p in R.track_sheet_parts(prof) if p.name == "near_sun")
        # 南北の線の手前は near_lit が受け持ち、near_sun は形を作らない（広げない奥の側にも出さない）
        self.assertIsNone(part.shape([mock.Mock(x=0.0, y=0.0), mock.Mock(x=0.0, y=1.0)], 1.0))


if __name__ == "__main__":
    unittest.main()
