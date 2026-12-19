"""精細化のラウンド（#934）の、空港の描き分け。blender/refine/round.py が AMI_FAMILY=airport のときに読む。

土台は今の本番（render.py と tools/blender/sheetlib/airport.py）。ROUND_SETTINGS: ラウンドの鍵 → 設定。
apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ本番の関数・値・色を差し替える（sheetlib は書き換えない）。
描くプロセスは対象ごとに別（render_parallel.py）で、この系統の対象は空港の 14 個だけなので、ここで差し替えても、ほかの物の絵は変わらない。

案の鍵は "<観点><案>"（例: A2wide）。どれも空の土台に 1 つの差分だけを載せる（前の案に積まない）。
選んだ組の版は、ユーザーが観点ごとに選んだ後に {**a, **b, ...} で作る（設定のキーは観点ごとに別なので重ならない）。
"0copy" は作りの確かめ: 下で写した色の関数（今の値のまま）に差し替えるだけで、今の src/ と同じ絵になるか（アイコン・カーソルのセルを除く）。

設定のキー（どれも無くてよい。観点ごとに 1 つ）:
    joint:   エプロンの目地（A2）。"wide" 目地を 1px 強に（左右の対称な距離で幅 0.021 升）/ "big" 1/2 升ごとの大きい板 / "tone" 板ごとに色を少し変える
    stain:   舗装の汚れ（A3）。"oil" エプロンの油の染み / "rub" 滑走路の真っすぐの升の主脚の帯のゴム跡 / "both" 油と rub /
             "rubend" 端の升の末端の線より奥のゴム跡（番号の黒い縁取りに見えたので落とした案。比べのために残す）
    edge:    舗装と路肩の境（A4）。"dark" 暗い縁線 / "soft" 路肩の外の縁を草（雪）の色へぼかす / "yellow" 誘導路の縁の黄色の線
    guide:   誘導線（A5）。"bold" 太く / "outline" 黒い縁取り
    rwmark:  滑走路の中心の破線と番号（A6）。"num" 番号を大きく・太く（横断帯・末端の線を手前へ寄せる）/ "dash" 破線を太く・長く
    snow:    雪の絵（A10）。"blend" 舗装と路肩の境をぼかす / "mark" 黄色を夏の色に濃く / "dark" 舗装を除雪した暗い色に

葉を足すときの注意（2026-12-19、ラウンド 1 の準備）:
- モジュールは sys.modules["sheetlib.airport"] から引く（docs/reference/way-addon.md の 8.2.4）。airport_sheet は KINDS・_build・各色の関数・
  LINE などの定数を、描くときにモジュールの名前で引くので、モジュールの名前を書き換えれば効く
- 過走帯の色の関数は AIRPORT_BUILDINGS["overrun"]["colour"] に関数そのものが入っているので、overrun_colour を書き換えても効かない
- 色ごとに 1 つの板（mesh）で、まだらの材質は板ごとの座標なので、板の外接箱が変わると色の粒が全体でずれる。土台との差の画素を数えるときは注意
- 色の格子は 1 升 200 分割（0.005 升 ≒ 縦 0.32px）。幅は格子の数で効く（目地の 1/3 升の線は 1 区画しか取れていない）
- 新しい色の名前は _RGB[False]・_RGB[True]・_GRAIN の 3 か所に足す（雪の色が無いと雪の行で止まる）
"""
import math
import sys

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
    "0copy": {"copy": True},  # 作りの確かめ: 写した色の関数（今の値）だけに差し替える
}

