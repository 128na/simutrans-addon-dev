"""街路樹の影を薄くした後処理（#1421。sheetlib の sidewalk.py の _soften_tree_shadow）が、コミットした絵に掛かっていること。
CI は描き直さないので、PNG を読んで確かめる（Blender なし）。影は黒の半透明の画素。
"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
KINDS = ("ginkgo", "sweetgum", "dogwood")
CORE, RIM, PLAIN = 84, 44, 120  # render.py の SIDEWALK_TREE_SHADOW_TONE と cells.py の SHADOW_ALPHA


def shadow_alpha(name):
    """シート name の黒の半透明の画素のアルファ（それ以外の画素は 0）"""
    im = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
    black = ~im[..., :3].any(-1) & (im[..., 3] < 255)
    return np.where(black, im[..., 3], 0)


class TreeShadowTest(unittest.TestCase):
    def test_plain_trees_use_the_soft_tones(self):
        for kind in KINDS:
            for variant in ("back", "front"):
                with self.subTest(kind=kind, variant=variant):
                    a = shadow_alpha(f"ami_sidewalk_tree_{kind}_{variant}")
                    self.assertEqual(set(np.unique(a).tolist()), {0, RIM, CORE})

    def test_hedge_trees_keep_only_the_hedge_shadow_dark(self):
        for kind in KINDS:
            for variant in ("back", "front"):
                with self.subTest(kind=kind, variant=variant):
                    a = shadow_alpha(f"ami_sidewalk_tree_{kind}_hedge_{variant}")
                    hedge = shadow_alpha(f"ami_sidewalk_hedge_{variant}")
                    self.assertFalse(((a == PLAIN) & (hedge != PLAIN)).any())


if __name__ == "__main__":
    unittest.main()
