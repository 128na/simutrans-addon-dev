"""精細化のラウンド（#1065）の、道路の信号機の描き分け。blender/refine/round.py が AMI_FAMILY=traffic_light のときに読む。

対象（round.py の FAMILIES の traffic_light）: 信号機の左側通行用 ami_sign_traffic_light と右側通行用 ami_sign_traffic_light_rhd。
土台は今の本番（render.py の SHEETS が呼ぶ tools/blender/sheetlib の roadsign.trafficlight_sheet → trafficlight3d.py）。

apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ trafficlight3d の関数（_jp_pole・_jp_head・_jp_ped）と値を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は信号機の 2 物だけなので、ほかの物の絵は変わらない。
差し替える関数は、trafficlight3d.py の同じ名前の関数を写し、案の差分（下の鍵）を足した物。鍵が無いときは写す前と同じ形を作る
（鍵 "0copy" で、写した関数だけで描いた絵が src/ と画素まで同じになることを確かめる。#1065 の記録）。
共有の sheetlib には口を足していない。モジュールは sys.modules["sheetlib.trafficlight3d"] から引く（docs/reference/way-addon.md の 8.2.4）。

寸法の目安（画面での大きさ。PX = H/16 が高さ 1px）: 柱は太さ約 1.7px・高さ 41px、腕は太さ約 1px、灯器は 12×4.6px（灯 3 つ、
レンズの直径 3px、間隔 3.7px、庇約 1px、背板は明るい灰）、歩行者用は 4.4×5.6px（灯 3.2×2.2px）。

鍵（どれも無くてよい。案の差分として LEAVES に書く）:
    copy        True: 写した関数で描く（ほかの鍵が無くても差し替える。足場の確かめだけ）
    seam        継ぎ目の帯の高さ（px）の一覧。柱より少し太い暗い帯（高さ 1px）
    foot        (太さの倍率, 高さ px): 足元の台を太く・高くする
    pole_mottle 柱・腕・笠・足元の材質を、元の色の ±この割合のまだらにする（艶のまだら）
    hood        灯器の庇の大きさの倍率（張り出しと厚み）
    head_shade  True: 灯器の面の下の縁に暗い帯（影）を足す
    lens_rim    灯のまわりの黒い枠の幅（px）
    lens_recess True: 消えた灯の中を暗くし、枠を前へ出す（凹んで見せる）
    plate_rim   背板の縁の色（sRGB）。背板のまわりに幅約 1px の枠を足す（裏からも見える）
    ped_hood    True: 歩行者用の灯ごとに庇を足す
    ped_lens    (幅 px, 高さ px): 歩行者用の灯の大きさ
    grime       汚れの場所の一覧（"foot" 柱の根元の帯、"head" 灯器の上面、"arm" 腕の錆の筋）
    lit_r       点いた灯の半径（px）。消えた灯は変えない
    glow_ring   点いた灯のまわりの、同じ夜に光る色の輪の幅（px）
    ctrl_box    True: 柱の根元に制御箱（灰、約 3×4px）を付ける
    conduit     True: 制御箱から柱に沿って上る配線の管を足す
"""
import importlib
import math
import sys

ROUND = "1"

TL = "ami_sign_traffic_light"
TL_RHD = "ami_sign_traffic_light_rhd"
_TARGETS = (TL, TL_RHD)
# 選ぶ画面に出すセル（combine.py の画面用。比べの画像は作業用のスクリプトで別に作る）: 組 0（東西が青）の柱 1 本（番号 0）・
# 左側通行の柱 2 本（番号 6）・右側通行用の柱 2 本（番号 4）
_CELLS = ((TL, 0, 0), (TL, 0, 6), (TL_RHD, 0, 4))

_WHITE = (236, 237, 233)
_BLACK = (22, 22, 24)

