"""精細化のラウンド（#922）の、在来線の種類違い（弾性まくらぎ直結軌道・ラダー・木まくらぎ・FFU）の描き分け。
blender/refine/round.py が AMI_FAMILY=rail_variants のときに読む。

対象（round.py の FAMILIES の rail_variants）: ami_rail_concrete・_tunnel、ami_rail_ladder・_tunnel、ami_rail_wood（と基盤・高架・橋・トンネルの版）、
ami_rail_ffu・_tunnel。土台は今の本番（render.py の「弾性まくらぎ直結軌道」「ラダー」「木まくらぎ」「FFU」の節と、tools/blender/sheetlib）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の描き分け（R.TRACK_PROFILES）に cfg を重ねる。
案の鍵は "<観点>_<案>"（スキル refine-rounds の「案と選んだ組の書き方」）。どれも空の土台に差分 1 つだけを載せる（前の案に積み上げない）。
試した案と評価は docs/records/2026-12-19_ami-rail-variants-refine-round1.md。

描き分けは import のときの写し（基盤・高架・橋の版は way の版の浅い写し、ラダーの skin は直結の skin と同じ辞書）なので、
中身を書き換えず、対象の描き分けごとに skin・snow_skin・replace・parts・diag_replace を写してから入れ直す。共有の sheetlib の値は変えない。
新しい部品（縁の帯・梁の頭の帯・まくらぎの色違い・木目）は、雪の絵では雪の材質にし（名前で引く snow_skin に足す）、
ラダーの分岐の斜めの側（在来線のまくらぎ。diag_replace）には描かない。

設定の鍵（どれも無くてよい。kinds は効かせる種類: concrete・ladder・wood・ffu）:
    bed           {"kinds", "rgb": (暗い側, 明るい側), "grain", "ramp"}: コンクリートの道床（部品 ballast・ballast_fill）の材質
    bed_edge      {"kinds", "rgb", "u": (内, 外)}: 道床ののり面（肩 ±1.45 から底 ±1.9）の上に、暗い帯を載せる（外形は変えない）
    sleeper       {"kinds", "rgb"}: まくらぎの色（夏の絵）
    ladder_beam   {"beam": (内, 外), "gap_rgb"}: ラダーの縦梁の横の範囲と、梁の間の帯の色
    ladder_head   {"head_u", "head_rgb", "side_u", "side_rgb"}: ラダーの梁の上面の外寄りに明るい帯、梁のすぐ外に暗い帯（在来線のレールの 3f と同じ明暗の 2 本）
    sleeper_var   {"kinds", "rgbs": [(暗い側, 明るい側), ...]}: まくらぎ 1 本ずつに色を割り当てる（タイルの中の位置で決めるので、隣のタイル・重なる経路でそろう）
    streak        {"kinds", "rgb", "w"}: まくらぎの上面に、長さ方向の明るい筋（木目）を 1 本ずつ 2 本載せる（長さと位置はまくらぎごとに変える）
    snow_sleeper  {"kinds", "rgb"}: 雪の絵のまくらぎの色。"bed" なら道床の雪と同じ（在来線と同じく、まくらぎも雪）
選んだ組で重ねるときは、bed（観点 1・2b・3b）が同じ鍵を書く。重ねる前に、どちらの値にするかを決める。
"""
import dataclasses
import math

# ---- ラウンド 1（2026-12-19。ユーザーが選んだ観点 1〜4・6〜9）
_CONC = ("concrete", "ffu")
_CONC_ALL = ("concrete", "ffu", "ladder")
_WOOD = ("wood",)
_FFU = ("ffu",)


def _scale(rgb, f):
    return tuple(min(1.0, x * f) for x in rgb)


