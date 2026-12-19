"""精細化のラウンド（#875）の、道路まわりの物の描き分け。blender/refine/round.py が AMI_FAMILY=roadside のときに読む。

対象（round.py の FAMILIES の roadside）: 中央分離帯・植栽の壁（ami_wall_road_<front|center|back>_<divider|planter>）、道路の電柱
（ami_road_pole_<back|front>）、板のある道路標識（ami_sign_<min_50|one_way|speed_40|speed_60|speed_80|stop>）。
土台は今の本番（render.py と tools/blender/sheetlib の road_parts.py・vegetation.py・sidewalk.py・roadpole.py・roadsign3d.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は上の物だけなので、ここで差し替えても、ほかの物（道路の壁・歩道の電柱・
信号機・横断歩道の標識など）の絵は変わらない。共有の sheetlib のファイルは書き換えない（このラウンドで口は足していない）。

ラウンド 1（2026-12-19）の案は、どれも同じ土台（空の辞書 = 今の本番）に 1 つの観点の差分だけを載せる（ADR 0029）。鍵は
<観点の番号><案の名前>（round.py が英数字だけを受けるので、区切りの _ は使わない）。観点の番号は #875 の候補の番号:
  1 分離帯のコンクリートの肌（curb）: 縁石の帯（median_curb。今は一色）の材質
      1joint  打ち継ぎ目の縦線（2.5 おき・幅 0.15・0.55 倍の暗さ。まだらは足さない）
      1mottle 道路の壁と同じまだら（±12%、Scale 25。refine-picks の 2conc）
      1stain  まだら + 大きなしみ（線路のコンクリートの段 2。TRACK_SURFACE）
  2 分離帯の天端（cap）: 縁石の帯の断面
      2chamfer 上の 2 つの角を 0.07 面取り（面が光を受けて明るい縁になるか）
      2edge    上面の両縁に明るい帯（幅 0.09。0.85 の白っぽいコンクリート）
      2coping  笠木（帯の上に、両側へ 0.10 張り出す厚み 0.08 の明るい板。下に影の線）
  4 植栽帯の草木（planter）: vegetation.planter_geo の代わりの形
      4rows3  生け垣を 3 列（歩道の生け垣 hedge_parts の段階 3 と同じ並べ方。房の間隔 10/28）
      4fine   葉の粒を細かく（生け垣の房の間隔 10/36・半径 0.75 倍、木の房を 90 個・半径 0.65 倍）
      4grass  低木と草の 2 層（生け垣を幅 0.50・高さ 0.85 倍に細くし、帯の全幅に草の層と草の房）
  6 電柱の電線（wire）
      6thin    電線を 1px の不透明に（歩道の電柱 1wirea と同じ後処理 sidewalk_thin_wires を道路の電柱のシートに掛ける）
      6two     腕木の上の電線を 3 本から 2 本に（中の 1 本を外す。通信線は残す）
      6twothin 2 本にして 1px
  7 電柱の柱（pole）
      7wood 木の柱（焦げ茶のまだら。縦に伸ばした木目の模様）
      7arm  腕金を太く（厚み 0.16→0.24・高さ 0.18→0.26）し、電線の下に白い碍子（0.16 角・高さ 0.22）を足す
  8 標識の板の縁と図柄（sign）
      8rim   縁取りを太く（最高速度の赤い縁 0.16→0.30、一時停止の白い縁を太く、一方通行に白い縁を足す。最低速度は実物に縁が無いので変えない）
      8glyph 図柄を大きく（数字 1.05→1.30 倍、最低速度の下線を太く、一方通行の矢印を太く、一時停止の白い帯を大きく）
  12 雪の絵: 対象はどれも季節の絵を持たない（way-object・roadsign。本体に口が無い）ので、案を作らない（記録）
比べた結果・AI のおすすめ・ためた判断は docs/records/2026-12-19_ami-roadside-refine-round1.md。

葉を足すときの注意（2026-12-19、このラウンドの下調べ）:
- モジュールは sys.modules["sheetlib.<名前>"] から引く（docs/reference/way-addon.md の 8.2.4）
- 道路の部品は sheetlib.sheetlib の ROAD_PARTS を描くときに引く（road_sheet）。部品の名前が median で始まる物が分離帯として 1 本だけ残る（select_walls）
- 縁石の帯の材質 median_curb は、描き分けの mat_skin（名前 → 材質）で替える。render.ROAD_MAT_SKIN は壁・基盤と共有の辞書なので、
  分離帯の描き分けにだけ新しい辞書を入れる
- 道路の電柱は sidewalk.py の _pole_parts（直線・坂・分岐）と roadpole.py の _diag_parts（斜め）の 2 か所で作る。両方に効かせる
- 標識の板の寸法（FACE・TEXT・BOLD）は roadsign3d.py の名前を描くときに引く。一時停止・一方通行の形は関数の中の値なので、PLATES の関数を替える
"""
import math
import os
import random
import sys
from dataclasses import replace

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
    "1joint": {"curb": "joint"},
    "1mottle": {"curb": "mottle"},
    "1stain": {"curb": "stain"},
    "2chamfer": {"cap": "chamfer"},
    "2edge": {"cap": "edge"},
    "2coping": {"cap": "coping"},
    "4rows3": {"planter": "rows3"},
    "4fine": {"planter": "fine"},
    "4grass": {"planter": "grass"},
    "6thin": {"wire": {"thin": True}},
    "6two": {"wire": {"xs": (-0.75, 0.75)}},
    "6twothin": {"wire": {"thin": True, "xs": (-0.75, 0.75)}},
    "7wood": {"pole": "wood"},
    "7arm": {"pole": "arm"},
    "8rim": {"sign": "rim"},
    "8glyph": {"sign": "glyph"},
}
# 選んだ組（2026-12-19、ユーザー「おすすめの組」。1・7 は変えない、12 は見送り）: 2coping・4rows3・6thin・8glyph の差分を重ねる。
# 4 つの差分は別のキー（cap・planter・wire・sign）を書くので、重ねても上書きし合わない（下の assert）
_PICKS = ("2coping", "4rows3", "6thin", "8glyph")
assert len({k for p in _PICKS for k in ROUND_SETTINGS[p]}) == len(_PICKS), "選んだ組の差分が同じキーを書いている"
ROUND_SETTINGS["1"] = {k: v for p in _PICKS for k, v in ROUND_SETTINGS[p].items()}