# 観点 → 案 → 土台との差分（案は同じ土台から作る）
_CASES = {
    "A2": {"wide": {"joint": "wide"}, "big": {"joint": "big"}, "tone": {"joint": "tone"}},
    "A3": {"oil": {"stain": "oil"}, "rub": {"stain": "rub"}, "both": {"stain": "both"}, "rubend": {"stain": "rubend"}},
    "A4": {"dark": {"edge": "dark"}, "soft": {"edge": "soft"}, "yellow": {"edge": "yellow"}},
    "A5": {"bold": {"guide": "bold"}, "outline": {"guide": "outline"}},
    "A6": {"num": {"rwmark": "num"}, "dash": {"rwmark": "dash"}},
    "A10": {"blend": {"snow": "blend"}, "mark": {"snow": "mark"}, "dark": {"snow": "dark"}},
}
for _v, _cs in _CASES.items():
    for _c, _d in _cs.items():
        ROUND_SETTINGS[f"{_v}{_c}"] = dict(_d)

_KEYS = {"copy", "joint", "stain", "edge", "guide", "rwmark", "snow"}


def _mod():
    return sys.modules["sheetlib.airport"]


def _lin(srgb):
    """sRGB（0〜255）→ 線形"""
    return tuple(((c / 255) / 12.92) if c / 255 <= 0.04045 else (((c / 255) + 0.055) / 1.055) ** 2.4 for c in srgb)


def _mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


def _hash(*k):
    """整数の組 → 0〜1 の決まった値（形の乱れ。乱数の種に依らない）"""
    h = 2166136261
    for x in k:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5BD1E995) & 0xFFFFFFFF
    h ^= h >> 15
    return h / 0xFFFFFFFF


# ---- 写した色の関数（sheetlib/airport.py の runway_colour・rw_shoulder_colour・apron_colour の、寸法を引数にした物。既定は今の値） ----
RW = dict(keys=(0.12, 0.55), thr=(0.60, 0.66), dash_hw=0.02, dash=None, num=None)


def _runway_colour(A, P):
    def runway_colour(r, u, v):
        a_ = A.arms(r)
        if not a_:
            return A.ASPHALT if abs(u - 0.5) < 0.4 and abs(v - 0.5) < 0.4 else None
        through_ns = (r & (A.N | A.S)) == (A.N | A.S)
        through_ew = (r & (A.E | A.W)) == (A.E | A.W)
        if len(a_) == 1:
            side = A.OPP[a_[0]]
            t = A.dist_from(side, u, v)
            c = u if side in (A.N, A.S) else v
            k0, k1 = P["keys"]
            if k0 <= t < k1 and 0.04 <= c < 0.96 and int((c - 0.04) / 0.0767) % 2 == 0:
                return A.WHITE  # 横断帯
            if P["thr"][0] <= t < P["thr"][1]:
                return A.WHITE  # 末端の線
            return A.number_colour(side, u, v) or P.get("end_fill", lambda *_: A.ASPHALT)(side, t, c)
        hw = P["dash_hw"]

        def dashed(s):
            if P["dash"] is None:
                return (s * 3) % 1 < 0.5
            d0, d1 = P["dash"]
            return d0 <= s < d1
        if (through_ns or (not through_ew and r & (A.N | A.S))) and abs(u - 0.5) < hw and dashed(v):
            return A.WHITE  # 中心の破線
        if (through_ew or (not through_ns and r & (A.E | A.W))) and abs(v - 0.5) < hw and dashed(u):
            return A.WHITE
        for b in a_:  # 脇の誘導路へ出る黄色の線（T 字）
            if (b in (A.N, A.S) and through_ew) or (b in (A.E, A.W) and through_ns):
                t = A.dist_from(b, u, v)
                c = u if b in (A.N, A.S) else v
                if t < 0.5 and abs(c - 0.5) < A.LINE:
                    return A.YELLOW
        if P.get("mid_fill") and r in (A.N | A.S, A.E | A.W):  # 真っすぐの升だけ（曲がり・T 字・十字には付けない）
            return P["mid_fill"](v if r == A.N | A.S else u, u if r == A.N | A.S else v)
        return A.ASPHALT
    return runway_colour


