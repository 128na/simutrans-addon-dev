"""精細化のラウンド（#873）の、路面表示の「その後に足した」19 物の描き分け。blender/refine/round.py が AMI_FAMILY=marking のときに読む。

対象（round.py の FAMILIES の marking）: ami_mark_expwy_a・_b・_c・_ramp_diverge・_ramp_merge、junction2_tb・_ts、junction4_e・_in_t・_out_ts、
junction6_cl_n/e/s/w・_e・_in_t・_in_tb・_m_tb、roundabout_b。土台は今の本番（render.py と tools/blender/sheetlib の marking.py・marking_turn.py）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・材質を差し替える。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は上の 19 物だけなので、ここで差し替えても、ほかの路面表示・道路の絵は変わらない。
ただし差し替える関数（_Plan.arrow・crosswalk・emit、_closed_line、_expwy_*）は、系統の外の路面表示（junction4_in・junction4_out・junction6_m・
junction4_c など）と共有する。案を本番に入れるときは、隣り合う兄弟の物にも同じ直しを入れるかを決める（記録の「そろい」）。

案の鍵は "1_<観点>_<案>"（スキル refine-rounds の「案と選んだ組の書き方」）。どれも空の土台に 1 つの差分だけを載せる（前の案に積まない）。
選んだ組の版 "1" は、ユーザーが観点ごとに選んだ後に {**a, **b, ...} で作る（キーは観点ごとに別なので重ならない）。
記録は docs/records/2026-12-19_ami-marking-refine-round1.md。

設定のキー（どれも無くてよい。観点ごとに 1 つ）:
    arrow:  矢印の寸法（marking.MARKING_ARROW に重ねる dict。観点 1）
    cross:  横断歩道の縞と停止線（(縞の幅, 周期, 4 車線の停止線の u, 2 車線の停止線の u)。停止線の u は None なら変えない。観点 2）
    chip:   太い白線（狭い方の幅が LINE_W の 1.25 倍を超える多角形 = 矢印・停止線・縞・太い破線）だけの塗料の欠け（(欠けの段の上端, Scale)。観点 3）
    skin:   路面の肌（"grain" 粒を粗く強く / "patch" 補修跡。一般道路は四角の継ぎ当て、高速は車輪の通る所の長い帯。観点 5）
    zebra:  高速の導流帯の縞（(幅, 間隔, 傾き, 枠の線とのすき間)。傾きは縞の v = 傾き × u の向き。今は 1 = 45°。観点 6）
    bound:  高速の本線との境の太い破線（(1 タイルの本数, 線の割合, 幅)。観点 7）
    closed: 閉じた側の路側線（"bold" 太く / "cover" 線の外の縁まで路面で覆う。観点 8）
    snow:   雪の絵（雪のセルを持つ種類だけ）の路面（"packed" 圧雪で白っぽい / "wet" 濡れて暗い / "patchy"・"buried" 路面に雪がまだらに残り、
            白線が所々埋もれる。観点 10）
"""
import math
import sys

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
}

