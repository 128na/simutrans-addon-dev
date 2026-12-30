"""tools/blender/level_greys.py（灰色の段をそろえる後処理。#1218）の検査。"""
import os
import sys
import unittest
from unittest import mock

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import level_greys as g  # noqa: E402
import zoom_preview  # noqa: E402
from test_edge_beds import load  # noqa: E402  bpy を差し替えて render.py を読む


def flat(rgb, size=6):
    return np.tile(np.array(rgb, np.uint8), (size, size, 1))


def screen(rgb):
    """ゲームの 16 ビットの画面の段（R・G・B とも 8 段きざみで比べる）。"""
    return tuple(int(v) >> 3 for v in rgb)


class LevelStepsTest(unittest.TestCase):
    def test_grey_on_a_step_boundary_gets_one_step_for_all_channels(self):
        out = g.level_steps(flat((119, 120, 121)))
        self.assertEqual(len(set(screen(out[0, 0]))), 1)

    def test_tint_of_a_face_is_kept(self):
        out = g.level_steps(flat((143, 143, 159)))
        r, gr, b = screen(out[0, 0])
        self.assertEqual((r - gr, b - gr), (0, 2))

    def test_coloured_pixels_are_untouched(self):
        src = flat((200, 40, 40))
        np.testing.assert_array_equal(g.level_steps(src), src)

    def test_clear_pixel_among_bright_greys_is_untouched(self):
        src = flat((240, 240, 240), 7)
        src[3, 3] = g.CLEAR
        self.assertEqual(tuple(g.level_steps(src)[3, 3]), g.CLEAR)

    def test_kept_specials_cover_the_grey_looking_colours_of_the_preview(self):
        colors = [(c >> 16, (c >> 8) & 255, c & 255) for c in zoom_preview.SPECIAL]
        grey = {c for c in colors if max(c) - min(c) <= 24}
        self.assertEqual(set(g.KEPT_SPECIALS), grey)

    def test_grey_looking_special_colours_are_untouched(self):
        for rgb in g.KEPT_SPECIALS:
            src = flat(rgb)
            np.testing.assert_array_equal(g.level_steps(src), src)

    def test_result_never_becomes_a_glowing_grey(self):
        for c in g.GLOWING_GREYS:
            out = g.level_steps(flat((c + 1, c, c)))
            self.assertNotEqual(tuple(int(v) for v in out[0, 0]), (c, c, c))
            self.assertEqual(screen(out[0, 0]), screen((c, c, c)))

    def test_single_dot_is_levelled_but_a_line_stays(self):
        dot = flat((128, 128, 128), 7)
        dot[3, 3] = (136, 136, 136)
        self.assertEqual(screen(g.level_steps(dot)[3, 3]), screen((128, 128, 128)))
        line = flat((128, 128, 128), 7)
        line[3, :] = (136, 136, 136)
        self.assertEqual(screen(g.level_steps(line)[3, 3]), screen((136, 136, 136)))

    def test_input_is_not_modified(self):
        src = flat((119, 120, 121))
        before = src.copy()
        g.level_steps(src)
        np.testing.assert_array_equal(src, before)


