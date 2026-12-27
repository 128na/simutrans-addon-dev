"""支柱・板・基礎を Blender で描く（#1530）。Blender の中で動く。置き場は、動かしたフォルダの下の raw/。

    cd <作業用のフォルダ>
    blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_parts.py -- <物>[:セル,セル…] ...
        物: guard（板と支柱）・guard_r（反射材つき）・rock（落石よけの支柱と基礎）

出力は raw/<物>.png（全部のセルを並べた 1 枚）と raw/<物>.txt（「セル 版と絵 左 上」の行。版 b|f = 柵が奥の側か手前の側か、
絵 b|f = 車両の後ろか前か）。
カメラ・光・縮尺は sheetlib のまま。ロープ・金網・影と、シートへの組みは compose.py。
"""
import math
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [HERE, os.path.join(REPO, "tools", "blender")]
import sheetlib as R  # noqa: E402
import lines as L  # noqa: E402

CW, CH, CY_IN, COLS = 144, 128, 84, 8      # 並べるときの 1 セルの画素と、その中のタイルの中心の行
# ガードレール（1 単位 ≈ 横 9px・高さ 7.8px）
RAIL_Z = (0.38, 0.88)       # 板の下端・上端（画面で約 4px。実物の 0.35m より厚い）
RAIL_IN = 0.10              # 板の面を、柵の中心から道路の側へ出す量
RAIL_T = 0.10               # 板の厚み（波の出っ張りを含む）
POST_W, POST_OUT, POST_H = 0.17, 0.08, 0.86     # 支柱の太さ・柵の中心から外へ・高さ
REFL_W, REFL_H = 0.24, 0.34                     # 反射材
# 落石よけ
BASE_W, BASE_H = 0.46, 0.42                     # コンクリートの基礎
ROCK_W, ROCK_D, ROCK_H = 0.20, 0.24, 2.20       # H 形鋼の支柱（柵に沿う幅・奥行き・上端）

WHITE = ("gr_white", (0.86, 0.87, 0.86), 0.5, 0.0, 0.30)
GROOVE = ("gr_groove", (0.36, 0.39, 0.41), 0.7, 0.0, 0.12)
BACK = ("gr_back", (0.58, 0.60, 0.61), 0.6, 0.0, 0.18)
POST = ("gr_post", (0.60, 0.62, 0.62), 0.6, 0.0, 0.16)
AMBER = ("gr_amber", (0.90, 0.36, 0.05), 0.5, 0.0, 0.25)
STEEL = ("rk_steel", (0.33, 0.35, 0.36), 0.6, 0.0, 0.06)
STEEL_CAP = ("rk_cap", (0.62, 0.64, 0.65), 0.6, 0.0, 0.10)


def concrete():
    return R.tiled_concrete_material("rk_base", (0.56, 0.56, 0.54), 0.10, 14.0, stain=0.10)


def sweep(pts, nrm, prof):
    """断面 prof = [(外向きの距離, 高さ)] を線に沿って押し出す"""
    verts, k = [], len(prof)
    from mathutils import Vector
    for p, n in zip(pts, nrm):
        verts += [Vector((p[0] + n[0] * o, p[1] + n[1] * o, z)) for o, z in prof]
    faces = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)
             for i in range(len(pts) - 1) for j in range(k)]
    faces += [tuple(reversed(range(k))), tuple(range((len(pts) - 1) * k, len(pts) * k))]
    return verts, faces


def post_box(p, z0, z1, along, across, out=0.0, turn=False):
    """支柱。向きはタイルの軸にそろえる（柵の向きに回すと、斜めと曲がりで画面の幅が 1px に細る）。turn なら柵の向きに回す"""
    x, y, n = p[0], p[1], p[2]
    if not turn and abs(n[1]) > abs(n[0]):
        along, across = across, along
    return R.box(x + n[0] * out, y + n[1] * out, (z0 + z1) / 2, across, along, z1 - z0, rot=math.atan2(n[1], n[0]) if turn else 0.0)