_CURB_RGB = (0.62, 0.61, 0.59)  # road_parts の _M_MEDIAN_CURB と同じ


def _mod(name):
    import importlib
    return sys.modules.get(name) or importlib.import_module(name)


# ---------------------------------------------------------------- 1 縁石の帯の材質

def _curb_material(R, render, n, kind):
    if kind == "joint":
        return lambda: R.tiled_concrete_material(f"r{n}_median_curb", _CURB_RGB, 0.0, 2.5, joint=(2.5, 0.15, 0.55))
    if kind == "mottle":
        a = render.ROAD_CONCRETE[0]
        return lambda: R.noisy_material(f"r{n}_median_curb", tuple(x * (1 - a) for x in _CURB_RGB), tuple(x * (1 + a) for x in _CURB_RGB),
                                        scale=render.ROAD_CONCRETE[1], rough=0.9)
    if kind == "stain":
        return lambda: R.tiled_concrete_material(f"r{n}_median_curb", _CURB_RGB, **render.TRACK_SURFACE)
    raise ValueError(kind)


def _divider_profiles(R):
    return [k for k in R.ROAD_PROFILES if k.startswith("wall_road_") and k.endswith("_divider")]


# ---------------------------------------------------------------- 2 縁石の帯の断面

def _cap_parts(RP, n, kind):
    """縁石の帯（median_curbL・R）の作り直しと、足す部品。どれも名前を median で始め、元の部品の属性（tall・corridor・thick）を写す"""
    sweep, merge = RP.sweep, RP.merge
    U, W, Hc = RP.MEDIAN_U, RP.MEDIAN_W, RP.MEDIAN_CURB_H
    light = (f"r{n}_median_cap", (0.80, 0.80, 0.78))

    def body(s, prof):
        def shape(path, k):
            u0, u1 = s * U * k, s * (U + W) * k
            pts = [(u0 + (u1 - u0) * a, z) for a, z in prof]
            return sweep(path, pts[::s])
        return shape

    if kind == "chamfer":
        c = 0.07 / W  # 帯の幅に対する割合
        prof = [(0.0, 0.0), (1.0, 0.0), (1.0, Hc - 0.07), (1.0 - c, Hc), (c, Hc), (0.0, Hc - 0.07)]
        return {s: (body(s, prof), []) for s in (-1, 1)}
    if kind == "edge":
        e = 0.09

        def edges(s):
            def shape(path, k):
                u0, u1 = s * U * k, s * (U + W) * k
                d = s * e * k
                strips = []
                for a, b in ((u0, u0 + d), (u1 - d, u1)):
                    strips.append(sweep(path, [(a, Hc), (b, Hc), (b, Hc + 0.01), (a, Hc + 0.01)][::s]))
                return merge(strips)
            return shape
        return {s: (None, [("median_edge", light, edges(s))]) for s in (-1, 1)}
    if kind == "coping":
        o, t = 0.10, 0.08

        def coping(s):
            def shape(path, k):
                u0, u1 = s * (U - o) * k, s * (U + W + o) * k
                return sweep(path, [(u0, Hc), (u1, Hc), (u1, Hc + t), (u0, Hc + t)][::s])
            return shape
        return {s: (None, [("median_cap", light, coping(s))]) for s in (-1, 1)}
    raise ValueError(kind)