# 観点 → 案 → 土台との差分（ADR 0029。案は同じ土台から作る）
_CASES = {
    # 1 矢印: 今は軸 0.3・矢じり 1.0 × 1.2・全長 3.0（実寸 1 ≈ 1.15m なので軸 0.35m・全長 3.5m。実物は軸 0.15m・全長 5m ほど〔推測〕）
    "arrow": {
        "real": {"arrow": dict(shaft_w=0.15, u0=-4.6, head_base=-3.1, head_w=0.8, turn_head=0.6, turn_head_w=0.7)},
        "bold": {"arrow": dict(shaft_w=0.45, head_base=-2.8, head_w=1.4, turn_len=0.6, turn_head=0.7, turn_head_w=1.3)},
    },
    # 2 横断歩道の縞・停止線: 今は縞 0.5・周期 1.0、停止線 0.34
    "cross": {
        "wide": {"cross": (0.75, 1.5, (0.35, 0.85), (2.05, 2.55))},   # 太く間引く・停止線も太く
        "real": {"cross": (0.40, 0.8, None, None)},                  # 実物比（縞 45cm・間 45cm〔推測〕）
    },
    # 3 塗料の欠け（太い線だけ。1px の路側線・破線は除く。前回 1chip は 1px の線が点々に切れた）
    "chip": {
        # 前回の 1chip（段 0.43・Scale 12）の量は、太い線だけに載せると 4 倍でもほぼ見えなかった（記録）ので、量を上げた 2 段
        # 欠けの材質は世界座標のノイズ（_world）。Scale は 1 単位あたり（3 ≈ 2px の粒）
        "light": {"chip": (0.43, 3.0)},
        "heavy": {"chip": (0.47, 4.0)},
    },
    # 5 アスファルトの肌（一般道路と高速は材質が別。同じ構造の試しを両方に）
    "skin": {
        "grain": {"skin": "grain"},
        "patch": {"skin": "patch"},
    },
    # 6 高速の導流帯の縞: 今は幅 0.25・間隔 0.6・45°、枠の線の内の縁まで
    "zebra": {
        "wide": {"zebra": (0.40, 1.0, 1.0, 0.0)},
        "steep": {"zebra": (0.25, 0.6, 2.5, 0.0)},
        "gap": {"zebra": (0.25, 0.6, 1.0, 0.15)},
    },
    # 7 本線との境の太い破線: 今は 1 タイルに 2 本・線 4 割・幅 0.30
    "bound": {
        "dense": {"bound": (3, 0.5, 0.30)},
        "bold": {"bound": (2, 0.4, 0.45)},
    },
    # 8 閉じた側の路側線
    "closed": {
        "bold": {"closed": "bold"},
        "cover": {"closed": "cover"},
    },
    # 10 雪の路面（今は夏と同じ路面 = 除雪した黒い路面）
    "snow": {
        "packed": {"snow": "packed"},
        "wet": {"snow": "wet"},
        "patchy": {"snow": "patchy"},   # 残雪のまだら（3 割）: 線は路面が出た所で見え、雪の所で埋もれる
        "buried": {"snow": "buried"},   # 雪が多く残る（6 割）: 線の多くが埋もれる
    },
}
_NUM = {"arrow": 1, "cross": 2, "chip": 3, "skin": 5, "zebra": 6, "bound": 7, "closed": 8, "snow": 10}
for _v, _cs in _CASES.items():
    for _c, _d in _cs.items():
        ROUND_SETTINGS[f"{_NUM[_v]}_{_v}_{_c}"] = dict(_d)

# 選んだ組（2026-12-19、ユーザー「曲がる矢印は直進と長さを揃えて縦長に、他はおすすめで」。#873 のコメント）:
# 1 = bold、3 = light、7 = bold（2・5・6・8・10 は変えない）。加えて、曲がる矢印（左・右）は直進の矢印と長さをそろえて縦長にする（turn_full）。
# 3 つの差分は別のキー（arrow・chip・bound）を書くので重ならない（drop のような一覧のキーは無い）
ROUND_SETTINGS["1"] = {"arrow": dict(_CASES["arrow"]["bold"]["arrow"], turn_full=True),
                       **_CASES["chip"]["light"], **_CASES["bound"]["bold"]}
assert len(ROUND_SETTINGS["1"]) == 3


def _mod():
    # sheetlib/__init__.py は部品の関数をモジュールと同じ名前で出すので、モジュールは sys.modules から引く（リファレンス 8.2.4）
    return sys.modules["sheetlib.marking"]


def _min_width(pts):
    """凸の多角形の狭い方の幅（辺ごとに、ほかの頂点までの最大の距離を取り、その最小）"""
    best = math.inf
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln < 1e-9:
            continue
        d = max(abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / ln for x, y in pts)
        best = min(best, d)
    return best


GRAIN_SCALE = 2.5


def _world(mat):
    """noisy_material のノイズの Vector に世界座標（Geometry の Position）をつなぐ。つながないと、板ごとの外接箱を 0〜1 とする座標になり、
    粒の大きさが板の大きさで変わる（小さな矢印・縞では 1px 未満の粒が平均されて、板全体がくすむ）。名前の新しい材質にだけ使う"""
    nt = mat.node_tree
    noise = next(nd for nd in nt.nodes if nd.bl_idname == "ShaderNodeTexNoise")
    if not noise.inputs["Vector"].is_linked:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    return mat


