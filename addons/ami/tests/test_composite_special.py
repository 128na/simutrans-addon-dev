"""高さのある部品を重ねて書くセルに、特殊色のマスクも同じ順で重ねて書くか（#726）。

tools/blender/sheetlib/cells.py の render_layers を、bpy と描画（render_cell・PNG の読み書き）を差し替えて流す（Blender は使わない）。
マスクを書き忘れると、make_sheet が夜に光る色を落とす。コミット済みの絵は変わらないので、描き直すまで気づけない。
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


class Ob:
    """render_layers が見るだけの部品"""

    def __init__(self, **props):
        self.props, self.hide_render = props, False

    def get(self, key, default=None):
        return self.props.get(key, default)


class CompositeSpecialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import cells
        cls.C = cells

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = tmp.name
        self.layers = {}  # render_cell の名前 → (絵の {x: アルファ}, マスクの {x: 番号})。画素は 1 行目の x で区別する
        C = self.C
        shape = (C.CELL, C.CELL)

        def save_rgba(path, rgba):
            with open(path, "wb") as f:
                np.save(f, rgba)

        def load_rgba8(path):
            with open(path, "rb") as f:
                return np.load(f)

        def render_cell(name, *_args, **_kw):
            alpha, mask = self.layers.get(name, ({}, {}))
            path = os.path.join(self.work, name + ".png")
            save_rgba(path, self.image(alpha))
            own = path[:-4] + "_own.png"
            save_rgba(own, np.full(shape + (4,), 255, np.uint8))
            if mask:
                m = np.zeros(shape + (4,), np.uint8)
                for x, code in mask.items():
                    m[0, x] = (code, 0, 0, 255)
                save_rgba(path[:-4] + "_mask.png", m)
            elif os.path.exists(path[:-4] + "_mask.png"):
                os.remove(path[:-4] + "_mask.png")
            return path

        self.load = load_rgba8
        for name, fake in (("WORK", self.work), ("render_cell", render_cell), ("load_rgba8", load_rgba8), ("save_rgba", save_rgba),
                           ("_ground_mask", lambda *a, **k: np.ones(shape, bool)),
                           ("near_camera", lambda obs, frame: [o for o in obs if o.get("near")])):
            p = mock.patch.object(C, name, fake)
            p.start()
            self.addCleanup(p.stop)

    def image(self, alpha):
        a = np.zeros((self.C.CELL, self.C.CELL, 4), np.uint8)
        for x, v in alpha.items():
            a[0, x] = (100, 100, 100, v)
        return a

    def mask_of(self, path):
        """path の絵のマスクの {x: 番号}。マスクが無ければ None"""
        p = path[:-4] + "_mask.png"
        if not os.path.exists(p):
            return None
        m = self.load(p)[0]
        return {int(x): int(m[x, 0]) for x in np.nonzero(m[:, 3] >= 128)[0]}

    def layers_of(self, **kw):
        obs = [Ob(), Ob(tall=True), Ob(tall=True, thin=True), Ob(tall=True, near=True)]
        return self.C.render_layers("c", obs, True, "ns", None, 0, 0, 0, frame=None, **kw)

    def scene(self):
        self.layers = {
            "c": ({1: 255, 2: 255}, {1: 12, 2: 12, 9: 12}),      # 本体の灯。2 は奥の部品に隠れる。9 は絵が透明
            "c_tallb": ({2: 255, 3: 255}, {3: 24}),              # 奥の部品の灯
            "c_tallb_thin": ({4: 200}, {4: 36}),                 # 細い部品の灯（足し込みの画素）
            "c_tallf": ({5: 255, 6: 100}, {5: 24, 6: 24}),       # 手前の灯。6 は薄くて絵から捨てる
        }

    def test_composited_cells_keep_masks(self):
        self.scene()
        full, front = self.layers_of()
        self.assertEqual(self.mask_of(full), {1: 12, 3: 24, 4: 36})
        self.assertEqual(self.mask_of(front), {5: 24})

    def test_separate_wall_layers_keep_masks(self):
        self.scene()
        _body, back, front = self.layers_of(separate=True)
        self.assertEqual(self.mask_of(back), {3: 24, 4: 36})
        self.assertEqual(self.mask_of(front), {5: 24})

    def test_stale_masks_are_removed(self):
        self.scene()
        full, front = self.layers_of()
        self.layers = {name: (alpha, {}) for name, (alpha, _mask) in self.layers.items()}
        self.layers_of()
        self.assertIsNone(self.mask_of(full))
        self.assertIsNone(self.mask_of(front))


if __name__ == "__main__":
    unittest.main()