def _apply_cap(n, kind):
    SL = sys.modules["sheetlib.sheetlib"]
    RP = sys.modules["sheetlib.road_parts"]
    plan = _cap_parts(RP, n, kind)
    out = []
    for p in SL.ROAD_PARTS:
        if p.name in ("median_curbL", "median_curbR"):
            s = -1 if p.name.endswith("L") else 1
            shape, extra = plan[s]
            out.append(replace(p, shape=shape) if shape else p)
            for nm, mat, shp in extra:
                out.append(replace(p, name=f"{nm}{p.name[-1]}", material=mat, shape=shp))
        else:
            out.append(p)
    SL.ROAD_PARTS = tuple(out)


# ---------------------------------------------------------------- 4 植栽の形（vegetation.planter_geo の写しに口を付けた物）

_GEO_CACHE = {}


def _planter_geo_factory(V, kind):
    """vegetation.planter_geo と同じ作りで、生け垣の列の数・房の間隔と大きさ・木の房の数と大きさ・草の層を替える"""
    rows, period, rad_k = 2, V.PLANTER_PERIOD_HEDGE, 1.0
    tree_n, tree_rk, edge_n, edge_rk = 40, 1.0, 14, 1.0
    hedge_w, hedge_hk, grass = V.PLANTER_HEDGE_W, 1.0, False
    if kind == "rows3":
        rows, period = 3, 28
    elif kind == "fine":
        period, rad_k, tree_n, tree_rk, edge_n, edge_rk = 36, 0.75, 90, 0.65, 28, 0.75
    elif kind == "grass":
        hedge_w, hedge_hk, grass = 0.50, 0.85, True
    else:
        raise ValueError(kind)
    step = V.HALF_TILE * 2 / period  # タイル 1 辺に period 個（隣のタイルと並びがそろう）

    def geo(path, s, k, **_ignored):  # 本番の口 rows・period は無視する（この版は kind で決める）
        from mathutils import Vector
        from sheetlib.road_parts import MEDIAN_U, MEDIAN_W
        AVOID, DEAD_END = V.AVOID, V.DEAD_END
        key = (kind, tuple((round(p.x, 4), round(p.y, 4)) for p in path), s, round(k, 4),
               tuple((tuple((round(q.x, 3), round(q.y, 3)) for q in pp), round(h, 3)) for pp, h in AVOID), DEAD_END[0])
        if key in _GEO_CACHE:
            return _GEO_CACHE[key]
        uc = s * (MEDIAN_U + MEDIAN_W / 2) * k
        out = {t: [] for t in V.PLANTER_TAGS + ("grass",)}
        hw = hedge_w / 2
        dx, dy = V.PLANTER_SHADOW
        h = V.PLANTER_HEDGE_H * hedge_hk

        def normal(ang):
            return Vector((math.sin(ang), -math.cos(ang), 0))

        for i, (p, ang) in enumerate(V.along(path, step, step / 2)):
            n_ = normal(ang)
            c = Vector((p.x, p.y, 0)) + n_ * uc
            if V._usable(c.x + dx, c.y + dy):
                out["shadow"].append(V.box(c.x + dx, c.y + dy, 0.03, step + 0.02, V.PLANTER_HEDGE_W * 1.1, 0.04, rot=ang))
            if not V._usable(c.x, c.y):
                continue
            out["soil"].append(V.box(c.x, c.y, 0.04, step + 0.02, V.PLANTER_HEDGE_W, 0.08, rot=ang))
            if grass:
                # 草の層: 帯の全幅に低い板と、両脇に小さな房（低木の生け垣の外にのぞく）
                out["grass"].append(V.box(c.x, c.y, 0.10, step + 0.02, V.PLANTER_HEDGE_W + 0.12, 0.05, rot=ang))
                rg = random.Random(5000 + (i % period) * 13)
                for side in (-1, 1):
                    lat = uc + side * (V.PLANTER_HEDGE_W / 2 - 0.02) + rg.uniform(-0.04, 0.04)
                    cc = Vector((p.x, p.y, 0)) + n_ * lat
                    r = rg.uniform(0.09, 0.14)
                    out["grass"].append(V._blob_geo(cc.x, cc.y, 0.13, r, r, r * 0.8, rg.randrange(1 << 30), jitter=0.25))
            for row in range(rows):
                rnd = random.Random(1000 + (i % period) * 7 + row)
                off = (row / (rows - 1) - 0.5) * (hw * 0.8 if rows == 2 else hedge_w * 0.7)
                lat = uc + off + rnd.uniform(-0.05, 0.05)
                hh = h * rnd.uniform(0.75, 1.1)
                rad = step * rnd.uniform(0.62, 0.85) * rad_k
                cc = Vector((p.x, p.y, 0)) + n_ * lat
                for lvl in range(2):
                    shade = (-0.55 if lvl == 0 else 0.45) + rnd.uniform(-0.3, 0.3) + (0.15 if row == rows - 1 else 0.0)
                    col = V._clump_color(rnd, shade)
                    col = "dark" if col == "core" else col
                    out[f"hg_{col}"].append(V._blob_geo(cc.x, cc.y, hh * (0.32 if lvl == 0 else 0.68), rad, rad,
                                                        hh * (0.40 if lvl == 0 else 0.34), rnd.randrange(1 << 30)))

        sc = V.PLANTER_TREE_SCALE
        first = (V.HALF_TILE + 1.5) - V.PLANTER_TREE_PITCH / 2
        for j, (p, ang) in enumerate([] if DEAD_END[0] else V.along(path, V.PLANTER_TREE_PITCH, first)):
            n_ = normal(ang)
            base = Vector((p.x, p.y, 0)) + n_ * uc
            top = base - n_ * (s * V.PLANTER_TREE_LEAN * k)
            if not (V._usable(base.x, base.y) and V._usable(top.x, top.y)):
                continue
            seed = j % V.PLANTER_TREE_SEEDS
            th = 1.5 * sc
            out["bark"].append(V.box(base.x, base.y, 0.3 * sc, 0.46 * sc, 0.46 * sc, 0.6 * sc, rot=ang))
            out["bark"].append(V.box(base.x, base.y, th / 2 + 0.3 * sc, 0.30 * sc, 0.30 * sc, th, rot=ang))
            zc = th + 0.55 * sc
            rx, ry, rz = 1.15 * sc, 1.15 * sc, 0.95 * sc
            rnd = random.Random(7 + seed)
            out["rd_core"].append(V._blob_geo(top.x, top.y, zc, rx * 0.8, ry * 0.8, rz * 0.8, 7 + seed, jitter=0.12))
            for q in range(tree_n):
                u = rnd.uniform(-0.8, 1.0)
                th2 = rnd.uniform(0, 2 * math.pi)
                ss = math.sqrt(max(0.0, 1 - u * u))
                r = rnd.uniform(0.62, 1.0)
                px, py, pz = ss * math.cos(th2) * rx * r, ss * math.sin(th2) * ry * r, u * rz * r
                shade = max(-1.0, min(1.0, u * 0.75 - (px / rx) * 0.35 + (py / ry) * 0.2)) * (0.6 + 0.4 * r)
                col = V._clump_color(rnd, shade)
                rad = rnd.uniform(0.34, 0.52) * sc * tree_rk
                out[f"rd_{col}"].append(V._blob_geo(top.x + px, top.y + py, zc + pz, rad, rad, rad * 0.85, rnd.randrange(1 << 30)))
            for q in range(edge_n):
                th2 = rnd.uniform(0, 2 * math.pi)
                u = rnd.uniform(-0.7, 0.9)
                ss = math.sqrt(1 - u * u)
                col = V._clump_color(rnd, u * 0.7)
                rad = rnd.uniform(0.16, 0.26) * sc * edge_rk
                out[f"rd_{col}"].append(V._blob_geo(top.x + ss * math.cos(th2) * 1.3 * sc, top.y + ss * math.sin(th2) * 1.3 * sc,
                                                    zc + u * 1.05 * sc, rad, rad, rad, rnd.randrange(1 << 30), jitter=0.2))
            out["shadow"].append(V._disc_geo(base.x + dx * 1.3, base.y + dy * 1.3, 0.01, 0.05, 1.3 * sc, 0.9 * sc))
        res = {t: V.merge(g) for t, g in out.items() if g}
        _GEO_CACHE.clear()
        _GEO_CACHE[key] = res
        return res
    return geo


