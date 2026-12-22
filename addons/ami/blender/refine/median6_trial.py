"""6 車線の中央分離帯に植える way-object の見本を描く（#1091。見本だけ。本番の render.py・dat には入れていない）。

使い方（addons/ami で。先に render_slots.py で枠の空きを見る）:
    & $env:SHEET_BLENDER -b --factory-startup --python-exit-code 1 --python blender/refine/median6_trial.py
出力: work/1091/src/ami_trial6_<a|b|c>_<x|y>.png と .dat。組むのは makeobj pak256（build.py の PAKSET と同じ）。ingame/median6_trial.py が組んで撮る。

案: a 低い生け垣 / b 低い生け垣と丸い広葉樹 / c 土の帯と丸い広葉樹（並木）。
端の絵（image[n/s/e/w]。way-object の線がそこで終わるタイル）: x 全幅のまま終わる（右折車線の区画の手前で止める）/ y 腕の 2 マス目の分離帯の先すぼまりに沿う。
座標は路面表示の腕（sheetlib の marking.py の _arm6_second）と同じで、u が交差点へ向かう向き、v がその左（左側通行で入る側）。
分離帯の寸法も同じ（半幅 1.685、コンクリの縁 0.4、2 マス目は u = -5 から -1 で入る側の縁が v = 0 へ寄る）。
低い物（土・生け垣・影・幹の下）は奥の絵（車の下）、樹冠と幹の上は手前の絵（車の上）に分ける。
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # addons/ami
sys.path[:0] = [os.path.join(HERE, "..", "..", "tools", "blender"), os.path.join(HERE, "blender")]
import sheetlib as R  # noqa: E402
from mathutils import Vector  # noqa: E402
from sheetlib import cells as C  # noqa: E402
from sheetlib import core  # noqa: E402
from sheetlib import sheetlib as S  # noqa: E402
from sheetlib import vegetation as V  # noqa: E402

OUT = os.path.join(HERE, "work", "1091", "src")
HALF = 5.0
CURB = R.MARKING_W6_CURB if hasattr(R, "MARKING_W6_CURB") else 1.685
CURB_W = 0.4
TAPER_END = -1.0         # 導流帯の三角の先（marking.py の MARKING_W4_TRI_U）
GRASS = CURB - CURB_W    # 芝の半幅 1.285
Z0 = 0.05                # 芝の上面
PERIOD = 26              # 房の数（タイル 1 辺）
STEP = 2 * HALF / PERIOD
HEDGE_H = 0.50           # 生け垣の高さ（今の植栽の 0.62 だと、奥の側のコンクリの縁が全部隠れた）
HEDGE_INSET = 0.40       # 生け垣の帯の縁を、芝の縁から内へ入れる量
END_GAP = 0.7            # 端の絵で、植栽の先を辺から内へ引く量
TREE_AT = {"b": (0.0,), "c": (-2.5, 2.5)}  # タイルの中の木の位置（c は今の植栽と同じ 2 本。b は奥の車が隠れすぎないよう 1 本）
TREE_SCALE = {"b": 1.0, "c": 1.12}
SPLIT_Z = 1.3            # 幹をこの高さで奥の絵と手前の絵に分ける
SHADOW = (0.9, -0.7)
RISE = 48

SOILS = {"soil": lambda: core.noisy_material("trial6_soil", (0.085, 0.055, 0.032), (0.17, 0.115, 0.07), scale=60.0, rough=1.0),
         "soil_dark": lambda: core.noisy_material("trial6_soil_dark", (0.040, 0.026, 0.016), (0.075, 0.050, 0.032), scale=60.0, rough=1.0)}

PLANS = "abc"
ENDS = "xy"
# (行, 列) → (軸, 交差点へ向かう向き)。向き 0 は直線。軸 ew は t = x・w = y、ns は t = y・w = -x（どちらも w は t の左）
CELLS = {(0, 2): ("ns", 0), (0, 3): ("ew", 0), (0, 5): ("ns", 1), (0, 6): ("ew", 1), (0, 7): ("ns", -1), (0, 8): ("ew", -1)}
KEYS = {(0, 2): "[ns]", (0, 3): "[ew]", (0, 5): "[s]", (0, 6): "[w]", (0, 7): "[n]", (0, 8): "[e]"}
FRONT = 4


def band(u, end, inset):
    """位置 u での植える帯の (v の下, v の上)。端 y は 2 マス目の分離帯の先すぼまりに沿う"""
    lo, hi = -GRASS + inset, GRASS - inset
    if end == "y":
        k = min(1.0, max(0.0, (u + HALF) / (TAPER_END + HALF)))
        hi = (CURB * (1 - k) - CURB_W - inset * (1 - 0.5 * k)) if k else hi
        lo = -CURB + CURB_W + inset * (1 - 0.5 * k)
    return lo, hi


def world(axis, t, w):
    return (t, w) if axis == "ew" else (-w, t)


def parts(plan, axis, sgn, end):
    """奥の絵・手前の絵の {材質のタグ: 形}"""
    back, front = ({t: [] for t in V.PLANTER_TAGS + ("soil_dark",)} for _ in range(2))
    s = sgn or 1
    end = end if sgn else None
    last = HALF - END_GAP if sgn else HALF + 1.0

    def put(t, w):  # 直線の並びの (t, w) を、端の絵では帯の中へ写す。置かないなら None
        u, v = s * t, s * w
        if u > last:
            return None
        lo0, hi0 = band(0, None, 0.0)
        lo, hi = band(u, end, 0.0)
        return t, s * (lo + (v - lo0) / (hi0 - lo0) * (hi - lo)), (hi - lo) / (hi0 - lo0)

    hedge = plan in "ab"
    rot = 0.0 if axis == "ew" else math.pi / 2
    sx, sy = SHADOW
    n = 5
    for i in range(-3, PERIOD + 3):
        t = -HALF + (i + 0.5) * STEP
        lo, hi = band(s * t, end, HEDGE_INSET + 0.12 if hedge else 0.25)
        if s * t <= last:
            mid, wid = s * (lo + hi) / 2, hi - lo
            x, y = world(axis, t, mid)
            back["soil"].append(core.box(x, y, Z0 + 0.03, STEP + 0.02, wid, 0.06, rot=rot))
            if hedge:
                back["shadow"].append(core.box(x + sx * 0.3, y + sy * 0.3, 0.02, STEP + 0.02, wid, 0.04, rot=rot))
        if not hedge:
            continue
        rnd0 = random.Random(4000 + i % PERIOD)
        for row in range(n):
            rnd = random.Random(rnd0.randrange(1 << 30))
            w = (row / (n - 1) - 0.5) * 2 * (GRASS - HEDGE_INSET - 0.24) + rnd.uniform(-0.05, 0.05)
            hh = HEDGE_H * rnd.uniform(0.78, 1.08)
            rad = STEP * rnd.uniform(0.66, 0.88)
            tt = t + rnd.uniform(-0.12, 0.12)
            shades = [(-0.55 if lvl == 0 else 0.45) + rnd.uniform(-0.3, 0.3) for lvl in range(2)]
            cols = [V._clump_color(rnd, sh) for sh in shades]
            seeds = [rnd.randrange(1 << 30) for _ in range(2)]
            at = put(tt, w)
            if at is None:
                continue
            tt, w, k = at
            if k < 0.75 and row % 2 and k < 0.5:  # 細い所は列を減らす
                continue
            x, y = world(axis, tt, w)
            for lvl in range(2):
                col = "dark" if cols[lvl] == "core" else cols[lvl]
                back[f"hg_{col}"].append(V._blob_geo(x, y, Z0 + hh * (0.32 if lvl == 0 else 0.68), rad, rad, hh * (0.40 if lvl == 0 else 0.34), seeds[lvl]))
    if plan in "bc" and end != "y":  # 先すぼまりのタイルには立てない（樹冠が導流帯の三角と右折車線に被った）
        for j, t in enumerate(TREE_AT[plan]):
            sc = TREE_SCALE[plan]
            tree(back, front, *world(axis, t, 0.0), sc, j)
            if plan == "c":  # 木の影は土の帯の中だけに、土の暗い色で描く（半透明の影は下の土も消し、芝・雪が透けて丸く抜けた）
                cx, cy = world(axis, t + (0.35 if axis == "ew" else -0.35), -0.3)
                r = (1.15 * sc, 0.62 * sc) if axis == "ew" else (0.62 * sc, 1.15 * sc)
                back["soil_dark"].append(V._disc_geo(cx, cy, 0.10, 0.125, *r))
    return back, front


def tree(back, front, x, y, sc, seed):
    """丸い広葉樹（vegetation.planter_geo の木と同じ作り。樹冠を道の側へ寄せず、幹の真上に置く）"""
    th = 1.75 * sc
    back["bark"].append(core.box(x, y, Z0 + 0.3 * sc, 0.46 * sc, 0.46 * sc, 0.6 * sc))
    top = Z0 + th + 0.3 * sc
    back["bark"].append(core.box(x, y, (Z0 + SPLIT_Z) / 2, 0.30 * sc, 0.30 * sc, SPLIT_Z - Z0))
    front["bark"].append(core.box(x, y, (SPLIT_Z + top) / 2, 0.30 * sc, 0.30 * sc, top - SPLIT_Z))
    zc = Z0 + th + 0.75 * sc
    rx, rz = 1.15 * sc, 0.95 * sc
    rnd = random.Random(7 + seed)
    front["rd_core"].append(V._blob_geo(x, y, zc, rx * 0.8, rx * 0.8, rz * 0.8, 7 + seed, jitter=0.12))
    for q in range(54):
        rim = q >= 40
        u = rnd.uniform(-0.7, 0.9) if rim else rnd.uniform(-0.8, 1.0)
        a = rnd.uniform(0, 2 * math.pi)
        ss = math.sqrt(max(0.0, 1 - u * u))
        r = 1.1 if rim else rnd.uniform(0.62, 1.0)
        px, py, pz = ss * math.cos(a) * rx * r, ss * math.sin(a) * rx * r, u * rz * r
        shade = max(-1.0, min(1.0, u * 0.75 - (px / rx) * 0.35 + (py / rx) * 0.2)) * (0.6 + 0.4 * r)
        col = V._clump_color(rnd, shade)
        rad = (rnd.uniform(0.16, 0.26) if rim else rnd.uniform(0.34, 0.50)) * sc
        front[f"rd_{col}"].append(V._blob_geo(x + px, y + py, zc + pz, rad, rad, rad * (1 if rim else 0.85), rnd.randrange(1 << 30)))


def cell(name, group):
    core.clear_models()
    group = {t: g for t, g in group.items() if g}
    if not group:
        return None
    for tag, geo in group.items():
        core.mesh_object(f"veg_{tag}", *core.merge(geo), SOILS[tag]() if tag in SOILS else V.planter_material(tag)())
    path = C.render_cell(name)
    im = C.load_rgba8(path).copy()
    C.cut_alpha(im, 128)
    C.save_rgba(path, im)
    C.save_own_mask(path[:-4] + "_own.png", C.spread_rows(C._ground_mask(None, None, C.ROAD_CY), up=RISE))
    return path


def draw(plan, end):
    name = f"ami_trial6_{plan}_{end}"
    core.set_anchor(C.ROAD_CY)
    cells = {}
    for (r, c), (axis, sgn) in CELLS.items():
        for dr, group in zip((0, FRONT), parts(plan, axis, sgn, end)):
            path = cell(f"{name}_{r + dr}_{c}", group)
            if path:
                cells[(r + dr, c)] = path
    cells[(0, 1)] = cells[(0, 0)] = cells[(0, 3)]
    C.make_sheet(cells, 2 * FRONT, 10, os.path.join(OUT, name + ".png"))
    off = "-64,-32"
    out = ["obj=way-object", f"name={name}", "copyright=128Na", "waytype=road", "own_waytype=road", "cost=3600", "maintenance=70", "topspeed=1030",
           "intro_year=1900", "intro_month=1", f"icon=> {name}.0.0", f"cursor={name}.0.1,{off}"]
    for rc, key in KEYS.items():
        for side, dr in (("back", 0), ("front", FRONT)):
            r, c = rc[0] + dr, rc[1]
            out.append(f"{side}image{key}=" + (f"{name}.{r}.{c},{off}" if (r, c) in cells else "-"))
    with open(os.path.join(OUT, name + ".dat"), "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(S.WORK, exist_ok=True)
    core.setup_scene()
    for p in PLANS:
        for e in ENDS:
            draw(p, e)
    print("[median6] done")
