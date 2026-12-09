"""ほかのアドオンの入口が使う口（#532）を、bpy を差し替えて読んで確かめる。sheetlib は import で定数が決まるので、別の Python のプロセスで読む。"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

PROBE = r"""
import os, sys
from unittest import mock
root = sys.argv[1]
sys.path[:0] = [os.path.join(root, "tools", "blender"), os.path.join(root, "addons", "ami", "blender")]
for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils", "numpy"):
    sys.modules[m] = mock.MagicMock()
import sheetlib as R
import ami_dat

src = {"groups": ("body",), "wall_sheet": "x", "write_walls": False, "wall_only": True, "label": "1"}
out = R.baked_walls(src)
assert out == {"groups": ("body", "wall"), "walls": "both", "label": "1"}, out
assert src["wall_sheet"] == "x" and src["groups"] == ("body",), src
assert R.baked_walls({"groups": ("wall",)})["groups"] == ("wall",)

R.TRACK_PROFILES["t"] = {"groups": (), "diag_widths": {"gauge": 0.5}, "bake_walls": True}
R.check_profile_keys()
for bad in ({"guage": 0.5}, {"bed": 0}):
    R.TRACK_PROFILES["t"] = {"groups": (), "diag_widths": bad}
    try:
        R.check_profile_keys()
    except SystemExit:
        pass
    else:
        raise AssertionError(bad)

# edge_line: false は路側線（印の無い線と口の点線 "dash"）だけを落とし、中央線・車線の境・停止線は残す（#552）
R.TRACK_PROFILES.clear()
R.ROAD_PROFILES["r"] = {"groups": (), "skin": {}, "edge_line": False}
R.check_profile_keys()
tiles = []
R.build_road.__globals__["assemble"] = lambda *a, **k: tiles.append(k["tile"]) or []
kept = [("p", 0.0, k) for k in ("center", "cdash", "cdash_wide", "lane", "stop")]
lines = [("p", 1.0), ("p", -1.0, "dash")] + kept
R.build_road([], lines, prof=R.ROAD_PROFILES["r"])
R.build_road([], lines, prof={"groups": (), "skin": {}})
assert tiles[0].lines == kept, tiles[0].lines
assert tiles[1].lines == lines, tiles[1].lines

# 雪の差し替えは部品の名前で引くので、門型の柱だけが当たり、片側の柱は当たらないこと（#560）
assert R.monorail_gate_fills()[0][0].name in R.MONO_SNOW_SKIN
assert R.monorail_pier_fills("center")[0][0].name not in R.MONO_SNOW_SKIN

name = next(n for n in ami_dat.VALUES if n not in ami_dat.FRONT_WAYS and n in ami_dat.BUILT)
assert "frontimage" not in ami_dat.dat_text(name, name)
text = ami_dat.dat_text(name, name, front=True)
plain = ami_dat.dat_text(name, name)


def row(t, key):
    return int(next(x for x in t.splitlines() if x.startswith(key + "=")).split("=")[1].split(".")[1])


# 手前の絵を持つ並びは、奥 4 行 → 手前 4 行 → 雪の奥 4 行 → 雪の手前 4 行
base = row(text, "image[ns][0]")
assert row(text, "frontimage[ns][0]") == base + 4, text
assert row(text, "image[ns][1]") == base + 8 and row(text, "frontimage[ns][1]") == base + 12, text
assert row(plain, "image[ns][1]") == base + 4, plain
front = next(iter(sorted(ami_dat.FRONT_WAYS)))
assert "frontimage" in ami_dat.dat_text(front, front)
assert "frontimage" not in ami_dat.dat_text(front, front, front=False)
"""


class ProfileHooksTest(unittest.TestCase):
    def test_hooks(self):
        env = {k: v for k, v in os.environ.items() if k not in ("SHEET_DIMS", "SHEET_PAK_SIZE")}
        p = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], env=env, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
