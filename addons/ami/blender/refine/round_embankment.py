"""精細化のラウンド（#939）の、盛土（法面）の描き分け。blender/refine/round.py が AMI_FAMILY=embankment のときに読む。
round_tunnelwall.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の embankment）: 盛土の way（ami_embankment_front・back と _closed・_pyramid）と盛土の建物
（ami_embankment_building・_corner）。どれも render.py の _emb_skin の材質（sheetlib の lattice_concrete_material）を使うので、
材質を変える案は建物にも同じにかかる（観点 10 のそろい）。土台は今の本番（render.py の EMBANKMENT_LATTICE・EMBANKMENT_WEATHER・
EMBANKMENT_DIAG_PERIOD・_emb_skin）。#804 の汚し・#852 の斜めの法枠・#853 の四角錐・#818 の lip は変えない。

ラウンド 1 の観点（2026-12-20、ユーザーが選んだ 6 つ。10 は独立の案を作らず、材質の案を建物にも描いて見る）:
  1 法枠の形、2 ブロックの肌、4 側面（縦の面）、5 天端の縁、9 雪、10 建物とのそろえ

鍵は "<観点>_<案>"。空の土台に 1 つの差分だけを載せる（前の案の版に積み上げない。スキル refine-rounds の「案と選んだ組の書き方」）。
案の辞書: "both"・"summer"・"snow" の各キーに、材質の引数（cell・rib・period・diag_period・width・soft・bump）と、
材質の後から足す葉（post: groove・grain・dish・drain・joint・cap）を書く。"both" の上に季節のキーを重ねる。

作り（共有の sheetlib を書き換えない）: lattice_concrete_material で作った材質の節点の木に、このプロセスの中でだけ節点を足す
（色の出口と Bump の高さの入口に割り込む。core.height_bands と同じ考え）。案の葉が無い鍵（0null）は render.py に何もしない。
core の lattice_concrete_material に足した口は 1 つ（既定の絵は変えない）: offset（升が奇数のとき枠をずらしてタイルの辺にリブを置く）。
斜めの升の明暗の巻きは 4 のままでよい（隣の斜めのタイルへのずれは iu・iv とも帯の升の数 _n で、iu±iv は 0 か ±2·_n。_n が偶数なら 4 の倍数）。

足場の確かめ（2026-12-20）: 0null を front・back・front_pyramid・back_closed・building・building_corner の 6 対象、0same（apply の skin を通して
本番と同じ値）を front・building・front_pyramid の 3 対象で描き、src/ と RGBA の画素で比べた。差はアイコン (0,0) とカーソル (0,1) のセルだけで、
ほかは全セル一致（core に口を足した後に描いた）。

形の口が無くて試していない葉: 天端の笠木を形で出っ張らせる案（観点 5）。_emb_solid に高い辺の縁の帯（つながる辺の EMB_OVERLAP・lip の
延ばしと合わせる）を足せば試せる。
"""
import math
import sys

_T = math.sqrt(0.5)

