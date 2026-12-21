"""精細化のラウンド（#1067）の、水路の踏切（跳ね橋）の描き分け。blender/refine/round.py が AMI_FAMILY=canal_crossing のときに読む。

対象（round.py の FAMILIES の canal_crossing）: 水路の踏切のシート 4 枚（ami_crossing_canal_rail〔線路 4 種で共通〕・_road_local・
_road_general・_road_expressway）。土台は今の本番（render.py の SHEETS が呼ぶ tools/blender/sheetlib/canal_crossing.py の
canal_crossing_sheet）。奥の絵の下地の運河と、床の路面の道路のセルは src/ から写す（変えない）。

apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ canal_crossing の関数（_leaf・_railings）と値（_M_*・GIRDER_D）を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は水路の踏切のシートだけなので、ほかの物の絵は変わらない。
共有の sheetlib には口を足していない。モジュールは sys.modules["sheetlib.canal_crossing"] から引く（docs/reference/way-addon.md の 8.2.4）。
まくらぎの色（A5）は canal_crossing の _M_SLEEPER・_M_SLEEPER_SNOW（deck_track の DECK_LOOK を import 時に写した組）だけを替えるので、
DECK_LOOK を共有する転車台・遷車台は変わらない。

寸法の目安（way-addon.md 12 章。直線の向き 1 単位 ≈ 7.2px、高さ 1 単位 ≈ 7.8px）: 桁は軸（岸）からタイルの中心まで 4.5（約 32px）。
道路の床は全幅 9.7（約 70px）、線路は 3.2（約 23px）。床の板の厚み 0.08、縁の桁の深さは道路 0.20・線路 0.10、欄干は高さ 0.8（約 6px）・
太さ 0.06・柱の間隔 1.1。閉じた絵は 2 枚を 78° 起こし、奥の側の桁は裏（下面）、手前の側の桁は表（路面）が見える。

鍵（どれも無くてよい。案の差分として LEAVES に書く）:
    under    起こした桁の裏（A1）: "grid" 横桁・縦桁の格子 / "dark" 裏を暗くして縁の桁の脇に陰の帯 / "rust" まだら・さびの筋
    face     起こした道路の桁の表（A2）: "lines" 写した道路の白線を形で描く / "tone" 路面の明るさと粒を写した道路に寄せる /
             "snowshoulder" 雪の絵だけ、写した道路の雪の路肩と同じ所を白く
    railing  欄干（A3）: "steel" 鋼の灰 / "thick" 太くして柱を間引く / "cap" 下の手すりを省き、笠木だけ明るく（柱は灰）
    edge     床の縁と桁の側面（A4）: "deep" 桁を深く / "lip" 床版を張り出して下に陰の帯 / "dark" 桁の青灰を暗く
    sleeper  線路の床のまくらぎ（A5）: "both" 夏は #922 の 6b・雪は 8a / "summer" 夏だけ 6b / "snow" 雪だけ 8a
"""
import importlib
import os
import sys

ROUND = "1"

ROAD_SHEETS = ("ami_crossing_canal_road_local", "ami_crossing_canal_road_general", "ami_crossing_canal_road_expressway")
RAIL_SHEET = "ami_crossing_canal_rail"
_ALL = (RAIL_SHEET, *ROAD_SHEETS)
_GEN = "ami_crossing_canal_road_general"


def _closed(sheet, col, snow=False):
    """閉じた絵の奥・手前を重ねた 1 枚（cells の stack）"""
    r = 2 if snow else 0
    return {"stack": (((sheet, r, col),), ((sheet, r + 1, col),))}


# combine.py の画面（予備）に出すセル。ユーザーに出す選ぶ画面は canal_monorail_compare.py が作る（運河に置いた絵も並べる）
_CELLS_CLOSED = {"temperate": (_closed(_GEN, 1), _closed(RAIL_SHEET, 1)), "snow": (_closed(_GEN, 1, True), _closed(RAIL_SHEET, 1, True))}
_CELLS_OPEN = {"temperate": ((_GEN, 0, 0), (RAIL_SHEET, 0, 0)), "snow": ((_GEN, 2, 0), (RAIL_SHEET, 2, 0))}

