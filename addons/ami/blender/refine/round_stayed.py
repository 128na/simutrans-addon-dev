"""精細化のラウンド（#933）の、斜張橋の飾りの描き分け。blender/refine/round.py が AMI_FAMILY=stayed のときに読む。
round_roadside.py と同じ形（ROUND_SETTINGS と apply）。

土台は今の本番（tools/blender/sheetlib/stayed.py の _build）。案はどれも、土台に 1 つの観点の差分だけを載せる（鍵は "<観点>_<案>"）。
apply は、このプロセスの中でだけ sys.modules["sheetlib.stayed"] の _build を、下の _build_case に差し替える。_build_case は差分が
空なら _build と同じ形を作る（鍵 "0same" で、0null と画素で同じになることを確かめる）。共有の stayed.py は変えない。

注意: stayed_sheet はタイルごとに橋の全体を (du, dz) だけ動かして作り直す。位置で決まる模様（Object・世界座標の材質）を使う案は、
部品の原点を橋の基準（主塔の根元の位置）に置き直して、タイルが変わっても同じ模様にする（_reorigin）。
"""
import sys

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
    "0same": {"same": True},  # 差し替えた _build_case が、差分なしで土台と同じ絵を作るか
}

# 観点 → 案 → 土台との差分。値の意味は _build_case の中で読む所を見る
_CASES = {
    # 1 ケーブル（今は半扇形。片側 8 本、取り付けの間隔 3.2px、半径 0.075）
    "1cable": {
        "1": {"cables": 5, "cable_r": 0.12},         # 本数を減らして太く（誇張。1 本ずつが 2px の線で読める）
        "2": {"cable_layout": "harp"},                # ハープ形（取り付けを主塔の下まで均等に散らし、ケーブルを平行に）
        "3": {"cable_layout": "fan", "cables": 6},    # 放射形（主塔の頭の 1 点に集める）
    },
    # 3 主塔の形（今は角柱 0.075 タイル＋小さな角の頭）
    "3pylon": {
        "1": {"pylon": "taper"},    # 先細り（根元 0.10 → 頭 0.055）と、とがった頭
        "2": {"pylon": "A"},        # 橋の向きに開く A 字（脚の根元 ±0.20 タイル）と、桁の下の横梁
        "3": {"pylon": "invY"},     # 桁をまたぐ逆 Y 字（脚の根元 ±0.13 タイル、高さ 45px で 1 本に）と、桁を受ける横梁
    },
    # 4 肌（今は 0.55〜0.62 の 2 色のまだら、物ごとの座標で Scale 30）
    "4skin": {
        "1": {"skin": "mottle"},    # ±12% のまだら（粒 約 4px。部品の座標）
        "2": {"skin": "stain"},     # まだら＋約 30px の大きなしみで最大 15% 暗く（線路の壁・橋脚の段 2 と同じ量）
        "3": {"skin": "steel"},     # 桁を塗装した鋼（明るい青灰の一色）、主塔は 2 のコンクリート
    },
    # 5 桁の厚みと底面の影（今は高さ -5〜+1px の 6px、幅 0.07 タイルの角の帯）
    "5girder": {
        "1": {"girder_h": (-10, 1)},                 # 厚い箱桁（11px）
        "2": {"girder": "overhang"},                 # 張り出した床版（幅 0.09、厚み 2px）と、その下の陰になった細い腹（幅 0.05、暗く）
        "3": {"girder_h": (-3, 1), "girder_w": 0.05},  # 薄く細い桁（省く方向。4px）
    },
    # 6 桁の縁と欄干（今は無い。外側の縁に足す。外側は本線と反対の側で、v の符号で決める）
    "6edge": {
        "1": {"edge": "rail"},      # 鋼の欄干（支柱 1/8 タイルおき、高さ 4px、上に笠木の細い棒）
        "2": {"edge": "parapet"},   # コンクリートの壁高欄（高さ 4px の薄い壁）
        "3": {"edge": "cornice"},   # 明るい地覆（桁の上の縁を外へ少し張り出した明るい帯）
    },
    # 7 雪の載り方（雪の絵だけ。今は桁と主塔の頭に厚み 1.6px の板、ケーブルは暗い灰）
    "7snow": {
        "1": {"snow_h": 0.8, "snow_cap": False},                 # 薄く、主塔の頭の雪を省く
        "2": {"snow_h": 3.0, "snow_wide": 1.5},                  # 厚く、桁の両脇へ張り出す（吹きだまり）
        "3": {"snow_cap": "heap", "cable_snow_rgb": (0.50, 0.52, 0.57)},  # 主塔の頭に盛り上がった雪と、着雪で明るくしたケーブル
    },
}
for _v, _cs in _CASES.items():
    for _c, _d in _cs.items():
        ROUND_SETTINGS[f"{_v}_{_c}"] = dict(_d)