# 観点ごとの案（土台との差分）
_CASES = {
    # 1 法枠の形
    "1": {
        # 升を大きく 3×3（period = TILE/3。升が奇数なので枠を period/2 ずらしてタイルの辺にリブを置く〔core の offset〕。
        # 斜めは TILE/√2 を偶数で割る決まりなので 2 升（帯の幅 7.07 を 2 つ。直線の 3.33 に大きさが近い）。直線 3・斜め 2 でサイクルが合わない
        # （ユーザーの決め「直線が4サイクルなのでそれと合わせる」〔#852〕を破る。直線と斜めのつなぎ目はゲームで確かめ待ち）
        "n3": {"both": {"period": 10.0 / 3, "diag_period": 10.0 / math.sqrt(2) / 2}},
        # 升を細かく 5×5（period = 2.0。奇数なので同じく period/2 ずらす。斜めは今の 4 升〔1.77〕のまま。大きさが近い）。手本の iss は 4×6 で、こちらに近い。
        # 直線 5・斜め 4 でサイクルが合わない（n3 と同じく #852 の決めを破る）
        "n5": {"both": {"period": 2.0}},
        # 升を細かく 6×6（偶数なのでずらさない。斜めも帯を 6 升〔TILE/√2/6 ≈ 1.18〕にして直線と同じサイクル。#852 の決めを守る升の数の案）
        "n6": {"both": {"period": 10.0 / 6, "diag_period": 10.0 / math.sqrt(2) / 6}},
        # リブを細く・縁を面取り（幅 0.5 → 0.30、縁のぼかし 0.18 → 0.14、陰影を 1.0 → 1.8 にして面取りの斜面を読ませる）
        "slim": {"both": {"width": 0.30, "soft": 0.14, "bump": 1.8}},
        # リブを凹の溝にする（Bump を反転、溝の色はブロックより暗い。夏は 0.20、雪は灰色のまま）。ブロック積みに近い見え方
        "groove": {"both": {"width": 0.34, "post": {"groove": True}}, "summer": {"rib": (0.19, 0.19, 0.185)}},
    },
    # 2 ブロックの肌
    "2": {
        # 骨材のざらつき: 升の面だけに細かい粒（約 2px）の明暗 ±6% と、その粒を Bump にも入れる
        # （初めの ±9%・Bump 0.25 は 4 倍で砂利の面に見えたので弱めた。2026-12-20）
        "grain": {"both": {"post": {"grain": {"amp": 0.06, "scale": 4.0, "bump": 0.10}}}},
        # 升ごとに中央を沈める（升の縁から中心へ下る四角錐の窪み。陰影で 4 面に見える。中心を 8% 暗く）
        # （初めの深さ 0.9 は面の陰がリブより強く、枠が読めなかったので 0.45 にした。2026-12-20）
        "dish": {"both": {"post": {"dish": {"depth": 0.45, "dark": 0.08}}}},
        # 水抜き穴（iss の法面と同じ。升の中心に暗い点、直径約 0.36〔画面で約 2.5px〕）
        "drain": {"both": {"post": {"drain": {"r": 0.18, "dark": 0.65}}}},
    },
    # 4 側面（縦の面。今は無地＋雨だれ）
    "4": {
        # 縦目地（打設の継ぎ目）: 法枠のリブと同じ 2.5 おきに、暗い縦の線（幅 0.22 ≒ 1.5px）を凹ませて入れる
        "joint": {"both": {"post": {"joint": {"period": 2.5, "width": 0.22, "dark": 0.35, "tone": 0.0}}}},
        # パネル分割: 5.0 おき（1 タイルに 2 枚）の太めの目地と、パネルごとの明暗 ±8%
        "panel": {"both": {"post": {"joint": {"period": 5.0, "width": 0.30, "dark": 0.40, "tone": 0.08}}}},
    },
    # 5 天端の縁（上の辺の笠木）。形の口が無いので材質で近づける（形で出っ張りを作る案は「口を足せば試せる」として報告）。
    # 盛土を段に重ねると、段の境ごとに明るい帯が繰り返す（#804 で地際の暗さを外したのと同じ作り。ゲームで確かめ待ち）
    "5": {
        # 天端から高さ 0.16 の帯を明るく（傾斜面と縦の面の上の縁。平らな箱の上は除く）
        "band": {"both": {"post": {"cap": {"depth": 0.16, "shadow": 0.0}}},
                 "summer": {"post": {"cap": {"color": (0.66, 0.66, 0.64)}}}, "snow": {"post": {"cap": {"color": (0.90, 0.89, 0.96)}}}},
        # 明るい帯の下に陰の線（出っ張った笠木の影に見せる）
        "ledge": {"both": {"post": {"cap": {"depth": 0.16, "shadow": 0.14, "shadow_dark": 0.45}}},
                  "summer": {"post": {"cap": {"color": (0.66, 0.66, 0.64)}}}, "snow": {"post": {"cap": {"color": (0.90, 0.89, 0.96)}}}},
    },
    # 9 雪（雪の絵だけ）
    "9": {
        # リブが雪に埋もれる: リブの色を雪に寄せ（0.40 → 0.64/0.65/0.70）、陰影を弱める（1.0 → 0.5）
        "bury": {"snow": {"rib": (0.64, 0.65, 0.70), "bump": 0.5}},
        # ブロックの雪を地面の雪に寄せて白く（0.78/0.82/0.90 → 0.88/0.87/0.96。赤を緑より上にして透明色から離す）。リブは灰色のまま
        "white": {"snow": {"cell": (0.88, 0.87, 0.96)}},
        # 雪がリブの両脇に積もり、リブの頭だけが細く出る（幅 0.5 → 0.26、色を濃く 0.40 → 0.30）
        "thin": {"snow": {"width": 0.26, "soft": 0.10, "rib": (0.30, 0.30, 0.31)}},
    },
}

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
    "0same": {"both": {"period": 2.5}},  # 作りの確かめ: apply の差し替え（skin）を通して本番と同じ値で描く（src/ と同じ絵になるか）
}
for _v, _cs in _CASES.items():
    for _c, _d in _cs.items():
        ROUND_SETTINGS[f"{_v}_{_c}"] = _d