def _rw_shoulder_colour(A, P):
    def rw_shoulder_colour(axis, side, r, u, v):
        a_ = A.arms(r)
        if A.is_corner(r):
            s1, s2 = A.OPP[a_[0]], A.OPP[a_[1]]
            if s2 in ((A.E, A.W) if axis == "ns" else (A.N, A.S)):
                s1, s2 = s2, s1
            w1, w2 = A.RW_W, A.TX_W
            a, b = A.dist_from(s1, u, v), A.dist_from(s2, u, v)
            F = A.FILLET
            paved = a < w1 or b < w2 or (a < w1 + F and b < w2 + F and (a - (w1 + F)) ** 2 + (b - (w2 + F)) ** 2 >= F ** 2)
            if not paved:
                return None
            if a < A.RW_IN:
                if A.RW_IN - 0.045 <= a < A.RW_IN - 0.015 and b >= w2:
                    return A.WHITE
                return A.ASPHALT
            return A.SHOULDER
        if not a_:
            return None
        d = A.dist_from(A._inner_side(side, axis == "ns"), u, v)
        if d >= A.RW_W:
            return None
        end = len(a_) == 1
        t = A.dist_from(A.OPP[a_[0]], u, v) if end else 1.0
        k0, k1 = P["keys"]
        h0, h1 = P["thr"]
        if d < A.RW_IN:
            if end and k0 <= t < k1 and d < A.RW_IN - 0.05 and int((d + 0.01) / 0.07) % 2 == 0:
                return A.WHITE
            if end and h0 <= t < h1:
                return A.WHITE
            if A.RW_IN - 0.045 <= d < A.RW_IN - 0.015 and (not end or t >= h0):
                return A.WHITE
            return A.ASPHALT
        return A.SHOULDER
    return rw_shoulder_colour


def _apron_colour(A, P):
    mode = P.get("joint")
    if mode is None:
        return A.apron_colour  # 今の関数のまま

    def apron_colour(u, v):
        J = 2 if mode == "big" else A.JOINTS
        if mode == "wide":
            # 左右に対称な距離で測る（今の関数は (t*3)%1 で測るので、1/3 升の線が格子の 1 区画、升の辺が 2 区画になる）
            for t in (u, v):
                if abs(t * J - round(t * J)) / J < 0.0105:
                    return A.JOINT
            return A.CONCRETE
        for t in (u, v):
            f = (t * J) % 1
            if f < A.JOINT_W or f > 1 - A.JOINT_W:
                return A.JOINT
        if mode == "tone":
            k = _hash(int(u * J), int(v * J), 7)
            return "concrete_dk" if k < 0.34 else ("concrete_lt" if k > 0.67 else A.CONCRETE)
        return A.CONCRETE
    return apron_colour


# ---- 汚れ（A3） ----
def _stain_spots(r):
    """エプロンのつながり方 r ごとの油の染み: [(u, v, 半径, 縦横比, 傾き)]。升に 1〜2 か所、つながり方で場所を変える"""
    n = 1 + int(_hash(r, 1) * 2)
    out = []
    for i in range(n):
        u = 0.18 + 0.64 * _hash(r, i, 2)
        v = 0.18 + 0.64 * _hash(r, i, 3)
        rad = 0.035 + 0.03 * _hash(r, i, 4)
        out.append((u, v, rad, 0.55 + 0.4 * _hash(r, i, 5), math.pi * _hash(r, i, 6)))
    return out


def _stain_at(r, u, v):
    """油の染み: "oil"（芯）・"oil_halo"（にじみ）・None"""
    best = None
    for su, sv, rad, asp, th in _stain_spots(r):
        du, dv = u - su, v - sv
        x = du * math.cos(th) + dv * math.sin(th)
        y = (-du * math.sin(th) + dv * math.cos(th)) / asp
        # 縁を角度でゆらす（同じ円を繰り返さない）
        ang = math.atan2(y, x)
        rr = rad * (1 + 0.25 * math.sin(3 * ang + 7 * _hash(su * 1000)) + 0.15 * math.sin(5 * ang + 3 * _hash(sv * 1000)))
        d = math.hypot(x, y)
        if d < rr * 0.55:
            return "oil"
        if d < rr:
            best = "oil_halo"
    return best


