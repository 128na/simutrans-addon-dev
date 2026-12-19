"""精細化のラウンド（#915）の、踏切の描き分け。blender/refine/round.py が AMI_FAMILY=crossing のときに読む。

対象（round.py の FAMILIES の crossing）: 線路 × 道路の踏切（ami_crossing_road_<道路 4>）、狭軌 × 道路（ami_crossing_narrow_road_<道路 4>）、
狭軌 × 線路（ami_crossing_narrow_rail。このラウンドの案は掛けない。観点 11 は外した）。
土台は今の本番（render.py の踏切の SHEETS と tools/blender/sheetlib/crossing.py）。踏切は道路のシートを src/ から写す（下地は変えない）。

ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ sheetlib.crossing の定数と
_deck（踏板・レールの頭と溝）・_assembly（遮断機・警報機 1 基）を差し替える。描くプロセスは対象ごとに別（render_parallel.py）で、
この系統の対象は踏切だけなので、ここで差し替えても、ほかの物の絵は変わらない。本番の src/・dist/・sheetlib は変えない。

案は土台（空の辞書 = 今の本番）に、1 つの観点の差分だけを載せる（スキル refine-rounds の「案と選んだ組の書き方」）。
鍵は <観点番号><短い名前>（round.py の pak 側が [0-9A-Za-z]+ だけを受けるので、アンダースコアを使わない）。
寸法の単位は 1 ≈ 1.15m、画面で直線の向き 1 ≈ 7.2px（docs/reference/way-addon.md の 12 章）。2px 効かせるには 0.28 以上にする。

設定のキー（どれも無くてよい。値の意味は _apply_* の説明）:
    panel: 夏の踏板の材質（("noisy", 暗い色, 明るい色, Scale, ramp) か ("flat", 色, 粗さ)）
    panel_snow: 雪の絵の踏板の材質（同じ形）
    joints: 踏板を横切る目地 (間隔, 幅, 色)。線路に沿って間隔ごと（タイルの辺から数える）
    edge: 踏板の縁の帯 (幅, 色, 粗さ, 金属[, 夏の絵だけか])。踏板の両縁（道路の側）に重ねる
    flange_w: レールの内側の溝の幅（土台 0.10）
    head_w: レールの頭の幅（外側の縁を内側の縁 + この幅に。土台は 0.14）
    wheel: 車輪の通る所の帯 (幅, 色, 粗さ, 雪の絵だけか)。線路に沿う位置は車線の中心 ±1.8 から ±0.8
    oil: 車線の中心の油の染み (線路に沿う幅, 暗い色, 明るい色, Scale)
    snow_shoulder: 雪の絵の踏板のうち、車道の外（線路に沿う位置 |s| > この値）にだけ雪の帯を残す (値, 色)
    snow_clear: 雪の絵の踏板を、線路に沿う位置 |s| <= この値だけ夏のゴムにし、外は土台の雪の踏板のまま（踏板を 3 本に分ける。
        snow_shoulder の薄い雪の板の下に暗い側面が見えた欠点を直した形。選んだ組の鍵 "1" で使う）
    const: sheetlib.crossing の定数を差し替える（{名前: 値}）
    arm_tip: 遮断かんの先端の反射板 (線路に沿う長さ, 太さ, 色, 発光)
    plate2: 警報灯の下の 2 段目の板 (横, 縦, 中心の高さ)
    halo: 閉じた絵の赤い灯の後ろの光輪 (大きさ, 色, 発光)
"""
import math
import sys

ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか。2026-12-19、9 枚とも全画素が一致）
}

