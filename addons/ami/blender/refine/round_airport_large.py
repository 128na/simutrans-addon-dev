"""精細化のラウンド（#1057）の、大型の駐機場と 3×3 の格納庫の描き分け。blender/refine/round.py が AMI_FAMILY=airport_large のときに読む。

対象（round.py の FAMILIES の airport_large）: 大型の駐機場 ami_air_stop_large、3×3 の格納庫の建物 ami_hangar_3x3、口の升の車庫
ami_hangar_3x3_bay。土台は今の本番（render.py と tools/blender/sheetlib/airport.py の airport_stand_sheet・airport_hangar_sheet・
airport_hangar_bay_sheet）。

観点 × 案は LEAVES（形は leaves.py の冒頭）。案の差分は、描き分けの値（色・寸法・箱の並び）だけを持つ。apply が値を集めて、
sheetlib の口（airport_stand_sheet・airport_hangar_sheet・airport_hangar_bay_sheet の look）に渡す。sheetlib のモジュールの値は書き換えない。
格納庫の観点（1〜7）は、口の升の絵を持つ車庫（bay）のシートにも同じ look を渡す（口の升の壁・屋根・扉も同じに変わる）。

寸法: 1 升 = 10 単位 = 26.4m（_M は 1m の単位）。格納庫の座標は升（u は東、v は南。3×3 の北西の角が 0）で、口を南に置いて書く
（sheetlib が向きに回す）。格納庫は高さ 20m、壁の厚み 0.3、屋根の板 0.3、筋は 1 升を 6 分。壁の面から出す量は 0.03 以内（sheetlib が決める）。
"""

ROUND = "1"

_M = 10.0 / 26.4          # 1m（単位）
_T = 10.0                 # 1 升（単位）
_ROOF_SNOW = ("airport_snow_roof", (0.90, 0.93, 0.97), 0.9)   # airport.py の _SNOW_ROOF と同じ
_WALL = (0.434, 0.468, 0.515)    # airport.py の壁 _lin((176, 182, 190))
_ROOF = (0.188, 0.216, 0.254)    # airport.py の屋根 _lin((120, 128, 138))


def _mul(rgb, k):
    return tuple(round(c * k, 4) for c in rgb)


def _rand(*k):
    """整数の組 → 0〜1 の決まった値（染みの場所。乱数の種に依らない）"""
    h = 2166136261
    for x in k:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5BD1E995) & 0xFFFFFFFF
    h ^= h >> 15
    return h / 0xFFFFFFFF


# ---- 格納庫 --------------------------------------------------------------------------------------------
_SEAM = ("r1057_hangar_seam", _mul(_WALL, 0.55), 0.7)
_PANEL = ("r1057_hangar_panel", _mul(_WALL, 0.86), 0.7)
_PLINTH = ("r1057_hangar_plinth", (0.17, 0.18, 0.19), 0.8)
_EAVE = ("r1057_hangar_eave", _mul(_WALL, 0.50), 0.8)
_JOINT = ("r1057_hangar_roof_joint", _mul(_ROOF, 0.60), 0.7)
_TONES = (("r1057_hangar_roof_tone_a", _mul(_ROOF, 0.90), 0.7), ("r1057_hangar_roof_tone_b", _ROOF, 0.7),
          ("r1057_hangar_roof_tone_c", _mul(_ROOF, 1.10), 0.7))


def _vent(cu, cv):
    """換気塔: 4m 角・高さ 3m の箱、4 面に暗い羽板、上に笠（雪では雪色）。口を南に置いた座標（升）"""
    body = ("r1057_hangar_vent", (0.30, 0.31, 0.33), 0.6)
    louver = ("r1057_hangar_vent_louver", (0.09, 0.09, 0.10), 0.6)
    s = 2.0 * _M / _T        # 半分の幅（升）
    top = 3.0 * _M
    o = 0.02 / _T            # 羽板を面から出す量（升）
    m = 0.25 / _T            # 羽板の端を角から離す量（升）
    out = [(cu - s, cu + s, cv - s, cv + s, 0.0, top - 0.06, body, body),
           (cu - s - 0.004, cu + s + 0.004, cv - s - 0.004, cv + s + 0.004, top - 0.06, top, body, _ROOF_SNOW)]
    za, zb = 0.30, top - 0.30
    out += [(cu - s + m, cu + s - m, cv + s, cv + s + o, za, zb, louver, louver),    # 南
            (cu - s + m, cu + s - m, cv - s - o, cv - s, za, zb, louver, louver),    # 北
            (cu + s, cu + s + o, cv - s + m, cv + s - m, za, zb, louver, louver),    # 東
            (cu - s - o, cu - s, cv - s + m, cv + s - m, za, zb, louver, louver)]    # 西
    return tuple(out)


