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
    bed_edge      {"kinds", "dark"}: 道床（部品 ballast）を上面の長方形とのり面の三角（部品 rv_bed_slope）に分け、のり面の色を dark 倍にする（外形は変えない）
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
    #   a: 粒を大きく（Scale 25 → 2.5。画素より細かい粒が平均されて一色に見えるのをやめ、数 px のむらにする。2 色は土台のまま、色の段を
    #      0.35〜0.65 から 0.42〜0.58 に狭めて、粒を 2 色に分ける。1 回目の 6・段そのまま、2 回目の 5 は、4 倍でもほとんど見えなかった）
    "bedskin_a": {"bed": {"kinds": _CONC, "rgb": (_BED_LO, _BED_HI), "grain": 2.5, "ramp": (0.42, 0.58)}},
    #   b: 明るさの幅を広げる（2 色を 0.47〜0.56 から 0.36〜0.68 へ、色の段を 0.42〜0.58 に狭めて 2 色に分ける。粒の大きさは土台のまま）
    "bedskin_b": {"bed": {"kinds": _CONC, "rgb": ((0.36, 0.36, 0.355), (0.68, 0.68, 0.67)), "grain": 25.0, "ramp": (0.42, 0.58)}},
    # 2 コンクリ道床の肩・縁（直結・FFU・ラダー）。外形（底 ±1.9・肩 ±1.45）は在来線と同じに決めてある（2026-11-21）ので動かさない
    #   a: のり面に暗い帯（在来線の 5shdark と同じ方向: 線路と床・地面の境を、道床の側の暗い縁で分ける）。道床を上面とのり面に分け、のり面の色を 0.55 倍。
    #      1 回目はのり面の上に薄い板を足したが、カーブ・分岐のセルで板が経路の角から三角に伸びて輪郭が変わった。2 回目は材質で法線の z が 0.97 未満の
    #      面を暗くしたが、2 段の坂（上面の法線の z も約 0.93）で上面まで暗くなった。どちらも落とした（記録）
    "bededge_a": {"bed_edge": {"kinds": _CONC_ALL, "dark": 0.55}},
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
    #   b: 梁の上面を明るい帯にし、梁のすぐ外に暗い帯（在来線のレール 3f と同じ、明るい頭と暗い影の 2 本の線）。
    #      最初の外寄りだけの頭（0.58〜0.73・0.88）と細い影（0.73〜0.81）は、変わった画素の差の中央値 7 で見分けられなかった（梁がもともと明るい）
    "ladder_b": {"ladder_head": {"head_u": (0.30, 0.73), "head_rgb": (0.95, 0.94, 0.91), "side_u": (0.73, 0.86),
                                 "side_rgb": (0.10, 0.10, 0.10)}},
    # 6 木まくらぎの色
    #   a: 明るく（焦げ茶 0.11〜0.19 → 0.22〜0.33。暗い砕石の間で黒い梯子に見えるのをやめ、木の茶として読ませる）
    "woodrgb_a": {"sleeper": {"kinds": _WOOD, "rgb": ((0.22, 0.16, 0.115), (0.33, 0.245, 0.175))}},
    #   b: 赤みを足す（防腐木）。明るい側の R − B 0.185 はレールの側面（0.30・0.19・0.15 の 0.15）を超える。slope_measure.py がレールを
    #      赤 − 青で探すので、本番に入れるなら先にその測りが狂わないかを確かめる
    "woodrgb_b": {"sleeper": {"kinds": _WOOD, "rgb": ((0.17, 0.075, 0.045), (0.26, 0.12, 0.075))}},
    # 7 木まくらぎの 1 本ずつのばらつき
    #   a: 明るさをまくらぎごとに 3 段（暗い・土台・明るい）に変える。最初の段（暗い 0.07〜0.12・明るい 0.18〜0.28）は、変わった画素の差の
    #      中央値 5 で見分けにくかったので、段を広げた（暗い 0.03〜0.06・明るい 0.30〜0.42）
    "woodvar_a": {"sleeper_var": {"kinds": _WOOD, "rgbs": [((0.03, 0.022, 0.015), (0.06, 0.042, 0.028)), None,
                                                            ((0.30, 0.22, 0.15), (0.42, 0.31, 0.21))]}},
    #   b: 木目の筋を誇張（まくらぎの上面に長さ方向の明るい筋を 2 本。長さと位置はまくらぎごと）。まくらぎの幅 0.24 は約 1.7px で、
    #      筋の幅 0.06（約 0.4px）・色 0.36 は中央値 5 で見えなかったので、幅 0.09・色 0.48 に誇張した
    "woodvar_b": {"streak": {"kinds": _WOOD, "rgb": (0.48, 0.38, 0.27), "w": 0.09}},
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