LEAVES = {
    "pole": {
        "label": "柱の肌と継ぎ目", "targets": _TARGETS, "cells": _CELLS, "recommend": "a",
        "why": "継ぎ目の帯が等倍でも柱の節として読める。足元の台（b）は根元が白い塊に見えやすい。まだら（c）は差の中央値 2 で等倍では見えない",
        "cases": {"a": ("継ぎ目の帯 2 か所", {"seam": (13, 27)}),
                  "b": ("継ぎ目 + 足元の台を太く", {"seam": (13, 27), "foot": (2.3, 2.2)}),
                  "c": ("艶のまだら ±8%", {"pole_mottle": 0.08})}},
    "hood": {
        "label": "灯器の庇", "targets": _TARGETS, "cells": _CELLS, "recommend": "0",
        "why": "庇を大きくすると点いた灯の上が隠れ、光る画素が 693 → 634 に減る。庇・影の帯は等倍で見分けられない",
        "cases": {"a": ("庇を 1.5 倍", {"hood": 1.5}),
                  "b": ("庇 1.5 倍 + 面の下の影の帯", {"hood": 1.5, "head_shade": True})}},
    "lens": {
        "label": "レンズ", "targets": _TARGETS, "cells": _CELLS, "recommend": "0",
        "why": "黒い枠は暗い灯器の上で等倍では見えず、光る画素が 693 → 639（凹みは 564）に減る。凹み（b）は消えた灯が沈んで灯が 3 つに見えにくい",
        "cases": {"a": ("黒い枠", {"lens_rim": 0.4}),
                  "b": ("黒い枠 + 消えた灯の凹み", {"lens_rim": 0.4, "lens_recess": True})}},
    "plate": {
        "label": "背板の縁", "targets": _TARGETS, "cells": _CELLS, "recommend": "a",
        "why": "白い縁は暗い路面の上でも灯器の外形を等倍で読ませ、裏の見える奥の灯器も縁で板に見える。黒い縁は路面の上で消え、草の上だけで効く",
        "cases": {"a": ("白の縁", {"plate_rim": _WHITE}),
                  "b": ("黒の縁", {"plate_rim": _BLACK})}},
    "ped": {
        "label": "歩行者用", "targets": _TARGETS, "cells": _CELLS, "recommend": "0",
        "why": "庇（a・c）は等倍で見分けられず、灯を少し隠す（光る画素 693 → 600・649）。灯の誇張だけの案（b）は横から見た灯が 1px 浮くので落とした",
        "cases": {"a": ("庇", {"ped_hood": True}),
                  "c": ("庇 + 灯の誇張", {"ped_hood": True, "ped_lens": (3.6, 2.6)})}},
    "dirt": {
        "label": "汚れ・錆", "targets": _TARGETS, "cells": _CELLS, "recommend": "a",
        "why": "根元の帯は等倍で柱の足元が締まって見える。灯器の上面（b）は等倍で見分けられず、腕の錆（c）は腕が桃色の点線に見えてくどい",
        "cases": {"a": ("柱の根元の汚れの帯", {"grime": ("foot",)}),
                  "b": ("根元 + 灯器の上面", {"grime": ("foot", "head")}),
                  "c": ("根元 + 灯器の上面 + 腕の錆の筋", {"grime": ("foot", "head", "arm")})}},
    "glow": {
        "label": "点灯の輝き（夜）", "targets": _TARGETS, "cells": _CELLS, "recommend": "a",
        "why": "点いた灯の光る画素が 693 → 762 に増え、夜の等倍で灯が 1 回り大きく読める。輪の案（b）は奥の灯器の裏に光る点が漏れるので落とした",
        "cases": {"a": ("点いた灯を半径 1.8px", {"lit_r": 1.8})}},
    "box": {
        "label": "制御箱", "targets": _TARGETS, "cells": _CELLS, "recommend": "a",
        "why": "箱は等倍で柱の根元の灰の塊として読め、信号機らしさが増す。管（b）は等倍で見分けられない",
        "cases": {"a": ("箱 1 つ", {"ctrl_box": True}),
                  "b": ("箱 + 配線の管", {"ctrl_box": True, "conduit": True})}},
}

# 描いた後に落とした案（欠陥が増えた。記録 docs/records/2026-12-21_ami-traffic-light-refine-round1.md）。描いた絵と比べの画像を
# 作り直せるよう、鍵は残す（traffic_light_compare.py --dropped で並べる。描くときは LEAVES に戻す）
DROPPED = {
    "ped": {"b": ("灯の誇張 3.6×2.6px", {"ped_lens": (3.6, 2.6)})},          # 横から見た歩行者用の灯が箱の脇に 1px 浮く
    "glow": {"b": ("半径 1.8px + 同じ色の 1px の輪", {"lit_r": 1.8, "glow_ring": 1.0})},   # 輪が背板の上の縁を越え、奥の灯器の裏に光る点が出る
}

ROUND_SETTINGS = {
    "0copy": {"copy": True},   # 足場の確かめ: 写した関数だけで描く（src/ と同じ絵になるか）
}