def _skylight():
    """棟（真ん中の列 u = 1.5、筋に沿う）の天窓の帯: 明るい枠（幅 2.6m・高さ 0.2）の上にガラス（幅 2m）。雪では枠もガラスも雪
    （ガラスを雪でも暗いままにすると、雪の屋根に濃い線が 1 本通って目立った）"""
    frame = ("r1057_hangar_skylight_frame", (0.62, 0.63, 0.64), 0.7)
    glass = ("r1057_hangar_skylight_glass", (0.05, 0.07, 0.10), 0.2)
    fw, gw = 1.3 * _M / _T, 1.0 * _M / _T
    return ((1.5 - fw, 1.5 + fw, 0.15, 2.85, 0.0, 0.20, frame, _ROOF_SNOW),
            (1.5 - gw, 1.5 + gw, 0.17, 2.83, 0.20, 0.26, glass, _ROOF_SNOW))


def _door(folded):
    """口の扉まわり（口の升 (1, 2)、口の面 v = 3）: 上の梁（17m の下 1.2m）と両脇の柱（幅 1.5m）。folded なら、柱の内側に
    畳んだ扉の束（幅 4m ずつ、暗い縦縞、壁の内側へ引っ込める）"""
    frame = ("r1057_hangar_door_frame", (0.14, 0.145, 0.155), 0.7)
    t = 0.30 / _T
    out_v = 3.0 + 0.026 / _T
    v0 = 3.0 - t - 0.001
    door_top = 17.0 * _M
    pw = 1.5 * _M / _T
    out = [(1.0, 1.0 + pw, v0, out_v, 0.0, door_top, frame, frame),
           (2.0 - pw, 2.0, v0, out_v, 0.0, door_top, frame, frame),
           (1.0, 2.0, v0, out_v, door_top - 1.2 * _M, door_top, frame, frame)]
    if folded:
        a = ("r1057_hangar_door_leaf", (0.20, 0.21, 0.22), 0.6)
        b = ("r1057_hangar_door_leaf_dark", (0.10, 0.105, 0.11), 0.6)
        dw = 4.0 * _M / _T
        strips = 7
        va, vb = 3.0 - t - 0.06, 3.0 - t - 0.008
        top = door_top - 1.2 * _M
        for u0 in (1.0 + pw, 2.0 - pw - dw):
            for i in range(strips):
                spec = a if i % 2 == 0 else b
                out.append((u0 + dw * i / strips, u0 + dw * (i + 1) / strips, va, vb, 0.0, top, spec, spec))
    return tuple(out)


def _rust():
    """屋根の錆: 升ごとに 2 か所、茶色の平らな染み（にじみと芯。夏だけ）。強さは空港のエプロンの油の染みにそろえる
    （にじみは屋根の輝度の約 0.78 倍、芯は約 0.52 倍。airport.py の OIL_HALO・OIL）"""
    halo = ("r1057_hangar_rust_halo", (0.20, 0.16, 0.12), 0.8)
    core = ("r1057_hangar_rust", (0.15, 0.10, 0.06), 0.8)
    out = []
    for y in range(3):
        for x in range(3):
            for i in range(2):
                cu = x + 0.18 + 0.64 * _rand(x, y, i, 1)
                cv = y + 0.18 + 0.64 * _rand(x, y, i, 2)
                r = (0.6 + 0.6 * _rand(x, y, i, 3)) * _M / _T * 1.6    # 半径 約 1〜1.9m
                asp = 0.6 + 0.8 * _rand(x, y, i, 4)
                out.append((cu - r, cu + r, cv - r * asp, cv + r * asp, 0.0, 0.010, halo, None))
                out.append((cu - r * 0.5, cu + r * 0.5, cv - r * asp * 0.5, cv + r * asp * 0.5, 0.0, 0.013, core, None))
    return tuple(out)


_HANGARS = ("ami_hangar_3x3", "ami_hangar_3x3_bay")
_MOUTH = ((1, 2), (2, 1), (1, 0), (0, 1))   # sheet_rows.HANGAR_MOUTH


