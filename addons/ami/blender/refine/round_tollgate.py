"""精細化のラウンド（#934）の、料金所の描き分け。blender/refine/round.py が AMI_FAMILY=tollgate のときに読む。

土台は今の本番（render.py と tools/blender/sheetlib/tollgate.py）。ROUND_SETTINGS: ラウンドの鍵 → 設定。
apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ sheetlib.tollgate の関数・値・材質を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は料金所 4 物だけなので、ここで差し替えても、ほかの物の絵は変わらない。

案の鍵は "<観点番号><短い名前>"（スキル refine-rounds の「案と選んだ組の書き方」）。どれも空の土台に 1 つの差分だけを載せる（前の案に積まない）。
選んだ組の版は、ユーザーが観点ごとに選んだ後に {**a, **b, ...} で作る（キーは観点ごとに別なので重ならない）。

設定のキー（どれも無くてよい。観点ごとに 1 つ）:
    roof:   屋根の肌と縁（"dark" 軒先の帯・裏・端の見切りを暗く / "seam" 上面に縦はぜの継ぎ目 / "gutter" 軒に雨どい。観点 1）
    booth:  柱とブース（"window" 有人の窓を大きく / "wall" 壁の色を締める / "column" ETC の柱を太く。観点 3）
    plate:  札（"big" 札と字を大きく / "bold" 字を太く / "rim" 札の外に白い縁。観点 4）
    bar:    遮断棒（"stripe" 縞を 8 → 5 に粗く / "thick" 棒を太く / "tip" 先に黄の反射板。観点 5）
    lamp:   信号灯（有人だけ。"big" 灯を大きく / "edge" 屋根の入口側の縁に移す / "post" 遮断棒の柱の上に発進の灯。観点 6）
    island: 島（"stripe" 端の縞を大きく 3 本 / "diag" 端を斜めの縞 / "curb" 島の縁に明るい縁石。観点 7）
    arrow:  路面の矢印（"n873" #873 の太い矢印と同じ寸法 / "long" 今の太さのまま縦長 / "white" 今の形で道路の白線と同じ色・発光。観点 8）

葉を足すときの注意:
- モジュールは sys.modules["sheetlib.tollgate"] から引く（docs/reference/way-addon.md の 8.2.4）。build・bar・plate・road_arrow・mat と定数は、
  描くときにモジュールから引くので、差し替えれば効く。build の中の直書きの寸法は Rig.box を包み、部品の名前で引数を書き換える
- 奥の絵（車両の下）か手前の絵かは、部品の名前（BACK_NAMES）で決まる。路面・島に足す物は奥の名前にする
- 材質は名前で使い回される（core.material は同じ名前があれば色を見ずに返す）。色を変えるときは新しい名前（r_tg_…）で作る
"""
import math
import sys

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}

# 観点 → 案 → 土台との差分（ADR 0029。案は同じ土台から作る）
_CASES = {
    1: {"roof": ("dark", "seam", "gutter")},
    3: {"booth": ("window", "wall", "column")},
    4: {"plate": ("big", "bold", "rim")},
    5: {"bar": ("stripe", "thick", "tip")},
    6: {"lamp": ("big", "edge", "post")},
    7: {"island": ("stripe", "diag", "curb")},
    8: {"arrow": ("n873", "long", "white")},
}
for _num, _d in _CASES.items():
    for _k, _names in _d.items():
        for _c in _names:
            ROUND_SETTINGS[f"{_num}{_c}"] = {_k: _c}
ROUND_SETTINGS["6off"] = {"lamp": "off"}   # 確かめ用（案でない）: 土台の信号灯が画面に何画素出ているか

KEYS = {"roof", "booth", "plate", "bar", "lamp", "island", "arrow"}


def _clip(pts, x0, x1, y0, y1):
    """凸多角形 pts（(x, y)）を長方形で切る（Sutherland–Hodgman）"""
    def cut(poly, inside, inter):
        out = []
        for i, p in enumerate(poly):
            q = poly[i - 1]
            if inside(p):
                if not inside(q):
                    out.append(inter(q, p))
                out.append(p)
            elif inside(q):
                out.append(inter(q, p))
        return out

    def at_x(xc):
        return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / (b[0] - a[0]))

    def at_y(yc):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (yc - a[1]) / (b[1] - a[1]), yc)

    for inside, inter in ((lambda p: p[0] >= x0, at_x(x0)), (lambda p: p[0] <= x1, at_x(x1)),
                          (lambda p: p[1] >= y0, at_y(y0)), (lambda p: p[1] <= y1, at_y(y1))):
        pts = cut(pts, inside, inter)
        if len(pts) < 3:
            return []
    return pts


