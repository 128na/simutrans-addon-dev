"""山道のガードレールと落石防護柵（道路の way-object。#1511。catalog.ROAD_GUARDS）のシートを描く。

- ガードレール（guard）: 白い波板と支柱、支柱の頭に 1 本おきの橙の反射材
- 落石防護柵（rock）: 鋼の支柱、横のロープ 3 本、低いコンクリートの基礎
柵の位置・版の分け方・支柱の並びは guard_lines.py。シートの並びは道路の壁（ami_wall_road_*）と同じ（奥の絵は行 0〜3、手前の絵は FRONT 下）。
支柱・板・基礎は Blender で描き、ロープは画面の画素で 1px の線を引く（Blender で描くと、縁が捨てられて切れ切れになる）。
形・寸法・色は案の組（docs/records/2026-12-26_ami-guardrail-ideas.md。#1530）。雪の絵は持てない（way-object にキーが無い）ので、
白い板は谷の線と支柱で読ませる。
"""
import math

import guard_lines as L
import numpy as np
import sheetlib as R
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core

FRONT = 4                   # 手前の絵の行のずらし（dat の _back_front と同じ）
ALPHA = 128                 # 半透明の縁は残さない（歩道の柵と同じ）

# ガードレール（1 単位 = 横 9px・高さ 7.8px）
RAIL_Z = (0.38, 0.88)       # 板の下端・上端（画面で約 4px。実物の 0.35m より厚い）
RAIL_IN = 0.10              # 板の面を、柵の中心から道路の側へ出す量
RAIL_T = 0.10               # 板の厚み（波の出っ張りを含む）
RAIL_GROW = 0.10            # 円弧の、画面で縦を向く所の板に足す厚み（足さないと 1px に細る）
RAIL_UPRIGHT = (-0.009, -0.230)     # 画面で縦の斜めの板の、外と内の面。板を真横から見るので、上面をちょうど 2 画素の列に合わせる
POST_W, POST_OUT, POST_H = 0.17, 0.08, 0.86     # 支柱の太さ・柵の中心から外へ・高さ
POST_BEHIND = 0.76          # 画面で横を向く板の後ろの支柱の高さ（0.86 のままだと、頭が板の上に 1px のぞく支柱とのぞかない支柱が混ざる）
REFL_W, REFL_H = 0.24, 0.34                     # 反射材
# 落石防護柵
BASE_W, BASE_H = 0.46, 0.42                     # コンクリートの基礎
ROCK_W, ROCK_D, ROCK_H = 0.20, 0.24, 2.20       # H 形鋼の支柱（柵に沿う幅・奥行き・上端）
ROPES = (0.96, 1.52, 2.08)                      # ロープの高さ（4.4px おき。5 本だと、縮めた表示で間が埋まって板に見えた）
ROPE, ROPE_TOP = (152, 160, 160), (192, 200, 200)   # ロープの仕上がりの色（上端だけ明るい）

WHITE = lambda: core.material("gr_white", (0.86, 0.87, 0.86), 0.5, emit=0.30)
GROOVE = lambda: core.material("gr_groove", (0.36, 0.39, 0.41), 0.7, emit=0.12)     # 波板の谷
BACK = lambda: core.material("gr_back", (0.58, 0.60, 0.61), 0.6, emit=0.18)         # 裏から見た板の下の側
POST = lambda: core.material("gr_post", (0.60, 0.62, 0.62), 0.6, emit=0.16)
AMBER = lambda: core.material("gr_amber", (0.90, 0.36, 0.05), 0.5, emit=0.25)
STEEL = lambda: core.material("rk_steel", (0.33, 0.35, 0.36), 0.6, emit=0.06)
STEEL_CAP = lambda: core.material("rk_cap", (0.62, 0.64, 0.65), 0.6, emit=0.10)
CONCRETE = lambda: core.tiled_concrete_material("rk_base", (0.56, 0.56, 0.54), 0.10, 14.0, stain=0.10)