_BED_LO, _BED_HI = (0.47, 0.47, 0.46), (0.56, 0.56, 0.55)  # render.CONC_BED_RGB（assert で同じかを見る）

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
    # 1 コンクリ道床の色・肌（直結・FFU）
    #   a: 粒を大きく（Scale 25 → 6。1 単位 ≈ 14px の 256 で粒が約 2px になり、画素より細かい粒が平均されて一色に見えるのをやめる）
    "bedskin_a": {"bed": {"kinds": _CONC, "rgb": (_BED_LO, _BED_HI), "grain": 6.0}},
    #   b: 明るさの幅を広げる（2 色を 0.47〜0.56 から 0.38〜0.66 へ、色の段を 0.42〜0.58 に狭めて 2 色に分ける。粒の大きさは土台のまま）
    "bedskin_b": {"bed": {"kinds": _CONC, "rgb": ((0.38, 0.38, 0.375), (0.66, 0.66, 0.65)), "grain": 25.0, "ramp": (0.42, 0.58)}},
    # 2 コンクリ道床の肩・縁（直結・FFU・ラダー）。外形（底 ±1.9・肩 ±1.45）は在来線と同じに決めてある（2026-11-21）ので動かさない
    #   a: のり面に暗い帯（在来線の 5shdark と同じ方向: 線路と床・地面の境を、道床の側の暗い縁で分ける）
    "bededge_a": {"bed_edge": {"kinds": _CONC_ALL, "rgb": ((0.25, 0.25, 0.245), (0.30, 0.30, 0.295)), "u": (1.47, 1.9)}},
    #   b: コンクリ全体を 0.85 倍に暗くして、明るい地面・床との縁を立てる
    "bededge_b": {"bed": {"kinds": _CONC_ALL, "rgb": (_scale(_BED_LO, 0.85), _scale(_BED_HI, 0.85)), "grain": 25.0}},
    # 3 直結のまくらぎ色と道床の差（直結だけ）
    #   a: まくらぎを +0.10 明るく（在来線の R4 と同じく、まくらぎ自体を明るくして見せる）
    "concslp_a": {"sleeper": {"kinds": ("concrete",), "rgb": ((0.76, 0.75, 0.72), (0.88, 0.87, 0.84))}},
    #   b: 道床を 0.70 倍に暗くして、まくらぎを浮かせる（#70 の「直結は明るい道床、在来線は暗い砕石」の見分けを弱める）
    "concslp_b": {"bed": {"kinds": ("concrete",), "rgb": (_scale(_BED_LO, 0.70), _scale(_BED_HI, 0.70)), "grain": 25.0}},
    # 4 ラダーの梁と梁の間
    #   a: 梁を外へ太らせ（外の縁 0.73 → 0.84。内の縁 0.30 は #89 で決めた値なので動かさない）、梁の間を暗く（0.10〜0.16 → 0.04〜0.07）
    "ladder_a": {"ladder_beam": {"beam": (0.30, 0.84), "gap_rgb": ((0.04, 0.04, 0.04), (0.07, 0.07, 0.07))}},
    #   b: 梁の上面の外寄りに明るい帯、梁のすぐ外に暗い帯（在来線のレール 3f と同じ、明るい頭と暗い影の 2 本の線）
    "ladder_b": {"ladder_head": {"head_u": (0.58, 0.73), "head_rgb": (0.88, 0.87, 0.84), "side_u": (0.73, 0.81),
                                 "side_rgb": (0.12, 0.12, 0.12)}},
    # 6 木まくらぎの色
    #   a: 明るく（焦げ茶 0.11〜0.19 → 0.22〜0.33。暗い砕石の間で黒い梯子に見えるのをやめ、木の茶として読ませる）
    "woodrgb_a": {"sleeper": {"kinds": _WOOD, "rgb": ((0.22, 0.16, 0.115), (0.33, 0.245, 0.175))}},
    #   b: 赤みを足す（防腐木。R − B はレールの側面 0.15 を超えないところまで。slope_measure.py がレールを赤 − 青で探す）
    "woodrgb_b": {"sleeper": {"kinds": _WOOD, "rgb": ((0.17, 0.075, 0.045), (0.26, 0.12, 0.075))}},
    # 7 木まくらぎの 1 本ずつのばらつき
    #   a: 明るさをまくらぎごとに 3 段（暗い・土台・明るい）に変える
    "woodvar_a": {"sleeper_var": {"kinds": _WOOD, "rgbs": [((0.07, 0.048, 0.032), (0.12, 0.085, 0.057)), None,
                                                            ((0.18, 0.125, 0.085), (0.28, 0.20, 0.135))]}},
    #   b: 木目の筋を誇張（まくらぎの上面に長さ方向の明るい筋を 2 本。長さと位置はまくらぎごと）
    "woodvar_b": {"streak": {"kinds": _WOOD, "rgb": (0.36, 0.28, 0.20), "w": 0.06}},
    # 8 木まくらぎの雪の見え方（8a は今のまま。見本では土台の列を 8a として並べる）
    #   b: もっと見せる（雪をかぶったまくらぎ 0.60〜0.74 → 0.42〜0.56）
    "woodsnow_b": {"snow_sleeper": {"kinds": _WOOD, "rgb": ((0.42, 0.405, 0.40), (0.56, 0.55, 0.545))}},
    #   c: 消して在来線と同じ（まくらぎも道床の雪の色）
    "woodsnow_c": {"snow_sleeper": {"kinds": _WOOD, "rgb": "bed"}},
    # 9 FFU の合成まくらぎの色
    #   a: 木（茶）から青灰へ寄せる（合成材の樹脂の色。木まくらぎと見分ける）
    "ffurgb_a": {"sleeper": {"kinds": _FFU, "rgb": ((0.23, 0.24, 0.27), (0.32, 0.33, 0.37))}},
    #   b: 濃く（0.22〜0.31 → 0.12〜0.18。明るいコンクリの道床との差を広げる）
    "ffurgb_b": {"sleeper": {"kinds": _FFU, "rgb": ((0.12, 0.085, 0.058), (0.18, 0.13, 0.09))}},
}

