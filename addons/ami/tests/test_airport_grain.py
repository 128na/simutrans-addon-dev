"""空港の舗装の粒（tools/blender/airport_grain.py と sheetlib/airport.py の _grained。#1375）を、bpy を差し替えて確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は決まりから直に書く: 振れは隣の段まで、割合は夏 50% 前後・雪 30% 前後、コンクリートの平均の差は 0.5 以内、線・目地・継ぎ目は変わらない（雪は路肩の地の色にだけ地面の雪の粒）、升の境でつながる。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np

from test_airport_hangar_trim import load_sheetlib
from test_airport_marks import A, TOOLS

sys.path.insert(0, os.path.abspath(TOOLS))
import airport_grain as G  # noqa: E402

N, E, S, W = 1, 2, 4, 8
NS, CROSS = N | S, N | E | S | W


def cell(kind, r, snow, side=None):
    """1 升の（粒の前, 後）の色と、升の地面の画素"""
    face = A._way_face(kind, side, r)
    before = A._face_rgb(face, snow, A.ROAD_CY)
    after = A._grained(before, face, snow, A.ROAD_CY, A.ROAD_CY)
    yy, xx = np.mgrid[0:A.CELL, 0:A.CELL] + 0.5
    ground = np.abs(xx - A.CELL / 2) / (A.CELL / 4) + np.abs(yy - A.ROAD_CY) / (A.CELL / 8) < 0.98
    return before, after, ground


def differ(v, mask):
    both = mask[:, 1:] & mask[:, :-1]
    return 100 * ((v[:, 1:] != v[:, :-1]) & both).sum() / both.sum()


def is_colour(rgb, colours):
    return np.any([(rgb == np.array(c)).all(-1) for c in colours], 0)


class AirportGrainTest(unittest.TestCase):
    def test_share_and_mean(self):
        asphalt, concrete, shoulder = A.PAVE["asphalt"], A.PAVE["concrete"][1:], A.PAVE["shoulder"]
        # (面, 色, 割合の範囲 夏・雪, 平均の差の上限)
        for kind, side, r, colours, summer, winter, drift in (
                ("runway", None, NS, asphalt, (42, 56), (25, 35), 2.0),
                ("taxiway", None, NS, asphalt, (42, 56), (25, 35), 2.5),
                ("apron", None, CROSS, concrete, (15, 25), (7, 13), 0.5),
                ("shoulder", "back", NS, shoulder, (5, 18), (2, 10), 0.7)):
            for snow, (lo, hi) in ((False, summer), (True, winter)):
                with self.subTest(kind=kind, snow=snow):
                    before, after, ground = cell(kind, r, snow, side)
                    m = ground & is_colour(before, colours)
                    if kind == "shoulder":   # 縁線（段 12）は別の色なので入らない
                        self.assertGreater(m.sum(), 100)
                    old, new = (np.floor(v[..., 1] / 8) * 8 for v in (before, after))
                    self.assertTrue(lo <= differ(new, m) <= hi, differ(new, m))
                    self.assertLessEqual(abs(new[m].mean() - old[m].mean()), drift)

    def test_only_one_step_and_no_tint(self):
        for kind, side, r in (("runway", None, NS), ("taxiway", None, CROSS), ("apron_line", None, NS), ("rw_shoulder", ("ew", "back"), E | W)):
            for snow in (False, True):
                with self.subTest(kind=kind, snow=snow):
                    before, after, _ = cell(kind, r, snow, side)
                    d = (after - before)[~is_colour(before, [A.SNOW[2]])]   # 雪の粒は下の別のテスト
                    self.assertTrue(np.isin(d, (-8, 0, 8)).all())
                    self.assertTrue((d == d[..., :1]).all(), "3 色が同じだけ動いていない")

    def test_lines_joints_seams_and_snow_are_kept(self):
        greys = [*A.PAVE["asphalt"], A.PAVE["concrete"][1], *A.PAVE["shoulder"]]
        for kind, side, r in (("runway", None, NS), ("runway", None, N), ("taxiway", None, NS), ("apron", None, 0), ("shoulder", "front", E | W)):
            for snow in (False, True):
                with self.subTest(kind=kind, r=r, snow=snow):
                    before, after, _ = cell(kind, r, snow, side)
                    rest = ~is_colour(before, greys + ([A.SNOW[2]] if snow else []))
                    np.testing.assert_array_equal(after[rest], before[rest])
        # エプロンの目地は、路肩と同じ色でも変わらない
        before, after, _ = cell("apron", CROSS, False)
        joint = is_colour(before, A.PAVE["concrete"][:1])
        self.assertGreater(joint.sum(), 100)
        np.testing.assert_array_equal(after[joint], before[joint])
        # 滑走路の舗装の継ぎ目（中心線から 0.335 升）は、1 本の暗い線のまま
        p = A._face_paint(A._way_face("runway", None, NS), False)
        seam = np.abs(np.abs(A.U - 0.5) - 0.335) < 0.008
        self.assertTrue((p.grain[seam] == G.NONE).all())

    def test_snow_shoulder_grain_is_like_the_ground(self):
        # 路肩の雪（#2039）は、地の色に地面の雪と同じ段の粒だけを足す
        allowed = [(224, 224, 240), (224, 224, 232), (232, 232, 240), (232, 232, 248)]   # 画面の地面の雪の色
        for kind, side, r in (("shoulder", "front", E | W), ("rw_shoulder", ("ew", "back"), E | W)):
            with self.subTest(kind=kind):
                before, after, ground = cell(kind, r, True, side)
                m = ground & is_colour(before, [A.SNOW[2]])
                self.assertGreater(m.sum(), 100)
                self.assertTrue(is_colour(after, allowed)[m].all())
                self.assertTrue((after[m] != before[m]).any())
        # 雪の地の色でも、路肩の雪（SNOW）でない面には入れない。2 度掛けても変わらない
        rgb = np.full((64, 64, 3), (224.0, 224.0, 240.0))
        dark = np.zeros((64, 64))
        for k in (G.NONE, G.ASPHALT, G.CONCRETE, G.SHOULDER):
            with self.subTest(kind=k):
                np.testing.assert_array_equal(G.apply(rgb, np.full((64, 64), k), dark, True, 32), rgb)
        kind = np.full((64, 64), G.SNOW)
        once = G.apply(rgb, kind, dark, True, 32)
        self.assertTrue((once != rgb).any())
        np.testing.assert_array_equal(G.apply(once, kind, dark, True, 32), once)

    def test_twice_is_the_same(self):
        rng = np.random.default_rng(1)
        rgb = np.repeat(rng.choice([44, 52, 68, 76, 124, 148, 172], (256, 256, 1)), 3, 2)
        kind, dark = rng.integers(0, 4, (256, 256)), rng.random((256, 256))
        once = G.apply(rgb, kind, dark, False, 128)
        self.assertTrue((once != rgb).any())
        np.testing.assert_array_equal(G.apply(once, kind, dark, False, 128), once)

    def test_table_continues_to_the_next_tiles(self):
        for scale in (1, 2):
            t = G.rank_map(scale)
            self.assertEqual(t.shape, (64 * scale, 128 * scale))
            np.testing.assert_array_equal(t, np.roll(t, (32 * scale, 64 * scale), (0, 1)))

    def test_bands_continue_to_the_next_tile(self):
        """帯・跡の濃さは、升の境でつながる（直線の両端が同じ）"""
        for kind in ("runway", "taxiway"):
            p = A._face_paint(A._way_face(kind, None, NS), False)
            self.assertLess(np.abs(p.dark[0] - p.dark[-1]).max(), 0.05)

    def test_night_mean_is_not_magenta(self):
        """いちばん暗い夜（赤・緑は 0.75^4、青は 0.83^4 倍。画面の色は赤・青 8 きざみ、緑 4 きざみ）でも、面の平均は緑が赤より明るい"""
        def night(rgb):
            v = (rgb // 8 * 8).astype(float)
            return np.floor(v[..., 0] * 0.75 ** 4 / 8) * 8, np.floor(v[..., 1] * 0.75 ** 4 / 4) * 4

        for kind, side, r in (("runway", None, NS), ("apron", None, CROSS), ("shoulder", "back", NS)):
            before, after, ground = cell(kind, r, False, side)
            m = ground & is_colour(before, [*A.PAVE["asphalt"], *A.PAVE["concrete"], *A.PAVE["shoulder"]])
            red, green = night(after)
            with self.subTest(kind=kind):
                self.assertGreater((green - red)[m].mean(), 3.0)
                self.assertGreaterEqual((green - red)[m].min(), 0)

    def test_shadow_gets_grain(self):
        """影の中の段（コンクリート 15・アスファルト 6）にも粒が入る"""
        for k, step in ((G.CONCRETE, 15), (G.ASPHALT, 6)):
            rgb = np.full((128, 128, 3), step * 8 + 4)
            out = G.apply(rgb, np.full((128, 128), k), np.zeros((128, 128)), False, 0)
            self.assertEqual(set(np.unique(out // 8)), {step - 1, step})


class GrainWiringTest(unittest.TestCase):
    """描く流れ（_paint_cell・_fill_stand_ground）が粒を掛けること"""

    def setUp(self):
        _, self.A, self.L = load_sheetlib()

    def paint(self, colour, cy):
        A = self.A
        saved = {}
        full = np.full((A.CELL, A.CELL, 4), 255, np.uint8)
        with mock.patch.object(A, "load_rgba8", return_value=full), \
                mock.patch.object(A, "save_rgba", lambda _p, v: saved.update(rgb=v[..., :3].astype(int))):
            A._paint_cell("x.png", A.colour_face(colour), False, cy)
        return saved["rgb"]

    def test_way_and_building_cells_get_the_grain_on_the_same_screen_rows(self):
        A = self.A
        apron = lambda _r, u, v: A.apron_colour(u, v)
        way, building = self.paint(apron, A.ROAD_CY), self.paint(apron, A.ROAD_CY + A.BUILDING_DROP)
        for rgb, cy in ((way, A.ROAD_CY), (building, A.ROAD_CY + A.BUILDING_DROP)):
            self.assertTrue((rgb != A._face_rgb(A.colour_face(apron), False, cy)).any())
        # 粒の表の頭は、道は ROAD_CY、建物は ROAD_CY + BUILDING_DROP にそろえる
        face, cy = A.colour_face(apron), A.ROAD_CY + A.BUILDING_DROP
        np.testing.assert_array_equal(building, A._grained(A._face_rgb(face, False, cy), face, False, cy, cy))
        flat = A._face_rgb(face, False, cy)
        self.assertTrue((A._grained(flat, face, False, cy, cy) != A._grained(flat, face, False, cy, cy + 1)).any())

    def test_stand_ground_fill_gets_the_grain(self):
        A, L = self.A, self.L
        im = np.zeros((A.CELL, A.CELL, 4), np.uint8)
        with mock.patch.object(L, "building_ground", return_value=np.ones((A.CELL, A.CELL), bool)):
            L._fill_stand_ground(im, im[..., 3], "n", False)
        face = A.colour_face(lambda _r, u, v: A.apron_colour(u, v))
        flat = A._face_rgb(face, False, A.ROAD_CY + A.BUILDING_DROP)
        self.assertTrue((im[..., :3] != flat.astype(np.uint8)).any())


if __name__ == "__main__":
    unittest.main()