def _upright(n):
    """柵が画面で縦を向く度合い（1 = 真横から見る。直線の柵は 0.71）"""
    return abs(n[0] + n[1]) * math.sqrt(0.5) / math.hypot(*n)


def _sweep(pts, nrm, prof, grow=0.0):
    """断面 prof = [(外向きの距離, 高さ)] を線に沿って押し出す。grow は、画面で縦を向く所で道路の側へ足す厚み"""
    k = len(prof)
    inner = min(o for o, _ in prof)
    wide = [grow * max(0.0, _upright(n) - 0.8) / 0.2 for n in nrm]
    verts = [Vector((p[0] + n[0] * v, p[1] + n[1] * v, z)) for p, n, g in zip(pts, nrm, wide) for o, z in prof
             for v in (o - g * (o < inner + 0.05),)]
    faces = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(pts) - 1) for j in range(k)]
    return verts, faces + [tuple(reversed(range(k))), tuple(range((len(pts) - 1) * k, len(pts) * k))]


def _post(p, z0, z1, along, across, out=0.0, turn=False):
    """支柱。向きはタイルの軸にそろえる（柵の向きに回すと、斜めと曲がりで画面の幅が 1px に細る）。turn なら柵の向きに回す"""
    x, y, n = p[:3]
    if not turn and abs(n[1]) > abs(n[0]):
        along, across = across, along
    return core.box(x + n[0] * out, y + n[1] * out, (z0 + z1) / 2, across, along, z1 - z0, rot=math.atan2(n[1], n[0]) if turn else 0.0)


def _posts(line, half):
    """支柱（隣のマスの影だけの物も）。snap の線は、中心を画素の境（half なら画素の真ん中）の列に合わせ、どの支柱も同じ幅に見せる"""
    for x, y, n, flag in line.posts + line.ghosts:
        if line.snap:
            px = _project(x, y, 0)[0]
            d = (math.floor(px) + 0.5 if half else round(px)) - px
            if not half and _upright(n) > 0.9:      # 画面で縦を向く所は、板との間にすき間が空かないように板の側へ寄せる
                d = (math.floor(px) if n[0] + n[1] > 0 else math.ceil(px)) - px
            x, y = (v + d / (12.8 * core.SCALE) for v in (x, y))
        yield x, y, n, flag


def _guard(line):
    """ガードレール 1 本 → [(手前の絵か, 形, 材質)]"""
    lo, hi = RAIL_Z
    f = lambda z: lo + (hi - lo) * z
    face, back = -RAIL_IN, -RAIL_IN + 0.03
    out = []
    for near, pts, nrm in line.runs():
        if all(abs(sum(p) - sum(pts[0])) < 1e-3 for p in pts):     # 画面で縦の斜め
            o, i = RAIL_UPRIGHT
            out.append((near, _sweep(pts, nrm, [(o, lo), (o, hi), (i, hi), (i, lo)]), WHITE))
        elif near:
            # 手前の柵は裏から見る: 上が明るく下が少し暗い 2 段にする（谷の線を入れると、東西の向きで 1px おきの点の並びになる）
            for a, b, m in ((0.45, 1.0, WHITE), (0.0, 0.45, BACK)):
                out.append((near, _sweep(pts, nrm, [(back, f(a)), (back, f(b)), (face - 0.04, f(b)), (face - 0.04, f(a))], RAIL_GROW), m))
        else:
            # 波板: 2 つの山と間の谷。谷は色も暗くして、等倍で 1 本の線に見せる
            for a, b in ((0.0, 0.32), (0.68, 1.0)):
                out.append((near, _sweep(pts, nrm, [(back, f(a)), (back, f(b)), (face - 0.02, f(b)), (face - RAIL_T + 0.02, f((a + b) / 2)),
                                                    (face - 0.02, f(a))], RAIL_GROW), WHITE))
            out.append((near, _sweep(pts, nrm, [(back, f(0.30)), (back, f(0.70)), (face, f(0.70)), (face, f(0.30))], RAIL_GROW), GROOVE))
    for p in _posts(line, False):
        near = L.is_near(p[2])
        behind = not near and p[2][1] - p[2][0] > 1.2       # 板が画面でほぼ横を向く所
        out.append((near, _post(p, -0.05, POST_BEHIND if behind and not p[3] else POST_H, POST_W, POST_W, POST_OUT), POST))
        if p[3]:
            q = (*(v + 0.5 / (12.8 * core.SCALE) for v in p[:2]), p[2]) if line.snap else p     # 反射材は 3 画素なので、中心を画素の真ん中へ
            out.append((near, _post(q, POST_H, POST_H + REFL_H, REFL_W, REFL_W), AMBER))
    for at, end in zip((0, -1), line.ends):
        if end:     # 端の袖: 板の端を丸めて包んだ、少し厚い端
            n = line.nrm[at]
            out.append((L.is_near(n), _post((*line.pts[at], n), lo - 0.02, hi + 0.02, 0.34, 0.24, -0.02, True), WHITE))
    return out