_SHEETS = {"concrete": "ami_rail_concrete", "ladder": "ami_rail_ladder", "ffu": "ami_rail_ffu", "wood": "ami_rail_wood"}


def _kind_of(sheet):
    """描き分けのシートの名前 → 種類（対象外は None）。木は基盤・高架・橋の版も含める。直結・ラダーは way の版だけ（トンネルは way の描き分けで描く）"""
    for kind, name in _SHEETS.items():
        if sheet == name or (kind == "wood" and sheet.startswith(name + "_")):
            return kind
    return None


def _noise(name, lo, hi, scale, ramp=None):
    """sheetlib の track_noise と同じ 2 色のまだら（Object 座標）。ramp（色の段）を渡せる"""
    def make():
        from sheetlib.core import noisy_material
        kw = {} if ramp is None else {"ramp": ramp}
        m = noisy_material(name, lo, hi, scale=scale, rough=0.9, **kw)
        nt = m.node_tree
        if not any(nd.type == "TEX_COORD" for nd in nt.nodes):
            tc = nt.nodes.new("ShaderNodeTexCoord")
            nt.links.new(tc.outputs["Object"], next(nd for nd in nt.nodes if nd.type == "TEX_NOISE").inputs["Vector"])
        return m
    return make


def _hash(p):
    """まくらぎの位置 → 整数。タイルの辺の上のまくらぎ（±5）は隣のタイルでも同じ値になるよう、タイルの 1 辺（10）で折り返す"""
    ax = int(round(p.x * 3.2)) % 32
    ay = int(round(p.y * 3.2)) % 32
    return ((ax * 40503 + ay * 34283 + 12345) * 2654435761 >> 11) & 0xFFFFFF


def _none_shape(path, k):
    return None