def _hangar_stack(layout, snow=False):
    """向き layout の 3×3 を組んだ 1 枚（奥の絵を全部置いてから手前の絵。口の升は車庫のシート）。並べ方は icons.py の hangar_picture"""
    tiles = sorted(((x, y) for y in range(3) for x in range(3)), key=lambda t: (t[0] + t[1], t[1]))
    layers = []
    for front in (0, 1):
        layer = []
        for x, y in tiles:
            dx, dy = (x - y) * 64, (x + y) * 32
            if (x, y) == _MOUTH[layout]:
                layer.append(("ami_hangar_3x3_bay", (2 if snow else 0) + front, layout, dx, dy))
            else:
                layer.append(("ami_hangar_3x3", (6 if snow else 0) + 3 * front + y, layout * 3 + x, dx, dy))
        layers.append(tuple(layer))
    return {"stack": tuple(layers)}


_HANGAR_CELLS = {"temperate": (_hangar_stack(0),), "snow": (_hangar_stack(0, True),)}
_HANGAR_CELLS_SUMMER = (_hangar_stack(0),)

# ---- 駐機場 --------------------------------------------------------------------------------------------
_RING = ("r1057_bridge_ring", (0.05, 0.055, 0.065), 0.6)


def _bellows():
    """搭乗橋の蛇腹の筋: 橋（c 0.16〜0.36・a 0.40〜0.48・3.2〜4.6m）を巻く暗い輪 5 本（幅 0.012 升、橋より 0.003 升太い）"""
    return tuple((c - 0.006, c + 0.006, 0.397, 0.483, 3.1, 4.7, _RING, _RING) for c in (0.19, 0.225, 0.26, 0.295, 0.33))


def _gate_roof():
    """ゲートの屋根（c 0.02〜0.16・a 0.30〜0.62・上 5m）の縁の立ち上がりと空調機、搭乗橋の先の乗降口"""
    rim = ("r1057_gate_rim", (0.35, 0.37, 0.40), 0.7)
    unit = ("r1057_gate_unit", (0.62, 0.63, 0.62), 0.6)
    door = ("r1057_bridge_door", (0.25, 0.26, 0.28), 0.6)
    w = 0.006
    return ((0.02, 0.16, 0.30, 0.30 + w, 5.0, 5.35, rim, _ROOF_SNOW),
            (0.02, 0.16, 0.62 - w, 0.62, 5.0, 5.35, rim, _ROOF_SNOW),
            (0.02, 0.02 + w, 0.30, 0.62, 5.0, 5.35, rim, _ROOF_SNOW),
            (0.16 - w, 0.16, 0.30, 0.62, 5.0, 5.35, rim, _ROOF_SNOW),
            (0.05, 0.11, 0.50, 0.58, 5.0, 5.7, unit, unit),
            (0.05, 0.11, 0.50, 0.58, 5.7, 5.8, unit, _ROOF_SNOW),
            (0.34, 0.37, 0.392, 0.488, 3.0, 4.8, door, door))


_STAND_CELLS = {"temperate": (("ami_air_stop_large", 0, 0), ("ami_air_stop_large", 0, 1)),
                "snow": (("ami_air_stop_large", 1, 0), ("ami_air_stop_large", 1, 1))}