# ラウンド 1 の選んだ組（2026-12-19、ユーザーが質問欄で「おすすめの組」を選んだ。1 ケーブル=2、3 主塔=2、4 肌=1、5 桁=2、6 縁=1、7 雪=2）。
# 6 つの差分はキーが重ならない（下の assert）。重ねるだけの版が "1"
_PICKS = {"1cable": "2", "3pylon": "2", "4skin": "1", "5girder": "2", "6edge": "1", "7snow": "2"}
_SET1 = {}
for _v, _c in _PICKS.items():
    assert not set(_SET1) & set(_CASES[_v][_c]), f"選んだ組のキーが重なる: {_v}"
    _SET1.update(_CASES[_v][_c])
ROUND_SETTINGS["1"] = dict(_SET1)
# 重ねると干渉する所を直した版（fit）: A 字の主塔ではケーブルを中心の線でなく同じ側の脚に取り付ける（中心の線のままだと、脚の間の空中で
# ケーブルが終わる）。張り出した床版では欄干を床版の縁に立てる（桁の幅 0.07 のままだと縁より約 1px 内側に立つ）
ROUND_SETTINGS["1fit"] = {**_SET1, "fit": True}

_KNOWN = {"same", "cables", "cable_r", "cable_layout", "pylon", "skin", "girder_h", "girder_w", "girder", "edge",
          "snow_h", "snow_cap", "snow_wide", "cable_snow_rgb", "fit"}


def apply(cfg, n, R, render):
    bad = set(cfg) - _KNOWN
    assert not bad, f"stayed の apply が知らないキー: {sorted(bad)}"
    if not cfg:
        return
    S = sys.modules["sheetlib.stayed"]
    S._build = lambda tile, v, ns, snow: _build_case(S, cfg, tile, v, ns, snow)


def _reorigin(origin):
    """いまある部品の原点を origin に置き直す（形は動かさない）。Object 座標の模様を橋に固定する"""
    import bpy
    from mathutils import Matrix
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or ob.name.startswith("clip"):
            continue
        ob.data.transform(Matrix.Translation(-origin))
        ob.location = origin


def _frustum(S, cu, cv, h0, h1, w0, w1, mat, ns):
    """四角の錐台（下の幅 w0・上の幅 w1、タイルの単位）。とがった頭は w1 を小さく。断面は正方形なので、世界の x・y で角を置く（core.box と同じ面の並び）"""
    from mathutils import Vector
    from sheetlib.core import mesh_object
    verts = []
    for h, w in ((h0, w0), (h1, w1)):
        c = S._pos(cu, cv, h, ns)
        for dx, dy in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            verts.append(c + Vector((dx * w * S.TILE, dy * w * S.TILE, 0)))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh_object("stayed", verts, faces, mat)