LEAVES = {
    "A1": {
        "label": "起こした桁の裏", "targets": _ALL, "cells": _CELLS_CLOSED, "recommend": "a",
        "why": "起こした奥の桁の裏が、のっぺりした灰の板から鋼の床の骨組みに読める。色は土台に近く、くどくならない",
        "evals": {"a": "横桁と縦桁が 3 倍で格子に見え、等倍でも面に区切りが出る。外形は土台と同じ",
                  "b": "裏がいちばん暗くなり、奥の桁が影の板に見える。開いた絵では手前の暗い桁と並んで重い",
                  "c": "まだらが汚れに見え、等倍ではざらつきだけが残る"},
        "cases": {"a": ("横桁・縦桁の格子", {"under": "grid"}),
                  "b": ("裏を暗く + 縁の桁の脇に陰の帯", {"under": "dark"}),
                  "c": ("まだら・さびの筋", {"under": "rust"})}},
    "A2": {
        "label": "起こした桁の表（道路）", "targets": ROAD_SHEETS, "cells": _CELLS_CLOSED, "recommend": "a",
        "why": "起こした手前の桁が、隣の道路と同じ白線の付いた路面として読める。夏と雪の両方に効く",
        "evals": {"a": "写した道路の白線の位置に、起こした面の縦の白線が出る（夏・雪とも）。等倍でもはっきり見える",
                  "b": "路面がわずかに暗く粒が出るだけで、等倍では土台とほとんど変わらない",
                  "c": "雪の絵だけ両脇が白くなる。夏は変わらない"},
        "cases": {"a": ("白線を形で描く", {"face": "lines"}),
                  "b": ("路面の明るさと粒を写した道路に寄せる", {"face": "tone"}),
                  "c": ("雪の絵だけ路肩を白く", {"face": "snowshoulder"})}},
    "A3": {
        "label": "欄干", "targets": _ALL, "cells": _CELLS_OPEN, "recommend": "a",
        "why": "形を変えずに、白く浮いた欄干を鋼の灰に落ち着かせる。b・c は外形が変わり、起こしたときの欄干の見え方も変わる",
        "evals": {"a": "欄干が白から灰になり、水面と路面の上で浮かない。外形は土台と同じ",
                  "b": "手すりが太く柱がまばらになる。3 倍では見えるが、等倍では線が太っただけに見える",
                  "c": "下の手すりが消えて笠木だけが明るい。等倍では欄干が細く途切れて見える"},
        "cases": {"a": ("鋼の灰", {"railing": "steel"}),
                  "b": ("太くして柱を間引く", {"railing": "thick"}),
                  "c": ("下の手すりを省き笠木だけ明るく", {"railing": "cap"})}},
    "A4": {
        "label": "床の縁と桁の側面", "targets": _ALL, "cells": _CELLS_OPEN, "recommend": "c",
        "why": "外形を変えずに、床の縁の下の桁が水面の青から分かれる。b の陰の帯は等倍ではほとんど見えず、a は起こした桁の根元の形が変わる",
        "evals": {"a": "桁が深くなり、床の縁の下に厚みが出る。起こした絵では桁の下端が長く見える（外形の差あり）",
                  "b": "床版が張り出して下に細い陰が出る。3 倍でやっと見える",
                  "c": "桁の青灰が暗くなり、床の縁がしまる。外形は土台と同じ"},
        "cases": {"a": ("桁を深く", {"edge": "deep"}),
                  "b": ("床版を張り出して下に陰の帯", {"edge": "lip"}),
                  "c": ("桁の青灰を暗く", {"edge": "dark"})}},
    "A5": {
        "label": "線路の床のまくらぎ", "targets": (RAIL_SHEET,),
        "cells": {"temperate": ((RAIL_SHEET, 0, 0),), "snow": ((RAIL_SHEET, 2, 0),)}, "recommend": "a",
        "why": "#922 で線路に選んだまくらぎ（夏 6b・雪 8a）に揃え、踏切の床だけ古いまくらぎが残らないようにする",
        "evals": {"a": "夏・雪とも隣の線路のまくらぎと同じ色になる。差は小さい",
                  "b": "夏だけ揃う。雪は土台のまま",
                  "c": "雪だけ揃う。夏は土台のまま"},
        "cases": {"a": ("夏 6b（赤みの防腐木）+ 雪 8a（淡く）", {"sleeper": "both"}),
                  "b": ("夏だけ 6b", {"sleeper": "summer"}),
                  "c": ("雪だけ 8a", {"sleeper": "snow"})}},
}