def _rubber_mid(s, c):
    """真っすぐの升のゴム跡。主脚の通る 2 本の帯に、とぎれとぎれの筋（升の中で同じ形を繰り返さない。升の辺で切れても目立たない薄さ）"""
    for g in (0.37, 0.63):
        x = c - g
        if abs(x) < 0.075:
            k = int((x + 0.075) / 0.0125)
            seg = int((s + 0.37 * _hash(k, 5)) / 0.09)
            p = 0.42 - 0.30 * abs(x) / 0.075
            if _hash(k, seg, int(g * 100), 9) < p:
                return True
    return False


def _rubber_at(t, c):
    """滑走路の端の升の、末端の線より奥（t ≥ 0.66）のゴム跡。主脚の通る 2 本の帯に、とぎれとぎれの筋。奥ほど濃い"""
    if t < 0.68:
        return False
    for g in (0.37, 0.63):  # 主脚の通る帯の中心（升の幅の中の位置）
        x = c - g
        if abs(x) < 0.075:
            k = int((x + 0.075) / 0.0125)          # 帯を細い筋に分ける
            seg = int((t + 0.37 * _hash(k, 3)) / 0.07)  # 筋を長さ 0.07 升ごとに切る（筋ごとにずらす）
            p = 0.45 + 0.50 * min(1.0, (t - 0.68) / 0.2) - 0.30 * abs(x) / 0.075
            if _hash(k, seg, int(g * 100)) < p:
                return True
    return False


# ---- 境の検出（A4・A10）----
_PAVED = None


def _near(fn, r, u, v, want, e, steps=3):
    """(u, v) から e までの格子の上（8 方向・steps 段）で、色が want に入る所があるか。あれば一番近い段（1〜steps）。升の外は見ない"""
    for k in range(1, steps + 1):
        d = e * k / steps
        for du, dv in ((d, 0), (-d, 0), (0, d), (0, -d), (d * 0.707, d * 0.707), (-d * 0.707, d * 0.707),
                       (d * 0.707, -d * 0.707), (-d * 0.707, -d * 0.707)):
            uu, vv = u + du, v + dv
            if 0 <= uu < 1 and 0 <= vv < 1 and fn(r, uu, vv) in want:
                return k
    return 0


def _tile_edge_dist(A, kind, side, r, u, v):
    """路肩の升で、隣の升の舗装（誘導路・滑走路）に接する升の辺までの距離（升）。接しなければ 1"""
    a_ = A.arms(r)
    if kind in ("shoulder", "outer"):
        if A.is_corner(r):
            return min(A.dist_from(A.OPP[a_[0]], u, v), A.dist_from(A.OPP[a_[1]], u, v))
        if not a_:
            return 1.0
        if kind == "outer" and len(a_) == 1:
            return 1.0  # 路肩の端の升の内の辺は、曲がりの升の外側の弧（路肩）に接する。舗装には接しない
        axis_ns = (r & (A.N | A.S)) == (A.N | A.S) if len(a_) >= 3 else bool(r & (A.N | A.S))
        return A.dist_from(A._inner_side(side, axis_ns), u, v)
    if kind == "rw_shoulder" and A.is_corner(r):
        axis = side[0]
        s1, s2 = A.OPP[a_[0]], A.OPP[a_[1]]
        if s2 in ((A.E, A.W) if axis == "ns" else (A.N, A.S)):
            s1, s2 = s2, s1
        return A.dist_from(s2, u, v)  # 誘導路の側の辺
    return 1.0