def _apply_planter(R, n, kind):
    V = sys.modules["sheetlib.vegetation"]
    SL = sys.modules["sheetlib.sheetlib"]
    V.planter_geo = _planter_geo_factory(V, kind)  # road_parts._planter_shape は _veg.planter_geo を描くときに引く
    if kind == "grass":
        grass_m = lambda: R.noisy_material(f"r{n}_planter_grass", (0.05, 0.16, 0.025), (0.20, 0.42, 0.07), scale=60.0, rough=0.9,
                                           ramp=(0.40, 0.60))
        tmpl = {p.name: p for p in SL.ROAD_PARTS}
        extra = []
        for side in ("L", "R"):
            s = -1 if side == "L" else 1
            base = tmpl[f"median_pl_soil{side}"]
            extra.append(replace(base, name=f"median_pl_grass{side}", material=grass_m,
                                 shape=(lambda s_: lambda path, k: V.planter_geo(path, s_, k).get("grass"))(s)))
        SL.ROAD_PARTS = SL.ROAD_PARTS + tuple(extra)


# ---------------------------------------------------------------- 6・7 道路の電柱

def _apply_wire(R, cfg):
    SW = sys.modules["sheetlib.sidewalk"]
    if "xs" in cfg:
        SW.POLE_WIRE_X = tuple(cfg["xs"])  # _pole_parts・roadpole._diag_parts が描くときに引く
    if cfg.get("thin"):
        SLm = sys.modules["sheetlib.sheetlib"]
        orig = R.road_pole_sheet

        def sheet(name, variant, *a, **kw):
            orig(name, variant, *a, **kw)
            SW.sidewalk_thin_wires(os.path.join(SLm.SRC, name + ".png"))
        R.road_pole_sheet = sheet  # render.SHEETS の lambda は R.road_pole_sheet を描くときに引く