LEAVES = {
    "wall": {
        "label": "1 [格納庫] 壁の板張り", "targets": _HANGARS, "cells": _HANGAR_CELLS,
        "recommend": "1", "why": "等倍で縦の継ぎ目が約 6px おきに読め、無地の壁が金属の板張りになる。2 は波板らしいが変わる画素が 2.5 倍（10.2 万）で、汚れ（観点 7）と重ねるとくどい",
        "note": "土台との差（格納庫のシート / 車庫のシート。画素数・差の中央値）: 1 = 40273・13 / 439・13、2 = 101821・10 / 1269・9。輪郭から 1px を超えて増えた画素は 0（東の面の北の端を壁の厚みから始めるように直した後。直す前は 2 で北東の角が 2px 出た）",
        "cases": {
            "1": ("縦の継ぎ目（1 升を 8 分、幅 0.13）", {"hangar_wall": {"wall_seams": (8, 0.13, _SEAM)}}),
            "2": ("継ぎ目＋ 1 枚おきに暗い板（0.86 倍）", {"hangar_wall": {"wall_seams": (8, 0.13, _SEAM), "wall_panels": (8, _PANEL)}}),
        },
    },
    "edge": {
        "label": "2 [格納庫] 足元と上の縁", "targets": _HANGARS, "cells": _HANGAR_CELLS,
        "recommend": "1", "why": "巾木で建物が地面に締まる（差の中央値 38）。2 の庇の影は屋根の縁の下にもう 1 本暗い線が入り、上が重く見える",
        "note": "差: 1 = 17236・38 / 12・2、2 = 32388・38 / 1412・28。口の升の口の面は壁が 17m から上だけなので巾木は無い。輪郭から 1px を超える増えは 0",
        "cases": {
            "1": ("足元の暗い巾木（2m）", {"hangar_edge": {"plinth": (2.0, _PLINTH)}}),
            "2": ("巾木＋上端の庇の影（1.2m）", {"hangar_edge": {"plinth": (2.0, _PLINTH), "eave": (1.2, _EAVE)}}),
        },
    },
    "roof": {
        "label": "3 [格納庫] 屋根の肌（夏だけ）", "targets": _HANGARS, "cells": _HANGAR_CELLS_SUMMER,
        "recommend": "1", "why": "筋と直角の継ぎ目で屋根の板の大きさが読める。2 の色むらは 3×3 全体で市松の帯に見え、くどい（変わる画素 11.6 万）。1 も筋と格子になるので、くどければ土台のまま",
        "note": "差: 1 = 22816・6 / 2882・6、2 = 115640・5 / 13355・5。雪の絵には描かない（選ぶ画面の雪の列は無い）。輪郭の増えは屋根の縁の 1px 以内",
        "cases": {
            "1": ("板の横の継ぎ目（1 升を 4 分）", {"hangar_roof": {"roof_joints": (4, 0.14, _JOINT)}}),
            "2": ("継ぎ目＋板ごとの色むら（0.9・1.0・1.1 倍）", {"hangar_roof": {"roof_joints": (4, 0.14, _JOINT), "roof_tones": (4, _TONES)}}),
        },
    },
    "equip": {
        "label": "4 [格納庫] 屋根の設備", "targets": _HANGARS, "cells": _HANGAR_CELLS,
        "recommend": "2", "why": "棟の天窓の帯は等倍でも 1 本の線として読め、格納庫らしい。1 の換気塔は約 8px 角の点で、広い屋根に対して小さい",
        "note": "差: 1 = 6367・38 / 0（換気塔は口の升に無い）、2 = 11274・33 / 3757・29。屋根の上に出る分だけ輪郭が増える（2 で 132 / 44 画素。2px 以内）。雪は笠と天窓の枠・ガラスに雪（ガラスを暗いままにすると雪の屋根に濃い線が通ったので直した）",
        "cases": {
            "1": ("換気塔 2 本（4m 角・高さ 3m）", {"hangar_equip": {"roof_boxes": _vent(0.5, 0.45) + _vent(2.5, 1.55)}}),
            "2": ("棟の天窓の帯＋換気塔 1 本", {"hangar_equip": {"roof_boxes": _skylight() + _vent(2.5, 0.5)}}),
        },
    },
    "door": {
        "label": "6 [格納庫] 口の扉まわり", "targets": _HANGARS,
        "recommend": "1", "why": "開口の縁が暗い枠で締まり、口の形が読める。2 の扉の束は口の升の手前の絵に入るので、ゲームで入った飛行機の翼の上に重なるおそれがある（未確認）",
        "note": "差: 1 = 1990・24 / 6990・28、2 = 2890・43 / 15792・45。増えた見える画素（車庫のシート 5240 / 12312）は開口の中（前は透明）で、はみ出しではない。口が北・西の向きは外から口が見えず、奥の絵（車庫のシートの列 2・3）にだけ出る。柱は開口を両脇 1.5m ずつ狭め、梁は開口の高さを 17m → 15.8m にする（見た目だけ。dat は変えない）",
        # 口が南・東は 3×3 を組んだ絵、北・西は口が外から見えないので、口の升の奥の絵（車庫のシートの行 0、列 2・3）だけ
        "cells": {"temperate": (_hangar_stack(0), _hangar_stack(1), ("ami_hangar_3x3_bay", 0, 2), ("ami_hangar_3x3_bay", 0, 3)),
                  "snow": (_hangar_stack(0, True), ("ami_hangar_3x3_bay", 2, 2))},
        "cases": {
            "1": ("暗い枠（梁 1.2m・柱 1.5m）", {"hangar_door": {"door_boxes": _door(False)}}),
            "2": ("枠＋畳んだ扉の束（4m ずつ）", {"hangar_door": {"door_boxes": _door(True)}}),
        },
    },
    "grime": {
        "label": "7 [格納庫] 壁・屋根の汚れ（夏だけ）", "targets": _HANGARS, "cells": _HANGAR_CELLS_SUMMER,
        "recommend": "1", "why": "雨だれは差の中央値 5 と弱く、壁の無地を和らげる。2 の錆は 18 か所の茶の点が屋根に散って、等倍で斑点に見える",
        "note": "強さの根拠: 雨だれは sheetlib の tiled_concrete_material の streak（材質の口。まだらは掛けない）で、盛土の夏の汚し EMBANKMENT_WEATHER の streak 0.16・streak_scale 2.0（render.py）にそろえた（トンネルの内壁は 0.20）。"
                "車庫（depot.py）・料金所（tollgate.py）は汚れを持たない。錆は空港のエプロンの油の染み（airport.py の OIL_HALO = 舗装の 0.78 倍・OIL = 0.52 倍）と同じ比の明るさ（屋根の輝度の約 0.78・0.51 倍の茶）。"
                "雨だれの模様は屋根の縁から下へ伸びる形ではなく、壁の高さ全体の縦の筋（材質の口に上からの減衰が無い）。模様は 1 升ごとに繰り返す（材質の座標が升の 1 辺で巻くため）。"
                "差: 1 = 43737・5 / 520・4、2 = 48074・6 / 1156・8",
        "cases": {
            "1": ("壁の雨だれ（streak 0.16）", {"hangar_grime": {"wall_weather": {"streak": 0.16, "streak_scale": 2.0}}}),
            "2": ("雨だれ＋屋根の錆", {"hangar_grime": {"wall_weather": {"streak": 0.16, "streak_scale": 2.0}, "roof_boxes": _rust()}}),
        },
    },
    "gate": {
        "label": "9 [駐機場] 搭乗口の建物", "targets": ("ami_air_stop_large",), "cells": _STAND_CELLS,
        "recommend": "1", "why": "側面の窓と蛇腹の筋で、ゲートと搭乗橋が建物として読める。2 の屋上の空調機・縁は 1〜2px の明るい点で、効きが小さい",
        "note": "差（駐機場のシート）: 1 = 1798・17、2 = 3934・19。止まる所の線（地面の板）は変えていない。2 の増えた輪郭 224 画素は屋上の物と乗降口で、輪郭から 1px 以内",
        "cases": {
            "1": ("両脇の窓の帯＋搭乗橋の蛇腹", {"stand_gate": {"side_glass": True, "boxes": _bellows()}}),
            "2": ("1 ＋屋根の縁と空調機・乗降口", {"stand_gate": {"side_glass": True, "boxes": _bellows() + _gate_roof()}}),
        },
    },
}