def _ramp_colors(mat):
    """noisy_material の 2 色（ValToRGB の段の色）"""
    for nd in mat.node_tree.nodes:
        if nd.bl_idname == "ShaderNodeValToRGB":
            els = nd.color_ramp.elements
            return tuple(els[0].color[:3]), tuple(els[-1].color[:3])
    raise ValueError(mat.name)


def apply(cfg, n, R, render):
    if not cfg:
        return
    M = _mod()
    P = M._Plan
    state = {"kind": None}

    # どの種類を描いているか（材質の差し替えを種類で分ける）
    sheet0 = R.marking_sheet

    def marking_sheet(sheet, kind, *a, **kw):
        state["kind"] = kind
        if "skin" in cfg and kw.get("paving"):
            base = kw["paving"]
            kw["paving"] = _skin_material(cfg["skin"], base, n, R) if cfg["skin"] == "grain" else base
            state["patch_mat"] = (lambda: _patch_material(base(), n, R, kind in M.MARKING_EXPWY_KINDS)) if cfg["skin"] == "patch" else None
        if "snow" in cfg and kw.get("paving"):
            base = kw["paving"]
            state["snow_pave"] = lambda: _snow_material(cfg["snow"], base(), n, R, render)
        return sheet0(sheet, kind, *a, **kw)
    R.marking_sheet = marking_sheet

    if "arrow" in cfg:   # arrow() は MARKING_ARROW を呼ぶときに引く
        spec = dict(M.MARKING_ARROW, **cfg["arrow"])
        turn_full = spec.pop("turn_full", False)
        M.MARKING_ARROW = spec
        if turn_full:
            arrow0 = P.arrow

            def arrow(self, c, turn, du=0.0):
                # 曲がるだけの矢印（左・右）: 横の軸と矢じりを、直進の矢印の先（head_tip）まで進める（矢じりの先の縁 = head_tip）。
                # 軸の始まり u0 は同じなので、長さが直進の矢印とそろい、横より縦に長い形になる。直進左折の枝（turn_u）は変えない
                # 直進左折の枝は、bold の太い矢じりどうしが付いて団子に見えた（2 車線の十字の腕などのゲームの画面）ので、枝の矢じりの先の縁を
                # 直進の矢じりの付け根から 0.3（約 2px）下げる
                if turn == "straight_left":
                    tu = min(spec["turn_u"], spec["head_base"] - spec["turn_head_w"] / 2 - 0.3)
                elif turn in ("left", "right"):
                    tu = spec["head_tip"] - spec["turn_head_w"] / 2
                else:
                    return arrow0(self, c, turn, du)
                M.MARKING_ARROW = dict(spec, turn_u=tu)
                try:
                    return arrow0(self, c, turn, du)
                finally:
                    M.MARKING_ARROW = spec
            P.arrow = arrow

    if "cross" in cfg:
        sw, period, stop4, stop2 = cfg["cross"]
        if stop4:
            M.MARKING_STOP_U = stop4
        if stop2:
            M.MARKING_W2_STOP_U = stop2

        def crosswalk(self, centers, span=M.MARKING_CROSSWALK_U):
            # 縞の並ぶ範囲（今の縞の外の縁から外の縁）を保ち、その中に幅 sw・周期 period の縞を真ん中にそろえて並べる
            w0 = M.MARKING_STRIPE_W / 2
            lo, hi = min(centers) - w0, max(centers) + w0
            k = int((hi - lo - sw) / period + 1e-9) + 1
            c0 = (lo + hi) / 2 - (k - 1) * period / 2
            for i in range(k):
                c = c0 + i * period
                self.quad(*span, c - sw / 2, c + sw / 2)
        P.crosswalk = crosswalk

    if "zebra" in cfg:
        zw, zstep, slope, gap = cfg["zebra"]

        def _expwy_zebra(plan, lo, hi, u0, u1):
            # 縞は v = slope * u - k の向き。間隔 zstep は縞に直角に測る。枠の線の内の縁から gap だけ離して切る
            e, hw = M.MARKING_E, zw / 2
            norm = math.hypot(1.0, slope)
            dk = zstep * norm             # k の刻み（v の向きの間隔）
            dv = hw * norm                # 縞の半幅の v の向きの量
            k = slope * u0 - 2 * M.TILE
            while k < slope * u1 + 2 * M.TILE:
                inside = [u for u in (u0 + (u1 - u0) * i / 400 for i in range(401))
                          if lo(u) + e + gap + dv <= slope * u - k <= hi(u) - e - gap - dv]
                if inside and (inside[-1] - inside[0]) * norm >= M.MARKING_ZEBRA_MIN:
                    a, b = inside[0], inside[-1]
                    plan.poly([(a, slope * a - k - dv), (b, slope * b - k - dv), (b, slope * b - k + dv), (a, slope * a - k + dv)])
                k += dk
        M._expwy_zebra = _expwy_zebra

    if "bound" in cfg:
        count, frac, bw = cfg["bound"]
        dashes0 = M._expwy_dashes

        def _expwy_dashes(plan, f, w, u0=-M.MARKING_HALF, u1=M.MARKING_HALF):
            if w <= M.LINE_W * 1.5:   # ランプの中央の破線（細い線）は変えない
                return dashes0(plan, f, w, u0, u1)
            for i in range(count):
                t0 = -M.MARKING_HALF + M.TILE * (i + (1 - frac) / 2) / count
                t1 = t0 + M.TILE * frac / count
                a, b = max(t0, u0), min(t1, u1)
                if b > a:
                    pts = [(a + (b - a) * j / 4, f(a + (b - a) * j / 4)) for j in range(5)]
                    for p, q in zip(pts, pts[1:]):
                        plan.seg(p, q, bw)
        M._expwy_dashes = _expwy_dashes

    if "closed" in cfg:
        def _closed_line(plan, m):
            mx, my = M._DIRS[m]
            h, E = M.MARKING_HALF, M.EDGE_LINE
            p0 = (mx * E - abs(my) * h, my * E - abs(mx) * h)
            p1 = (mx * E + abs(my) * h, my * E + abs(mx) * h)
            if cfg["closed"] == "bold":
                plan.seg(p0, p1, 0.25)
            else:   # cover: 線の外の縁（+ 0.15）まで、タイルの端から端の路面で覆う（下の道路の路側のまだらの始まりを外へ送る）
                plan.seg(p0, p1)
                P_, o = M.MARKING_PAVE_IN, E + M.LINE_W
                px, py = -my, mx
                plan.pave_poly([(mx * s + px * t, my * s + py * t) for s, t in ((P_, -h), (o, -h), (o, h), (P_, h))])
        M._closed_line = _closed_line

    if "chip" in cfg or "skin" in cfg or "snow" in cfg:
        emit0 = P.emit
        thick_w = M.LINE_W * 1.25
        chip_mat = []

        def emit(self, a, mat, voff=0.0, pave_mat=None, snow_mat=None, *args, **kw):
            if "snow" in cfg and snow_mat is not None and pave_mat is not None:
                pave_mat = state["snow_pave"]()
            extra = []
            if "skin" in cfg and cfg["skin"] == "patch" and pave_mat is not None and state.get("patch_mat"):
                extra.append(("accents", _patches(M, self, voff, state["kind"] in M.MARKING_EXPWY_KINDS), state["patch_mat"]()))
            if "chip" in cfg and self.polys:
                thin = [p for p in self.polys if _min_width(p) <= thick_w]
                thick = [p for p in self.polys if _min_width(p) > thick_w]
                if thick:
                    if not chip_mat:
                        top, scale = cfg["chip"]
                        lo, hi = render.MARKING_WORN[0], render.MARKING_WORN[1]
                        chip_mat.append(_world(R.noisy_material(f"r{n}_marking_chip_thick", (0.30, 0.30, 0.32), hi, scale=scale, rough=0.6,
                                                                emit=0.35, ramp=(top - 0.03, top))))
                    self.polys = thin
                    extra.append(("polys", thick, chip_mat[0]))
            emit0(self, a, mat, voff, pave_mat, snow_mat, *args, **kw)
            for layer, polys, m in extra:
                if not polys:
                    continue
                q = P()
                q.elev = self.elev
                if layer == "polys":
                    q.polys = polys
                    emit0(q, a, m, voff, overflow=kw.get("overflow", 0.0), open_ends=kw.get("open_ends", False))
                else:
                    q.accents = polys
                    emit0(q, a, mat, voff, accent_mat=m, overflow=kw.get("overflow", 0.0))
        P.emit = emit