class RenderHookTest(unittest.TestCase):
    """render.py の LEVEL_GREYS に入れたシートは、描いた後に後処理が掛かる。"""

    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()

    def test_box_tunnel_walls_are_listed(self):
        c = self.catalog
        want = {c.tunnel_wall_rail("box", old, cat) for old in (False, True) for cat in (False, True)}
        want |= {c.tunnel_wall_road("box", shape) for shape in (None, "arc", "ell")}
        self.assertLessEqual(want, set(self.render.LEVEL_GREYS))

    def test_listed_sheets_are_drawn_through_the_hook(self):
        for name in self.render.LEVEL_GREYS:
            run = self.render.SHEETS[name]
            run = getattr(run, "__wrapped__", run)  # 道路の坑口は、外側で路面の粒も入れる（_road_grain。#1350）
            self.assertTrue(run.__qualname__.startswith("_level_greys."), name)

    def test_only_portals_get_the_turf(self):
        R = self.render.R
        sheet = np.concatenate([flat((119, 120, 121)), np.full((6, 6, 1), 255, np.uint8)], axis=2)
        walls = self.catalog.tunnel_wall_rail("box", False, False)
        for name, turf in ((self.render.PORTAL_SHEETS[0], True), (walls, False)):
            calls = []
            run = self.render.SHEETS[name]
            run = getattr(run, "__wrapped__", run)
            with mock.patch.object(R, "tunnel_sheet", lambda *a, **kw: None), mock.patch.object(R, "way_sheet", lambda *a, **kw: None, create=True), \
                    mock.patch.object(R, "sheet_path", lambda n: n), mock.patch.object(R, "load_rgba8", lambda p: sheet.copy()), \
                    mock.patch.object(R, "save_rgb", lambda p, a: None), \
                    mock.patch.object(self.render.portal_turf, "apply", lambda rgb, scale=1: calls.append(1) or rgb):
                draw = dict(zip(run.__code__.co_freevars, (c.cell_contents for c in run.__closure__)))
                self.assertEqual(draw["turf"], turf, name)
                if turf:
                    run()
                    self.assertEqual(len(calls), 1, name)

    def test_hook_levels_the_written_picture_after_drawing(self):
        R = self.render.R
        sheet = np.concatenate([flat((119, 120, 121)), np.full((6, 6, 1), 255, np.uint8)], axis=2)
        calls = []
        with mock.patch.object(R, "sheet_path", lambda n: n), mock.patch.object(R, "load_rgba8", lambda p: calls.append(("load", p)) or sheet.copy()), \
                mock.patch.object(R, "save_rgb", lambda p, a: calls.append(("save", p, a))):
            self.render._level_greys("x", lambda: calls.append(("draw",)))()
        self.assertEqual([c[0] for c in calls], ["draw", "load", "save"])
        self.assertEqual(calls[-1][1], "x.png")
        np.testing.assert_array_equal(calls[-1][2], g.level_steps(sheet[..., :3]))

    def test_portals_are_listed_and_keep_bluish_pixels(self):
        portals = {n for n in self.render.SHEETS if n.endswith("_tunnel")} - {self.render.catalog.POWER_TUNNEL}  # 送電線の坑口は別の作り（#1523）
        self.assertEqual(portals, set(self.render.PORTAL_SHEETS))
        self.assertLessEqual(portals, set(self.render.LEVEL_GREYS))
        R = self.render.R
        sheet = np.concatenate([flat((119, 120, 116)), np.full((6, 6, 1), 255, np.uint8)], axis=2)
        sheet[:, 3:, :3] = (207, 207, 220)  # 雪
        sheet[0, 0, :3] = (119, 120, 123)  # B − G = 3 は境目の下（そろえる）
        sheet[0, 1, :3] = (119, 120, 124)  # B − G = 4 は境目（そろえない）
        saved = []
        with mock.patch.object(R, "sheet_path", lambda n: n), mock.patch.object(R, "load_rgba8", lambda p: sheet.copy()), \
                mock.patch.object(R, "save_rgb", lambda p, a: saved.append(a)):
            self.render._level_greys("x", lambda: None, keep_bluish=True)()
        level = g.level_steps(sheet[..., :3])
        np.testing.assert_array_equal(saved[0][:, 3:], sheet[:, 3:, :3])
        np.testing.assert_array_equal(saved[0][0, 1], sheet[0, 1, :3])
        for y, x in ((0, 0), (3, 1)):
            np.testing.assert_array_equal(saved[0][y, x], level[y, x])

    def test_every_portal_is_drawn_with_the_dress_and_keeps_bluish_pixels(self):
        R = self.render.R
        sheet = np.concatenate([flat((207, 207, 220)), np.full((6, 6, 1), 255, np.uint8)], axis=2)
        for name in self.render.PORTAL_SHEETS:
            calls, saved = [], []
            own = name == self.catalog.GUIDEWAY_TUNNEL  # 新交通の坑口（#1954）は tunnel_sheet を通らず、同じ材質（portal_look）で自分で描く
            with mock.patch.object(self.render.guideway_ground, "tunnel_sheet", lambda n: calls.append({})), mock.patch.object(R, "tunnel_sheet", lambda *a, **kw: calls.append(kw)), mock.patch.object(R, "sheet_path", lambda n: n), \
                    mock.patch.object(R, "load_rgba8", lambda p: sheet.copy()), mock.patch.object(R, "save_rgb", lambda p, a: saved.append(a)):
                self.render.SHEETS[name]()
            self.assertEqual(len(calls), 1, name)
            if not own:
                self.assertIs(calls[0].get("dress"), self.render.PORTAL_DRESS, name)
            np.testing.assert_array_equal(saved[0], sheet[..., :3], name)


class EvenFacesTest(unittest.TestCase):
    def test_small_jitter_on_a_face_is_averaged(self):
        src = flat((119, 119, 119), 9)
        src[::2, ::2] = (121, 121, 121)
        out = g.even_faces(src, np.zeros((9, 9), bool))
        self.assertLessEqual(int(out.max()) - int(out.min()), 1)

    def test_edge_between_faces_does_not_move(self):
        src = flat((119, 119, 119), 8)
        src[:, 4:] = (127, 127, 127)
        np.testing.assert_array_equal(g.even_faces(src, np.zeros((8, 8), bool)), src)

    def test_fixed_pixels_are_neither_changed_nor_averaged(self):
        src = flat((119, 119, 119))
        src[:, ::2] = (121, 121, 121)
        fixed = np.zeros((6, 6), bool)
        fixed[:, ::2] = True
        np.testing.assert_array_equal(g.even_faces(src, fixed), src)


if __name__ == "__main__":
    unittest.main()
