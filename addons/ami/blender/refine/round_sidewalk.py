"""精細化のラウンド（#874）の、歩道まわりの物の描き分け。blender/refine/round.py が AMI_FAMILY=sidewalk のときに読む。

対象（round.py の FAMILIES の sidewalk）: 歩道の種類・高架の歩道（ami_sidewalk_<舗装>・ami_sidewalk_elev）、生け垣（ami_sidewalk_hedge_*）、
街路樹（ami_sidewalk_tree_*）、電柱（ami_sidewalk_pole_*）、歩道の柵と柵つきの電柱（ami_wall_sidewalk_*）。ami_sidewalk 本体は入れない。
土台は今の本番（render.py と tools/blender/sheetlib の sidewalk.py・vegetation.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の設定に cfg を重ねる。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は歩道系だけなので、ここで差し替えても #874 の外の物
（道路の電柱 ami_road_pole_*、中央分離帯の植栽 ami_wall_road_*_planter、ami_sidewalk 本体）の絵は変わらない。

葉を足すときの注意（2026-12-19、第 1 段の下調べ）:
- モジュールは sys.modules["sheetlib.sidewalk"]・sys.modules["sheetlib.vegetation"] から引く。`import sheetlib.sidewalk` などは、
  sheetlib/__init__.py が名前を写して出すので、モジュールでなく同じ名前の物を返すことがある（docs/reference/way-addon.md の 8.2.4）
- R.HEDGE_H・R.POLE_H のような R の名前を書き換えても効かない（__init__.py が import のときに写した値。描く関数は自分のモジュールの名前を引く）。
  sidewalk.py が road_parts・wall_parts から `from … import` で取った値（CURB_W・SIDEWALK_H・_M_CURB・_M_BASE など）も写しなので、
  road_parts 側を書き換えても sidewalk.py には効かない。sidewalk モジュールの名前を書き換える
- 関数の引数の既定値は定義のときに決まる（_fence_cell の rise=FENCE_RISE、sidewalk_tree_sheet の count など）。値を替えるなら呼ぶ側の関数を包む
- 写実性の段階 detail=3 は sidewalk.py の _hedge_edge・_tree_edge に直書き。生け垣・木の作りを替えるなら、
  vegetation の hedge_parts・tree_parts（と SPECIES の項目）を包む・差し替える
- 材質は名前で使い回される（core の material・noisy_material は同じ名前の材質があればそれを返す）。色・模様を替える材質は、
  f"r{n}_..." のような新しい名前で作る（round_wave3.py と同じ）
- 本番に入れる段では巻き添えが出る: vegetation の _leaf_mat・_clump_color・_HEDGE・_LEAF・_M_SOIL・SHADOW_RGB（影）・樹皮の材質 veg_bark は
  中央分離帯の植栽（planter_geo・planter_material。road_parts.py 297〜308 行）と共有。電柱の部品（_pole_parts・pole_shift・POLE_*・_M_SW_POLE*・
  FENCE_ALPHA・_own・_jobs・SIDEWALK_H・PAVING_TH）は道路の電柱（roadpole.py。_pole_parts は 95 行）が使う。本番に入れるときは引数・別の名前で分けるか、巻き添えを決めてから直す
- 舗装の種類の材質は render.SIDEWALK_PAVINGS（dict）の値。ami_sidewalk 本体の SIDEWALK_PAVING は替えない

ラウンド 1（2026-12-19。記録は docs/records/2026-12-19_ami-sidewalk-refine-round1.md）の葉。鍵は葉ごとに a・b の 2 案（1arm2 は 1 案）:
    crown: 街路樹の樹冠を 1 つの殻から k 個の塊に分ける（塊の間に隙間、明暗の幅を広げる、幹を明るい灰に）。値は (k, 縦の半径の倍率, ずらし, 横の半径の倍率)
    pit: 街路樹の根元に植樹ます（約 10px 角の縁石の枠）を足し、樹冠を lift だけ上げて幹を見せる。値は (中身 "soil"|"grate", lift)
    trim: 生け垣を丸い房の帯から、刈り込んだ箱（平らな上面）に替える。値は植え込みの縁石を付けるか（真偽）
    wire: 電線を画面で 1px にする（列ごとに線の中ほどの 1 画素だけ残す）。値は不透明度（255 = 不透明、それ未満は半透明）
    arm2: 低圧の 2 段目の腕金と電線 2 本を足す
    mix: 舗装（brick・tile）の敷石の一部を別の濃さの色にする。値は混ぜる割合、または (割合, 色差の倍率)
ゲームの画面で見た欠点の直し（2026-12-19。ラウンド 1 の版だけに入れる）:
    hang: 樹冠のいちばん下の塊の下端の房を中へ寄せて上げ、房の色 core を dark に読み替える（crown と一緒に使う）
    shadow: 種 → 倍率。街路樹の影の楕円の半径とずれを縮める（sidewalk._tree_edge を差し替える。本番の TREE_SHADOW_R は変えない）
"""
import math
import sys

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
    # 1 回目（塊の縦の半径 h/k×0.55・ずらし 0.42・横の半径 0.70/0.60・幹の太さ 1 倍）は塊が離れすぎて玉を串に刺した形（盆栽）になった。
    # 2 回目（今の値）: 塊を重ねて 1 つの不ぞろいな輪郭にし、幹を細くする。値は (k, 縦の半径の倍率, ずらし, 横の半径の倍率)
    "1crowna": {"crown": (3, 0.85, 0.28, 0.85)},
    "1crownb": {"crown": (5, 0.95, 0.30, 0.78)},
    "1pita": {"pit": ("soil", 0.6)},
    "1pitb": {"pit": ("grate", 0.6)},
    "1trima": {"trim": False},
    "1trimb": {"trim": True},
    "1wirea": {"wire": 255},
    "1wireb": {"wire": 150},
    "1arm2": {"arm2": True},
    "1mixa": {"mix": 0.1},
    "1mixb": {"mix": 0.2},
    # 舗装の混ぜの色差の試し（ゲームの広場でタイルごとの繰り返しが斜めの列に見えたので。値は (割合, 色差の倍率)）
    "1mixc": {"mix": (0.1, 0.5)},
    "1mixd": {"mix": (0.1, 0.35)},
    # ラウンド 1: 採った葉（樹冠 3 塊・電線 1px 不透明・舗装に 1 割の別の色）。植樹ます・刈り込み・2 段目の腕金は採らない（記録）
    # 樹冠は 1crowna の塊を、ずらしを 0.15 に減らし、房の高さの樹冠の半径に合わせて細らせる（5 つ目の値。円すい形の種の先を残す）
    # ゲームで見た欠点の直し（2026-12-19）: hang（下端に垂れる房と core の色の房を出さない）・shadow（影を樹冠の幅に合わせて縮める）・
    # mix の色差を 0.7 倍に（タイルごとの繰り返しを目立たなくする。0.5 倍・0.35 倍は混ぜがほぼ見えなくなった）
    "1": {"crown": (3, 0.85, 0.15, 0.85, True), "hang": True, "shadow": {"ginkgo": 0.55, "sweetgum": 0.65, "dogwood": 0.66},
          "wire": 255, "mix": (0.1, 0.7)},
}

