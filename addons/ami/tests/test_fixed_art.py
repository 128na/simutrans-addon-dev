"""直した見た目が戻っていないかを確かめる（#1276）。CI は描き直さないので、コミット済みの 128 のシートの画素と、合成した画像で見る。

fixed_art_points.json の points は [x, y, qx, qy]。(x, y) はその直しのコミットで色が変わった画素、(qx, qy) は同じセルで直しの前後とも
ほぼ変わらず、直した後の (x, y) とほぼ同じ色の画素。直しが外れて描き直されると、(x, y) と (qx, qy) の色が食い違う。色そのものは
持たないので、全体の明るさを一様に変えても落ちない。形を意図して変えて落ちたら、シートを開いて直した所が残っているのを確かめ、点を選び直す
（選ぶのは、直しのコミットの前後の差から。今のシートとの差から選ぶと、後の別の直しの画素が混ざる）。
色の差が小さい所（分岐の行の一部など）には点が無い。

256 の PNG はコミットしないので、256 の直し（_heal_snow_edge・_heal_wall_top）は合成した画像で見る。
"""

import ast
import glob
import json
import os
import re
import unittest
from unittest import mock

import numpy as np
from PIL import Image

from test_edge_beds import ROOT, load

TESTS = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(TESTS)
SHEETLIB = os.path.join(ROOT, "tools", "blender", "sheetlib")


class FixedPixelsTest(unittest.TestCase):
    def test_fixed_pixels_stay(self):
        with open(os.path.join(TESTS, "fixed_art_points.json"), encoding="utf-8") as f:
            entries = json.load(f)
        for e in entries:
            with self.subTest(fix=e["fix"], sheet=e["sheet"]):
                with Image.open(os.path.join(ADDON, "src", e["sheet"] + ".png")) as im:
                    img = np.array(im.convert("RGBA")).astype(int)
                img[img[..., 3] == 0] = 0  # 透けた画素の色は比べない
                differ = [
                    (x, y) for x, y, qx, qy in e["points"] if np.abs(img[y, x] - img[qy, qx]).max() > 8
                ]
                self.assertEqual(differ, [], f"{e['fix']}: 直す前の絵に戻っている（画素の x, y）")


def sheetlib_nodes():
    """sheetlib の全部のソースの構文の節（コメントと文字列は入らない。関数を別のファイルへ移しても拾う）"""
    for path in glob.glob(os.path.join(SHEETLIB, "*.py")):
        with open(path, encoding="utf-8") as f:
            yield from ast.walk(ast.parse(f.read()))


