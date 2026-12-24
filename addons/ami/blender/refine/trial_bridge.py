"""形で橋と分かる橋の試し（#1321）。本番の src/・dat は変えず、work/1321/src/ にシートと dat を書く。

アドオンのディレクトリで（Blender。対象を渡さなければ全部）:
    <blender> -b --factory-startup --python-exit-code 1 --python blender/refine/trial_bridge.py -- ami_trial_truss_bridge
シートと dat から試しの pak を組む（Blender を使わない）:
    python -X utf8 blender/refine/trial_bridge.py
描くのは夏だけ。シートは橋のシート（10 列）の行 0〜3 が back、同じ並びの行 4〜7 が front。何升ものアーチは斜張橋の飾りと同じ並び。
"""
import os
import re
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_BLENDER = os.path.dirname(_HERE)
ROOT = os.path.dirname(_BLENDER)
sys.path[:0] = [_BLENDER, os.path.join(ROOT, "..", "..", "tools", "blender")]
OUT = os.path.join(ROOT, "work", "1321", "src")
SHADOW = os.environ.get("TRIAL_SHADOW", "0") == "1"  # 既定は無し: まくらぎの列が汚れて見え、壁（way-object）には影が続かない
# 名前 → (形, 鋼の色)。べんがら色と、淡い緑
BRIDGES = {"ami_trial_truss_bridge": ("truss", (0.40, 0.115, 0.075)), "ami_trial_plate_bridge": ("plate", (0.155, 0.27, 0.195))}
ARCHES = {"ami_trial_arch_front": "front", "ami_trial_arch_back": "back"}
FRONT_ROW = 4
ARCH_ANCHOR = 184  # アーチのシートの、升の中心の行（ほかは 128）。128 は上の横材が、208 は真ん中の升（土台が 2 段低い）の下弦が切れた


def _cell_of(key):
    end, d, steps = key
    if not end:
        return 0, {"ns": 2, "ew": 3}[d]
    return {"ramp": (1, "nwse".index(d)), "start": (3, "nsew".index(d))}[end][0], \
        {"ramp": "nwse", "start": "nsew"}[end].index(d) + (5 if steps == 2 else 0)


def draw_bridge(name):
    import numpy as np
    import bpy
    import render  # noqa: F401  描き分けの表を作る
    import sheetlib as R
    import sheetlib.cells as K
    import sheetlib.sheetlib as S
    from sheetlib import through_bridge as T
    kind, rgb = BRIDGES[name]
    prof = R.TRACK_PROFILES["ami_rail_ballast_bridge"] if "ami_rail_ballast_bridge" in R.TRACK_PROFILES else \
        next(p for p in R.TRACK_PROFILES.values() if p.get("sheet") == "ami_rail_ballast_bridge")
    layers = {}

    def draw_layers(key, far, near, body):
        meshes = [ob for ob in bpy.context.scene.objects if ob.type == "MESH"]
        saved = {ob.name: ob.hide_render for ob in meshes}
        solid = [ob for ob in body if not ob.get("tall")]
        for tag, show, hold in (("far", far, solid), ("near", near, [])):
            for ob in meshes:
                ob.hide_render = ob not in show and ob not in hold
                ob.is_holdout = ob in hold
            path = K.render_cell(f"{name}_{'_'.join(map(str, key))}_{tag}")
            im = K.load_rgba8(path).copy()
            K.cut_alpha(im, K.THIN_ALPHA)
            layers[(_cell_of(key), tag)] = im
        for ob in meshes:
            ob.is_holdout = False
            ob.hide_render = saved[ob.name]
        for ob in far + near:
            ob.hide_render = not SHADOW
            ob.visible_camera = False  # 床に影だけを落とす

    def make_sheet(cells, rows, cols, out):
        base_make(cells, rows, cols, out)
        sheet = K.load_rgba8(out)
        rgb = np.concatenate([sheet[..., :3], np.full((FRONT_ROW * K.CELL, sheet.shape[1], 3), K.TRANSPARENT, np.uint8)])
        for ((r, c), tag), im in layers.items():
            r += FRONT_ROW if tag == "near" else 0
            fixed, _ = K.finalize(im)
            sl = (slice(r * K.CELL, (r + 1) * K.CELL), slice(c * K.CELL, (c + 1) * K.CELL))
            rgb[sl] = np.where(im[..., 3:] == 255, fixed, rgb[sl])
        K.save_rgb(out, rgb)

    base_make = S.make_sheet
    R.TRACK_PROFILES[name] = dict(prof, sheet=name, snow=False, bridge_dress=T.through_dress(
        kind, rgb, R.WALL_U + R.WALL_W, prof["datums"]["bed"], name, draw_layers))
    S.make_sheet = make_sheet
    try:
        R.track_sheet(name)
    finally:
        S.make_sheet = base_make