def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def _post(m, p, rot45, period, offset, K, S):
    """lattice_concrete_material の材質 m に、案の葉（p）の節点を足す（色の出口と Bump の高さに割り込む）。"""
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    bp = next(n for n in N if n.type == "BUMP")
    col = bsdf.inputs["Base Color"].links[0].from_socket
    hgt = bp.inputs["Height"].links[0].from_socket

    def op(kind, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation = kind
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def mul_color(a, k):
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        kc = N.new("ShaderNodeCombineColor")
        for ch in ("Red", "Green", "Blue"):
            L.new(k, kc.inputs[ch])
        L.new(a, mx.inputs["A"])
        L.new(kc.outputs["Color"], mx.inputs["B"])
        return mx.outputs["Result"]

    def mix_to(a, t, rgb):
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        L.new(t, mx.inputs["Factor"])
        L.new(a, mx.inputs["A"])
        mx.inputs["B"].default_value = (*rgb, 1)
        return mx.outputs["Result"]

    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(N.new("ShaderNodeTexCoord").outputs["Object"], sep.inputs["Vector"])
    nsep = N.new("ShaderNodeSeparateXYZ")
    L.new(N.new("ShaderNodeNewGeometry").outputs["Normal"], nsep.inputs["Vector"])
    up = op("MULTIPLY", op("SUBTRACT", op("ABSOLUTE", nsep.outputs["Z"]), 0.4), 4.0, clamp=True)  # core と同じ「上を向いた面」
    if rot45:
        sx = op("MULTIPLY", sep.outputs["X"], -1.0) if rot45 == "mirror" else sep.outputs["X"]
        ax = op("MULTIPLY", op("ADD", sx, sep.outputs["Y"]), _T)
        ay = op("MULTIPLY", op("SUBTRACT", sx, sep.outputs["Y"]), _T)
    else:
        ax, ay = sep.outputs["X"], sep.outputs["Y"]
        if offset:
            ax, ay = op("ADD", ax, offset), op("ADD", ay, offset)
    fx = op("FRACT", op("DIVIDE", ax, period))
    fy = op("FRACT", op("DIVIDE", ay, period))
    k_dark = None

    def dark(t, amount):
        return op("SUBTRACT", 1.0, op("MULTIPLY", t, amount))

    def kmul(k):
        nonlocal k_dark
        k_dark = k if k_dark is None else op("MULTIPLY", k_dark, k)

    if p.get("groove"):
        bp.invert = True
    if p.get("grain"):
        g = p["grain"]
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = g["scale"] * K.SCALE
        n.inputs["Detail"].default_value = 0.0
        L.new(N.new("ShaderNodeTexCoord").outputs["Object"], n.inputs["Vector"])
        # 粒: 0.5 の上下を 4 倍に立てて ±amp の倍率
        t = op("SUBTRACT", op("MULTIPLY", op("SUBTRACT", n.outputs["Fac"], 0.5), 4.0, clamp=False), 0.0)
        t = op("MINIMUM", op("MAXIMUM", t, -1.0), 1.0)
        face = op("MULTIPLY", up, op("SUBTRACT", 1.0, hgt, clamp=True))  # 升の面だけ（リブ・縦の面には掛けない）
        kmul(op("ADD", 1.0, op("MULTIPLY", op("MULTIPLY", t, face), g["amp"])))
        hgt = op("ADD", hgt, op("MULTIPLY", op("MULTIPLY", t, g["bump"]), face))
    if p.get("dish"):
        d = p["dish"]
        e = op("MINIMUM", op("MINIMUM", fx, op("SUBTRACT", 1.0, fx)), op("MINIMUM", fy, op("SUBTRACT", 1.0, fy)))  # 升の縁から 0〜0.5
        bowl = op("MULTIPLY", e, 2.0, clamp=True)  # 中心で 1
        hgt = op("SUBTRACT", hgt, op("MULTIPLY", op("MULTIPLY", bowl, d["depth"]), up))
        kmul(dark(op("MULTIPLY", bowl, up), d["dark"]))
    if p.get("drain"):
        d = p["drain"]
        dx, dy = op("SUBTRACT", fx, 0.5), op("SUBTRACT", fy, 0.5)
        dist = op("MULTIPLY", op("SQRT", op("ADD", op("MULTIPLY", dx, dx), op("MULTIPLY", dy, dy))), period)
        t = op("MULTIPLY", op("SUBTRACT", d["r"], dist), 1.0 / 0.05, clamp=True)
        kmul(dark(op("MULTIPLY", t, up), d["dark"]))
    if p.get("joint"):
        j = p["joint"]
        side = op("SUBTRACT", 1.0, up)
        # 縦の面の、面に沿う水平の座標（core の雨だれの u と同じ: 水平の法線に垂直な向き。斜辺の面でも斜辺に沿う）
        nxs, nys = nsep.outputs["X"], nsep.outputs["Y"]
        inv = op("DIVIDE", 1.0, op("MAXIMUM", op("SQRT", op("ADD", op("MULTIPLY", nxs, nxs), op("MULTIPLY", nys, nys))), 1e-3))
        s = op("SUBTRACT", op("MULTIPLY", sep.outputs["X"], op("MULTIPLY", nys, inv)), op("MULTIPLY", sep.outputs["Y"], op("MULTIPLY", nxs, inv)))
        f = op("FRACT", op("DIVIDE", s, j["period"]))
        dd = op("MULTIPLY", op("MINIMUM", f, op("SUBTRACT", 1.0, f)), j["period"])
        soft = 0.06
        jt = op("MULTIPLY", op("SUBTRACT", j["width"] / 2 + soft / 2, dd), 1.0 / soft, clamp=True)
        jt = op("MULTIPLY", jt, side)
        kmul(dark(jt, j["dark"]))
        hgt = op("SUBTRACT", hgt, op("MULTIPLY", jt, 0.6))
        if j.get("tone"):
            idx = N.new("ShaderNodeCombineXYZ")
            L.new(op("FLOOR", op("ADD", op("DIVIDE", s, j["period"]), 1e-4)), idx.inputs["X"])
            L.new(op("ADD", nsep.outputs["X"], op("MULTIPLY", nsep.outputs["Y"], 2.0)), idx.inputs["Y"])
            wn = N.new("ShaderNodeTexWhiteNoise")
            wn.noise_dimensions = "3D"
            L.new(idx.outputs["Vector"], wn.inputs["Vector"])
            tone = op("ADD", 1.0, op("MULTIPLY", op("MULTIPLY", op("SUBTRACT", wn.outputs["Value"], 0.5), 2.0 * j["tone"]), side))
            kmul(tone)
    if k_dark is not None:
        col = mul_color(col, k_dark)
    if p.get("cap"):
        c = p["cap"]
        m[K.SLOPE_DZ] = True  # apply_slope が坂で持ち上げた高さを書く（坂のセルでも天端からの高さで帯を引く）
        dz = N.new("ShaderNodeAttribute")
        dz.attribute_name = K.SLOPE_DZ
        z = op("SUBTRACT", sep.outputs["Z"], dz.outputs["Fac"])
        top = S.ELEV_STEPS * K.H
        notflat = op("MULTIPLY", op("SUBTRACT", 0.985, op("ABSOLUTE", nsep.outputs["Z"])), 60.0, clamp=True)  # 平らな面（箱の上）は除く
        band = op("MULTIPLY", op("SUBTRACT", z, top - c["depth"]), 1.0 / 0.03, clamp=True)
        col = mix_to(col, op("MULTIPLY", band, notflat), c["color"])
        if c.get("shadow"):
            lo = top - c["depth"] - c["shadow"]
            sh = op("MULTIPLY", op("MULTIPLY", op("SUBTRACT", z, lo), 1.0 / 0.03, clamp=True), op("SUBTRACT", 1.0, band))
            col = mul_color(col, dark(op("MULTIPLY", sh, notflat), c["shadow_dark"]))
        hgt = op("ADD", hgt, op("MULTIPLY", band, notflat))
    bsdf_in = bsdf.inputs["Base Color"]
    L.new(col, bsdf_in)
    L.new(hgt, bp.inputs["Height"])


def apply(cfg, n, R, render):
    if not cfg:
        return  # 0null: 本番の設定のまま
    K = sys.modules["sheetlib.core"]
    S = sys.modules["sheetlib.sheetlib"]
    base_lat, base_w = render.EMBANKMENT_LATTICE, render.EMBANKMENT_WEATHER

    def params(season):
        p = {"cell": base_lat[season][0], "rib": base_lat[season][1], "period": base_lat["period"], "bump": base_lat["bump"],
             "diag_period": render.EMBANKMENT_DIAG_PERIOD}
        return _merge(_merge(p, cfg.get("both", {})), cfg.get(season, {}))

    def make(name, season, rot45):
        p = params(season)
        period = p["diag_period"] if rot45 else p["period"]
        kw = {k: p[k] for k in ("width", "soft") if k in p}
        # 1 タイルの升が奇数（(TILE/2)/period が半端）なら、枠を period/2 ずらしてタイルの辺にリブを置く（core の offset。#939）
        half = (R.TILE / 2) / period
        offset = period / 2 if not rot45 and abs(half - round(half)) > 1e-6 else 0.0
        if offset:
            kw["offset"] = offset

        def build():
            m = R.lattice_concrete_material(name, p["cell"], p["rib"], period=period, bump=p["bump"], weather=base_w[season],
                                            rot45=rot45, **kw)
            if p.get("post") and not m.get("r939"):
                _post(m, p["post"], rot45, period, offset, K, S)
                m["r939"] = True
            return m
        return build

    def skin(season):
        return {R.EMBANKMENT_MAT[0]: make(f"ami_embankment_lattice_{season}", season, False),
                R.EMBANKMENT_DIAG_MAT[0]: make(f"ami_embankment_lattice_diag_{season}", season, True),
                R.EMBANKMENT_DIAG_MIRROR_MAT[0]: make(f"ami_embankment_lattice_diag_mirror_{season}", season, "mirror")}
    render._emb_skin = skin
    print(f"[round_embankment] {n}: summer={params('summer')} snow={params('snow')}")