class HealTest(unittest.TestCase):
    """256 の雪の縁（#1274）と端の壁の上の面（#1275）の点線を塗る後処理"""

    @classmethod
    def setUpClass(cls):
        cls.R = load()[0].R

    def heal(self, name, img):
        func = getattr(self.R, name)
        out = []
        patch = {"load_rgba8": lambda path: img, "save_rgba": lambda path, a: out.append(a)}
        with mock.patch.dict(func.__globals__, patch):
            func("cell.png")
        return out[0]

    def image(self, *columns):
        """列ごとに上からの明るさを並べた絵。None は透明"""
        img = np.zeros((len(columns[0]), len(columns), 4), np.uint8)
        for x, greys in enumerate(columns):
            for y, g in enumerate(greys):
                if g is not None:
                    img[y, x] = (g, g, g, 255)
        return img

    def greys(self, img):
        return img[..., 0].T.tolist()

    def test_snow_edge(self):
        # 2 列目は上が雪でないので、暗い縁はそのまま。上の 2 画素の値は変えて、すぐ上を写すのを見る
        img = self.image((None, 250, 230, 120, None), (None, 130, 120, 110, None))
        out = self.heal("_heal_snow_edge", img)
        self.assertEqual(self.greys(out), [[0, 250, 230, 230, 0], [0, 130, 120, 110, 0]])

    def test_wall_top(self):
        # 2 列目は明るさの差が小さいので、上の面はそのまま
        img = self.image((None, 200, 100, 90, None), (None, 110, 100, 90, None))
        out = self.heal("_heal_wall_top", img)
        self.assertEqual(self.greys(out), [[0, 100, 100, 90, 0], [0, 110, 100, 90, 0]])

    def test_deck_edge(self):
        """雪の床の縁: 手前の隣の床に隠れない、上が雪の暗い画素だけを塗る（#1314）"""
        n = self.R.CELL
        dy, w = n // 8, n // 4
        img = np.zeros((n, n, 4), np.uint8)
        img[w : 2 * w, w : 2 * w] = (225, 225, 235, 255)  # 雪の床。東の隣は (dy, w) ずれた所から隠す
        img[w : 2 * w, 2 * w : 3 * w] = (225, 225, 235, 255)
        own = img[..., 3] > 0
        y, x = w + dy - 1, 2 * w + 5  # 隣の床のすぐ上
        img[y, x, :3] = 174
        img[y, x + 2, :3] = 174
        img[y - 1, x + 2, :3] = 60  # 真上が雪でない（白線・舗装）
        img[y - 4, x + 4, :3] = 174  # 境から離れた所
        out = self.R._heal_deck_edge(img, own, "e")
        self.assertEqual(out[y, x].tolist(), [225, 225, 235, 255])
        img[y, x, :3] = (225, 225, 235)
        np.testing.assert_array_equal(out, img)  # ほかは変わらない
        img[y, x, :3] = 174
        np.testing.assert_array_equal(self.R._heal_deck_edge(img, own, ""), img)
        hole = own.copy()
        hole[y, x] = False  # 持ち分の外は塗らない
        np.testing.assert_array_equal(self.R._heal_deck_edge(img, hole, "e"), img)
        img[y - 1, x, :3] = 190  # 真上が雪の明るさでなければ、下が暗くても塗らない
        img[y, x, :3] = 100
        np.testing.assert_array_equal(self.R._heal_deck_edge(img, own, "e"), img)
        img[y - 1, x, :3] = (225, 225, 235)
        img[y, x, :3] = (225, 225, 235)
        img[y, w + 5, :3] = 174  # 南の隣は (dy, -w) ずれた所から隠す
        self.assertEqual(self.R._heal_deck_edge(img, own, "s")[y, w + 5].tolist(), [225, 225, 235, 255])

    def test_near_closed(self):
        for name, sides in (("ns", "e"), ("ew", "s"), ("up12", "e"), ("up2_6", "s"), ("ramp_n", "e"), ("start2_w", "s"), ("nw", "se"), ("nse", ""), ("n", "se")):
            self.assertEqual(self.R._near_closed(name), sides, name)

    def test_thin_asphalt(self):
        """256 の雪の絵の路面の板は薄い（厚いと切り口が点線になる。#1274）"""
        made = []
        func = self.R._thin_asphalt
        with mock.patch.dict(func.__globals__, {"box": lambda *a: made.append(a)}):
            func(mock.Mock(size=(1.0, 1.0)), 0)
        self.assertLessEqual(made[0][5], 0.005)

    def test_heals_are_called(self):
        """後処理を呼ぶ側が消えていない（256 のシートは CI に無いので、ソースの呼び出し・参照を見る）"""
        nodes = list(sheetlib_nodes())
        called = {n.func.id for n in nodes if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        used = {n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
        self.assertLessEqual({"_heal_snow_edge", "_heal_wall_top", "_heal_deck_edge"}, called)
        self.assertIn("_thin_asphalt", used)


class StayedHostTest(unittest.TestCase):
    """斜張橋の道具が、地上の道を本線と取り違えない（#1203）。tile_x は、指した高さに何も無いと地面のタイルを返す"""

    def test_stayed_looks_up_the_exact_height(self):
        with open(os.path.join(ADDON, "script_tools", "scenes", "stayed.nut"), encoding="utf-8") as f:
            code = re.sub(r"//.*", "", f.read())

        def body(name):
            text = code[code.index(f"function {name}(") :]
            return text[: text.index("\n}")]

        self.assertIn("get_tile_at_height(z)", body("ami_tile_z"))
        self.assertIn("ami_tile_z(x, y, z)", body("ami_host_at"))
        self.assertNotRegex(code, r"\btile_x\([^()]*,\s*h?z\)")  # 高さを指す tile_x


if __name__ == "__main__":
    unittest.main()
