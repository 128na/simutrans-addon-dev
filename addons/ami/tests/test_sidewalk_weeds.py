"""草の生えた歩道（#1517）。

値は敷石の歩道と同じ。草のシートは敷石の歩道のシートから作る（weeds_walk.py）ので、敷石の外の画素を変えず、雪の草は夏の半分以下。
敷石の歩道を描き直したら、草の版も描き直す（`render_parallel.py ami_sidewalk_weeds_sparse ami_sidewalk_weeds_dense`）。
"""
import hashlib
import os
import re
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TOOLS = os.path.join(AMI, "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")
sys.path.insert(0, os.path.join(AMI, "blender"))

# 草の版を描いたときの敷石の歩道のシートの画素の指紋。敷石の歩道を描き直したら、草の版も描き直してから書き換える
BASE_SHA256 = "b7eee70972d8bd4b8b429d18541a504df150c597ef731007a86326bd55a2e22b"
# 描き直しの比べで許す画素の数。縁の丸めは計算の環境で変わる（2026-12-27、CI の Linux と手元の Windows で少ない版が 20 画素違った）
ROUNDING_PIXELS = 100


def specials():
    """描くときに避ける特殊色（sheetlib の core.py の SPECIAL）"""
    with open(os.path.join(TOOLS, "sheetlib", "core.py"), encoding="utf-8") as f:
        ns = {"_hex": lambda *v: [((x >> 16) & 255, (x >> 8) & 255, x & 255) for x in v]}
        exec(re.search(r"(?ms)^SPECIAL = \{.*?^\}", f.read()).group(0), ns)
    return {c for v in ns["SPECIAL"].values() for c in v}


def sheet(name):
    return np.array(Image.open(os.path.join(AMI, "src", name + ".png")).convert("RGB")).astype(int)


def values(name):
    with open(os.path.join(AMI, "src", name + ".dat"), encoding="utf-8") as f:
        lines = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
    return {k: lines[k] for k in ("waytype", "cost", "maintenance", "intro_year", "topspeed", "system_type")}


class SidewalkWeedsTest(unittest.TestCase):
    def test_values_match_the_stone_sidewalk(self):
        import catalog
        self.assertEqual(len(catalog.SIDEWALK_WEEDS), 2)
        for name in catalog.SIDEWALK_WEEDS:
            self.assertEqual(values(name), values(catalog.SIDEWALK))

    def test_sheets_only_change_the_paving_and_snow_has_less_grass(self):
        import catalog
        base = sheet(catalog.SIDEWALK)
        h = base.shape[0] // 2  # 上が夏、下が雪
        key = base[-1, -1]      # 透過の色
        paved = (base != key).any(-1)
        paved[:256, :512] = False  # アイコンとカーソル
        counts = {}
        for name in catalog.SIDEWALK_WEEDS:
            out = sheet(name)
            self.assertEqual(out.shape, base.shape)
            changed = (out != base).any(-1)
            changed[:256, :512] = False
            self.assertFalse((changed & ~paved).any(), name)
            summer, snow = int(changed[:h].sum()), int(changed[h:].sum())
            self.assertTrue(0 < snow * 2 <= summer, (name, summer, snow))
            after = out[h:][changed[h:]]
            self.assertFalse((after[:, 1] - after[:, 0] > 12).any(), f"{name}: 雪の草に緑が残っている")
            counts[name] = summer
        sparse, dense = (counts[f"{catalog.SIDEWALK}_weeds_{k}"] for k in ("sparse", "dense"))
        self.assertLess(sparse, dense)

    def test_base_sidewalk_is_the_one_the_weeds_were_drawn_on(self):
        import catalog
        got = hashlib.sha256(sheet(catalog.SIDEWALK).astype(np.uint8).tobytes()).hexdigest()
        self.assertEqual(got, BASE_SHA256, "敷石の歩道が変わった。草の版を描き直して BASE_SHA256 を書き換える")

    def test_committed_sheets_match_the_current_code(self):
        """weeds_walk.py を直して描き直し忘れると落ちる。アイコンとカーソルは icons.py が描くので比べない"""
        import catalog
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            import weeds_walk
        ref = sheet(catalog.SIDEWALK).astype(np.uint8)
        for name, look in catalog.SIDEWALK_WEEDS.items():
            out = weeds_walk.make_sheet(look, ref, specials()).astype(int)
            diff = (out != sheet(name)).any(-1)
            diff[:256, :512] = False
            self.assertLessEqual(int(diff.sum()), ROUNDING_PIXELS, f"{name}: 描き直すと画素が変わる")


if __name__ == "__main__":
    unittest.main()