def apply(cfg, n, R, render):
    if not cfg:
        return
    bad = set(cfg) - _KEYS
    assert not bad, f"airport の apply が知らない鍵: {sorted(bad)}"
    A = _mod()
    st = {"snow": False, "kind": None, "side": None}

    # 描いている種類と雪かを覚える（色の関数は雪を知らないので、_build を包む）
    build0 = A._build

    def _build(colour_fn, r, snow):
        st["snow"] = snow
        return build0(colour_fn, r, snow)
    A._build = _build
    kinds0 = dict(A.KINDS)
    for k, f in kinds0.items():
        A.KINDS[k] = (lambda k, f: lambda side: (st.update(kind=k, side=side), f(side))[1])(k, f)

    def color(name, summer, snow, grain):
        A._RGB[False][name], A._RGB[True][name] = summer, snow
        A._GRAIN[name] = grain

    # 写した色の関数（0copy と、寸法を変える案の土台）
    P = dict(RW)
    P["joint"] = None
    A.runway_colour = _runway_colour(A, P)
    A.rw_shoulder_colour = _rw_shoulder_colour(A, P)

    S0, C0 = A._RGB[False], A._RGB[True]

    # A2 エプロンの目地
    if "joint" in cfg:
        P["joint"] = cfg["joint"]
        A.apron_colour = _apron_colour(A, P)
        if cfg["joint"] == "tone":
            color("concrete_dk", tuple(x * 0.93 for x in S0[A.CONCRETE]), tuple(x * 0.96 for x in C0[A.CONCRETE]), A._GRAIN[A.CONCRETE])
            color("concrete_lt", tuple(x * 1.07 for x in S0[A.CONCRETE]), tuple(min(1, x * 1.03) for x in C0[A.CONCRETE]), A._GRAIN[A.CONCRETE])

    # A3 汚れ
    if "stain" in cfg:
        if cfg["stain"] in ("oil", "both"):
            color("oil_halo", tuple(x * 0.78 for x in S0[A.CONCRETE]), C0[A.CONCRETE], (0.85, 1.10))
            color("oil", tuple(x * 0.52 for x in S0[A.CONCRETE]), C0[A.CONCRETE], (0.80, 1.15))
            apron0 = A.apron_colour
            line0 = A.apron_line_colour

            def stained(c, r, u, v):
                if c in (A.CONCRETE,) and not st["snow"]:  # 雪の絵は雪に埋もれて見えない（染みは描かない）
                    s = _stain_at(r, u, v)
                    if s:
                        return s
                return c
            A.KINDS["apron"] = (lambda side: (st.update(kind="apron", side=side),
                                              lambda r, u, v: stained(apron0(u, v), r, u, v))[1])
            A.KINDS["apron_line"] = (lambda side: (st.update(kind="apron_line", side=side),
                                                   lambda r, u, v: stained(line0(r, u, v), r, u, v))[1])
        if cfg["stain"] in ("rub", "both", "rubend"):
            color("rubber", (0.011, 0.011, 0.012), (0.30, 0.33, 0.38), (0.80, 1.20))
        if cfg["stain"] in ("rub", "both"):
            P["mid_fill"] = lambda s_, c_: "rubber" if _rubber_mid(s_, c_) else A.ASPHALT
        if cfg["stain"] == "rubend":

            def end_fill(side, t, c):
                if _rubber_at(t, c):
                    return "rubber"
                return A.ASPHALT
            P["end_fill"] = end_fill

    # A4 舗装と路肩の境
    if "edge" in cfg:
        mode = cfg["edge"]
        e = {"dark": 0.022, "soft": 0.036, "yellow": 0.022}[mode]
        color("edge_dark", tuple(x * 0.50 for x in S0[A.SHOULDER]), (0.58, 0.62, 0.68), (0.85, 1.10))
        grass, snowg = _lin((74, 138, 46)), _lin((226, 228, 238))
        color("edge_soft1", _mix(S0[A.SHOULDER], grass, 0.55), _mix(C0[A.SHOULDER], snowg, 0.55), (0.85, 1.12))
        color("edge_soft2", _mix(S0[A.SHOULDER], grass, 0.25), _mix(C0[A.SHOULDER], snowg, 0.25), (0.82, 1.18))
        paved = {A.ASPHALT, A.WHITE, A.YELLOW}
        k0 = dict(A.KINDS)
        for kind, f in k0.items():
            if kind in ("apron", "apron_line", "runway"):
                continue
            if mode == "yellow" and kind == "rw_shoulder":
                continue

            def wrap(side, kind=kind, f=f):
                fn = f(side)

                def g(r, u, v):
                    c = fn(r, u, v)
                    if c != A.SHOULDER:
                        return c
                    if mode == "soft":
                        k = _near(fn, r, u, v, {None}, e, steps=2)
                        return c if not k else ("edge_soft1" if k == 1 else "edge_soft2")
                    hit = _tile_edge_dist(A, kind, side, r, u, v) < e or _near(fn, r, u, v, paved, e, steps=3)
                    if not hit:
                        return c
                    return "edge_dark" if mode == "dark" else A.YELLOW
                return g
            A.KINDS[kind] = wrap

    # A5 誘導線
    if "guide" in cfg:
        if cfg["guide"] == "bold":
            A.LINE = 0.026
        else:
            color("outline", (0.018, 0.018, 0.020), (0.30, 0.32, 0.36), (0.9, 1.1))
            OUT = 0.016
            for kind in ("taxiway", "apron_line"):
                f = A.KINDS[kind]

                def wrap(side, f=f):
                    fn = f(side)

                    def g(r, u, v):
                        c = fn(r, u, v)
                        if c in (A.ASPHALT, A.CONCRETE, A.JOINT):
                            line = A.LINE
                            A.LINE = line + OUT
                            try:
                                c2 = fn(r, u, v)
                            finally:
                                A.LINE = line
                            if c2 == A.YELLOW:
                                return "outline"
                        return c
                    return g
                A.KINDS[kind] = wrap

    # A6 滑走路の中心の破線と番号
    if "rwmark" in cfg:
        if cfg["rwmark"] == "num":
            P["keys"], P["thr"] = (0.06, 0.40), (0.44, 0.50)
            A.NUM_T0, A.NUM_T1 = 0.56, 0.97
            A.NUM_W, A.NUM_GAP = 0.17, 0.05
        else:
            P["dash_hw"], P["dash"] = 0.032, (0.2, 0.8)

    # A10 雪の絵
    if "snow" in cfg:
        mode = cfg["snow"]
        if mode == "mark":
            C0[A.YELLOW] = S0[A.YELLOW]
        elif mode == "dark":
            C0[A.ASPHALT] = (0.30, 0.33, 0.38)
            C0[A.CONCRETE] = (0.46, 0.49, 0.54)
            C0[A.JOINT] = (0.34, 0.37, 0.42)
        else:  # blend: 路肩の雪の、舗装に接する所を 3 段でぼかす（雪の絵だけ）
            for i, t in enumerate((0.72, 0.48, 0.24), 1):
                color(f"slush{i}", S0[A.SHOULDER], _mix(C0[A.SHOULDER], C0[A.ASPHALT], t), (0.88, 1.10))
            e = 0.05
            paved = {A.ASPHALT, A.WHITE, A.YELLOW}
            k0 = dict(A.KINDS)
            for kind, f in k0.items():
                if kind in ("apron", "apron_line", "runway"):
                    continue

                def wrap(side, kind=kind, f=f):
                    fn = f(side)

                    def g(r, u, v):
                        c = fn(r, u, v)
                        if c != A.SHOULDER or not st["snow"]:
                            return c
                        dt = _tile_edge_dist(A, kind, side, r, u, v)
                        k = min(3, int(dt / (e / 3)) + 1) if dt < e else 0
                        k2 = _near(fn, r, u, v, paved, e, steps=3)
                        ks = [x for x in (k, k2) if x]
                        return f"slush{min(ks)}" if ks else c
                    return g
                A.KINDS[kind] = wrap