# 観点 → 案 → 土台との差分
_CASES = {
    # 1 踏板の肌（今は一色の黒灰のゴム）
    "1": {
        # 道路の路面 1bin の下敷き: 2 値に近い粒（段 0.47〜0.53）。1bin の Scale 60・色差 0.085 では差の中央値が 4 で見えなかったので、
        # 粒を粗く（Scale 30、約 2px）、2 色を離した（0.03〜0.17）
        "grain": {"panel": ("noisy", (0.03, 0.03, 0.035), (0.17, 0.17, 0.175), 30.0, (0.47, 0.53))},
        # ゴムの板の継ぎ目: 線路に沿って 1.25 おき（約 9px）に幅 0.28（約 2px）の暗い目地
        "joint": {"joints": (1.25, 0.28, (0.012, 0.012, 0.014))},
        # 材質をコンクリートの板に（明るい灰のまだら。古い踏切の敷板）
        "conc": {"panel": ("noisy", (0.30, 0.30, 0.29), (0.40, 0.40, 0.385), 25.0, (0.40, 0.60))},
    },
    # 2 踏板と路面の縁
    "2": {
        # 縁に暗い溝（段の影）: 両縁 0.28
        # 初めは雪の絵にも掛けたが、雪の踏板の奥の縁に真っ黒の線が 1 本だけ出て浮いたので、夏の絵だけにした（溝は雪で埋まる）
        "groove": {"edge": (0.28, (0.008, 0.008, 0.009), 0.9, 0.0, True)},
        # 縁に鋼の縁金: 両縁 0.25 の明るい灰
        "frame": {"edge": (0.25, (0.50, 0.50, 0.48), 0.5, 0.0)},
        # 踏板を明るくして路面との色差を大きく（0.075 → 0.17）
        "light": {"panel": ("flat", (0.17, 0.17, 0.175), 0.9)},
    },
    # 3 レールの頭と溝（頭は既に路面軌道の 1brighthg と同じ明るさ・幅 0.14。溝は 0.10）
    "3": {
        # 溝を太く（0.10 → 0.22、約 1.6px）
        "groove": {"flange_w": 0.22},
        # 頭を太く（0.14 → 0.22）。隣の線路のタイルのレールとの辺の段を見る
        "wide": {"head_w": 0.22},
    },
    # 4 遮断かん（縞 0.4・太さ 0.1）
    "4": {
        "fine": {"const": {"ARM_STRIPE": 0.2}},
        "bold": {"const": {"ARM_STRIPE": 0.7, "ARM_W": 0.16}},
        # 先端に赤い反射板（長さ 0.35・太さ 0.22）
        "tip": {"arm_tip": (0.35, 0.22, (0.95, 0.06, 0.04), 1.0)},
    },
    # 5 柱と X 字の標識（板の長さ 1.3・幅 0.22。柱の太さ 0.12 は約 0.9px で、細くする案は作れない）
    "5": {
        # X を大きく（長さ 1.8・幅 0.32）、少し上げて灯と重ならないように
        "bigx": {"const": {"SIGN_L": 1.8, "SIGN_W": 0.32, "SIGN_Z": 2.95}},
        # 2 段の標識: 灯の下に黄の板（黒い縁）をもう 1 枚
        "plate": {"plate2": (0.75, 0.38, 1.55)},
    },
    # 6 警報灯（灯 0.2・背板 0.95×0.34）
    "6": {
        "big": {"const": {"LAMP_SIZE": 0.30, "LAMP_GAP": 0.40, "LAMP_PLATE": (1.20, 0.46, 0.05),
                          "_M_PLATE": ("crossing_plate_r1", (0.0, 0.0, 0.0), 1.0)}},
        # 閉じた絵の点いた灯の後ろに、一回り大きい橙の発光の板（光輪。層は二値に切られるので不透明の形で作る）
        # 初めの橙 (1.0, 0.45, 0.12)・発光 1.5 は灯ごと橙に見え、赤が抜けたので、暗い赤に替えた
        "halo": {"halo": (0.40, (0.85, 0.06, 0.03), 0.8)},
    },
    # 9 汚れ
    "9": {
        # ゴムの擦れ跡: 車輪の通る所（車線の中心 ±0.8）に明るい灰の帯 0.35
        "scuff": {"wheel": (0.35, (0.17, 0.17, 0.165), 0.95, False)},
        # 油の染み: 車線の中心に暗いまだらの染み（線路に沿う 0.7。道路に沿っては踏板の幅いっぱい）
        "oil": {"oil": (0.7, (0.008, 0.008, 0.010), (0.04, 0.035, 0.03), 18.0)},
    },
    # 10 雪（今は踏板全体が一色の雪 0.80）
    "10": {
        # 薄く積もった雪: 雪とぬかるみの灰のまだら
        "thin": {"panel_snow": ("noisy", (0.30, 0.31, 0.33), (0.80, 0.83, 0.88), 20.0, (0.45, 0.55))},
        # 轍: 車輪の通る所の雪を抜く（暗いぬかるみの帯 0.45）
        "rut": {"wheel": (0.45, (0.10, 0.10, 0.11), 0.9, True)},
        # 車道の雪を除けた形（道路の雪の絵と同じく車道は黒く、路肩 |s| > 3.4 だけ雪）
        "clear": {"snow_shoulder": (3.4, (0.80, 0.83, 0.88))},
    },
}
for _v, _cs in _CASES.items():
    for _c, _d in _cs.items():
        ROUND_SETTINGS[_v + _c] = dict(_d)