_KEYS = ("copy", "seam", "foot", "pole_mottle", "hood", "head_shade", "lens_rim", "lens_recess", "plate_rim", "ped_hood",
         "ped_lens", "grime", "lit_r", "glow_ring", "ctrl_box", "conduit")


def apply(cfg, n, R, render):
    opt = {k: cfg[k] for k in _KEYS if k in cfg}   # 鍵を呼ばれた時点で読む（leaves.Tracked が読まれない鍵を止める）
    if not opt:
        return
    importlib.import_module("sheetlib.trafficlight3d")
    T = sys.modules["sheetlib.trafficlight3d"]
    from sheetlib import roadsign as rs
    from sheetlib import roadsign3d as r3
    from sheetlib.core import box, material, mesh_object, noisy_material, recalc_normals

    PX = T.PX
    tag = f"r{n}"

    if "ped_lens" in opt:
        w, h = opt["ped_lens"]
        T.PED_LENS_W, T.PED_LENS_H = w * PX, h * PX

    def mat(name, rgb, rough=0.6):
        return material(f"{tag}_{name}", r3._lin(rgb), rough)

    def ring(name, fr, r0, r1, t0, t1, m, seg=24):
        """板の座標 fr の、半径 r0〜r1・厚み t0〜t1 の輪"""
        verts = []
        for t in (t0, t1):
            for r in (r0, r1):
                verts += [fr.p(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), t) for i in range(seg)]
        idx = lambda layer, k, i: layer * 2 * seg + k * seg + i % seg  # noqa: E731
        faces = []
        for i in range(seg):
            j = i + 1
            faces.append((idx(1, 0, i), idx(1, 1, i), idx(1, 1, j), idx(1, 0, j)))   # 前の面
            faces.append((idx(0, 0, j), idx(0, 1, j), idx(0, 1, i), idx(0, 0, i)))   # 後ろの面
            faces.append((idx(0, 1, i), idx(0, 1, j), idx(1, 1, j), idx(1, 1, i)))   # 外の側面
            faces.append((idx(0, 0, j), idx(0, 0, i), idx(1, 0, i), idx(1, 0, j)))   # 内の側面
        ob = mesh_object(name, verts, faces, m)
        recalc_normals(ob)
        return ob

    def pole_material():
        base = rs._M_ROADSIGN_POLE
        k = opt.get("pole_mottle")
        if not k:
            return material(*base)
        rgb = base[1]
        return noisy_material(f"{tag}_pole_mottle", tuple(v * (1 - k) for v in rgb), tuple(v * (1 + k) for v in rgb),
                              scale=3.0, rough=base[2], world=True)

    def _jp_head(c, n_, light, rhd=False):
        head_mat = material("tl_head", r3._lin(T._HEAD_RGB), 0.5)
        mesh_object("tl_jp_head", *T._aabb(c, n_, T.JP_HEAD_W, T.HEAD_T, T.JP_HEAD_H), head_mat)
        pc = (c[0] - n_[0] * (T.HEAD_T / 2 + 0.035), c[1] - n_[1] * (T.HEAD_T / 2 + 0.035), c[2])
        pw, ph = T.JP_HEAD_W + 0.22, T.JP_HEAD_H + 0.22
        mesh_object("tl_jp_plate", *T._aabb(pc, n_, pw, 0.07, ph), material("tl_plate", r3._lin(T._PLATE_RGB), 0.6))
        face = r3.Frame((c[0] + n_[0] * T.HEAD_T / 2, c[1] + n_[1] * T.HEAD_T / 2, c[2]), n_)
        dx = -T.JP_LENS_DX if rhd else T.JP_LENS_DX
        hood = opt.get("hood", 1.0)
        hood_d, hood_t = T.JP_HOOD_D * hood, 0.05 * hood
        for a, color in ((-dx, "G"), (0.0, "Y"), (dx, "R")):
            lit = color == light
            lc = face.p(a, 0.0, 0.0)
            lr = opt["lit_r"] * PX if lit and "lit_r" in opt else T.LENS_R
            r3._disc(f"tl_lens_{color}", r3.Frame(tuple(lc), n_), lr, 0.0, 0.07, T._lens_mat(color, lit), seg=24)
            hc = face.p(a, T.LENS_R + 0.06 + (hood_t - 0.05) / 2, hood_d / 2)
            mesh_object("tl_hood", *T._aabb(tuple(hc), n_, T.LENS_R * 2.3, hood_d, hood_t), head_mat)
            lf = r3.Frame(tuple(lc), n_)
            if "lens_rim" in opt:   # 黒い枠（凹みの案は枠を灯より前へ出す）
                ring(f"{tag}_rim", lf, T.LENS_R, T.LENS_R + opt["lens_rim"] * PX, 0.0, 0.12 if opt.get("lens_recess") else 0.06,
                     mat("lens_rim", _BLACK, 0.5))
            if opt.get("lens_recess") and not lit:   # 消えた灯の中を暗く（奥まって影になる）
                off = tuple(int(v * 0.55) for v in T._LENS[color][1])
                r3._disc(f"{tag}_recess", lf, T.LENS_R * 0.62, 0.07, 0.075, mat(f"recess_{color}", off, 0.5), seg=24)
            if lit and "glow_ring" in opt:   # 夜に光る色の輪（同じ特殊色。#891）
                m = material(f"{tag}_glow_{color}", r3._lin(T._LENS[color][0]), 0.4, 0.0, 1.6, T._GLOW[color])
                ring(f"{tag}_glow", lf, lr, lr + opt["glow_ring"] * PX, 0.0, 0.05, m)
        if opt.get("head_shade"):   # 面の下の縁の暗い帯
            sc = face.p(0.0, -T.JP_HEAD_H / 2 + 0.045, 0.01)
            mesh_object(f"{tag}_shade", *T._aabb(tuple(sc), n_, T.JP_HEAD_W, 0.02, 0.09), mat("shade", (14, 14, 16), 0.7))
        if "plate_rim" in opt:   # 背板のまわりの枠（背板と同じ厚み。表からも裏からも見える）
            m = mat("plate_rim", opt["plate_rim"], 0.6)
            e = 0.13
            pf = r3.Frame(pc, n_)
            for a, b, w, h in ((0, (ph + e) / 2, pw + 2 * e, e), (0, -(ph + e) / 2, pw + 2 * e, e),
                               ((pw + e) / 2, 0, e, ph), (-(pw + e) / 2, 0, e, ph)):
                q = pf.p(a, b, 0.0)
                mesh_object(f"{tag}_plate_rim", *T._aabb(tuple(q), n_, w, 0.07, h), m)
        if "head" in opt.get("grime", ()):   # 灯器の上面の暗い汚れ
            tc = (c[0], c[1], c[2] + T.JP_HEAD_H / 2 + 0.008)
            mesh_object(f"{tag}_grime_head", *T._aabb(tc, n_, T.JP_HEAD_W * 0.98, T.HEAD_T * 0.98, 0.016),
                        noisy_material(f"{tag}_grime_head", r3._lin((20, 19, 17)), r3._lin((44, 40, 34)), scale=6.0, rough=0.9, world=True))

    def _jp_ped(px, py, p, green):
        z = T.PED_CENTER_PX * PX
        off = T.POLE_W / 2 + 0.03
        c = (px + p[0] * (off + T.PED_T / 2), py + p[1] * (off + T.PED_T / 2), z)
        mesh_object("tl_ped", *T._aabb(c, p, T.PED_W, T.PED_T, T.PED_H), material("tl_head", r3._lin(T._HEAD_RGB), 0.5))
        mesh_object("tl_ped_bracket", *box(px + p[0] * off / 2, py + p[1] * off / 2, z, *((off, 0.1, 0.1) if p[0] else (0.1, off, 0.1))),
                    material(*rs._M_ROADSIGN_POLE))
        face = r3.Frame((c[0] + p[0] * T.PED_T / 2, c[1] + p[1] * T.PED_T / 2, z), p)
        w, h = T.PED_LENS_W / 2, T.PED_LENS_H / 2
        for dz, color, lit in ((T.PED_LENS_DZ, "R", not green), (-T.PED_LENS_DZ, "G", green)):
            rect = [(-w, dz - h), (w, dz - h), (w, dz + h), (-w, dz + h)]
            r3._prism(f"tl_ped_{color}", face, rect, 0.0, 0.05, T._ped_mat(color, lit))
            if opt.get("ped_hood"):   # 灯ごとの庇（灯の上の縁から前へ）
                hc = face.p(0.0, dz + h + 0.025, 0.06)
                mesh_object(f"{tag}_ped_hood", *T._aabb(tuple(hc), p, T.PED_W * 0.92, 0.12, 0.05),
                            material("tl_head", r3._lin(T._HEAD_RGB), 0.5))

    def _jp_pole(corner, final, arm, light, ped_green, rhd=False):
        px, py = T.CORNERS[corner][0] * rs.ROADSIGN_INSET, T.CORNERS[corner][1] * rs.ROADSIGN_INSET
        sx, sy = T.CORNERS[final]
        n_, axis = T.ARMS[arm]
        d = (-sx, 0) if axis == "NS" else (0, -sy)
        pole_mat = pole_material()
        top = T.JP_ARM_POLE_TOP_PX * PX
        mesh_object("tl_pole", *box(px, py, top / 2, T.POLE_W, T.POLE_W, top), pole_mat)
        fw, fh = (T.POLE_W * 1.5, 0.12) if "foot" not in opt else (T.POLE_W * opt["foot"][0], opt["foot"][1] * PX)
        foot_mat = pole_mat
        mesh_object("tl_foot", *box(px, py, fh / 2, fw, fw, fh), foot_mat)
        mesh_object("tl_cap", *box(px, py, top + 0.03, T.POLE_W * 1.25, T.POLE_W * 1.25, 0.06), pole_mat)
        za = T.JP_ARM_Z_PX * PX
        reach = T.JP_ARM_LEN + T.JP_HEAD_W * 0.35
        arm_mat = pole_mat
        if "arm" in opt.get("grime", ()):   # 腕の錆の筋（亜鉛めっきの灰に、錆の色の 1px ほどのまだら）
            g = rs._M_ROADSIGN_POLE[1]
            arm_mat = noisy_material(f"{tag}_arm_rust", g, r3._lin((112, 66, 38)), scale=7.0, rough=0.6, ramp=(0.54, 0.58), world=True)
        mesh_object("tl_arm", *box(px + d[0] * reach / 2, py + d[1] * reach / 2, za,
                                   *((reach, T.JP_ARM_T, T.JP_ARM_T) if d[0] else (T.JP_ARM_T, reach, T.JP_ARM_T))), arm_mat)
        hx, hy = px + d[0] * T.JP_ARM_LEN, py + d[1] * T.JP_ARM_LEN
        r = 0.07 + T.HEAD_T / 2 - 0.035
        T._jp_head((hx + n_[0] * r, hy + n_[1] * r, T.JP_ARM_CENTER_Z), n_, light, rhd)
        T._jp_ped(px, py, d, ped_green)
        # ---- 案の足し物（柱）
        for zpx in opt.get("seam", ()):   # 継ぎ目の帯（柱より少し太い、高さ 1px の暗い帯）
            mesh_object(f"{tag}_seam", *box(px, py, zpx * PX, T.POLE_W + 0.04, T.POLE_W + 0.04, PX), mat("seam", (104, 106, 108), 0.5))
        if "foot" in opt.get("grime", ()):   # 柱の根元の汚れの帯（高さ約 3px）と足元
            gm = noisy_material(f"{tag}_grime_foot", r3._lin((70, 64, 54)), r3._lin((104, 98, 88)), scale=6.0, rough=0.9, world=True)
            gh = 3.0 * PX
            mesh_object(f"{tag}_grime_foot", *box(px, py, gh / 2, T.POLE_W + 0.02, T.POLE_W + 0.02, gh), gm)
            mesh_object(f"{tag}_grime_base", *box(px, py, fh / 2, fw + 0.02, fw + 0.02, fh + 0.01), gm)
        if opt.get("ctrl_box"):   # 制御箱（柱の、腕と反対の側。灰の箱 約 3×4px）
            bw, bt, bh = 0.36, 0.22, 4.0 * PX
            o = T.POLE_W / 2 + bt / 2
            bz = 1.2 * PX + bh / 2
            bc = (px - d[0] * o, py - d[1] * o, bz)
            mesh_object(f"{tag}_box", *T._aabb(bc, (-d[0], -d[1]), bw, bt, bh), mat("ctrl_box", (168, 172, 166), 0.6))
            if opt.get("conduit"):   # 箱の上から柱に沿って上る管
                t = 0.08
                z0, z1 = bz + bh / 2, 14.0 * PX
                q = T.POLE_W / 2 + t / 2
                mesh_object(f"{tag}_conduit", *box(px - d[0] * q, py - d[1] * q, (z0 + z1) / 2, t, t, z1 - z0),
                            mat("conduit", (128, 130, 128), 0.6))

    T._jp_head, T._jp_ped, T._jp_pole = _jp_head, _jp_ped, _jp_pole