def _rock(line):
    """落石防護柵 1 本の基礎と支柱（ロープは _ropes）"""
    w = BASE_W / 2
    out = [(near, _sweep(pts, nrm, [(-w, -0.02), (w, -0.02), (w, BASE_H), (-w, BASE_H)]), CONCRETE) for near, pts, nrm in line.runs()]
    for p in _posts(line, True):
        near = L.is_near(p[2])
        out.append((near, _post(p, BASE_H - 0.05, ROCK_H, ROCK_W, ROCK_D), STEEL))
        out.append((near, _post(p, ROCK_H, ROCK_H + 0.13, ROCK_W + 0.04, ROCK_D + 0.04), STEEL_CAP))
    return out


MAKERS = {"guard": _guard, "rock": _rock}


def _project(x, y, z):
    """世界の点 → セルの中の画素"""
    return (C.CELL / 2 + (x + y) * 6.4 * core.SCALE,
            C.ROAD_CY + (x - y) * 3.2 * core.SCALE - z * core.PX_PER_UNIT * math.sin(math.radians(60)))


def _stroke(im, a, b, rgb):
    """画面の点 a から b へ 1px の線。長い向きに 1 画素ずつ進むので、隣のマスの線と同じ段になる"""
    flat = abs(b[0] - a[0]) >= abs(b[1] - a[1])
    if not flat:
        a, b = a[::-1], b[::-1]
    if a[0] > b[0]:
        a, b = b, a
    for i in range(math.ceil(a[0] - 0.5), math.ceil(b[0] - 0.5)):
        j = math.floor(a[1] + (b[1] - a[1]) * (i + 0.5 - a[0]) / (b[0] - a[0]))
        im[(j, i) if flat else (i, j)] = (*rgb, 255)


def _ropes(im, line, near, h):
    """1 本の柵のロープのうち、手前（near）か奥の絵に入る区間を im に引く"""
    s0, s1 = (0.12 if line.ends[0] else 0.0), line.length - (0.12 if line.ends[1] else 0.0)
    cuts = [s0, *(a for a in line.acc if s0 < a < s1), s1]
    pt = lambda s, z: (lambda p: _project(p[0], p[1], z + h(p[0], p[1])))(line.at(s))
    for z in ROPES:
        for a, b in zip(cuts, cuts[1:]):
            if L.is_near(line.at((a + b) / 2)[2]) == near:
                _stroke(im, pt(a, z), pt(b, z), ROPE_TOP if z == ROPES[-1] else ROPE)


def _own(h, pad):
    """このマスが描く画素（菱形の列の中で、手前の 2 辺より上。上へは限らない）。pad は左右へ広げる列の数"""
    left, bottom, right = (_project(x, y, h(x, y))[1] for x, y in ((-L.HALF, -L.HALF), (L.HALF, -L.HALF), (L.HALF, L.HALF)))
    n, half, w = C.CELL, C.CELL // 2, 64 * core.SCALE
    x = np.arange(n) + 0.5
    edge = np.where(x < half, left + (bottom - left) * (x - half + w) / w, bottom + (right - bottom) * (x - half) / w)
    return (abs(x - half) < w + pad) & (np.arange(n)[:, None] + 0.5 < edge + core.SCALE / 2)