_HANGAR_KEYS = ("hangar_wall", "hangar_edge", "hangar_roof", "hangar_equip", "hangar_door", "hangar_grime")
_JOINED = ("roof_boxes", "door_boxes", "boxes")   # 2 つの観点が書いたら足し合わせる口


def _join(parts):
    look = {}
    for part in parts:
        for k, v in (part or {}).items():
            if k in _JOINED:
                look[k] = tuple(look.get(k, ())) + tuple(v)
            else:
                assert k not in look, f"look の {k} を 2 つの観点が書いている"
                look[k] = v
    return look


def apply(cfg, n, R, render):
    catalog = render.catalog
    hangar = _join(cfg.get(k) for k in _HANGAR_KEYS)
    if hangar:
        render.SHEETS[catalog.AIRPORT_HANGAR] = lambda: R.airport_hangar_sheet(R.sheet_path(catalog.AIRPORT_HANGAR + ".png"), look=hangar)
        render.SHEETS[catalog.AIRPORT_HANGAR_BAY] = lambda: R.airport_hangar_bay_sheet(R.sheet_path(catalog.AIRPORT_HANGAR_BAY + ".png"),
                                                                                       look=hangar)
    stand = cfg.get("stand_gate")
    if stand:
        render.SHEETS[catalog.AIRPORT_STAND] = lambda: R.airport_stand_sheet(R.sheet_path(catalog.AIRPORT_STAND + ".png"), look=dict(stand))