def _skin_material(kind, base, n, R):
    """観点 5 の grain: 路面のまだらを粗く（世界座標で 1 単位あたり GRAIN_SCALE。土台は 10 単位の板で Scale 60 ≈ 1 単位あたり 6）、2 色の差を 1.6 倍に広げる"""
    def make():
        lo, hi = _ramp_colors(base())
        mid = [(a + b) / 2 for a, b in zip(lo, hi)]
        away = lambda c: tuple(max(0.0, m + 1.6 * (x - m)) for x, m in zip(c, mid))
        return _world(R.noisy_material(f"r{n}_marking_grain_{base().name}", away(lo), away(hi), scale=GRAIN_SCALE, rough=0.9, ramp=(0.44, 0.56)))
    return make


def _patch_material(base, n, R, expwy):
    """観点 5 の patch: 補修跡の材質（元の路面より暗く、細かい粒の新しいアスファルト）"""
    lo, hi = _ramp_colors(base)
    k = 0.72 if expwy else 0.70
    return R.noisy_material(f"r{n}_marking_patch_{base.name}", tuple(x * k for x in lo), tuple(x * k for x in hi), scale=90.0, rough=0.85,
                            ramp=(0.47, 0.53))


# 補修跡の形（タイルの (u, v - voff)。u は描く向き a、v はその左）。一般道路は四角の継ぎ当て 2 つ、高速は車輪の通る所の長い帯。
# タイルの辺にかけない（タイルごとに同じ絵なので、辺をまたぐと継ぎ目で切れる）
_PATCH_STREET = (((-3.3, -1.5), (0.6, 2.1)), ((0.9, 2.4), (-2.2, -1.2)))
_PATCH_EXPWY = (((-3.8, 2.6), (-2.0, -0.8)),)