# 選んだ組（2026-12-19、ユーザーの言葉「１変えない ２変えない ３groove ４変えない ５変えない ６big ９変えない 10clear」）:
# 3groove・6big・10clear を重ねる。キーは flange_w・const・snow_clear で重ならない。
# 10clear は、路肩の雪の帯（薄い板）の下に夏のゴムの踏板の暗い側面が見えたので、形を直した: 踏板そのものを線路に沿って
# 路肩（雪の材質）・車道（ゴム）・路肩（雪）の 3 つに分ける（snow_clear）。路肩の側面も雪の色になり、路肩は土台の雪の踏板と同じ形になる
ROUND_SETTINGS["1"] = {**_CASES["3"]["groove"], **_CASES["6"]["big"], "snow_clear": _CASES["10"]["clear"]["snow_shoulder"][0]}
assert len(ROUND_SETTINGS["1"]) == 3

LANE_WHEELS = (-2.6, -1.0, 1.0, 2.6)  # 車輪の通る所（線路に沿う位置。車線の中心 ±1.8 から ±0.8）
LANE_CENTERS = (-1.8, 1.8)


def apply(cfg, n, R, render):
    C = sys.modules["sheetlib.crossing"]
    K = sys.modules["sheetlib.core"]
    from mathutils import Vector

    for k, v in cfg.get("const", {}).items():
        assert hasattr(C, k), k
        setattr(C, k, v)

    def mat_spec(spec, name):
        if spec[0] == "noisy":
            _, lo, hi, scale, ramp = spec
            return lambda: R.noisy_material(name, lo, hi, scale=scale, rough=0.9, ramp=ramp)
        _, rgb, rough = spec
        return (name, rgb, rough)

    if "panel" in cfg:
        C._M_PANEL = mat_spec(cfg["panel"], f"r{n}_panel")
    if "panel_snow" in cfg:
        C._M_PANEL_SNOW = mat_spec(cfg["panel_snow"], f"r{n}_panel_snow")
    if "snow_shoulder" in cfg:
        C._M_PANEL_SNOW = C._M_PANEL  # 車道は夏と同じゴム。路肩だけ雪の帯を足す（下）
    if "flange_w" in cfg:
        C.FLANGE_W = cfg["flange_w"]

    orig_deck, orig_assembly = C._deck, C._assembly

    def frame(track_path):
        d = (track_path[1] - track_path[0]).normalized()
        return Vector((d.x, d.y, 0.0)), math.atan2(d.y, d.x)

    def flat_box(d, rot, s, along, across, top, mat, name, u=0.0):
        """線路に沿う位置 s・道路に沿う位置 u に、線路に沿う長さ along・道路に沿う長さ across の薄い板（上面 top）"""
        nrm = Vector((-d.y, d.x, 0.0))
        c = d * s + nrm * u
        return K.mesh_object(name, *K.box(c.x, c.y, top - 0.002, along, across, 0.004, rot=rot), mat)

    def across_boxes(d, rot, s, along, top, mat, name, rail):
        """踏板を道路に沿って横切る板。レールの頭と溝の所は抜く（板をレールより上に置くので、レールを覆わない）"""
        half, r_in, r_out = C.PANEL_HALF, rail[0] - C.FLANGE_W, rail[1]
        spans = ((-half, -r_out), (-r_in, r_in), (r_out, half))
        return [flat_box(d, rot, s, along, b - a, top, mat, name, u=(a + b) / 2) for a, b in spans]

    def deck(track_path, snow, datums, rail):
        if "head_w" in cfg:
            rail = (rail[0], rail[0] + cfg["head_w"], rail[2])
        obs = orig_deck(track_path, snow, datums, rail)
        top = rail[2] + 0.006  # 踏板（上面 rail[2]）とレールの頭（+0.002）の上。近すぎると踏板と奥行きを取り合って欠ける。レールの所は抜く
        d, rot = frame(track_path)
        half = C.PANEL_HALF
        extra = []
        if "joints" in cfg:
            pitch, w, rgb = cfg["joints"]
            m = K.make_material((f"r{n}_joint", rgb, 0.9))
            k = int(K.TILE / 2 / pitch)
            for i in range(-k, k + 1):
                extra += across_boxes(d, rot, i * pitch, w, top, m, "crossing_joint", rail)
        if "edge" in cfg:
            w, rgb, rough, metal, *summer_only = cfg["edge"]
            m = K.make_material((f"r{n}_edge", rgb, rough, metal))
            for sgn in ((-1, 1) if not (snow and summer_only and summer_only[0]) else ()):
                extra.append(flat_box(d, rot, 0.0, K.TILE + 1.0, w, top, m, "crossing_edge", u=sgn * (half - w / 2)))
        if "wheel" in cfg:
            w, rgb, rough, snow_only = cfg["wheel"]
            if snow == snow_only:
                m = K.make_material((f"r{n}_wheel{'_snow' if snow else ''}", rgb, rough))
                for s in LANE_WHEELS:
                    extra += across_boxes(d, rot, s, w, top, m, "crossing_wheel", rail)
        if "oil" in cfg and not snow:
            along, lo, hi, scale = cfg["oil"]
            m = R.noisy_material(f"r{n}_oil", lo, hi, scale=scale, rough=0.4, ramp=(0.42, 0.58))
            for s in LANE_CENTERS:
                extra += across_boxes(d, rot, s, along, top, m, "crossing_oil", rail)
        if "snow_shoulder" in cfg and snow:
            lim, rgb = cfg["snow_shoulder"]
            m = K.make_material((f"r{n}_shoulder_snow", rgb, 0.9))
            ln = K.TILE / 2 + 1.0 - lim
            for sgn in (-1, 1):
                extra += across_boxes(d, rot, sgn * (lim + ln / 2), ln, top, m, "crossing_snow", rail)
        if "snow_clear" in cfg and snow:
            # 土台の雪の踏板（obs[0]。タイルの端から端までの 1 本）を消して、路肩（雪）・車道（夏のゴム）・路肩（雪）の 3 本に分けて作り直す
            import bpy
            lim = cfg["snow_clear"]
            panel = obs.pop(0)
            assert panel.name.startswith("crossing_panel"), panel.name
            bpy.data.objects.remove(panel, do_unlink=True)
            s0, s1 = track_path[0].dot(d.xy), track_path[1].dot(d.xy)
            rubber = K.make_material(C._M_PANEL, "crossing_panel")
            snow_m = K.make_material(C._M_PANEL_SNOW, "crossing_panel")
            for (a, b), m in (((s0, -lim), snow_m), ((-lim, lim), rubber), ((lim, s1), snow_m)):
                extra.append(C._strip([d.xy * a, d.xy * b], -half, half, rail[2], rail[2] + 0.3, m, "crossing_panel"))
        move = K.datum_move(datums["rail"])
        for ob in extra:
            if move is not None:
                for v in ob.data.vertices:
                    v.co += move
            K.clip_to_tile(ob)
        return obs + extra

    def assembly(pos, a, f, closed):
        obs = orig_assembly(pos, a, f, closed)
        p, av, fv = Vector((*pos, 0.0)), Vector((*a, 0.0)), Vector((*f, 0.0))
        face = math.atan2(av.y, av.x)
        if "arm_tip" in cfg:
            ln, w, rgb, emit = cfg["arm_tip"]
            m = K.make_material((f"r{n}_arm_tip", rgb, 0.5, 0.0, emit))
            g = p + av * C.GATE_IN
            pivot = g + Vector((0, 0, C.GATE_BOX[2] - C.ARM_W / 2))
            dv = av if closed else Vector((0, 0, 1))
            c = pivot + dv * (C.ARM_LEN - ln / 2)
            size = (ln, w, w) if closed else (w, w, ln)
            obs.append(K.mesh_object("crossing_arm_tip", *K.box(c.x, c.y, c.z, *size, rot=face), m))
        if "plate2" in cfg:
            sx, sz, z = cfg["plate2"]
            black = K.make_material(C._M_BLACK, "crossing_black")
            yellow = K.make_material(C._M_YELLOW, "crossing_yellow")
            c = p + Vector((0, 0, z))
            obs.append(K.mesh_object("crossing_plate2", *K.box(c.x, c.y, c.z, sx, 0.04, sz, rot=face), black))
            for sgn in (-1, 1):
                q = c + fv * sgn * 0.025
                obs.append(K.mesh_object("crossing_plate2_face", *K.box(q.x, q.y, q.z, sx - 0.12, 0.02, sz - 0.12, rot=face),
                                         yellow))
        if "halo" in cfg and closed:
            size, rgb, emit = cfg["halo"]
            m = K.make_material((f"r{n}_halo", rgb, 0.5, 0.0, emit))
            c = p + Vector((0, 0, C.LAMP_Z))
            for side in (-1, 1):
                for sgn in (-1, 1):
                    q = c + av * side * C.LAMP_GAP + fv * sgn * (C.LAMP_PLATE[2] / 2 + 0.005)
                    obs.append(K.mesh_object("crossing_halo", *_thin_box(K, q, size, face), m))
        return obs

    C._deck, C._assembly = deck, assembly


def _thin_box(K, q, size, face):
    """背板の面に貼る、size 角で厚み 0.01 の板（向かってくる側の向きに薄い）"""
    return K.box(q.x, q.y, q.z, size, 0.01, size, rot=face)