ROUND_SETTINGS = {}

# 寸法・色（案の差分の中身。ここで決めた値は記録に写す）
UNDER_BEAM = dict(step=1.1, width=0.10, depth=0.6, rgb=(0.13, 0.135, 0.14))   # 横桁の間隔・幅・深さ（縁の桁の深さに対する割合）・色
UNDER_DARK = dict(plate=(0.10, 0.104, 0.11), band=(0.025, 0.026, 0.03), band_w=0.45)  # 暗い裏の板と、縁の桁の脇の陰の帯（幅）
UNDER_RUST = dict(rgb=(0.30, 0.31, 0.32), amp=0.16, grain=3.0, stain=0.35, stain_scale=0.9, streak=0.45, streak_scale=4.0,
                  tint=(1.14, 0.97, 0.84))
LINE_RGB = (0.86, 0.87, 0.885)      # 白線（起こした桁の表の明るさで、写した道路の白線 248,249,251 に近くなる色。2026-12-21 に src/ で測った）
SHOULDER_SNOW_RGB = (0.68, 0.67, 0.75)   # 雪の路肩（写した道路の雪の路肩 223,222,233 に近くなる色）
# 起こした桁の表は、今の 0.035 で 55,56,59 に描かれ、写した道路の路面（40,40,45。高速は 30,30,36）より明るい（2026-12-21 に src/ で測った）。
# 同じ光の当たり方のまま写した道路の明るさにする倍率（線形の比）と、粒（±25%、粒の細かさは道路の路面に近い 35）
TONE = {"ami_crossing_canal_road_local": 0.55, "ami_crossing_canal_road_general": 0.555, "ami_crossing_canal_road_expressway": 0.34}
TONE_AMP = 0.25
RAILING_STEEL = (0.46, 0.48, 0.50)        # #933 の斜張橋 6 案 1 の鋼の欄干の色
RAILING_THICK = dict(w=0.10, post=2.2)
RAILING_CAP = dict(cap=(0.97, 0.97, 0.96), post=(0.50, 0.51, 0.52))
EDGE_DEEP = {"road": 0.30, "rail": 0.15}   # 下端: 道路 −0.38（水面 −0.45 より上。#117）
EDGE_LIP = dict(over=0.12, band=0.07, band_rgb=(0.02, 0.022, 0.026))
EDGE_DARK = (0.10, 0.165, 0.225)          # 桁の青灰 (0.20, 0.33, 0.45) の半分

INSET_PLATE, INSET_BEAM = 0.15, 0.2   # 裏の板・帯、縦桁を桁の両端から内へ止める長さ

_KEYS = ("under", "face", "railing", "edge", "sleeper")