def _patches(M, plan, voff, expwy):
    out = []
    for (u0, u1), (v0, v1) in (_PATCH_EXPWY if expwy else _PATCH_STREET):
        rect = [(u0, v0 + voff), (u1, v0 + voff), (u1, v1 + voff), (u0, v1 + voff)]
        for pv in plan.paves:   # 路面の板の内だけ（凸の多角形どうしの重なり）
            pts = rect
            for nn, c in M._inset_planes(pv, 0.0):
                pts = M._clip(pts, nn, c)
                if len(pts) < 3:
                    break
            if len(pts) >= 3 and abs(M._area(pts)) > 1e-3:
                out.append(pts)
    return out


SNOW_PATCHY = {"patchy": (0.56, 0.58), "buried": (0.47, 0.49)}   # ノイズの段（上が雪）。patchy は 3 割ほど、buried は 6 割ほどが雪


def _snow_material(kind, base, n, R, render):
    """観点 10: 雪の絵の路面。packed は圧雪（路面から雪へ 6 割寄せたまだら）、wet は濡れて暗い路面（0.7 倍・照りを強く）"""
    lo, hi = _ramp_colors(base)
    if kind in SNOW_PATCHY:   # 残雪のまだら: 黒い路面に、世界座標のまだらで雪が残る（白線は路面の上なので、雪の所では埋もれて見える）
        snow = render.ROAD_SNOW_RGB
        a = tuple((x + y) / 2 for x, y in zip(lo, hi))
        return _world(R.noisy_material(f"r{n}_marking_{kind}_{base.name}", a, snow, scale=0.8, rough=0.9, emit=0.1, ramp=SNOW_PATCHY[kind]))
    if kind == "packed":
        snow = render.ROAD_SNOW_RGB
        mix = lambda c, t: tuple(x + (s - x) * t for x, s in zip(c, snow))
        return R.noisy_material(f"r{n}_marking_packed_{base.name}", mix(lo, 0.50), mix(hi, 0.68), scale=35.0, rough=0.9, emit=0.08,
                                ramp=(0.40, 0.60))
    return R.noisy_material(f"r{n}_marking_wet_{base.name}", tuple(x * 0.7 for x in lo), tuple(x * 0.7 for x in hi), scale=60.0, rough=0.35,
                            spec=0.8, ramp=(0.47, 0.53))
