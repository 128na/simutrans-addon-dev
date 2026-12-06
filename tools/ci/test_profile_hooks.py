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