# ---------------------------------------------------------------- 樹冠（crown）・植樹ます（pit）

# 塊の置き方: 塊 j の高さ（樹冠の下端からの割合 u）と、軸からずらす向き（度。0 = +x）。ずらす量は樹冠の半径 × 0.42
_MASSES = {
    3: [(0.22, 200.0), (0.50, 20.0), (0.80, 120.0)],
    5: [(0.14, 250.0), (0.32, 40.0), (0.50, 160.0), (0.68, 300.0), (0.86, 90.0)],
}
_PALE_BARK = ((0.10, 0.095, 0.085), (0.50, 0.48, 0.44))  # 明るい灰の幹（手本の pak128 の木の白い幹）
_HANG_UU = -0.6    # hang: いちばん下の塊で、これより下（塊の縦の半径に対する割合）の房は、この高さまで上げる
_HANG_PULL = 0.6   # hang: 上げる房の、塊の中心からの横のずれに掛ける倍率（中へ寄せる）
_HANG_CORE = 0.55  # hang: いちばん下の芯の縦の半径（塊の縦の半径に対する割合。上げた下端より芯が下に出ないように）


def _contrast(pal):
    """明暗の幅を広げた葉の色（明るい側を明るく、暗い側を暗く）"""
    k = {"yellow": 1.45, "light": 1.4, "mid": 1.05, "dark": 0.75, "core": 0.5}
    return {c: tuple(min(1.0, v * k[c]) for v in rgb) for c, rgb in pal.items()}