def guard(line, reflect):
    """[(手前の絵か, 形, 材質)]"""
    lo, hi = RAIL_Z
    h = hi - lo
    face, back = -RAIL_IN, -RAIL_IN + 0.03
    out = []
    for near, pts, nrm in line.runs():
        f = lambda z: lo + h * z
        if len(pts) == 2 and abs((pts[1][0] + pts[1][1]) - (pts[0][0] + pts[0][1])) < 1e-3:
            # 画面で縦の斜め: 板を真横から見るので、上面をちょうど 2 画素の列に合わせる（半端な位置では縁が捨てられて細る）
            out.append((near, sweep(pts, nrm, [(-0.009, lo), (-0.009, hi), (-0.230, hi), (-0.230, lo)]), WHITE))
            continue
        if near:
            # 手前の柵は裏から見る: 上が明るく下が少し暗い 2 段にする（谷の線を入れると、東西の向きで 1px おきの点の並びになる）
            for a, b, m in ((0.45, 1.0, WHITE), (0.0, 0.45, BACK)):
                out.append((near, sweep(pts, nrm, [(back, f(a)), (back, f(b)), (face - 0.04, f(b)), (face - 0.04, f(a))]), m))
            continue
        # 波板: 2 つの山と間の谷。谷は色も暗くして、等倍で 1 本の線に見せる
        for a, b in ((0.0, 0.32), (0.68, 1.0)):
            m = (a + b) / 2
            out.append((near, sweep(pts, nrm, [(back, f(a)), (back, f(b)), (face - 0.02, f(b)), (face - RAIL_T + 0.02, f(m)), (face - 0.02, f(a))]), WHITE))
        out.append((near, sweep(pts, nrm, [(back, f(0.30)), (back, f(0.70)), (face, f(0.70)), (face, f(0.30))]), GROOVE))
    for p in line.posts:
        near = L.is_near(p[2])
        out.append((near, post_box(p, -0.05, POST_H, POST_W, POST_W, POST_OUT), POST))
        if reflect and p[3]:
            out.append((near, post_box(p, POST_H, POST_H + REFL_H, REFL_W, REFL_W, 0.0), AMBER))
    for at_end, e in enumerate(line.ends):
        if e:       # 端の袖: 板の端を丸めて包んだ、少し厚い端
            x, y = line.pts[-at_end]
            n = line.nrm[-at_end]
            out.append((L.is_near(n), post_box((x, y, n), lo - 0.02, hi + 0.02, 0.34, 0.24, -0.02, True), WHITE))
    return out


def rock(line, _):
    out = []
    w = BASE_W / 2
    for near, pts, nrm in line.runs():
        out.append((near, sweep(pts, nrm, [(-w, -0.02), (w, -0.02), (w, BASE_H), (-w, BASE_H)]), None))
    for p in line.posts:
        near = L.is_near(p[2])
        out.append((near, post_box(p, BASE_H - 0.05, ROCK_H, ROCK_W, ROCK_D), STEEL))
        out.append((near, post_box(p, ROCK_H, ROCK_H + 0.13, ROCK_W + 0.04, ROCK_D + 0.04), STEEL_CAP))
    return out


KINDS = {"guard": (guard, False), "guard_r": (guard, True), "rock": (rock, False)}


def main():
    """全部のセルを 1 枚の大きな絵に並べて一度に描く（描く時間は枚数で決まり、画素の数ではほとんど変わらない）。
    セルのずらしは画面でちょうど CW・CH 画素の倍数にするので、画素の並びは 1 枚ずつ描いたときと同じになる"""
    os.makedirs("raw", exist_ok=True)
    scene = R.setup_scene()
    cam = scene.camera.data
    scene.camera.location *= 6         # 並べた絵の下の端の物が、カメラの手前で切られないように離す
    cam.clip_end = 1000
    r = scene.render
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        kind, only = (arg.split(":") + [""])[:2]
        make, refl = KINDS[kind]
        t = time.time()
        jobs = []
        for name in L.CELLS.values():
            if only and name not in only.split(","):
                continue
            groups = {}
            for ln in L.lines(name):
                for near, geo, spec in make(ln, refl):
                    groups.setdefault(("f" if ln.near else "b") + ("f" if near else "b"), []).append((geo, spec))
            jobs += [(name, v, g) for v, g in sorted(groups.items())]
        cols = min(COLS, len(jobs))
        rows = -(-len(jobs) // cols)
        w, h = cols * CW, rows * CH
        r.resolution_x, r.resolution_y = w, h
        cam.ortho_scale = max(w, h) / R.PX_PER_UNIT
        R.clear_models()
        for i, (name, v, group) in enumerate(jobs):
            sx = (i % cols + 0.5) * CW - w / 2                          # セルの中心の、絵の中心からの画素
            sy = (i // cols) * CH + CY_IN - h / 2
            a, b = sx / 6.4, sy / 3.2                                   # x + y と x - y
            for (vs, fs), spec in group:
                ob = R.mesh_object("p", vs, fs, R.material(*spec) if spec else concrete())
                R.recalc_normals(ob)
                if name in L.SLOPES:
                    R.apply_slope(ob, L.SLOPES[name])
                ob.location = ((a + b) / 2, (a - b) / 2, 0)
        path = os.path.abspath(f"raw/{kind}.png")
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        with open(f"raw/{kind}.txt", "w", encoding="utf8") as f:
            f.writelines(f"{name} {v} {i % cols * CW} {i // cols * CH}\n" for i, (name, v, _) in enumerate(jobs))
        print(f"[parts] {kind} {len(jobs)} セル {w}x{h} {time.time() - t:.0f} 秒", flush=True)


main()