def apply(cfg, n, R, render):
    if not cfg:
        return
    assert render.CONC_BED_RGB == (_BED_LO, _BED_HI), "土台の道床の色が render.py と違う（案の値を見直す）"
    for prof in list(R.TRACK_PROFILES.values()):
        kind = _kind_of(str(prof.get("sheet", "")))
        if kind is None:
            continue
        skin = dict(prof.get("skin", {}))
        snow = dict(prof.get("snow_skin", {}))
        rep = dict(prof.get("replace", {}))
        parts = list(prof.get("parts", ()))
        diag = dict(prof.get("diag_replace", {}))
        snow_bed = snow.get("ballast", render._snow_bed)

        def on(key):
            c = cfg.get(key)
            return c if c is not None and kind in c.get("kinds", (kind,)) else None

        c = on("bed")
        if c:
            mat = _noise(f"rv_bed_{n}", *c["rgb"], c["grain"], c.get("ramp"))
            skin["ballast"] = skin["ballast_fill"] = mat
        c = on("bed_edge")
        if c:
            parts.append(R.Part("rv_bed_edge", "bed", "bed", ("rv_bed_edge", c["rgb"][0]), _edge_shape(R, render, *c["u"])))
            skin["rv_bed_edge"] = _noise(f"rv_bed_edge_{n}", *c["rgb"], render.CONC_BED_GRAIN)
            snow["rv_bed_edge"] = snow_bed  # 分岐の斜めの側も道床は同じなので、diag_replace では消さない
        c = on("sleeper")
        if c:
            skin["sleeper"] = _noise(f"rv_sleeper_{kind}_{n}", *c["rgb"], 5.0)
        if kind == "ladder" and cfg.get("ladder_beam"):
            c = cfg["ladder_beam"]
            rep["sleeper"] = dataclasses.replace(rep["sleeper"], shape=_beam_shape(R, render, *c["beam"]))
            rep["oil"] = dataclasses.replace(rep["oil"], material=_noise(f"rv_ladder_gap_{n}", *c["gap_rgb"], 3.0),
                                             shape=R.centre_strip_shape(c["beam"][0] + 0.02, render._GAP_Z, 0.001))
        if kind == "ladder" and cfg.get("ladder_head"):
            c = cfg["ladder_head"]
            new = (R.Part("rv_beam_head", "rail", "gauge", ("rv_beam_head", c["head_rgb"], 0.6, 0.0),
                          R._strip_shape(*c["head_u"], render._BEAM_Z1 + 0.0005, 0.001)),
                   R.Part("rv_beam_side", "rail", "gauge", ("rv_beam_side", c["side_rgb"], 0.9, 0.0),
                          R._strip_shape(*c["side_u"], render._GAP_Z + 0.0015, 0.001)))
            parts += new
            for p in new:  # 雪では雪の色、分岐の斜めの側（梁の無い在来線のまくらぎ）には描かない
                snow[p.name] = snow_bed
                diag[p.name] = dataclasses.replace(p, shape=_none_shape)
        c = on("sleeper_var")
        if c:
            nv = len(c["rgbs"])
            base = skin.get("sleeper")
            snow_slp = snow.get("sleeper", snow_bed)
            for i, rgb in enumerate(c["rgbs"]):
                nm = "sleeper" if i == 0 else f"rv_sleeper_v{i}"
                shape = _sleeper_subset(R, render, i, nv)
                if i == 0:
                    rep["sleeper"] = dataclasses.replace(rep["sleeper"], shape=shape)
                else:
                    parts.append(dataclasses.replace(rep["sleeper"], name=nm, shape=shape))
                skin[nm] = base if rgb is None else _noise(f"rv_sleeper_v{i}_{n}", *rgb, 5.0)
                snow[nm] = snow_slp
        c = on("streak")
        if c:
            parts.append(R.Part("rv_streak", "rail", "gauge", ("rv_streak", c["rgb"], 0.9, 0.0), _streak_shape(R, render, c["w"])))
            snow["rv_streak"] = snow.get("sleeper", snow_bed)
        c = on("snow_sleeper")
        if c:
            snow["sleeper"] = render._snow_bed if c["rgb"] == "bed" else _noise(f"rv_snow_sleeper_{n}", *c["rgb"], 5.0)
        prof["skin"], prof["snow_skin"], prof["replace"], prof["parts"] = skin, snow, rep, tuple(parts)
        if diag:
            prof["diag_replace"] = diag


