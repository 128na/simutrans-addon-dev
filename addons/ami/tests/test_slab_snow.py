"""スラブ軌道と転車台の雪の色を、ほかの線路の道床の雪にそろえる差し替え（#1418）。CI は描き直さないので、ここで確かめる。
render.py の読み方は test_edge_beds.py の load（bpy を差し替える。Blender は使わない）。
"""
import unittest

from test_edge_beds import load

# スラブの雪の絵で、道床の雪の色にする部品（道床・スラブ、汚れの帯と締結装置の周りのさび、基盤の床）
NAMES = ("slab_bed", "slab_fill", "slab", "slab_notch", "rust0", "rust1", "oil", "sleeper_rust", "base")


class SlabSnowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()

    def profile(self, key):
        return self.render.R.TRACK_PROFILES[key]["snow_skin"]

    def test_slab_uses_the_track_snow(self):
        t = self.catalog.RAIL_SLAB
        keys = [t.key] + [self.render._p(t.base(v)) for v in self.catalog.VARIANTS]
        for key in keys:
            for name in NAMES:
                with self.subTest(way=key, part=name):
                    self.assertIs(self.profile(key)[name], self.render._snow_bed)

    def test_old_position_keeps_its_colour(self):
        t = next(t for t in self.catalog.OLD_TRACKS if t.key.startswith(self.catalog.RAIL_SLAB.key))
        for key in [t.key] + [self.render._p(t.base(v)) for v in self.catalog.VARIANTS]:
            for name in NAMES:
                with self.subTest(way=key, part=name):
                    self.assertIsNot(self.profile(key).get(name), self.render._snow_bed)

    def test_turntable_snow_is_the_track_snow(self):
        self.assertEqual(self.render.R.turntable_sheet.__globals__["TT_SNOW_RGB"], self.render.SNOW_BED_RGB)


if __name__ == "__main__":
    unittest.main()