def _layer(cell, parts, slope, h):
    """部品を 1 枚に描く（RGBA。不透明か透明だけ）。h は地面の高さ"""
    core.clear_models()
    for i, ((verts, faces), mat) in enumerate(parts):
        level = slope and mat is AMBER      # 反射材は坂でも傾けず、真ん中の高さだけ持ち上げる（傾けると角が 1px 欠けたり出たりする）
        if level:
            x, y = (sum(v[k] for v in verts) / len(verts) for k in (0, 1))
            verts = [(v[0], v[1], v[2] + h(x, y)) for v in verts]
        ob = core.mesh_object(f"guard{i}", verts, faces, mat())
        core.recalc_normals(ob)
        if slope and not level:
            core.apply_slope(ob, slope)
    im = C.load_rgba8(C.render_cell(cell)).copy()
    im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
    C.cut_alpha(im, ALPHA)
    return im


def _lower_foot(im, on):
    """手前の基礎の裾を pak128 の 1px 下げる（線路の壁の wall_foot と同じ 1px。道路の壁は 2px。#1287）。下げないと、路面の縁が黒い線で出る"""
    for x in np.nonzero(on.any(axis=0))[0]:
        y = np.nonzero(on[:, x])[0][-1]
        im[y + 1:y + 1 + core.SCALE, x] = im[y, x]


def _cell(sheet, name, sides):
    """1 セルの (奥の絵, 手前の絵)。sides = (奥の版の柵の種類, 手前の版の柵の種類)。描く物が無い絵は None"""
    slope, h = L.SLOPES.get(name), L.height(name)
    # 曲がりの内側の角の落石防護柵（支柱の無い小さい弧）は描かない: 片側だけ敷いた脚の隣で、ロープの切れ端が浮く（#2085）
    todo = [(ln, sides[ln.near]) for ln in L.lines(name)
            if sides[ln.near] and not (sides[ln.near] == "rock" and name.startswith(("arc_", "ell_")) and not ln.posts)]
    out = []
    for near in (False, True):
        parts = [(geo, mat) for ln, kind in todo for v, geo, mat in MAKERS[kind](ln) if v == near]
        if not parts:
            out.append(None)
            continue
        im = np.zeros((C.CELL, C.CELL, 4), np.uint8)
        for ln, kind in todo:
            if kind == "rock":
                _ropes(im, ln, near, h)
        im[~_own(h, 0)] = 0
        solid = _layer(f"{sheet}_{name}_{'front' if near else 'back'}", parts, slope, h)
        on = (solid[..., 3] > 0) & _own(h, 1 if slope else 0)   # 坂は、上がった側の端の最後の 1 列が切れないように広げる（道路の壁と同じ）
        level = [_project(*p, 0)[0] for ln, _ in todo if ln.level and L.is_near(ln.nrm[0]) == near for p in ln.pts]
        if level:                       # 画面で横の斜め（奥の絵と手前の絵に 1 本ずつ）: 隣の柵との境の列で切る
            on[:, :round(min(level))] = False
            on[:, round(max(level)):] = False
        im[on] = solid[on]
        if near and sides[near] == "rock":
            _lower_foot(im, on)
        out.append(im)
    return out


def sheet(name, sides, curve):
    """シート name を描く。sides は _cell、curve は曲がりの形（arc・ell。None なら曲がりのキーは斜めのセルを指す）。
    アイコンとカーソルのセルは icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    out = np.zeros((2 * FRONT * n, 10 * n, 4), np.uint8)
    for (r, c), cname in {**L.CELLS, **L.curve_cells(curve)}.items():
        if core.ONLY and cname not in core.ONLY:
            continue
        for dr, im in zip((0, FRONT), _cell(name, cname, sides)):
            if im is not None:
                out[(r + dr) * n:(r + dr + 1) * n, c * n:(c + 1) * n] = im
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgb(R.sheet_path(name + ".png"), out[..., :3])
    print(f"[sheet] {name}")