def _marks(ctx, snow):
    """写した道路の直線のセル（南北）の白い所を、経路の座標（u, s）の帯の一覧 [(u0, u1, [(s0, s1), …]), …] にする。
    セルの画素は、今のカメラ（道路と同じ基準位置 ROAD_CY）で地面（z = 0）の点を写した位置から読む"""
    key = ("marks", snow)
    if key in ctx:
        return ctx[key]
    import bpy
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    CC = sys.modules["sheetlib.canal_crossing"]
    from sheetlib.cells import load_rgba8
    from sheetlib.core import CELL
    sheet = load_rgba8(ctx["road_png"])
    r = CC.CANAL_SNOW_ROWS if snow else 0
    cell = sheet[r * CELL:(r + 1) * CELL, 2 * CELL:3 * CELL].astype(np.float32)   # 南北の直線 (0, 2)
    scene = bpy.context.scene
    cam = scene.camera
    bpy.context.view_layer.update()   # 作った直後のカメラは位置の行列がまだ古い（夏の 1 回目で全幅が白と読めた）

    def white(u, s):
        v = world_to_camera_view(scene, cam, CC._to_xyz("ns", u, s, 0.0))
        x, y = int(v.x * CELL), int((1 - v.y) * CELL)
        if not (0 <= x < CELL and 0 <= y < CELL):
            return False
        p = cell[y, x]
        return p[3] > 0 and p[:3].mean() > (170 if snow else 150) and (p[:3].max() - p[:3].min()) < 40

    half = CC.ROAD_DECK_HALF
    us = [round(-half + 0.01 + 0.02 * i, 4) for i in range(int(2 * half / 0.02))]
    ss = [round(-4.9 + 0.1 * j, 4) for j in range(99)]
    frac = [sum(white(u, s) for s in ss) / len(ss) for u in us]
    runs, start, prev = [], None, None
    for u, f in zip(us + [None], frac + [0.0]):
        if f > 0.2 and start is None:
            start = u
        elif f <= 0.2 and start is not None:
            runs.append((start - 0.01, prev + 0.01))
            start = None
        prev = u
    out = []
    for u0, u1 in runs:
        uc = (u0 + u1) / 2
        on = [white(uc, s) for s in ss]
        spans, st, ps = [], None, None
        for s, w in zip(ss + [None], on + [False]):
            if w and st is None:
                st = s
            elif not w and st is not None:
                spans.append((st - 0.05, ps + 0.05))
                st = None
            ps = s
        out.append((u0, u1, spans))
    ctx[key] = out
    print(f"[round_canal_crossing] {os.path.basename(ctx['road_png'])} {'雪' if snow else '夏'} の白い帯: "
          + ", ".join(f"u {a:.2f}〜{b:.2f}（{len(sp)} 区間）" for a, b, sp in out), flush=True)
    return out


