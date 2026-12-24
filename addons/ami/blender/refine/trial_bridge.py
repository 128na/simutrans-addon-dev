"""形で橋と分かる橋の試し（#1321）。本番の src/・dat は変えず、work/1321/src/ にシートと dat を書く。

アドオンのディレクトリで（Blender。対象を渡さなければ全部）:
    <blender> -b --factory-startup --python-exit-code 1 --python blender/refine/trial_bridge.py -- ami_trial_truss_bridge
シートと dat から試しの pak を組む（Blender を使わない）:
    python -X utf8 blender/refine/trial_bridge.py
橋のシートは 10 列で、行 0〜3 が夏の back、4〜7 が雪の back、8〜15 が同じ並びの front。何升ものアーチは斜張橋の飾りと同じ並び。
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
BRIDGES = {"ami_trial_truss_bridge": (0.40, 0.115, 0.075)}  # 名前 → 鋼の色（べんがら色）
CATENARY = "ami_trial_truss_catenary"  # 橋の中間の升に敷く架線（壁と柱が無く、梁を主構の垂直材で受ける）
PILLARS = int(os.environ.get("TRIAL_PILLARS", "4"))  # 橋脚の間隔（升）。本体は橋の始点でなく座標の倍数の升に立てる
PIER = (5.3, 1.5)  # 橋脚の (横切る長さ, 沿う長さ)。主構の外の面（2.5）を受ける幅
ARCHES = {"ami_trial_arch_front": "front", "ami_trial_arch_back": "back"}
SNOW_ROW, FRONT_ROW = 4, 8  # 行 0〜3 が夏の back、4〜7 が雪の back、8〜15 が同じ並びの front
ARCH_ANCHOR = 184  # アーチのシートの、升の中心の行（ほかは 128）。128 は上の横材が、208 は真ん中の升（土台が 2 段低い）の下弦が切れた


def _cell_of(key):
    end, d, steps, snow = key
    top = SNOW_ROW if snow else 0
    if not end:
        return top, {"ns": 2, "ew": 3}[d]
    row, order = {"ramp": (1, "nwse"), "start": (3, "nsew")}[end]
    return top + row, order.index(d) + (5 if steps == 2 else 0)


def draw_bridge(name):
    import numpy as np
    import bpy
    import render  # noqa: F401  描き分けの表を作る
    import sheetlib as R
    import sheetlib.cells as K
    import sheetlib.sheetlib as S
    from sheetlib import through_bridge as T
    rgb = BRIDGES[name]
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
    R.TRACK_PROFILES[name] = dict(prof, sheet=name, pier_box=(*PIER, prof["pier_box"][2]), bridge_dress=T.through_dress(
        rgb, R.WALL_U + R.WALL_W, prof["datums"]["bed"], name, draw_layers))
    S.make_sheet = make_sheet
    try:
        R.track_sheet(name)
    finally:
        S.make_sheet = base_make


def draw_catenary(name):
    """架線つきの壁の single の版から、壁と柱を除いた way-object"""
    import bpy
    import render
    import sheetlib as R
    import sheetlib.sheetlib as S
    key = next(k for k, p in R.TRACK_PROFILES.items() if p.get("wall_sheet") == "ami_wall_rail_single_catenary")
    layers = S.render_layers

    def no_walls(cname, obs, *a, **k):
        for ob in [ob for ob in obs if (ob.get("pname") or "").startswith(("wall", "endw", "cat_pole"))]:
            obs.remove(ob)
            bpy.data.objects.remove(ob, do_unlink=True)
        return layers(cname, obs, *a, **k)

    R.TRACK_PROFILES[name] = dict(R.TRACK_PROFILES[key], sheet=name + "_work", wall_sheet=name)
    S.render_layers = no_walls
    try:
        R.track_sheet(name)
    finally:
        S.render_layers = layers


def draw_arch(name):
    """斜張橋の飾りの描き方（7 升の形を升ごとに切り分ける）のまま、形だけをアーチに替える。雪の行も同じ絵"""
    from sheetlib import stayed as Y
    from sheetlib import through_bridge as T
    saved = Y.set_anchor, Y._build, Y._s.SRC
    Y.set_anchor = lambda _y: saved[0](ARCH_ANCHOR)  # 横材が画面の上へ長く伸びるので、升の中心をセルの下寄りに置く
    Y._build, Y._s.SRC = T.arch_build, OUT
    try:
        Y.stayed_sheet(name, "road", ARCHES[name])
    finally:
        Y.set_anchor, Y._build, Y._s.SRC = saved


def bridge_dat(name):
    """本番の線路の橋の dat から、夏と雪の front つきの dat を作る"""
    with open(os.path.join(ROOT, "src", "ami_rail_ballast_bridge.dat"), encoding="utf8") as f:
        text = f.read().replace("ami_rail_ballast_bridge", name)
    text = re.sub(r"pillar_distance=\d+", f"pillar_distance={PILLARS}", text)
    out = []
    for line in text.splitlines():
        if re.match(r"front(image|ramp2?|start2?)\[", line):
            continue
        out.append(line)
        m = re.match(r"back(image|ramp2?|start2?)(\[\w+\]\[\d\])=(\w+)\.(\d+)\.(\d+)(.*)", line)
        if m:
            out.append(f"front{m[1]}{m[2]}={m[3]}.{int(m[4]) + FRONT_ROW}.{m[5]}{m[6]}")
    return "\n".join(out) + "\n"


def catenary_dat():
    """本番の架線つきの壁の dat から。本線の架線に重ねて敷くと置き換わるよう、速さを少し上げる。端の絵も中間と同じにする"""
    with open(os.path.join(ROOT, "src", "ami_wall_rail_single_catenary.dat"), encoding="utf8") as f:
        text = f.read().replace("ami_wall_rail_single_catenary", CATENARY).replace("topspeed=1100", "topspeed=1101")
    for ends, col in (("sn", 2), ("we", 3)):
        for e in ends:
            text = re.sub(rf"(image\[{e}\]=\w+\.\d)\.\d", rf"\1.{col}", text)
    return text


def pack():
    import ami_dat
    names = [n for n in (*BRIDGES, CATENARY, *ARCHES) if os.path.exists(os.path.join(OUT, n + ".png"))]
    for n in names:
        text = bridge_dat(n) if n in BRIDGES else catenary_dat() if n == CATENARY else ami_dat.stayed_dat_text(n, "road", ARCHES[n]).replace(",-64,-32", f",-64,{96 - ARCH_ANCHOR}")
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
        sheets = {n: (lambda n=n: draw_bridge(n)) for n in BRIDGES} | {CATENARY: lambda: draw_catenary(CATENARY)} | {n: (lambda n=n: draw_arch(n)) for n in ARCHES}
        R.run_targets(sheets, list(sheets))