# 選んだ組（2026-12-19、ユーザー「おすすめの組」）: 2=2a、3=3b、4=4a、6=6b、9=9b。1・7・8 は変えない。2a は直結・ラダーの基盤・高架・橋にもそろえる（「そろえる」）。
# 同じ鍵 sleeper（6b の木と 9b の FFU）は一覧で重ねる。bed（3b。直結だけ）は 2a ののり面の色の元にもなる（apply の bed_edge）
ROUND_SETTINGS["1"] = {**ROUND_SETTINGS["bededge_a"], **ROUND_SETTINGS["concslp_b"], **ROUND_SETTINGS["ladder_a"],
                       "sleeper": [ROUND_SETTINGS["woodrgb_b"]["sleeper"], ROUND_SETTINGS["ffurgb_b"]["sleeper"]]}
_PICKS = ("bededge_a", "concslp_b", "ladder_a", "woodrgb_b", "ffurgb_b")
assert sum(len(ROUND_SETTINGS[k]) for k in _PICKS) == len(ROUND_SETTINGS["1"]) + 1, "選んだ組の鍵が sleeper のほかにも重なっている"

_SHEETS = {"concrete": "ami_rail_concrete", "ladder": "ami_rail_ladder", "ffu": "ami_rail_ffu", "wood": "ami_rail_wood"}


def _kind_of(sheet):
    """描き分けのシートの名前 → 種類（対象外は None）。基盤・高架・橋の版も含める（トンネルは way の描き分けで描く）。旧描画位置（_old）は含めない。
    ラウンド 1 の案の段（2026-12-19）は直結・ラダーの基盤・高架・橋を描かなかった（描いたシートだけが変わる）。選んだ組の段で、ユーザーの決め
    「そろえる」に合わせて描く対象に足した"""
    if "_old" in sheet:
        return None
    for kind, name in _SHEETS.items():
        if sheet == name or sheet.startswith(name + "_"):
            return kind
    return None


def _walled(sheet):
    """壁のある版（基盤・高架・橋）か。行き止まりの道床は端の壁の内側の面で止める（render.py の _EDGE_BED）"""
    return any(f"_{x}" in sheet for x in ("base_", "elev_", "bridge"))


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


def _merge(R, geos):
    geos = [g for g in geos if g is not None]
    return R.merge(geos) if geos else None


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
            """設定の鍵 key のうち、この種類に効くもの。選んだ組で同じ鍵を種類ごとに重ねるときは、値を一覧にする（観点 6b と 9b の sleeper）"""
            for c in (lambda v: v if isinstance(v, list) else [v])(cfg.get(key)):
                if c is not None and kind in c.get("kinds", (kind,)):
                    return c
            return None

        c = on("bed")
        if c:
            mat = _noise(f"rv_bed_{n}", *c["rgb"], c["grain"], c.get("ramp"))
            skin["ballast"] = skin["ballast_fill"] = mat
        c = on("bed_edge")
        if c:
            # 道床（断面は底 ±1.9・肩 ±1.45 の台形）を、上面の長方形と左右ののり面の三角に分け、のり面だけを暗い材質にする。外形は同じ。
            # 雪の絵は、のり面も道床の雪（snow_skin の ballast と同じ）
            # 壁のある版（基盤・高架・橋）は、行き止まりの道床を端の壁の内側の面で止める（render.py の _EDGE_BED と同じ beyond）。
            # のり面の色・粒は、同じ組の道床の材質（観点 1・2b・3b の bed）があればそれに暗さを掛ける（組んだ版で、のり面と上面の色をそろえる）
            top, us, ub = render.EMBED_TOP - 0.001, render.CONC_BED_HALF, render._BALLAST_BOTTOM
            beyond = render._stop_at_end_wall(render._DATUMS["bed"]) if _walled(str(prof.get("sheet", ""))) else 0.5
            rep["ballast"] = dataclasses.replace(rep["ballast"], shape=R.bed_to_edge([(-us, 0.0), (us, 0.0), (us, top), (-us, top)], beyond))
            slopes = [R.bed_to_edge([(s * us, 0.0), (s * ub, 0.0), (s * us, top)][::s], beyond) for s in (1, -1)]
            bed = on("bed")
            lo_hi, grain = (bed["rgb"], bed["grain"]) if bed else (render.CONC_BED_RGB, render.CONC_BED_GRAIN)
            parts.append(R.Part("rv_bed_slope", "bed", "bed", ("rv_bed_slope", _scale(lo_hi[0], c["dark"])),
                                lambda path, k, f=slopes: _merge(R, [sh(path, k) for sh in f])))
            skin["rv_bed_slope"] = _noise(f"rv_bed_slope_{kind}_{n}", *(_scale(x, c["dark"]) for x in lo_hi), grain)
            snow["rv_bed_slope"] = snow_bed
            # 分岐の絵では、bed_fills の名前の部品（道床）だけが走行面の経路で作られる（sheetlib の track_sheet の on_bed）。のり面も同じ経路で作るよう
            # bed_fills に入れる（入れないと、T字の経路の斜めの延長に沿って、のり面が輪郭の外へ三角に伸びた）。すき間埋めの板は、中心の幅 0.1 の
            # 地面すれすれの薄い板にして、道床の下に隠す
            prof["bed_fills"] = dict(prof.get("bed_fills", R.BED_FILLS), rv_bed_slope=(0.1, 0.0002, 0.0006))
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