_INSULATOR = (0.16, 0.22)  # 碍子の太さ・高さ


def _apply_pole(R, n, kind):
    SW = sys.modules["sheetlib.sidewalk"]
    RP = sys.modules["sheetlib.roadpole"]
    if kind == "wood":
        # 木の柱: 焦げ茶（クレオソートを塗った木）。縦に伸ばした細かいまだらで木目
        SW._M_SW_POLE = lambda: _wood_material(n)
        return
    if kind != "arm":
        raise ValueError(kind)
    L, T, AH = SW.POLE_ARM
    SW.POLE_ARM = (L, 0.24, 0.26)
    ins_m = (f"r{n}_insulator", (0.82, 0.82, 0.80), 0.4, 0.0)
    orig_level = SW._pole_parts
    orig_diag = RP._diag_parts

    def ins_box(x, y, z):
        w, hgt = _INSULATOR
        return SW.mesh_object("pole_insulator", *SW.box(x, y, z + hgt / 2, w, w, hgt), SW.make_material(ins_m, "pole_insulator"))

    def level(exits, slope, variant):
        obs = orig_level(exits, None, variant)
        ox, oy = SW.pole_shift(variant)
        z0 = SW.SIDEWALK_H + SW.PAVING_TH
        za = z0 + SW.POLE_H - SW.POLE_ARM_DOWN
        ztop = za + SW.POLE_ARM[2] / 2 - 0.02
        ns = any(d in exits for d in "ns")
        ew = any(d in exits for d in "ew")
        new = []
        if ns or not ew:
            new += [ins_box(ox + w, oy, ztop) for w in SW.POLE_WIRE_X]
        if ew:
            new += [ins_box(ox, oy + w, ztop) for w in SW.POLE_WIRE_X]
        if slope:
            for ob in obs + new:
                SW.apply_slope(ob, slope)
        return obs + new

    def diag(exits, back, variant):
        from mathutils import Vector
        orig_diag(exits, back, variant)
        a, b = exits
        mid = Vector((RP._MID[a][0] + RP._MID[b][0], RP._MID[a][1] + RP._MID[b][1])) * (RP.TILE / 4)
        out = Vector(back).normalized() * (1 if variant == "back" else -1)
        if out.dot(mid) <= 0:  # 柱の無いセル
            return
        pos = mid + out * (abs(SW.pole_shift("back")[0]) / math.sqrt(2))
        u = Vector((RP._MID[b][0] - RP._MID[a][0], RP._MID[b][1] - RP._MID[a][1])).normalized()
        if u.x < 0:
            u = -u
        across = Vector((u.y, -u.x)) if u.y > 0 else Vector((-u.y, u.x))
        za = SW.POLE_H - SW.POLE_ARM_DOWN
        for w in SW.POLE_WIRE_X:
            q = pos + across * (w / math.sqrt(2))
            ins_box(q.x, q.y, za + SW.POLE_ARM[2] / 2 - 0.02)

    SW._pole_parts = level
    RP._diag_parts = diag