def apply(cfg, n, R, render):
    if not cfg:
        return
    unknown = set(cfg) - KEYS
    assert not unknown, f"tollgate の apply が知らないキー: {sorted(unknown)}"
    import bpy
    M = sys.modules["sheetlib.tollgate"]
    C = sys.modules["sheetlib.core"]
    mat = C.material
    hooks = {}    # 部品の名前 → fn(rig, (cx, cy, cz, sx, sy, sz, m)) → 引数（None なら描かない）
    extras = []   # fn(rig, booth, lanes, face, m, climate): 足す部品
    state = {}

    box0 = M.Rig.box

    def box(self, name, cx, cy, cz, sx, sy, sz, m):
        f = hooks.get(name)
        if f:
            a = f(self, (cx, cy, cz, sx, sy, sz, m))
            if a is None:
                return None
            cx, cy, cz, sx, sy, sz, m = a
        return box0(self, name, cx, cy, cz, sx, sy, sz, m)
    M.Rig.box = box

    build0 = M.build

    def build(variant, face, angle, climate):
        state.update(variant=variant, face=face, climate=climate)
        objs = build0(variant, face, angle, climate)
        if extras:
            r = M.Rig(angle)
            m = M.mat(climate)
            booth, lanes = M.VARIANTS[variant]
            for f in extras:
                f(r, booth, lanes, face, m, climate)
            objs = objs + r.objs
        return objs
    M.build = build

    def setm(newm):
        return lambda r, a: (*a[:6], newm())

    ih = M.ISLAND[2]

    # ---- 観点 1 屋根 ----
    roof = cfg.get("roof")
    if roof == "dark":   # 軒先の帯と裏をほぼ黒に、端の見切りを暗い灰に（今は 0.20・0.42）
        hooks["roof_fascia"] = hooks["roof_soffit"] = setm(lambda: mat("r_tg_roof_edge_dark", (0.07, 0.075, 0.09), 0.6))
        hooks["roof_end"] = setm(lambda: mat("r_tg_roof_trim_dark", (0.20, 0.21, 0.24), 0.6))
    elif roof == "seam":   # 縦はぜ（屋根の流れの向きの細い畝）を 1.25 おき（約 9px）に 7 本。雪は雪の色を少し暗く
        def seams(r, booth, lanes, face, m, climate):
            yy, E, Z = M.ROOF_Y, M.EAVE_Z, M.ROOF_Z1
            h, w = 0.05, 0.07
            sm = mat("r_tg_roof_seam_" + climate, (0.70, 0.74, 0.82) if climate == "snow" else (0.40, 0.42, 0.46), 0.6)
            for k in range(1, 8):
                x = -M.ROOF_X + 1.25 * k
                for s in (-1, 1):
                    M.prism_yz(r, "roof_seam", [(s * yy, E), (0, Z), (0, Z + h), (s * yy, E + h)][::s], x - w, x + w, sm)
        extras.append(seams)
    elif roof == "gutter":   # 軒の外に雨どい（幅 0.22・高さ 0.18。中間の灰）
        def gutter(r, booth, lanes, face, m, climate):
            gm = mat("r_tg_gutter", (0.50, 0.52, 0.56), 0.5)
            for s in (-1, 1):
                r.box("roof_gutter", 0, s * (M.ROOF_Y + 0.12), M.ROOF_Z0 + 0.09, M.ROOF_X * 2, 0.22, 0.18, gm)
        extras.append(gutter)
    else:
        assert roof is None, roof

    # ---- 観点 3 柱とブース ----
    booth_c = cfg.get("booth")
    if booth_c == "window":   # 窓を 2.3×0.8 → 2.7×1.0 に、枠も上へ
        hooks["glass"] = lambda r, a: (a[0], a[1], ih + 1.3, a[3], 2.7, 1.0, a[6])
        hooks["glass_frame"] = lambda r, a: (a[0], a[1], ih + 1.82, a[3], 2.8, a[5], a[6])
    elif booth_c == "wall":   # 壁（ブース・首・ETC の柱）を 0.62 → 0.40 の締まった灰に
        hooks["booth"] = hooks["neck"] = hooks["column"] = setm(lambda: mat("r_tg_wall_dark", (0.40, 0.42, 0.45), 0.8))
    elif booth_c == "column":   # ETC の柱を 1.0 → 1.3 角に（継ぎ目・柱頭も同じだけ太く。台座は島の幅 1.6 に収めて 1.4 → 1.56）
        # 1.5 角（台座 1.9）も試したが、台座が島の縁から 0.15（約 1px）はみ出した（2026-12-19）
        for nm in ("column", "column_joint", "column_cap"):
            hooks[nm] = lambda r, a: (a[0], a[1], a[2], a[3] + 0.3, a[4] + 0.3, a[5], a[6])
        hooks["column_base"] = lambda r, a: (a[0], a[1], a[2], 1.56, 1.56, a[5], a[6])
    else:
        assert booth_c is None, booth_c

    # ---- 観点 4 札 ----
    plate_c = cfg.get("plate")
    if plate_c:
        assert plate_c in ("big", "bold", "rim"), plate_c
        W, H, Z0, ts, off = M.PLATE[0], M.PLATE[1], M.PLATE_Z0, 1.0, 0.0
        if plate_c == "big":   # 札 2.7×1.7 → 3.2×1.95（上の縁は同じ 3.8）、字は 1.15 倍
            W, H = 3.2, 1.95
            Z0 = M.PLATE_Z0 + M.PLATE[1] - H
            ts = 1.15
        # bold: 同じ字を上下左右に 0.05 ずらして 4 つ重ねる（線が縦横とも約 0.1 = 0.7px 太る）。
        # Blender の文字の Offset 0.07 で太らせる形も試したが、「一般」の線がところどころ抜けて欠けた（2026-12-19）
        shifts = ((-0.05, 0), (0.05, 0), (0, -0.05), (0, 0.05)) if plate_c == "bold" else ((0, 0),)

        def plate(r, cx, face, color, label, m):
            y = face * (M.ROOF_Y + 0.07)
            r.box("plate", cx, y, Z0 + H / 2, W, 0.14, H, m[color])
            r.box("plate_frame", cx, y, Z0 + H - 0.05, W, 0.16, 0.1, m["white"])
            if plate_c == "rim":   # 札の外の左右と下に白い縁（幅 0.14 ≈ 1px）
                for s in (-1, 1):
                    r.box("plate_frame", cx + s * (W / 2 + 0.07), y, Z0 + H / 2 - 0.07, 0.14, 0.14, H + 0.14, m["white"])
                r.box("plate_frame", cx, y, Z0 - 0.07, W + 0.28, 0.14, 0.14, m["white"])
            fp, size, xs = {"ETC": (M.FONT_JA, 1.2, 1.0), "一般": (M.FONT_JA, 1.1, 1.2)}[label]
            for dx, dz in shifts:
                _text(M, C, bpy, r, "plate_text", label, fp, size * ts, cx + dx, Z0 + H / 2 + dz, y + face * 0.07, face, 0.06, m["white"], xs, off)
        M.plate = plate

    # ---- 観点 5 遮断棒 ----
    bar_c = cfg.get("bar")
    if bar_c:
        assert bar_c in ("stripe", "thick", "tip"), bar_c
        segs = 5 if bar_c == "stripe" else 8
        hh = 0.20 if bar_c == "thick" else 0.13

        def bar(r, sx, y, openness, m, length=None):
            r.box("bar_post", sx * 0.55, y, ih + 0.55, 0.42, 0.42, 1.1, m["white"])
            r.box("bar_box", sx * 0.55, y, ih + 1.2, 0.5, 0.5, 0.2, m["red"])
            th = math.radians(openness)
            dx, dz = sx * math.cos(th), math.sin(th)
            nx, nz = -dz * sx, dx * sx
            hx, hz = sx * 0.75, M.BAR_Z
            L = length or M.BAR_LEN
            for i in range(segs):
                t0, t1 = L * i / segs, L * (i + 1) / segs
                pts = [(hx + dx * t + nx * hh * k, hz + dz * t + nz * hh * k) for t, k in ((t0, -1), (t1, -1), (t1, 1), (t0, 1))]
                r.prism_xz("bar_arm", pts, y - hh, y + hh, m["red" if i % 2 == 0 else "white"])
            if bar_c == "tip":   # 棒の先に黄の反射板（0.36 角）
                q = 0.18
                tx, tz = hx + dx * L, hz + dz * L
                pts = [(tx + dx * a + nx * q * b, tz + dz * a + nz * q * b) for a, b in ((-0.36, -1), (0, -1), (0, 1), (-0.36, 1))]
                r.prism_xz("bar_arm", pts, y - q, y + q, m["yellow"])
        M.bar = bar

    # ---- 観点 6 信号灯（有人だけ） ----
    lamp_c = cfg.get("lamp")
    if lamp_c == "big":   # 灯の箱 0.5×0.5×0.28 → 0.75×0.75×0.42、灯の面 0.3×0.18 → 0.5×0.3
        hooks["lamp"] = lambda r, a: (a[0], a[1], M.ROOF_Z0 - 0.45, 0.75, 0.75, 0.42, a[6])
        hooks["lamp_face"] = lambda r, a: (a[0], a[1] / 0.26 * 0.39, M.ROOF_Z0 - 0.45, 0.5, 0.03, 0.3, a[6])
    elif lamp_c == "edge":   # 灯を屋根の下の真ん中から、入口側の屋根の縁（札の島の側の横）へ移す。入口へ緑だけを向ける
        hooks["lamp"] = hooks["lamp_face"] = lambda r, a: None

        def edge(r, booth, lanes, face, m, climate):
            if booth != "staffed":
                return
            for sx in (-1, 1):
                en = sx if lanes == "opposite" else face
                y = en * (M.ROOF_Y + 0.12)
                x = sx * 0.38
                r.box("lamp_edge", x, y, M.ROOF_Z0 - 0.3, 0.42, 0.24, 0.6, m["black"])
                r.box("lamp_edge_face", x, y + en * 0.12, M.ROOF_Z0 - 0.3, 0.26, 0.03, 0.4, m["lamp_g"])  # 名前を変える（"lamp" は上で外す）
        extras.append(edge)
    elif lamp_c == "post":   # 遮断棒の柱の上に発進の灯（赤・緑の 2 灯。入口の向きに面を向ける）。屋根の下の灯はそのまま
        def post(r, booth, lanes, face, m, climate):
            if booth != "staffed":
                return
            for sx in (-1, 1):
                by = -sx * M.BAR_Y if lanes == "opposite" else -face * M.BAR_Y
                en = 1 if by < 0 else -1          # 柱の面は入口（棒と反対の側）へ向ける
                x = sx * 0.55
                r.box("lamp", x, by, ih + 1.7, 0.36, 0.3, 0.8, m["black"])
                r.box("lamp_face", x, by + en * 0.16, ih + 1.88, 0.24, 0.03, 0.24, m["lamp_r"])
                r.box("lamp_face", x, by + en * 0.16, ih + 1.52, 0.24, 0.03, 0.24, m["lamp_g"])
        extras.append(post)
    elif lamp_c == "off":   # 確かめ用（案でない）: 灯を外して、土台で灯が何画素見えているかを測る
        hooks["lamp"] = hooks["lamp_face"] = lambda r, a: None
    else:
        assert lamp_c is None, lamp_c

    # ---- 観点 7 島 ----
    isl = cfg.get("island")
    if isl:
        assert isl in ("stripe", "diag", "curb"), isl
        M.BACK_NAMES = set(M.BACK_NAMES) | {"island_curb", "island_hz2"}   # 足す縞は "island_hz2"（"island_hz" は外す hook にかかる）
        ix, iy, _ = M.ISLAND
        x0, x1 = -(ix - 0.15), ix - 0.15
        y1 = iy - 0.15     # 島の上面の端
        if isl in ("stripe", "diag"):
            hooks["island_hz"] = lambda r, a: None

            def stripes(r, booth, lanes, face, m, climate):
                for s in (-1, 1):
                    if isl == "stripe":   # 端から黄・黒・黄の 3 本（幅 0.4。今は黄・黒の 2 本で幅 0.3）
                        for i, col in enumerate(("yellow", "black", "yellow")):
                            yc = y1 - 0.2 - 0.4 * i
                            r.box("island_hz2", 0, s * yc, ih + 0.012, x1 - x0, 0.4, 0.024, m[col])
                    else:   # 端から 1.2 の範囲を、45° の黄黒の縞（幅 0.3）で塗る
                        r.box("island_hz2", 0, s * (y1 - 0.6), ih + 0.010, x1 - x0, 1.2, 0.02, m["black"])
                        lo = y1 - 1.2
                        c = lo - x1 - 0.6
                        while c < y1 - x0:   # 縞は y = x + c 〜 x + c + 0.3 の帯。間隔 0.6（y の向き）
                            band = [(x0 - 1, x0 - 1 + c), (x1 + 1, x1 + 1 + c), (x1 + 1, x1 + 1 + c + 0.3), (x0 - 1, x0 - 1 + c + 0.3)]
                            c += 0.6
                            pts = _clip(band, x0, x1, lo, y1)
                            if pts:
                                M.flat_poly(r, "island_hz2", [(x, s * y) for x, y in (pts if s > 0 else pts[::-1])], ih + 0.024, m["yellow"])
            extras.append(stripes)
        else:   # 島の上面の縁を明るい縁石（幅 0.15・高さ 0.06）で囲む
            def curb(r, booth, lanes, face, m, climate):
                cm = mat("r_tg_curb_" + climate, (0.86, 0.88, 0.92) if climate == "snow" else (0.70, 0.70, 0.68), 0.85)
                w = 0.15
                for s in (-1, 1):
                    r.box("island_curb", s * (ix - w / 2), 0, ih + 0.02, w, iy * 2, 0.08, cm)
                    r.box("island_curb", 0, s * (iy - w / 2), ih + 0.02, ix * 2, w, 0.08, cm)
            extras.append(curb)

    # ---- 観点 8 路面の矢印 ----
    arr = cfg.get("arrow")
    if arr:
        assert arr in ("n873", "long", "white"), arr
        # 今: 尾 cy - 1.2d、軸 幅 0.52・長さ 1.4、矢じり 幅 1.6・長さ 1.2（全長 2.6）
        shaft_w, shaft_len, head_w, head_len = {"n873": (0.45, 1.6, 1.4, 1.4),   # #873 の bold（marking の MARKING_ARROW_STYLE）
                                                "long": (0.52, 2.0, 1.6, 1.4),   # 今の太さのまま全長 3.4（島の側へ伸ばす）
                                                "white": (0.52, 1.4, 1.6, 1.2)}[arr]

        def road_arrow(r, cx, cy, d, m):
            pm = m["paint"]
            if arr == "white" and state.get("climate") != "snow":   # 道路の白線と同じ色と発光（marking.MARKING_LINE）
                pm = mat("r_tg_paint_line", (0.80, 0.80, 0.82), 0.6, 0.0, 0.35)
            t0 = cy - d * 1.2
            hb = t0 + d * shaft_len
            a, b = shaft_w / 2, head_w / 2
            M.flat_poly(r, "road_arrow", [(cx - a, t0), (cx + a, t0), (cx + a, hb), (cx - a, hb)], 0.075, pm)
            M.flat_poly(r, "road_arrow", [(cx - b, hb), (cx + b, hb), (cx, hb + d * head_len)], 0.075, pm)
        M.road_arrow = road_arrow


def _text(M, C, bpy, r, name, body, font_path, size, cx, cz, y, face, thick, m, xs, offset):
    """sheetlib.tollgate.text_mesh の写しに、字の輪郭を太らせる offset（Blender の文字の Offset）を足した物"""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    if font_path not in M._FONTS:
        M._FONTS[font_path] = bpy.data.fonts.load(font_path)
    cu.font = M._FONTS[font_path]
    cu.size = size
    cu.extrude = thick / 2
    cu.offset = offset
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    pts = [v.co.copy() for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)
    verts = []
    for p in pts:
        lx, lz, ly = p.x * xs, p.y, p.z
        if face > 0:
            lx = -lx
        verts.append(r._p(cx + lx, y + face * ly, cz + lz))
    ob2 = C.mesh_object(name, verts, faces, m)
    r.objs.append(ob2)
    return ob2