def _edge_shape(R, render, u0, u1):
    """道床ののり面（肩 CONC_BED_HALF から底 _BALLAST_BOTTOM）の上に少し浮かせた薄い帯（左右 2 本）。行き止まりは道床と同じくタイルの端まで延ばす。
    内の縁 u0 は肩より少し外にし、帯の上面を道床の上面より下に保つ（T字・十字で、隣の経路の道床の上面に帯が出ない）"""
    top, us, ub = render.EMBED_TOP - 0.001, render.CONC_BED_HALF, render._BALLAST_BOTTOM
    zs = lambda u: top * (ub - u) / (ub - us)
    eps, th = 0.0015, 0.002
    assert zs(u0) + eps + th < top, "縁の帯が道床の上面より上に出る（u0 を外へ）"
    shapes = [R.bed_to_edge([(s * u0, zs(u0) + eps), (s * u1, zs(u1) + eps), (s * u1, zs(u1) + eps + th), (s * u0, zs(u0) + eps + th)][::s])
              for s in (1, -1)]

    def shape(path, k):
        geos = [g for g in (f(path, k) for f in shapes) if g is not None]
        return R.merge(geos) if geos else None
    return shape


def _beam_shape(R, render, a0, b0):
    """render._beam_shape と同じ形で、横の範囲だけ替えたもの"""
    z0, z1 = render._BEAM_Z0, render._BEAM_Z1

    def shape(path, k):
        a, b = a0 * k, b0 * k
        return R.merge([R.sweep(path, [(s * a, z0), (s * b, z0), (s * b, z1), (s * a, z1)][::s]) for s in (1, -1)])
    return shape


def _sleepers(R, render, path):
    return R.along(path, *render._sleeper_fit(path, render.SLEEPER_PITCH))


def _sleeper_subset(R, render, idx, nv):
    """在来線のまくらぎ（render._sleeper_shape と同じ箱）のうち、位置の値で idx 番に当たるものだけ"""
    def shape(path, k):
        boxes = [R.box(p.x, p.y, R.SLEEPER_Z, R.SLEEPER_W, R.SLEEPER_LEN * k, R.SLEEPER_H, rot=ang)
                 for p, ang in _sleepers(R, render, path) if _hash(p) % nv == idx]
        return R.merge(boxes) if boxes else None
    return shape


def _streak_shape(R, render, w):
    """まくらぎの上面に、長さ方向の筋を 2 本（まくらぎの幅の中で前後にずらす）。長さ（まくらぎの 0.45〜0.85）と位置はまくらぎごとに変える。
    上面のさび（sleeper_rust。上面の 0.002 上）より下に置く"""
    z = R.SLEEPER_Z + R.SLEEPER_H / 2 + 0.0008

    def shape(path, k):
        out = []
        full = R.SLEEPER_LEN * k
        for p, ang in _sleepers(R, render, path):
            h = _hash(p)
            d = (math.cos(ang), math.sin(ang))
            nrm = (-math.sin(ang), math.cos(ang))
            for j, off in enumerate((-0.055, 0.05)):
                L = (0.45 + 0.40 * ((h >> (5 * j)) % 8) / 7) * full
                s = (((h >> (5 * j + 12)) % 9) / 8 - 0.5) * (full - L)
                cx, cy = p.x + d[0] * off + nrm[0] * s, p.y + d[1] * off + nrm[1] * s
                out.append(R.box(cx, cy, z, w, L, 0.001, rot=ang))
        return R.merge(out) if out else None
    return shape
