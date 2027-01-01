"""街灯の細い柱が 1/2 の表示で途切れない（#2240・#2250）。
本体の 1/2 は 2x2 に半透明があるとその画素だけを出す（docs/reference/pak-image-color.md）。"""
import unittest
from pathlib import Path

try:
    import numpy as np
    from PIL import Image
except ImportError:
    np = Image = None

SRC = Path(__file__).resolve().parents[1] / "src"
KEY = (231, 255, 255)          # 透明色
CELL = 256
SHEETS = ("ami_wall_road_suzuran_lamp", "ami_sidewalk_light_back", "ami_wall_road_front_divider_light",
          "ami_wall_road_center_divider_light", "ami_wall_road_front_planter_light", "ami_wall_road_center_planter_light",
          "ami_sidewalk_light_andon_back", "ami_sidewalk_light_quay", "ami_wall_road_median_hedge_light")


def _blocks(mask):
    return mask.reshape(CELL // 2, 2, CELL // 2, 2).any(axis=(1, 3))


def breaks(cell):
    """細い柱（横の不透明の並びが 4px 以下）が半透明に負け、隣の区画にも残らない所が、縦に 2 区画続く数"""
    a = cell[..., 3]
    solid = a == 255
    thin = np.zeros_like(solid)
    for y in np.flatnonzero(solid.any(axis=1)):
        edges = np.flatnonzero(np.diff(np.concatenate(([0], solid[y].view(np.int8), [0]))))
        for x0, x1 in zip(edges[::2], edges[1::2]):
            if x1 - x0 <= 4:
                thin[y, x0:x1] = True
    glow = _blocks((a > 0) & (a < 255))
    kept = _blocks(solid) & ~glow
    near = kept.copy()
    near[:, 1:] |= kept[:, :-1]
    near[:, :-1] |= kept[:, 1:]
    gone = _blocks(thin) & glow & ~near
    return int((gone[1:] & gone[:-1]).sum())


@unittest.skipIf(Image is None, "numpy か Pillow が無い")
class LampHalfZoomTest(unittest.TestCase):
    def test_posts_stay_connected_at_half_zoom(self):
        for name in SHEETS:
            with self.subTest(name=name):
                with Image.open(SRC / f"{name}.png") as f:
                    sheet = np.array(f.convert("RGBA"))
                sheet[(sheet[..., :3] == KEY).all(-1), 3] = 0
                alpha = sheet[..., 3]
                self.assertTrue(((alpha > 0) & (alpha < 255)).any(), "光の輪の無いシートは、調べたことにならない")
                bad = [(y // CELL, x // CELL) for y in range(0, sheet.shape[0], CELL) for x in range(0, sheet.shape[1], CELL)
                       if breaks(sheet[y:y + CELL, x:x + CELL])]
                self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
