"""精細化のラウンド（#998）の、車庫・操車場・路面軌道の架線・石畳の路面軌道の描き分け。blender/refine/round.py が AMI_FAMILY=depot のときに読む。

対象（round.py の FAMILIES の depot）: 車庫 6 物（ami_<rail|tram|road|monorail|maglev|narrow>_depot。配らない船の車庫は描かない）、
操車場 ami_rail_yard、路面軌道の架線 ami_tram_catenary、石畳の路面軌道 ami_tram_stone。土台は今の本番（render.py と
tools/blender/sheetlib の depot.py・yard.py・catenary_parts.py）。

観点 × 案は LEAVES（形は leaves.py の冒頭）。案の差分は、描き分けの値（色・寸法・形の名前）だけを持つ（関数を入れると、描いた絵の
設定の控え〔combine.py の spec〕が回ごとに変わる）。apply が値から、sheetlib の口（depot_sheet・yard_sheet の look、
catenary_parts の tram_cat_fills）に渡す物を作る。sheetlib のモジュールの値は書き換えない（pak256 の tools/ami_way_blender.py も同じ関数を使う）。

ラウンド 1（2026-12-20。ユーザーが選んだ観点: 1・2・4・5・7・8・9・11）。リニア・狭軌の車庫にも同じ変更を当てる（ユーザーの決定）。

屋上の設備（観点 2）の決まり（check_depot.py と docs/objects/depot.md）: 絵は箱 1 段の六角形の中、奥の絵の上端は y32 より下。
笠木の上面がちょうど 2 段（BOX_H）で、その上に高架や箱積みの物が載るので、屋上の物の上端は BOX_H より下に収める
（越屋根と室外機は屋根を下げて、立ち上がりの中に収める）。壁から出す物（枠・シャッターの箱・窓の枠）も、壁の面からタイルの端までの
0.1（depot.py の OUTSET）より外へ出さない（外へ出る部品も含めてタイルの中。2026-11-21 のユーザーの決定）。
"""

ROUND = "1"

# 車庫は入口を南に置いた座標（タイル 1 辺 = 10、壁の外の面は ±4.9、屋根は壁の内側の ±4.6）。z は屋根の上面から
_IN = 4.6
_GLASS = ("r998_depot_glass", (0.22, 0.28, 0.34), 0.2)
_ROOF_SNOW = ("depot_roof_snow", (0.90, 0.93, 0.97), 0.9)   # depot.py の _M_DEPOT_ROOF_SNOW と同じ