def _materials(S, cfg, snow):
    from sheetlib.core import material, noisy_material, tiled_concrete_material
    C = S._CONCRETE
    concrete = noisy_material("ami_stayed_concrete", C[0], C[1], scale=C[2], rough=0.85)
    girder = pylon = concrete
    mid = tuple((a + b) / 2 for a, b in zip(C[0], C[1]))
    skin = cfg.get("skin")
    if skin == "mottle":
        girder = pylon = tiled_concrete_material("ami_stayed_r_mottle", mid, 0.12, 2.5)
    elif skin in ("stain", "steel"):
        pylon = tiled_concrete_material("ami_stayed_r_stain", mid, 0.12, 2.5, stain=0.15, stain_scale=0.35)
        girder = pylon if skin == "stain" else material("ami_stayed_r_steel", (0.60, 0.64, 0.68), rough=0.5)
    white = noisy_material("ami_stayed_snow", S._SNOW[0], S._SNOW[1], scale=S._SNOW[2], rough=0.9)
    rgb = cfg.get("cable_snow_rgb", S._CABLE_SNOW_RGB)
    if snow:
        cable = material("ami_stayed_cable_snow" if "cable_snow_rgb" not in cfg else "ami_stayed_r_cable_snow", rgb)
    else:
        cable = material("ami_stayed_cable", S._CABLE_RGB, emit=0.35)
    return girder, pylon, white, cable


