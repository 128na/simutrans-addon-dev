"""壁を焼き込む道路（bake_walls。#1832）の road_sheet を、bpy を差し替えて流して確かめる。sheetlib は import で定数が決まるので、別のプロセスで読む。
分岐の切り替わった絵（nse1・sew2 など）が枝の経路つきで作られること（本線だけだと枝の口に壁が立つ）と、高架の雪の縁の直しが
重ねた絵（_full.png）ではなく本体の持ち分マスクを読むことを見る。"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

PROBE = r"""
import os, sys
from unittest import mock
root = sys.argv[1]
sys.path[:0] = [os.path.join(root, "tools", "blender")]
for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils", "numpy"):
    sys.modules[m] = mock.MagicMock()
import sheetlib as R

scope = R.road_sheet.__globals__
paths_of, built, loaded = {}, [], []


class Mask:
    def __getitem__(self, key):
        return 200


def build_road(paths, *args, **kwargs):
    built.append(tuple(paths))
    return [{"tall": True}]


def render_layers(name, *args, **kwargs):
    paths_of[name] = built[-1]
    if kwargs.get("separate"):
        return name + ".png", None, None
    return name + "_full.png", None


def load_rgba8(path):
    loaded.append(path)
    return Mask()


fakes = dict(build_road=build_road, render_layers=render_layers, load_rgba8=load_rgba8)
for n in ("render_cell", "render_icon", "render_cursor", "make_sheet", "clear_models", "set_anchor", "select_walls", "trim_end_walls",
          "build_base", "near_frame", "_heal_deck_edge", "_heal_snow_edge", "save_rgba", "_paint_road_end_sides", "drop_strip_arm_walls"):
    fakes[n] = mock.MagicMock()
fakes["_beyond_prisms"] = lambda *a, **k: []
fakes["_road_diag_cuts"] = lambda *a, **k: (None, None)
# 経路は端点の組にして、切り替わった絵と通常の T字の経路が同じかを比べられるようにする
fakes["straight"] = lambda a, b, ext=None: (tuple(a), tuple(b))
scope.update(fakes)

base = {"prefix": "t_", "groups": ("body",), "skin": {}, "expressway": True, "switches": True, "elevated": True,
        "write_walls": False, "label": "1", "style": "expressway", "wall_sheet": "w"}
# 壁を焼き込む版（wall_sheet は baked_walls が外す）と、壁を way-object に分ける版（AMI）の両方
for key, extra in (("baked", {"bake_walls": True}), ("split", {"walls": "both"})):
    paths_of.clear()
    loaded.clear()
    R.ROAD_PROFILES[key] = dict(base, sheet=key, **extra)
    R.road_sheet(key)
    for n in ("nse", "new", "nsw", "sew"):
        for snow in ("", "snow_"):
            tee = paths_of["t_" + snow + n]
            assert len(tee) == 2, (key, n, tee)
            for k in (1, 2):
                assert paths_of[f"t_{snow}{n}{k}"] == tee, (key, snow, n, k, paths_of[f"t_{snow}{n}{k}"], tee)
    owns = [p for p in loaded if p.endswith("_own.png")]
    assert all("_full" not in p for p in owns), owns
    if key == "baked":
        assert owns, loaded
"""


class BakeWallsRoadTest(unittest.TestCase):
    def test_switch_mouths(self):
        env = {k: v for k, v in os.environ.items() if k not in ("SHEET_DIMS", "SHEET_PAK_SIZE", "SHEET_ONLY")}
        p = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], env=env, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