def apply(cfg, n, R, render):
    opt = {k: cfg[k] for k in _KEYS if k in cfg}   # 鍵を呼ばれた時点で読む（leaves.Tracked が読まれない鍵を止める）
    if not opt:
        return
    importlib.import_module("sheetlib.canal_crossing")
    CC = sys.modules["sheetlib.canal_crossing"]
    from sheetlib.core import make_material, noisy_material, tiled_concrete_material
    from sheetlib import core as _core
    tag = f"r{n}"
    ctx = {}

    # 道路のシートの名前を、桁を作る関数（_leaf）に渡す（canal_crossing_sheet は render.py の SHEETS から R.canal_crossing_sheet で呼ばれる）
    orig_sheet = CC.canal_crossing_sheet

    def sheet_wrap(sheet, canal_sheet, kind, *a, road_sheet=None, **kw):
        ctx.clear()
        ctx.update(sheet=sheet, kind=kind, road_png=os.path.join(_core.SRC, road_sheet) if road_sheet else None)
        return orig_sheet(sheet, canal_sheet, kind, *a, road_sheet=road_sheet, **kw)
    R.canal_crossing_sheet = sheet_wrap
    CC.canal_crossing_sheet = sheet_wrap

    class _Dirs(dict):
        """canal_crossing_sheet が回す向きの辞書。回している向きを ctx に控える（_leaf は向きを受けないので、奥の側の桁を知るため）"""
        def items(self):
            for k, v in dict.items(self):
                ctx["way_dir"] = k
                yield k, v
    CC.CANAL_CROSSING_DIRS = _Dirs(CC.CANAL_CROSSING_DIRS)

    # ---- A3 欄干
    style = opt.get("railing")
    if style == "steel":
        CC._M_RAILING = (f"{tag}_railing_steel", RAILING_STEEL, 0.5)
    elif style in ("thick", "cap"):
        def railings(part, half, s0, s1, z, mat, sides=(-1, 1)):
            """canal_crossing._railings の写しに、太さ・柱の間隔（thick）、下の手すりを省いて笠木と柱の色を分ける（cap）を足した物"""
            w = RAILING_THICK["w"] if style == "thick" else CC.RAILING_W
            step = RAILING_THICK["post"] if style == "thick" else CC.RAILING_POST
            cap = make_material((f"{tag}_railing_cap", RAILING_CAP["cap"], 0.5), "canal_crossing_railing") if style == "cap" else mat
            post = make_material((f"{tag}_railing_post", RAILING_CAP["post"], 0.5), "canal_crossing_railing") if style == "cap" else mat
            k = max(1, round(abs(s1 - s0) / step))
            h = CC.RAILING_H
            for side in sides:
                u = side * (half - w)
                part.box(u - w / 2, u + w / 2, s0, s1, z + h - w, z + h, cap, "canal_crossing_railing_top")
                if style != "cap":
                    part.box(u - w / 2, u + w / 2, s0, s1, z + h * 0.5 - w / 2, z + h * 0.5 + w / 2, mat, "canal_crossing_railing_mid")
                for i in range(k + 1):
                    s = s0 + (s1 - s0) * i / k
                    s = min(max(s, min(s0, s1) + w / 2), max(s0, s1) - w / 2)
                    part.box(u - w / 2, u + w / 2, s - w / 2, s + w / 2, z, z + h - (w if style == "cap" else 0), post,
                             "canal_crossing_railing_post")
        CC._railings = railings

    # ---- A4 床の縁と桁の側面（深さは軸の高さ〔閉じた絵で桁を起こす高さ〕にも効く: canal_crossing_sheet が GIRDER_D を読む）
    edge = opt.get("edge")
    if edge == "deep":
        CC.GIRDER_D = dict(EDGE_DEEP)
    elif edge == "dark":
        CC._M_GIRDER = (f"{tag}_girder_dark", EDGE_DARK, 0.6)

    # ---- A5 まくらぎ（跳ね橋の床だけ。DECK_LOOK は変えない）
    sl = opt.get("sleeper")
    if sl in ("both", "summer"):
        CC._M_SLEEPER = R.track_noise(f"{tag}_cc_wood_sleeper", *render.WOOD_SLEEPER_RGB, 5.0)
    if sl in ("both", "snow"):
        CC._M_SLEEPER_SNOW = R.track_noise(f"{tag}_cc_wood_sleeper_snow", (0.60, 0.585, 0.575), (0.74, 0.73, 0.725), 5.0)

    under, face = opt.get("under"), opt.get("face")
    if not (under or face or edge == "lip"):
        return

    orig_leaf = CC._leaf

    def leaf(kind, hinge, snow, rail, top):
        p = orig_leaf(kind, hinge, snow, rail, top)
        s0, s1 = sorted((hinge, 0.0))
        half = CC.ROAD_DECK_HALF if kind == "road" else CC.RAIL_DECK_HALF
        zb = top - CC.DECK_T                       # 床の板の下面
        ug = half - CC.GIRDER_W                    # 縁の桁の内の面
        gd = CC.GIRDER_D[kind]
        # 裏に足す物は桁の両端から少し内に止める（起こした桁の先で、手前へ出た分が桁の外形の外へのぞかないように。形を土台と同じに保つ）
        e0, e1 = s0 + INSET_PLATE, s1 - INSET_PLATE
        b0, b1 = s0 + INSET_BEAM, s1 - INSET_BEAM
        # ---- A1 起こした桁の裏（下ろした絵では床の板と縁の桁に隠れる。下端は縁の桁より上）。裏が見えるのは奥の側の桁だけなので、
        # 手前の側の桁には足さない（足すと、起こした手前の桁の根元で 1px が外形の外へ出た）
        far = (hinge > 0) == (CC.CANAL_CROSSING_DIRS[ctx["way_dir"]][1] < 0)
        if not far:
            pass
        elif under == "grid":
            m = make_material((f"{tag}_under_beam", UNDER_BEAM["rgb"], 0.7), "canal_crossing_girder")
            d, w = gd * UNDER_BEAM["depth"], UNDER_BEAM["width"]
            k = max(1, round(abs(s1 - s0) / UNDER_BEAM["step"]))
            for i in range(k):
                s = s0 + (s1 - s0) * (i + 0.5) / k
                p.box(-ug, ug, s - w / 2, s + w / 2, zb - d, zb, m, "canal_crossing_under_beam")
            for u in ((-half / 3, half / 3) if kind == "road" else (0.0,)):
                p.box(u - w / 2, u + w / 2, b0, b1, zb - d * 0.8, zb, m, "canal_crossing_under_stringer")
        elif under == "dark":
            p.box(-ug, ug, e0, e1, zb - 0.006, zb - 0.001, make_material((f"{tag}_under_dark", UNDER_DARK["plate"], 0.8), "canal_crossing_deck"),
                  "canal_crossing_under_plate")
            band = make_material((f"{tag}_under_band", UNDER_DARK["band"], 0.9), "canal_crossing_girder")
            bw = min(UNDER_DARK["band_w"], ug * 0.4)
            for sgn in (-1, 1):
                p.box(*sorted((sgn * ug, sgn * (ug - bw))), e0, e1, zb - 0.009, zb - 0.006, band, "canal_crossing_under_band")
        elif under == "rust":
            mat = lambda: tiled_concrete_material(f"{tag}_under_rust", UNDER_RUST["rgb"], UNDER_RUST["amp"], UNDER_RUST["grain"],  # noqa: E731
                                                  stain=UNDER_RUST["stain"], stain_scale=UNDER_RUST["stain_scale"],
                                                  streak=UNDER_RUST["streak"], streak_scale=UNDER_RUST["streak_scale"], rough=0.8,
                                                  tint=UNDER_RUST["tint"])
            p.box(-ug, ug, e0, e1, zb - 0.006, zb - 0.001, make_material(mat, "canal_crossing_deck"), "canal_crossing_under_plate")
        # ---- A4 b 床版の張り出しと陰の帯
        if edge == "lip":
            deck = make_material(CC._M_DECK_SNOW if snow and kind == "rail" else CC._M_DECK, "canal_crossing_deck")
            band = make_material((f"{tag}_lip_band", EDGE_LIP["band_rgb"], 0.9), "canal_crossing_girder")
            for sgn in (-1, 1):
                p.box(*sorted((sgn * half, sgn * (half + EDGE_LIP["over"]))), s0, s1, zb, top, deck, "canal_crossing_deck_lip")
                p.box(*sorted((sgn * half, sgn * (half + 0.004))), s0, s1, zb - EDGE_LIP["band"], zb, band, "canal_crossing_lip_band")
        # ---- A2 起こした道路の桁の表（下ろした絵では写した道路のセルに隠れる）
        if kind == "road" and face:
            u_in = half - CC.RAILING_W * 2           # 起こした桁の路面の板の横の範囲（_leaf の canal_crossing_road）
            z0, z1 = top + 0.002, top + 0.006
            if face == "lines":
                m = make_material((f"{tag}_face_line", LINE_RGB, 0.6), "canal_crossing_road")
                for u0, u1, spans in _marks(ctx, snow):
                    if u1 - u0 > 0.6:   # 雪の路肩の白い帯は線でない
                        continue
                    u0, u1 = max(u0, -u_in), min(u1, u_in)
                    for a, b in spans:
                        a, b = max(a, s0), min(b, s1)
                        if b - a > 0.02 and u1 > u0:
                            p.box(u0, u1, a, b, z0, z1, m, "canal_crossing_face_line")
            elif face == "tone":
                k = TONE[ctx["sheet"]]
                base = CC._M_ASPHALT[1]
                lo = tuple(x * k * (1 - TONE_AMP) for x in base)
                hi = tuple(x * k * (1 + TONE_AMP) for x in base)
                m = make_material(lambda: noisy_material(f"{tag}_face_tone_{ctx['sheet']}", lo, hi, scale=35, rough=0.9), "canal_crossing_road")
                p.box(-u_in, u_in, s0, s1, z0, z1, m, "canal_crossing_face_tone")
            elif face == "snowshoulder" and snow:
                m = make_material((f"{tag}_face_shoulder", SHOULDER_SNOW_RGB, 0.9), "canal_crossing_road")
                for u0, u1, spans in _marks(ctx, True):
                    if u1 - u0 <= 0.6:  # 線は外す（路肩の帯だけ）
                        continue
                    u0, u1 = max(u0, -u_in), min(u1, u_in)
                    if u1 > u0:
                        p.box(u0, u1, s0, s1, z0, z1, m, "canal_crossing_face_shoulder")
        return p
    CC._leaf = leaf