def _crown_species(V, R, n, crown, lift, hang=False):
    """vegetation._species_parts の代わり: 幹と、k 個の塊に分けた樹冠。
    hang なら、いちばん下の塊の下端（uu < _HANG_UU）の房を中へ寄せて上げ、房の色の core を dark に読み替え、いちばん下の芯を縮める
    （ゲームの画面で、樹冠の左下に core の色の房が 1 つ垂れて、幹の脇に浮いた黒い塊に見えた。2026-12-19）。
    乱数の引く回数は変えない（変えると樹冠の房が全部並び替わる）"""
    def parts(obs, style, cx, cy, z0, scale, detail, trunk):
        import random
        k, kz, koff, kr, *rest = crown
        taper = bool(rest and rest[0])
        sp = V.SPECIES[style]
        sc = scale
        bark = V.make_material(lambda: R.noisy_material(f"r{n}_bark", *_PALE_BARK, scale=60.0, rough=0.95, ramp=(0.35, 0.65)), f"r{n}_bark")
        th, tw = sp["trunk_h"] * sc + lift, sp["trunk_w"] * sc * 0.75
        h, prof = sp["h"] * sc, sp["profile"]
        pal = _contrast(sp["pal"])
        zb = z0 + th - 0.1 * sc
        obs.append(V.mesh_object("veg_trunk", *V.box(cx, cy, z0 + 0.3 * sc, tw * 1.25, tw * 1.25, 0.5 * sc), bark))
        # 幹は樹冠の中ほどまで（塊の隙間から見える）
        tt = th + h * 0.45
        obs.append(V.mesh_object("veg_trunk", *V.box(cx, cy, z0 + tt / 2 + 0.3 * sc, tw, tw, tt), bark))
        seed = {"ginkgo": 31, "sweetgum": 47, "dogwood": 59}[style] + 1000
        rnd = random.Random(seed)
        per = max(20, sp["count"] // k)
        for j, (u0, ang) in enumerate(_MASSES[k]):
            Rm = prof(u0) * sc
            a = math.radians(ang)
            mx, my = cx + math.cos(a) * Rm * koff, cy + math.sin(a) * Rm * koff
            mz = zb + h * u0
            rr = Rm * kr  # 塊の横の半径
            rz = h / k * kz  # 塊の縦の半径（隣の塊との間に小さな隙間）
            # 芯は「dark」の色（「core」だと塊の隙間から黒い穴に見えた。2026-12-19、ラウンド 1 の通しの絵のモミジバフウの上の塊）
            core_z = rz * (_HANG_CORE if hang and j == 0 else 0.75)
            obs.append(V._blob("veg_core", mx, my, mz, rr * 0.75, rr * 0.75, core_z, V._leaf_mat(f"r{n}{style}_dark", pal["dark"]), seed + j))
            for i in range(per):
                uu = rnd.uniform(-0.75, 1.0)
                t2 = rnd.uniform(0, 2 * math.pi)
                s = math.sqrt(max(0.0, 1 - uu * uu))
                r = rnd.uniform(0.6, 1.0)
                px, py, pz = s * math.cos(t2) * rr * r, s * math.sin(t2) * rr * r, uu * rz * r
                px0, py0 = px, py  # 細らせる前の位置（hang で寄せ直すとき用）
                if taper:  # 房の高さでの樹冠の半径に合わせて塊を細らせる（円すい形の種の先を残す）
                    f = max(0.3, min(1.5, prof(min(1.0, u0 + pz / h)) / max(prof(u0), 0.05)))
                    px, py = px * f, py * f
                gx = (mx + px - cx) / max(prof(0.5) * sc, 0.1)  # 樹冠全体の中での位置（-1〜1 ほど）
                gy = (my + py - cy) / max(prof(0.5) * sc, 0.1)
                shade = uu * 0.7 + (u0 - 0.5) * 0.6 - gx * 0.6 + gy * 0.35  # 塊の上・樹冠の上・左（西）・奥（北）が明るい
                shade = max(-1.0, min(1.0, shade)) * (0.6 + 0.4 * r)
                col = V._clump_color(rnd, shade)
                rad = rnd.uniform(sp["rmin"], sp["rmax"]) * sc * 1.1
                if hang:
                    # 色と大きさは元の位置で決めてから（_clump_color は色の枝で乱数を引く回数が変わるので、位置を先に変えると以降の房が並び替わる）、
                    # いちばん下の塊の下端の房は、塊の中心の方へ寄せて下端の高さまで上げる（樹冠の下に垂れて浮かないように。消すと樹冠の下の方に透けた穴があいた）
                    if j == 0 and uu < _HANG_UU:
                        px, py, pz = px0 * _HANG_PULL, py0 * _HANG_PULL, _HANG_UU * rz * r
                        if taper:
                            f = max(0.3, min(1.5, prof(min(1.0, u0 + pz / h)) / max(prof(u0), 0.05)))
                            px, py = px * f, py * f
                    if col == "core":
                        col = "dark"
                obs.append(V._blob("veg_clump", mx + px, my + py, mz + pz, rad, rad, rad * 0.85,
                                   V._leaf_mat(f"r{n}{style}_{col}", pal[col]), seed + 10 + j * 400 + i, jitter=0.25, sub=1))
            for i in range(sp["flowers"] // k):  # ハナミズキの白い花
                uu = rnd.uniform(-0.2, 1.0)
                t2 = rnd.uniform(0, 2 * math.pi)
                s = math.sqrt(max(0.0, 1 - uu * uu))
                rad = rnd.uniform(*sp.get("flower_r", (0.22, 0.32))) * sc
                obs.append(V._blob("veg_flower", mx + s * math.cos(t2) * rr, my + s * math.sin(t2) * rr, mz + uu * rz, rad, rad, rad * 0.7,
                                   V.make_material(lambda: R.noisy_material("veg_flower", tuple(c * 0.8 for c in V._FLOWER), V._FLOWER, scale=40.0,
                                                                            rough=0.9, ramp=(0.4, 0.6)), "veg_flower"),
                                   seed + 3000 + j * 400 + i, jitter=0.15, sub=1))
    return parts


def _shadow_tree_edge(SW, ks):
    """sidewalk._tree_edge の代わり: 影の楕円の半径（TREE_SHADOW_R）と根元からのずれ（TREE_SHADOW × 1.3）を、種ごとに ks[style] 倍にする。
    樹冠を細くした分だけ影を縮め、前（ラウンド 0）の影と樹冠の大きさの比を保つ（ずれも同じ倍率にして、影と根元の重なり方を前と同じにする）"""
    def tree_edge(style, count, hedge):
        k = ks.get(style, 1.0)

        def edge(side, sides, _mat, slope):
            half = SW.TILE / 2
            z0 = SW.SIDEWALK_H + SW.PAVING_TH
            along_x = side in "ns"
            across = (half - SW.TREE_IN) * (1 if side in "ne" else -1)
            obs = SW._hedge_edge(side, sides, None, slope) if hedge else []
            ts = [0.0] if count == 1 else [-SW.TREE_PITCH / 2, SW.TREE_PITCH / 2]
            dx, dy = (v * k for v in SW.TREE_SHADOW)
            rx, ry = (v * k for v in SW.TREE_SHADOW_R[style])
            trees = []
            for t in ts:
                cx, cy = (t, across) if along_x else (across, t)
                trees += SW._veg.tree_parts(style, cx, cy, z0, scale=SW.TREE_SCALE, detail=3)
                trees += SW._veg.shadow_parts(cx, cy, z0, rx, ry, dx * 1.3, dy * 1.3)
            if slope:
                for ob in trees:
                    SW.apply_slope(ob, slope)
            return obs + trees
        return edge
    return tree_edge


def _pit_parts(V, R, n, kind, cx, cy, z0):
    """植樹ます: 約 10px 角（1.3）の縁石の枠と、中身（土か鉄の格子）"""
    side, fw = 1.3, 0.13
    frame = V.make_material((f"r{n}_pit_frame", (0.42, 0.42, 0.40), 0.85, 0.0), f"r{n}_pit_frame")
    if kind == "soil":
        fill = V.make_material(lambda: R.noisy_material(f"r{n}_pit_soil", (0.035, 0.024, 0.015), (0.09, 0.065, 0.045), scale=50.0, rough=1.0,
                                                        ramp=(0.4, 0.6)), f"r{n}_pit_soil")
    else:
        fill = V.make_material(lambda: R.brick_material(f"r{n}_pit_grate", (0.09, 0.09, 0.095), (0.012, 0.012, 0.012), 1.3), f"r{n}_pit_grate")
    obs = [V.mesh_object("pit_fill", *V.box(cx, cy, z0 + 0.008, side - 2 * fw, side - 2 * fw, 0.016), fill)]
    for dx, dy, sx, sy in ((0, (side - fw) / 2, side, fw), (0, -(side - fw) / 2, side, fw),
                           ((side - fw) / 2, 0, fw, side - 2 * fw), (-(side - fw) / 2, 0, fw, side - 2 * fw)):
        obs.append(V.mesh_object("pit_frame", *V.box(cx + dx, cy + dy, z0 + 0.03, sx, sy, 0.06), frame))
    return obs


# ---------------------------------------------------------------- 生け垣（trim）

def _hedge_trim(V, R, n, curb):
    """vegetation.hedge_parts の代わり: 刈り込んだ箱（側面は暗い緑のまだら、上面は明るい緑）。curb なら両脇に植え込みの縁石"""
    side_m = lambda: R.noisy_material(f"r{n}_hedge_side", (0.015, 0.06, 0.012), (0.08, 0.25, 0.04), scale=28.0, rough=0.9, ramp=(0.30, 0.70))
    top_m = lambda: R.noisy_material(f"r{n}_hedge_top", (0.08, 0.24, 0.035), (0.26, 0.52, 0.07), scale=28.0, rough=0.9, ramp=(0.30, 0.70))
    curb_m = (f"r{n}_hedge_curb", (0.55, 0.55, 0.52), 0.85, 0.0)

    def parts(cx, cy, z0, sx, sy, h, seed=5, scale=1.0, detail=3):
        soil = V.make_material(V._M_SOIL, "veg_soil")
        obs = [V.mesh_object("veg_soil", *V.box(cx, cy, z0 + 0.04, sx, sy, 0.08), soil)]
        long_x = sx >= sy
        w = (sy if long_x else sx) * 0.86
        top_h = 0.08
        body_h = h * 0.92 - top_h
        bx, by = (sx, w) if long_x else (w, sy)
        obs.append(V.mesh_object("hedge_body", *V.box(cx, cy, z0 + 0.08 + body_h / 2, bx, by, body_h), V.make_material(side_m, f"r{n}_hedge_side")))
        obs.append(V.mesh_object("hedge_top", *V.box(cx, cy, z0 + 0.08 + body_h + top_h / 2, bx, by, top_h), V.make_material(top_m, f"r{n}_hedge_top")))
        if curb:
            cw, ch = 0.13, 0.14
            off = (sy if long_x else sx) / 2 + cw / 2
            mat = V.make_material(curb_m, f"r{n}_hedge_curb")
            for s in (-1, 1):
                if long_x:
                    obs.append(V.mesh_object("hedge_curb", *V.box(cx, cy + s * off, z0 + ch / 2, sx, cw, ch), mat))
                else:
                    obs.append(V.mesh_object("hedge_curb", *V.box(cx + s * off, cy, z0 + ch / 2, cw, sy, ch), mat))
        return obs
    return parts


# ---------------------------------------------------------------- 電柱（arm2・wire）

def _arm2_pole_parts(SW, orig):
    """sidewalk._pole_parts の代わり: 元の柱・腕木・電線に、低圧の 2 段目の腕金（短い）と電線 2 本を足す"""
    def parts(exits, slope, variant):
        obs = orig(exits, slope, variant)  # 元の部品（坂は元の中で当て済み）
        half = SW.TILE / 2
        ox, oy = SW.pole_shift(variant)
        z0 = SW.SIDEWALK_H + SW.PAVING_TH
        arm, wire = (SW.make_material(m, p) for m, p in ((SW._M_SW_POLE_ARM, "pole_arm"), (SW._M_SW_POLE_WIRE, "pole_wire")))
        L, T, AH = SW.POLE_ARM
        za = z0 + SW.POLE_H - SW.POLE_ARM_DOWN - 0.85
        ns = any(d in exits for d in "ns")
        ew = any(d in exits for d in "ew")
        arms = (["x"] if ns or not ew else []) + (["y"] if ew else [])
        new = []
        for axis in arms:
            sx, sy = (L * 0.6, T) if axis == "x" else (T, L * 0.6)
            new.append(SW.mesh_object("pole_arm2", *SW.box(ox, oy, za, sx, sy, AH), arm))
        zw = za + AH / 2 + SW.POLE_WIRE[1] / 2
        for d in exits:
            sign = 1 if d in "ne" else -1
            for w in (-0.42, 0.42):
                if d in "ns":
                    new.append(SW._pole_wire("y", oy, sign * (half + SW.POLE_PAD), ox + w, zw, oy, wire))
                else:
                    new.append(SW._pole_wire("x", ox, sign * (half + SW.POLE_PAD), oy + w, zw, ox, wire))
        if slope:
            for ob in new:
                SW.apply_slope(ob, slope)
        return obs + new
    return parts


def _wire_sheet(C, orig, alpha):
    """sidewalk.make_sheet の代わり（電柱のシートだけ）: 書いたシートを読み直し、電線の画素（暗い茶）を線の太さ 1 画素にする（ゆるい線は列ごと、急な線は行ごと）。
    alpha < 255 なら電線の画素を半透明にして RGBA で書く"""
    import numpy as np

    def make_sheet(cells, rows, cols, out):
        orig(cells, rows, cols, out)
        if "pole" not in out.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]:
            return
        im = C.load_rgba8(out)
        rgb = im[..., :3].astype(np.int32)
        wire = (rgb.max(-1) < 60) & ((rgb[..., 0] - rgb[..., 2]) >= 3)
        opaque = ~np.all(rgb == np.array(C.TRANSPARENT), -1)
        def mids(m):
            """列ごとに、続く画素の組（run）の中ほどの 1 画素（mid）と、各画素の組の長さ（length）"""
            mid = np.zeros_like(m)
            length = np.zeros(m.shape, np.int32)
            for x in range(m.shape[1]):
                col = m[:, x]
                if not col.any():
                    continue
                ys = np.nonzero(col)[0]
                breaks = np.nonzero(np.diff(ys) > 1)[0]
                for s, e in zip(np.concatenate([[0], breaks + 1]), np.concatenate([breaks, [len(ys) - 1]])):
                    mid[ys[(s + e) // 2], x] = True
                    length[ys[s]:ys[e] + 1, x] = e - s + 1
            return mid, length
        # ゆるい線（縦の組が横の組より短い）は列ごとに 1 画素、急な線（坂の電線）は行ごとに 1 画素（列ごとにすると点線になる）
        col_mid, vlen = mids(wire)
        row_mid, hlen = (a.T for a in mids(wire.T))
        keep = np.where(vlen <= hlen, col_mid, row_mid)
        # 列ごと・行ごとの切り替わりで線が切れた所をつなぐ: 消す画素のうち、残す画素が 2 つ隣にあり、その 2 つが互いに隣り合わない（間が切れている）物は残す
        nb = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0)]
        pad = np.pad(keep, 1)
        Hh, Ww = keep.shape
        sh = {o: pad[1 + o[0]:1 + o[0] + Hh, 1 + o[1]:1 + o[1] + Ww] for o in nb}
        bridge = np.zeros_like(keep)
        for i, a in enumerate(nb):
            for b in nb[i + 1:]:
                if max(abs(a[0] - b[0]), abs(a[1] - b[1])) >= 2:
                    # a と b の両方に隣り合う残す画素 c があれば、もうつながっている
                    via = [c for c in nb if c not in (a, b) and max(abs(c[0] - a[0]), abs(c[1] - a[1])) <= 1
                           and max(abs(c[0] - b[0]), abs(c[1] - b[1])) <= 1]
                    linked = np.zeros_like(keep)
                    for c in via:
                        linked |= sh[c]
                    bridge |= sh[a] & sh[b] & ~linked
        keep |= wire & bridge
        drop = wire & ~keep
        # 柱・腕木の上を横切る所は消さない（消すと柱に穴があく）: 左右が電線でない不透明の画素
        left = np.zeros_like(drop)
        right = np.zeros_like(drop)
        left[:, 1:] = opaque[:, :-1] & ~wire[:, :-1]
        right[:, :-1] = opaque[:, 1:] & ~wire[:, 1:]
        drop &= ~(left & right)
        rgb8 = im[..., :3].copy()
        rgb8[drop] = C.TRANSPARENT
        if alpha >= 255:
            C.save_rgb(out, rgb8)
        else:
            a = np.full(wire.shape, 255, np.uint8)
            a[wire & ~drop] = alpha
            C.save_rgba(out, np.concatenate([rgb8, a[..., None]], axis=2))
        print(f"[round] {out}: 電線 {int(wire.sum())} 画素のうち {int(drop.sum())} を消した（不透明度 {alpha}）")
    return make_sheet


# ---------------------------------------------------------------- 舗装（mix）

def _mix_brick(name, rgb, mortar, scale, third, frac):
    """敷石の材質（core.brick_material と同じ Brick）に、敷石の frac の割合を third の色にする 2 つ目の Brick（同じ目地・同じ乱数）を重ねる"""
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    b1 = N.new("ShaderNodeTexBrick")
    b1.inputs["Scale"].default_value = scale
    b1.inputs["Color1"].default_value = (*rgb, 1)
    b1.inputs["Color2"].default_value = (*(x * 0.85 for x in rgb), 1)
    b1.inputs["Mortar"].default_value = (*mortar, 1)
    b1.inputs["Mortar Size"].default_value = 0.03
    b2 = N.new("ShaderNodeTexBrick")
    b2.inputs["Scale"].default_value = scale
    b2.inputs["Color1"].default_value = (0, 0, 0, 1)
    b2.inputs["Color2"].default_value = (1, 1, 1, 1)
    b2.inputs["Mortar"].default_value = (0, 0, 0, 1)
    b2.inputs["Mortar Size"].default_value = 0.03
    b2.inputs["Bias"].default_value = -(1.0 - frac)  # 敷石ごとの乱数 + Bias が 0 を超える物（frac の割合）だけ白
    L.new(tc.outputs["Object"], b1.inputs["Vector"])
    L.new(tc.outputs["Object"], b2.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateColor")
    L.new(b2.outputs["Color"], sep.inputs["Color"])
    gt = N.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.0
    L.new(sep.outputs[0], gt.inputs[0])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(gt.outputs[0], mix.inputs["Factor"])
    L.new(b1.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (*third, 1)
    L.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


# 舗装 → (敷石の色, 目地, Scale, 混ぜる色)。敷石の色・目地・Scale は render.SIDEWALK_PAVINGS と同じ
_MIX = {
    "brick": ((0.30, 0.10, 0.06), (0.11, 0.08, 0.07), 0.6, (0.15, 0.065, 0.045)),   # 赤れんがに濃い焦げ茶の敷石
    "tile": ((0.44, 0.38, 0.28), (0.17, 0.15, 0.12), 0.35, (0.27, 0.26, 0.24)),     # ベージュの平板に灰色の平板
}


def apply(cfg, n, R, render):
    unknown = set(cfg) - {"crown", "pit", "trim", "wire", "arm2", "mix", "hang", "shadow"}
    assert not unknown, f"sidewalk の apply が知らない鍵: {sorted(unknown)}"
    assert "hang" not in cfg or "crown" in cfg, "hang は crown と一緒に使う"
    V = sys.modules["sheetlib.vegetation"]
    SW = sys.modules["sheetlib.sidewalk"]
    C = sys.modules["sheetlib.cells"]
    if "shadow" in cfg:
        SW._tree_edge = _shadow_tree_edge(SW, cfg["shadow"])
    if "crown" in cfg or "pit" in cfg:
        lift = cfg["pit"][1] if "pit" in cfg else 0.0
        if "crown" in cfg:
            V._species_parts = _crown_species(V, R, n, cfg["crown"], lift, hang=bool(cfg.get("hang")))
        elif lift:
            orig_sp = V._species_parts

            def lifted(obs, style, cx, cy, z0, scale, detail, trunk, _o=orig_sp):
                # 元の木を lift だけ上げ、下に幹を継ぎ足す（樹冠の下端が上がって幹が見える）
                _o(obs, style, cx, cy, z0 + lift, scale, detail, trunk)
                tw = V.SPECIES[style]["trunk_w"] * scale
                obs.append(V.mesh_object("veg_trunk", *V.box(cx, cy, z0 + (lift + 0.6 * scale) / 2, tw * 1.2, tw * 1.2, lift + 0.6 * scale), trunk))
            V._species_parts = lifted
        if "pit" in cfg:
            orig_tp = V.tree_parts

            def tree_parts(style, cx, cy, z0, scale=1.0, detail=3, _o=orig_tp):
                return _o(style, cx, cy, z0, scale=scale, detail=detail) + _pit_parts(V, R, n, cfg["pit"][0], cx, cy, z0)
            V.tree_parts = tree_parts
    if "trim" in cfg:
        V.hedge_parts = _hedge_trim(V, R, n, cfg["trim"])
    if "arm2" in cfg:
        SW._pole_parts = _arm2_pole_parts(SW, SW._pole_parts)
    if "wire" in cfg:
        SW.make_sheet = _wire_sheet(C, SW.make_sheet, cfg["wire"])
    if "mix" in cfg:
        # 値は割合、または (割合, 色差の倍率)。倍率 c で混ぜる色を元の敷石の色から c だけ寄せる（1 = _MIX の色そのまま）
        frac, c = cfg["mix"] if isinstance(cfg["mix"], tuple) else (cfg["mix"], 1.0)
        for pv, (rgb, mortar, scale, third) in _MIX.items():
            third = tuple(a + c * (b - a) for a, b in zip(rgb, third))
            tag = "" if c == 1.0 else f"_c{int(round(c * 100))}"  # 色が違えば材質の名前も変える（名前で使い回されるので）
            render.SIDEWALK_PAVINGS[pv] = (lambda pv=pv, rgb=rgb, mortar=mortar, scale=scale, third=third, tag=tag:
                                           _mix_brick(f"r{n}_sidewalk_{pv}{tag}", rgb, mortar, scale, third, frac))
