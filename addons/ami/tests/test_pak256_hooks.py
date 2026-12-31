"""pak256 が使う 256 の口（SHEET_PAK_SIZE=256）が、読めて dat の文を作れるか（ADR 0067・#1944）。

AMI は pak128 専用で、256 の dat も絵も持たない。pak256 は `AMI_COMMIT` の版のこのリポジトリを読み、256 の大きさで
render.py を読み込んで絵を描き、ami_dat.py の関数で dat の文を作る（pak256 の tools/ami_way.py・ami_way_blender.py）。
bpy は差し替える（描画はしない）。sheetlib は import で大きさが決まるので、別の Python のプロセスで読む。
"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

PROBE = r"""
import os, sys
from unittest import mock
root = sys.argv[1]
sys.path[:0] = [os.path.join(root, "tools", "blender"), os.path.join(root, "addons", "ami", "blender")]
for m in ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils"):
    sys.modules[m] = mock.MagicMock()
import sheet_settings, render, ami_dat, catalog, render_slots, icons

R = render.R
assert R.SCALE == 2 and sheet_settings.SUFFIX == "256", (R.SCALE, sheet_settings.SUFFIX)
assert ami_dat.SRC.endswith("src256"), ami_dat.SRC
assert R.TRACK_PROFILES and R.ROAD_PROFILES
assert sheet_settings.SLOT_DIR and sheet_settings.SLOTS >= 1 and render_slots.SlotPool


def has(text, key):
    assert key in text, (key, text[:400])


b = "ami_rail_ballast"
way = ami_dat.dat_text(b, b, front=True)
has(way, "frontimage")
has(way, ",-128,-64")  # 絵のずれは pak128 の 2 倍
has(ami_dat.bridge_dat_text(b + "_bridge", b, b + "_bridge"), "obj=bridge")
has(ami_dat.tunnel_dat_text(b + "_tunnel", b, b + "_tunnel"), "obj=tunnel")
has(ami_dat.pier_dat_text("ami_pier_rail", "ami_pier_rail"), "obj=way")
has(ami_dat.wall_dat_text("ami_catenary", "ami_catenary", catenary=True, tram=True), "obj=way-object")
depot = ami_dat.depot_dat_text(catalog.DEPOTS[0])
has(depot, "obj=building")
has(depot, ",-128,-192")
crossed = 0
for name, (track, r) in catalog.CROSSINGS.items():
    has(ami_dat.crossing_dat_text(name, track.way, r, catalog.crossing_sheet(r)), "obj=crossing")
    crossed += 1
    break
for name, (narrow, track) in catalog.NARROW_RAIL_CROSSINGS.items():
    has(ami_dat.narrow_rail_crossing_dat_text(name, narrow, track), "obj=crossing")
    crossed += 1
    break
for name, way in catalog.CANAL_CROSSINGS.items():
    has(ami_dat.canal_crossing_dat_text(name, way), "obj=crossing")
    has(catalog.canal_crossing_sheet(way), "ami_crossing_canal")
    crossed += 1
    break
assert crossed == 3, crossed
assert catalog.NARROW_CROSSING_RAIL_SHEET
# pak256 は景観の高架の運河で canal_snow_rows を差し替える（tools/ami_way.py）。差し替えが dat の雪の行に効くこと
ami_dat.sheet_rows.canal_snow_rows = lambda front: 40
has(ami_dat.dat_text(catalog.CANAL, catalog.CANAL), "image[ns][1]=%s.40.2," % catalog.CANAL)
"""


class Pak256HooksTest(unittest.TestCase):
    def test_render_and_dat_text_at_256(self):
        env = {k: v for k, v in os.environ.items() if k not in ("SHEET_DIMS", "SHEET_ONLY", "SHEET_LAYOUT")}
        env["SHEET_PAK_SIZE"] = "256"
        p = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], env=env, capture_output=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))

    def test_ami_build_and_release_stop_at_256(self):
        env = dict(os.environ, SHEET_PAK_SIZE="256")
        for script, args in (("build.py", []), ("release.py", ["--version", "v9.9", "--paks", "ami"])):
            with self.subTest(script=script):
                path = os.path.join(ROOT, "addons", "ami", "pack", script)
                p = subprocess.run([sys.executable, "-X", "utf8", path, *args], env=env, capture_output=True, timeout=120)
                self.assertNotEqual(p.returncode, 0)
                self.assertIn("pak128 専用", p.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
