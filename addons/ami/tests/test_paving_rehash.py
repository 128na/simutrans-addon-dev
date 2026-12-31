"""make_paving_floor.py --rehash（指紋だけの書き換え。#2048）。建物のシートの写しの画素をわざと変えて、舗装の検査が落ち、書き換えた後に通ることを確かめる。"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import make_paving_floor as M  # noqa: E402
import test_building_paving as T  # noqa: E402

CHANGED, KEPT = "ami_viaduct_gate", "ami_control_tower"


class PavingRehashTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        original = {n: T.rgba(n) for n in (CHANGED, KEPT)}
        with open(T.HASHES, encoding="utf-8") as f:
            stored = json.load(f)
        hashes = os.path.join(self.tmp, "hashes.json")
        with open(hashes, "w", encoding="utf-8") as f:
            json.dump({n: stored[n] for n in original}, f)
        for n in original:
            shutil.copy(os.path.join(T.SRC, n + ".png"), self.tmp)
        for target, name, value in ((T, "SRC", self.tmp), (T, "HASHES", hashes), (T, "LEAST", {n: T.LEAST[n] for n in original}),
                                    (M, "old_sheet", lambda base, n: original[n])):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def paint(self, inside):
        """CHANGED のシートの、マスクの中か外の不透明な 1 画素を赤くする"""
        im = T.rgba(CHANGED)
        mask = np.array(Image.open(T.mask_path(CHANGED)).convert("1"))
        opaque = (im[..., :3] != T.TRANSPARENT).any(-1)
        y, x = np.argwhere(opaque & (mask == inside))[0]
        im[y, x] = (255, 0, 0, 255)
        Image.fromarray(im).save(os.path.join(self.tmp, CHANGED + ".png"))

    def passes(self):
        result = unittest.TestResult()
        T.BuildingPavingTest("test_pixels_outside_the_floor_are_unchanged").run(result)
        self.assertEqual(result.errors, [])
        return not result.failures

    def read(self):
        with open(T.HASHES, encoding="utf-8") as f:
            return json.load(f)

    def test_rehash_accepts_the_change_only_with_write(self):
        before = self.read()
        self.paint(inside=False)
        self.assertFalse(self.passes())
        self.assertEqual(M.rehash("base", self.tmp), [CHANGED])
        self.assertTrue(os.path.exists(os.path.join(self.tmp, CHANGED + "_rehash.png")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, KEPT + "_rehash.png")))
        self.assertEqual(self.read(), before)
        M.rehash("base", self.tmp, "--write")
        self.assertTrue(self.passes())
        self.assertEqual(self.read()[KEPT], before[KEPT])
        self.assertNotEqual(self.read()[CHANGED], before[CHANGED])

    def test_change_inside_the_floor_is_left_alone(self):
        before = self.read()
        self.paint(inside=True)
        self.assertEqual(M.rehash("base", self.tmp, "--write"), [])
        self.assertEqual(self.read(), before)

    def test_base_that_does_not_match_the_stored_hash_stops(self):
        self.paint(inside=False)
        broken = {**self.read(), CHANGED: "0"}
        with open(T.HASHES, "w", encoding="utf-8") as f:
            json.dump(broken, f)
        with self.assertRaises(SystemExit):
            M.rehash("base", self.tmp, "--write")

    def test_base_committed_after_the_redraw_stops(self):
        before = self.read()
        self.paint(inside=False)
        redrawn = T.rgba(CHANGED)
        original = M.old_sheet
        with mock.patch.object(M, "old_sheet", lambda base, n: redrawn if n == CHANGED else original(base, n)):
            with self.assertRaises(SystemExit):
                M.rehash("base", self.tmp, "--write")
        self.assertEqual(self.read(), before)


if __name__ == "__main__":
    unittest.main()