def _wood_material(n):
    import bpy
    name = f"r{n}_pole_wood"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, Lk = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 0.12)  # 縦に伸ばす（木目）
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 30.0
    noise.inputs["Detail"].default_value = 2.0
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = (0.035, 0.022, 0.013, 1)
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = (0.11, 0.070, 0.040, 1)
    Lk.new(tc.outputs["Object"], mp.inputs["Vector"])
    Lk.new(mp.outputs["Vector"], noise.inputs["Vector"])
    Lk.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    Lk.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


# ---------------------------------------------------------------- 8 標識の板

def _apply_sign(kind):
    G = _mod("sheetlib.roadsign3d")
    rs = G.rs
    if kind == "rim":
        G.FACE = 0.70  # 最高速度の白地の半径（残りが赤い縁。0.16 → 0.30）

        def stop(fr, d):
            h = d * G.PX
            w = h * 1.1
            tri = lambda k, oy: [(-w / 2 * k, h / 2 * k + oy), (w / 2 * k, h / 2 * k + oy), (0, -h / 2 * k + oy)]
            G._back(fr, tri(1, 0))
            G._prism("edge", fr, tri(1, 0), 0.0, 0.10, G._mat("sg_white", rs._WHITE))
            G._prism("red", fr, tri(0.58, h * 0.10), 0.10, 0.13, G._mat("sg_red", rs._RED))  # 白い縁を太く（0.72 → 0.58）
            G._prism("bar", fr, [(-w * 0.15, h * 0.12), (w * 0.15, h * 0.12), (w * 0.15, h * 0.20), (-w * 0.15, h * 0.20)], 0.13, 0.16,
                     G._mat("sg_white", rs._WHITE))

        def one_way(fr, d):
            h = d * G.PX
            w = h * 0.64
            rect = lambda k: [(-w / 2 * k, -h / 2 * k), (w / 2 * k, -h / 2 * k), (w / 2 * k, h / 2 * k), (-w / 2 * k, h / 2 * k)]
            G._back(fr, rect(1))
            G._prism("rim", fr, rect(1), 0.0, 0.10, G._mat("sg_white", rs._WHITE))  # 白い縁（実物の 326 の B も白い縁）
            G._prism("plate", fr, [(-w / 2 + h * 0.08, -h / 2 + h * 0.08), (w / 2 - h * 0.08, -h / 2 + h * 0.08),
                                   (w / 2 - h * 0.08, h / 2 - h * 0.08), (-w / 2 + h * 0.08, h / 2 - h * 0.08)], 0.10, 0.12,
                     G._mat("sg_blue", rs._BLUE))
            s = w * 0.12
            arrow = [(-s, -h * 0.33), (s, -h * 0.33), (s, h * 0.08), (w * 0.27, h * 0.08), (0, h * 0.34), (-w * 0.27, h * 0.08), (-s, h * 0.08)]
            G._prism("arrow", fr, arrow, 0.12, 0.15, G._mat("sg_white", rs._WHITE))
        G.plate_stop, G.plate_one_way = stop, one_way
    elif kind == "glyph":
        G.TEXT = 1.30  # 数字の高さ（円の半径に対する比。1.05 → 1.30）

        def min_(fr, text, d):
            r = d / 2 * G.PX
            G._back(fr, G._circle(r))
            G._disc("disc", fr, r, 0.0, 0.10, G._mat("sg_blue", rs._BLUE))
            G._text("txt", fr, text, r * G.TEXT, 0.10, G._mat("sg_white", rs._WHITE), cy=r * 0.14)
            G._prism("bar", fr, [(-r * 0.55, -r * 0.62), (r * 0.55, -r * 0.62), (r * 0.55, -r * 0.42), (-r * 0.55, -r * 0.42)], 0.10, 0.13,
                     G._mat("sg_white", rs._WHITE))

        def stop(fr, d):
            h = d * G.PX
            w = h * 1.1
            tri = lambda k, oy: [(-w / 2 * k, h / 2 * k + oy), (w / 2 * k, h / 2 * k + oy), (0, -h / 2 * k + oy)]
            G._back(fr, tri(1, 0))
            G._prism("edge", fr, tri(1, 0), 0.0, 0.10, G._mat("sg_white", rs._WHITE))
            G._prism("red", fr, tri(0.72, h * 0.07), 0.10, 0.13, G._mat("sg_red", rs._RED))
            G._prism("bar", fr, [(-w * 0.25, h * 0.04), (w * 0.25, h * 0.04), (w * 0.25, h * 0.22), (-w * 0.25, h * 0.22)], 0.13, 0.16,
                     G._mat("sg_white", rs._WHITE))  # 白い帯を大きく（幅 0.36 → 0.50・高さ 0.10 → 0.18）

        def one_way(fr, d):
            h = d * G.PX
            w = h * 0.64
            rect = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
            G._back(fr, rect)
            G._prism("plate", fr, rect, 0.0, 0.10, G._mat("sg_blue", rs._BLUE))
            s = w * 0.20  # 軸を太く（0.14 → 0.20）
            arrow = [(-s, -h * 0.40), (s, -h * 0.40), (s, h * 0.06), (w * 0.44, h * 0.06), (0, h * 0.43), (-w * 0.44, h * 0.06), (-s, h * 0.06)]
            G._prism("arrow", fr, arrow, 0.10, 0.13, G._mat("sg_white", rs._WHITE))
        G.plate_min, G.plate_stop, G.plate_one_way = min_, stop, one_way
    else:
        raise ValueError(kind)


# ---------------------------------------------------------------- 入口

def apply(cfg, n, R, render):
    unknown = set(cfg) - {"curb", "cap", "planter", "wire", "pole", "sign"}
    assert not unknown, f"roadside の apply が知らない鍵: {sorted(unknown)}"
    if "curb" in cfg:
        m = _curb_material(R, render, n, cfg["curb"])
        for k in _divider_profiles(R):
            prof = R.ROAD_PROFILES[k]
            prof["mat_skin"] = dict(prof.get("mat_skin") or {}, median_curb=m)  # 壁・基盤と共有の辞書は変えない（新しい辞書を入れる）
    if "cap" in cfg:
        _apply_cap(n, cfg["cap"])
    if "planter" in cfg:
        _apply_planter(R, n, cfg["planter"])
    if "wire" in cfg:
        _apply_wire(R, cfg["wire"])
    if "pole" in cfg:
        _apply_pole(R, n, cfg["pole"])
    if "sign" in cfg:
        _apply_sign(cfg["sign"])