def draw_arch(name):
    """斜張橋の飾りの描き方（7 升の形を升ごとに切り分ける）のまま、形だけをアーチに替える。雪の行も同じ絵"""
    from sheetlib import stayed as Y
    from sheetlib import through_bridge as T
    anchor = Y.set_anchor
    Y.set_anchor = lambda _y: anchor(ARCH_ANCHOR)  # 横材が画面の上へ長く伸びるので、升の中心をセルの下寄りに置く
    Y._build, Y._s.SRC = T.arch_build, OUT
    Y.stayed_sheet(name, "road", ARCHES[name])


def bridge_dat(name):
    """本番の線路の橋の dat から、夏だけ・front つきの dat を作る"""
    with open(os.path.join(ROOT, "src", "ami_rail_ballast_bridge.dat"), encoding="utf8") as f:
        text = f.read().replace("ami_rail_ballast_bridge", name)
    out = []
    for line in text.splitlines():
        if re.match(r"\w+\[\w+\]\[1\]=", line) or line.startswith("front"):
            continue
        out.append(re.sub(r"^(\w+\[\w+\])\[0\]=", r"\1=", line))
        m = re.match(r"back(image|ramp2?|start2?)(\[\w+\])\[0\]=(\w+)\.(\d+)\.(\d+)(.*)", line)
        if m:
            out.append(f"front{m[1]}{m[2]}={m[3]}.{int(m[4]) + FRONT_ROW}.{m[5]}{m[6]}")
    for key, dirs in (("pillar", "sw"), ("image2", ("ns", "ew")), ("pillar2", "sw")):
        out += [f"front{key}[{d}]={name}.0.9,-64,-32" for d in dirs]
    return "\n".join(out) + "\n"


def pack():
    import ami_dat
    names = [n for n in (*BRIDGES, *ARCHES) if os.path.exists(os.path.join(OUT, n + ".png"))]
    for n in names:
        text = bridge_dat(n) if n in BRIDGES else ami_dat.stayed_dat_text(n, "road", ARCHES[n]).replace(",-64,-32", f",-64,{96 - ARCH_ANCHOR}")
        with open(os.path.join(OUT, n + ".dat"), "w", encoding="utf8", newline="\n") as f:
            f.write(text)
    pak = os.path.join(ROOT, "work", "1321", "ami_trial_1321.pak")
    r = subprocess.run(["makeobj", "pak256", pak, *(n + ".dat" for n in names)], cwd=OUT, capture_output=True, text=True, encoding="utf8", errors="replace")
    log = r.stdout + r.stderr
    if r.returncode or "warning" in log.lower() or "error" in log.lower():
        sys.exit(log)
    print(pak, names)


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
    except ImportError:
        pack()
    else:
        import render  # noqa: F401
        import sheetlib as R
        import sheetlib.cells as K
        import sheetlib.core as Q
        import sheetlib.sheetlib as S
        os.makedirs(OUT, exist_ok=True)
        for _m in (Q, K, S, R):
            _m.WORK = os.path.join(ROOT, "work", "1321", "tmp")
        S.SRC = OUT
        R.skip_placeholder_icons()
        sheets = {n: (lambda n=n: draw_bridge(n)) for n in BRIDGES} | {n: (lambda n=n: draw_arch(n)) for n in ARCHES}
        R.run_targets(sheets, list(sheets))