def _seams(pitch, w, rgb):
    """防水シートの継ぎ目: 南北に通る細い暗い帯（雪では描かない）"""
    n = int(2 * _IN // pitch)
    xs = [-pitch * (n - 1) / 2 + pitch * i for i in range(n)]
    spec = ("r998_depot_roof_seam", rgb, 0.8)
    return tuple((spec, None, (x - w / 2, x + w / 2, -_IN, _IN, 0.0, 0.015)) for x in xs)


def _monitor(drop):
    """越屋根: 棟に沿う細長い箱（側面に明かり取りの窓の帯、上に張り出した明るい屋根）。上端は笠木の上面より 0.03 下。
    端は立ち上がりから 1.6 離す（近いと、笠木の線の上に箱の端が出て見えた）"""
    top = 0.18 + drop - 0.03
    body = ("r998_depot_monitor", (0.70, 0.70, 0.68), 0.8)
    cap = ("r998_depot_monitor_cap", (0.60, 0.62, 0.64), 0.7)
    y = 3.0
    return ((body, body, (-0.9, 0.9, -y, y, 0.0, top - 0.06)),
            (_GLASS, _GLASS, (-0.92, 0.92, -y + 0.2, y - 0.2, top - 0.42, top - 0.12)),
            (cap, _ROOF_SNOW, (-1.0, 1.0, -y - 0.08, y + 0.08, top - 0.06, top)))


def _skylights():
    """天窓 3 枚: 明るい枠の上にガラスの板（屋根の上 0.13 まで。立ち上がり 0.18 より低い）。雪では枠に雪"""
    frame = ("r998_depot_skylight_frame", (0.78, 0.78, 0.76), 0.7)
    out = []
    for y in (-2.7, 0.0, 2.7):
        out.append((frame, _ROOF_SNOW, (-1.0, 1.0, y - 0.9, y + 0.9, 0.0, 0.10)))
        out.append((_GLASS, _GLASS, (-0.85, 0.85, y - 0.75, y + 0.75, 0.0, 0.13)))
    return tuple(out)


def _units(drop):
    """室外機 2 台と換気塔 1 本（屋根を drop 下げて、上端を笠木の上面より 0.03 下に収める）"""
    top = 0.18 + drop - 0.03
    unit = ("r998_depot_unit", (0.80, 0.80, 0.78), 0.6)
    fan = ("r998_depot_unit_fan", (0.20, 0.20, 0.21), 0.6)
    vent = ("r998_depot_vent", (0.56, 0.57, 0.59), 0.5)
    louver = ("r998_depot_vent_louver", (0.18, 0.18, 0.19), 0.6)
    out = []
    for y in (-3.2, -1.9):
        out.append((unit, unit, (-3.4, -2.2, y - 0.45, y + 0.45, 0.0, top - 0.15)))
        out.append((fan, _ROOF_SNOW, (-3.15, -2.45, y - 0.3, y + 0.3, top - 0.15, top - 0.14)))
    out.append((vent, vent, (2.2, 3.0, 2.2, 3.0, 0.0, top)))
    out.append((louver, louver, (3.0, 3.02, 2.35, 2.85, top - 0.35, top - 0.1)))   # 手前に向く 2 面の羽板
    out.append((louver, louver, (2.35, 2.85, 2.18, 2.2, top - 0.35, top - 0.1)))
    out.append((vent, _ROOF_SNOW, (2.15, 3.05, 2.15, 3.05, top - 0.02, top)))
    return tuple(out)


# 側壁の窓の柱形の間（区画）の中心。柱形は y −1.733〜−1.433・1.433〜1.733（depot.py の柱形の並び）
_BAYS = (-3.167, 0.0, 3.167)
_LIGHT = ("r998_depot_window_frame", (0.95, 0.95, 0.93), 0.6)

_DEPOT_TARGETS = tuple(f"ami_{k}_depot" for k in ("rail", "tram", "road", "monorail", "maglev", "narrow"))
# 選ぶ画面のセル: layout 0（入口が南）の奥・手前。雪は行 2・3
_DEPOT_CELLS = {"temperate": (("ami_rail_depot", 0, 0), ("ami_rail_depot", 1, 0)),
                "snow": (("ami_rail_depot", 2, 0), ("ami_rail_depot", 3, 0))}
_YARD_CELLS = {"temperate": (("ami_rail_yard", 0, 0), ("ami_rail_yard", 0, 1), ("ami_rail_yard", 0, 6)),
               "snow": (("ami_rail_yard", 1, 0), ("ami_rail_yard", 1, 1), ("ami_rail_yard", 1, 6))}

LEAVES = {
    "roof": {
        "label": "1 [車庫] 屋上の面と縁", "targets": _DEPOT_TARGETS, "cells": _DEPOT_CELLS,
        "recommend": "1", "why": "無地の屋上に向きのある筋が入り、等倍でも屋根と読める。2 は線路の基盤と同じ肌で建物らしさが薄く（変わった画素の差の中央値 4）、3 は明るい縁が消えて輪郭が重くなる",
        "note": "雪の絵: 1・2 は屋根が雪に覆われて土台と同じ（3 の笠木だけ雪でも効く）。影響: 車庫 6 物（リニア・狭軌を含む）",
        "cases": {
            "1": ("防水シートの継ぎ目（南北に通る暗い筋 1.5 おき）", {"depot_roof": {"boxes": _seams(1.5, 0.14, (0.28, 0.29, 0.31))}}),
            "2": ("打ち放しのまだら（線路の基盤の段 2）", {"depot_roof": {"mat": {"roof": ("concrete", "r998_depot_roof_mottle", (0.40, 0.42, 0.44))}}}),
            "3": ("笠木を暗く締める", {"depot_roof": {"mat": {"coping": ("r998_depot_coping_dark", (0.30, 0.30, 0.30), 0.7)}}}),
        },
    },
    "equip": {
        "label": "2 [車庫] 屋上の設備", "targets": _DEPOT_TARGETS, "cells": _DEPOT_CELLS,
        "recommend": "1", "why": "pak128 の TrainDepot と同じ越屋根で車庫らしさが一番出る。等倍でも棟の箱が読める。屋根を下げた分、奥の立ち上がりの内側が暗い帯に見える",
        "note": "全案とも笠木の上面（2 段）より下に収め、check_depot.py の判定（六角形の中・奥の絵の上端 y32）に通った。1・3 は屋根を 0.45・0.35 下げる",
        "cases": {
            "1": ("越屋根（屋根を 0.45 下げ、棟に明かり取りの箱）", {"depot_equip": {"drop": 0.45, "boxes": _monitor(0.45)}}),
            "2": ("天窓 3 枚（屋根はそのまま）", {"depot_equip": {"boxes": _skylights()}}),
            "3": ("室外機 2 台と換気塔（屋根を 0.35 下げる）", {"depot_equip": {"drop": 0.35, "boxes": _units(0.35)}}),
        },
    },
    "window": {
        "label": "4 [車庫] 窓", "targets": _DEPOT_TARGETS, "cells": _DEPOT_CELLS,
        "recommend": "1", "why": "等倍でも窓の列と読め、車庫の高い側壁に合う。2 は桟で割れて小窓の並びに見え、3 の枠は明るい壁の面でほとんど見えない（差の中央値 8）",
        "cases": {
            "1": ("縦長の高窓（区画に 2 つ、0.7×1.5）", {"depot_window": {"w": 0.7, "h": 1.5,
                                                                "ys": tuple(c + s * 0.65 for c in _BAYS for s in (-1, 1))}}),
            "2": ("横に連ねた帯の窓（区画に 1 つ、桟で 4 枚に割る）", {"depot_window": {"w": 2.3, "h": 0.6, "ys": _BAYS,
                                                                       "bars": (0.575, 0.1, _LIGHT)}}),
            "3": ("今の窓に明るい枠", {"depot_window": {"out": 0.05, "frame": (0.15, 0.03, _LIGHT)}}),
        },
    },
    "door": {
        "label": "5 [車庫] 入口のシャッターと枠", "targets": _DEPOT_TARGETS, "cells": _DEPOT_CELLS,
        "recommend": "2", "why": "開口の縁が暗い線で締まり、等倍でも入口の形が読める。3 の縞は 1〜2px の枠で点線になり、くどい",
        "note": "案 1（巻き上げたシャッターの箱）は落とした: 入口の上から帯の下まで約 2px しか無く、帯の下の 1px の暗い線にしかならなかった。庇はタイルの外へ出せない（壁の面からタイルの端まで 0.1）ので作っていない",
        # 落とした案 1（巻き上げたシャッターの箱。depot.py の look の door の housing）: 入口の上から帯の下まで 0.3（約 2px）しか無く、
        # 箱は帯の下の 1px の暗い線にしかならなかった（変わった画素 83。出す量はタイルの中の 0.1 まで）。値は
        # {"housing": (0.1, ("r998_depot_housing", (0.26, 0.27, 0.28), 0.5))}
        "cases": {
            "2": ("枠を太く暗く（幅 0.3・出 0.1）", {"depot_door": {
                "frame_w": 0.3, "frame_out": 0.1, "mat": ("r998_depot_frame_dark", (0.20, 0.20, 0.20), 0.6)}}),
            "3": ("枠を黄と黒の縞に", {"depot_door": {
                "frame_w": 0.25, "mat": ("r998_depot_frame_yellow", (0.86, 0.70, 0.10), 0.5),
                "stripes": (0.35, ("r998_depot_frame_black", (0.07, 0.07, 0.07), 0.5))}}),
        },
    },
    "bar": {
        "label": "7 [操車場] 柵の横の棒", "targets": ("ami_rail_yard",), "cells": _YARD_CELLS,
        "recommend": "1", "why": "上と中ほどの 2 本とも切れずに続く線になり、柵の作りは残る。2 は軽いが手すりだけに見える。3 の縞は黒い粒が並んでくどい",
        "cases": {
            "1": ("棒を太く（0.15 → 0.22）", {"yard_bar": {"bar_t": 0.22}}),
            "2": ("中ほどの棒を省き、上の 1 本を 0.20 に", {"yard_bar": {"bars": (1.0,), "bar_t": 0.20}}),
            "3": ("太くして黄と黒の縞", {"yard_bar": {"bar_t": 0.22, "bar_stripes": (0.5, ("r998_yard_rail_black", (0.07, 0.07, 0.07), 0.5))}}),
        },
    },
    "deck": {
        "label": "8 [操車場] 歩み板（夏・雪）", "targets": ("ami_rail_yard",), "cells": _YARD_CELLS,
        "recommend": "1", "why": "夏も雪も縁の暗い線で歩み板の形が読める（雪で地面に溶ける件も解く）。2 は夏だけ、3 は雪だけで、どちらも効きが小さい",
        "cases": {
            "1": ("縁に暗い桁（側面と上の縁が暗い線に）", {"yard_deck": {"deck_edge": (0.15, 0.12, ("r998_yard_edge", (0.17, 0.18, 0.19), 0.7))}}),
            "2": ("グレーチングの暗い筋 2 本（夏だけ）", {"yard_deck": {"deck_strips": (2, 0.16, ("r998_yard_strip", (0.20, 0.21, 0.22), 0.7))}}),
            "3": ("雪の歩み板に踏まれた帯（雪だけ）", {"yard_deck": {"snow_trodden": (0.5, ("r998_yard_trodden", (0.64, 0.67, 0.72), 0.9))}}),
        },
    },
    "pole": {
        "label": "9 [路面の架線] 柱と腕の形", "targets": ("ami_tram_catenary",),
        "recommend": "1", "why": "pak128 の路面の架線と同じ吊り材つきの腕で、路面の架線らしさが出る。2 の丸柱は細く明るくなって存在感が減る。3 の台は等倍で小さな点",
        "note": "線路の架線（CAT_POLE_S などの定数）は変えない（路面だけの口 tram_cat_fills）。雪の絵は無い（way-object は季節の絵を持たない）",
        "cells": (("ami_tram_catenary", 0, 2), ("ami_tram_catenary", 4, 2), ("ami_tram_catenary", 0, 3), ("ami_tram_catenary", 4, 3)),
        "cases": {
            "1": ("腕に斜めの吊り材", {"tram_pole": {"brace": (1.1, 0.45, 0.14)}}),
            "2": ("先細りの丸柱（根元 半径 0.22・上 0.13）", {"tram_pole": {"round": (0.22, 0.13)}}),
            "3": ("柱の根元にコンクリートの台", {"tram_pole": {"base": (0.7, 0.45)}}),
        },
    },
    "stone": {
        "label": "11 [石畳] 敷石の大きさと色", "targets": ("ami_tram_stone",),
        "recommend": "2", "why": "茶のまま 80 の路面軌道と見分けがつき、敷石の粒が少し大きく読める。1 の灰は床の中央値が 142 になり、80 の床（155）に近づいて見分けが弱まる。3 は床の帯が約 12px と狭く、ほぼ見えない",
        "cells": (("ami_tram_stone", 0, 2), ("ami_tram_stone", 0, 3), ("ami_tram_stone", 0, 10)),
        "cases": {
            "1": ("灰の御影石", {"tram_stone": {"rgb": (0.44, 0.44, 0.42), "mortar": (0.16, 0.16, 0.15)}}),
            "2": ("敷石を大きく（Scale 0.9 → 0.6）", {"tram_stone": {"scale": 0.6}}),
            "3": ("濃い敷石を 1 割混ぜる（歩道の 1mixa と同じ作り）", {"tram_stone": {"mix": (0.1, 0.7, (0.15, 0.11, 0.08))}}),
        },
    },
}

_STONE = {"rgb": (0.33, 0.27, 0.21), "mortar": (0.11, 0.095, 0.08), "scale": 0.9}   # render.py の _TRAM_STONE_BED と同じ


def _mat(R, spec):
    """差分の材質の値 → depot_sheet・yard_sheet の材質の組。("concrete", 名前, 色) は線路の基盤と同じ打ち放しのまだら"""
    if spec[0] == "concrete":
        _, name, rgb = spec
        return (name, lambda: R.tiled_concrete_material(name, rgb, amp=0.12, grain=2.5 if R.SCALE == 1 else 5.0,
                                                       stain=0.15 if R.SCALE == 1 else 0.07, stain_scale=0.35))
    return spec


def _depot_look(cfg, R):
    roof, equip, win, door = (cfg.get(k) for k in ("depot_roof", "depot_equip", "depot_window", "depot_door"))
    look = {}
    mat = {}
    if roof:
        mat.update({k: _mat(R, v) for k, v in roof.get("mat", {}).items()})
    boxes = []
    for part in (roof, equip):
        if part:
            boxes += [(None if a is None else _mat(R, a), None if b is None else _mat(R, b), geo) for a, b, geo in part.get("boxes", ())]
    if boxes:
        look["roof_boxes"] = tuple(boxes)
    if equip and equip.get("drop"):
        look["roof_drop"] = equip["drop"]
    if win:
        look["window"] = dict(win)
    if door:
        d = {k: v for k, v in door.items() if k != "mat"}
        if "mat" in door:
            mat["frame"] = door["mat"]
        look["door"] = d
    if mat:
        look["mat"] = mat
    return look


def apply(cfg, n, R, render):
    import sys
    catalog = render.catalog
    look = _depot_look(cfg, R)
    if look:
        for d in catalog.DEPOTS:
            if d.name in catalog.NOT_DISTRIBUTED:
                continue
            render.SHEETS[d.name] = (lambda d: lambda: R.depot_sheet(R.sheet_path(d.name + ".png"), d.kind, R.WORK,
                                                                     render._depot_floor_way(d.kind), look=look))(d)
    yard = {}
    for key in ("yard_bar", "yard_deck"):
        yard.update(cfg.get(key) or {})
    if yard:
        render.SHEETS[catalog.RAIL_YARD] = lambda: R.yard_sheet(R.sheet_path(catalog.RAIL_YARD + ".png"), R.WORK, look=yard)
    pole = cfg.get("tram_pole")
    if pole:
        CP = sys.modules["sheetlib.catenary_parts"]
        kw, extra = {}, []
        if "round" in pole:
            kw["pole"] = CP.tram_pole_round(*pole["round"])
        if "brace" in pole:
            extra.append(("cat_brace_tram", CP._M_BEAM, CP.tram_arm_brace(*pole["brace"]), None, dict(front=True)))
        if "base" in pole:
            base = ("cat_base_tram", (0.62, 0.62, 0.60), 0.8)
            build = CP.tram_pole_base(*pole["base"])
            extra += [("cat_base_tram", base, build, False, {}), ("cat_base_tram", base, build, True, dict(front=True))]
        prof = R.TRACK_PROFILES[f"{render.TRAM_KEY}_catenary"]
        prof["cell_fills"] = CP.tram_cat_fills(extra=tuple(extra), **kw)
    stone = cfg.get("tram_stone")
    if stone:
        v = dict(_STONE, **{k: stone[k] for k in ("rgb", "mortar", "scale") if k in stone})
        if "mix" in stone:
            frac, c, dark = stone["mix"]
            third = tuple(a + c * (b - a) for a, b in zip(v["rgb"], dark))
            bed = lambda: R.sidewalk_mix_brick_material(f"r998_tram_stone_mix{n}", v["rgb"], v["mortar"], v["scale"], third, frac)
        else:
            bed = lambda: R.brick_material(f"r998_tram_stone_{n}", v["rgb"], v["mortar"], v["scale"])
        prof = R.TRACK_PROFILES[render.TRAM_STONE_KEY]
        skin = {"tram_bed": bed, "tram_gore": bed}
        prof["skin"] = dict(prof["skin"], **skin)
        prof["snow_skin"] = dict(prof["snow_skin"], **skin)