def _build_case(S, cfg, tile, v, ns, snow):
    """sheetlib.stayed._build と同じ形に、cfg の差分を載せて作る（cfg が "same" だけなら _build と同じ）"""
    from sheetlib.core import material
    girder_m, pylon_m, white, cable = _materials(S, cfg, snow)
    du = -(tile - 3)
    dz = -16 * S.STAYED_BASES[tile]
    lo, hi = cfg.get("girder_h", S.STAYED_GIRDER_H)
    gw = cfg.get("girder_w", S.STAYED_GIRDER_W)
    L, TOP, PW = 2 * S.STAYED_HALF, S.STAYED_TOP, S.STAYED_PYLON_W
    out = -1.0 if v > 0 else 1.0  # 外側（本線と反対）の v の向き。手前の物（v<0）は +v、奥の物は -v
    # 桁
    if cfg.get("girder") == "overhang":
        slab = 0.09
        S._box(du, v, hi - 2 + dz, hi + dz, L, slab, girder_m, ns)
        web = material("ami_stayed_r_web", tuple(x * 0.62 for x in (0.585, 0.585, 0.555)), rough=0.9)
        S._box(du, v, lo + dz, hi - 2 + dz, L, 0.05, web, ns)
    else:
        S._box(du, v, lo + dz, hi + dz, L, gw, girder_m, ns)
    top_edge = hi  # 雪を載せる高さ
    # 縁と欄干
    edge = cfg.get("edge")
    if edge == "rail":
        steel = material("ami_stayed_r_railing", (0.46, 0.48, 0.50), rough=0.5)
        deck = 0.09 if cfg.get("fit") and cfg.get("girder") == "overhang" else gw
        ve = v + out * (deck / 2 - 0.008)
        S._box(du, ve, hi + 3.2 + dz, hi + 4.4 + dz, L, 0.016, steel, ns)  # 笠木
        k = int(round(L * 8))
        for i in range(k + 1):
            S._box(du - L / 2 + i / 8, ve, hi + dz, hi + 3.2 + dz, 0.016, 0.016, steel, ns)
    elif edge == "parapet":
        pm = material("ami_stayed_r_parapet", (0.66, 0.66, 0.63), rough=0.85)
        S._box(du, v + out * (gw / 2 - 0.008), hi + dz, hi + 4 + dz, L, 0.016, pm, ns)
    elif edge == "cornice":
        cm = material("ami_stayed_r_cornice", (0.74, 0.74, 0.71), rough=0.8)
        S._box(du, v + out * 0.008, hi - 1.5 + dz, hi + 0.5 + dz, L, gw + 0.016, cm, ns)
    # 主塔
    shape = cfg.get("pylon", "box")
    cap_h = 3
    if shape == "box":
        S._box(du, v, -S.STAYED_LEG + dz, TOP + dz, PW, PW, pylon_m, ns)
        cap = PW * 4 / 3
        S._box(du, v, TOP + dz, TOP + 3 + dz, cap, cap, pylon_m, ns)
    elif shape == "taper":
        _frustum(S, du, v, -S.STAYED_LEG + dz, TOP + dz, 0.10, 0.055, pylon_m, ns)
        _frustum(S, du, v, TOP + dz, TOP + 8 + dz, 0.07, 0.012, pylon_m, ns)
        cap = 0.07
        cap_h = 8
    elif shape == "A":
        r = PW * S.TILE / 2 * 0.8
        for sgn in (-1, 1):
            S._strut(S._pos(du + sgn * 0.20, v, -S.STAYED_LEG + dz, ns), S._pos(du, v, TOP + 1 + dz, ns), r, pylon_m)
        S._box(du, v, lo - 4 + dz, lo + dz, 0.30, PW, pylon_m, ns)  # 桁の下の横梁
        cap = PW * 4 / 3
        S._box(du, v, TOP + dz, TOP + 3 + dz, cap, cap, pylon_m, ns)
    elif shape == "invY":
        r = PW * S.TILE / 2 * 0.8
        join = 45
        for sgn in (-1, 1):
            S._strut(S._pos(du, v + sgn * 0.13, -S.STAYED_LEG + dz, ns), S._pos(du, v, join + 2 + dz, ns), r, pylon_m)
        S._box(du, v, lo - 3 + dz, lo + dz, PW, 0.28, pylon_m, ns)  # 桁を受ける横梁
        S._box(du, v, join + dz, TOP + dz, PW, PW, pylon_m, ns)
        cap = PW * 4 / 3
        S._box(du, v, TOP + dz, TOP + 3 + dz, cap, cap, pylon_m, ns)
    else:
        raise AssertionError(shape)
    # 雪
    if snow:
        sh = cfg.get("snow_h", S.STAYED_SNOW_H)
        sw = (0.09 if cfg.get("girder") == "overhang" else gw) * cfg.get("snow_wide", 1.0)
        S._box(du, v, top_edge + dz, top_edge + sh + dz, L, sw, white, ns)
        sc = cfg.get("snow_cap", True)
        if sc and shape != "taper":
            S._box(du, v, TOP + cap_h + dz, TOP + cap_h + sh + dz, cap, cap, white, ns)
            if sc == "heap":
                _frustum(S, du, v, TOP + cap_h + sh + dz, TOP + cap_h + sh + 2.5 + dz, cap * 0.9, cap * 0.35, white, ns)
        elif sc and shape == "taper":
            _frustum(S, du, v, TOP + 4 + dz, TOP + 7 + dz, 0.05, 0.02, white, ns)
    # ケーブル
    n = cfg.get("cables", S.STAYED_CABLES)
    rad = cfg.get("cable_r", S.STAYED_CABLE_R)
    layout = cfg.get("cable_layout", "semi")
    for sign in (-1, 1):
        for i in range(1, n + 1):
            end = sign * (S.STAYED_HALF - S.STAYED_CABLE_END) * i / n
            if layout == "semi":
                top = TOP - 3 - (n - i) * S.STAYED_CABLE_GAP
            elif layout == "harp":
                top = hi + 14 + (TOP - 3 - hi - 14) * i / n
            else:  # fan
                top = TOP - 3
            at = du
            if cfg.get("fit") and shape == "A":  # 同じ側の脚の、その高さの位置
                at = du + sign * 0.20 * (TOP + 1 - top) / (TOP + 1 + S.STAYED_LEG)
            S._strut(S._pos(at, v, top + dz, ns), S._pos(du + end, v, hi + dz, ns), rad, cable)
    if cfg.get("skin"):
        _reorigin(S._pos(du, v, dz, ns))

