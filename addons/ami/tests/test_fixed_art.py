"""直した見た目が戻っていないかを確かめる（#1276）。CI は描き直さないので、コミット済みの 128 のシートの画素と、合成した画像で見る。

fixed_art_points.json の points は [x, y, qx, qy]。(x, y) は直しで色が変わった画素、(qx, qy) は同じセルで直しの前後とも変わらず、
直した後の (x, y) と同じ色の画素。直しが外れて描き直されると、(x, y) と (qx, qy) の色が食い違う。色そのものは持たないので、
全体の色を変えても落ちない。形を意図して変えて落ちたら、シートを開いて直した所が残っているのを確かめ、点を選び直す。

256 の PNG はコミットしないので、256 の直し（_heal_snow_edge・_heal_wall_top）は合成した画像で見る。
"""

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
                same = [
                    np.abs(img[y, x] - img[qy, qx]).max() <= 12 for x, y, qx, qy in e["points"]
                ]
                self.assertGreaterEqual(np.mean(same), 0.75, f"{e['fix']}: 直す前の絵に戻っている")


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

    def column(self, *greys):
        """1 列の絵。None は透明"""
        img = np.zeros((len(greys), 1, 4), np.uint8)
        for y, g in enumerate(greys):
            if g is not None:
                img[y, 0] = (g, g, g, 255)
        return img

    def test_snow_edge(self):
        out = self.heal("_heal_snow_edge", self.column(None, 230, 230, 120, None))
        self.assertEqual(out[:, 0, 0].tolist(), [0, 230, 230, 230, 0])
        road = self.column(None, 120, 120, 120, None)  # 上が雪でなければ、暗い縁はそのまま
        np.testing.assert_array_equal(self.heal("_heal_snow_edge", road), road)

    def test_wall_top(self):
        out = self.heal("_heal_wall_top", self.column(None, 200, 100, 100, None))
        self.assertEqual(out[:, 0, 0].tolist(), [0, 100, 100, 100, 0])
        flat = self.column(None, 110, 100, 100, None)  # 明るさの差が小さい上の面はそのまま
        np.testing.assert_array_equal(self.heal("_heal_wall_top", flat), flat)

    def test_heals_are_called(self):
        """後処理を呼ぶ側が消えていない（256 のシートは CI に無いので、呼び出しの行を見る）"""
        source = ""
        for path in glob.glob(os.path.join(SHEETLIB, "*.py")):
            with open(path, encoding="utf-8") as f:
                source += f.read()
        for name in ("_heal_snow_edge", "_heal_wall_top"):
            with self.subTest(name=name):
                self.assertRegex(source, rf"(?<!def ){re.escape(name)}\(")


class StayedHostTest(unittest.TestCase):
    """斜張橋の道具が、地上の道を本線と取り違えない（#1203）。tile_x は、指した高さに何も無いと地面のタイルを返す"""

    def test_stayed_looks_up_the_exact_height(self):
        with open(os.path.join(ADDON, "script_tools", "scenes", "stayed.nut"), encoding="utf-8") as f:
            code = re.sub(r"//.*", "", f.read())
        host = code[code.index("function ami_host_at") :]
        host = host[: host.index("\n}")]
        self.assertIn("ami_tile_z(x, y, z)", host)
        self.assertNotRegex(code, r"\btile_x\(")


if __name__ == "__main__":
    unittest.main()
