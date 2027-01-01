"""AMI のアイコン・カーソルの札の中身（色の種類と字）を、dat から決める（#767）。Blender・numpy を使わない。

icons.py が絵にし、checks/check_icon_cards.py が控えと比べる。色や字の決め方はここ（名前で決まる分は catalog.NAME_KINDS）。
決まりは docs/objects/icons.md の「アイコンの規格」。ICONS_CONFIG（ほかのアドオン向け。#532）の中身はここを通らない（icons_config.py）。
"""
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "..", "..", "tools", "blender"))
sys.path.insert(0, _HERE)  # Blender の --python は、スクリプトのディレクトリを探す先に入れない
import catalog  # noqa: E402

# 背景色（左上 → 右下のグラデーション）。種類で決める
WAY_BG = {"rail": ((0, 196, 96), (0, 112, 56)), "tram": ((214, 160, 0), (140, 92, 0)),
          "road": ((96, 132, 196), (40, 64, 120)), "expwy": ((70, 90, 190), (24, 30, 96)),
          "monorail": ((168, 72, 200), (96, 32, 120)),  # モノレール（#113）は紫（色相 285。ほかの waytype と 20 度以上離す。check_icons.py）
          "canal": ((0, 170, 190), (0, 96, 112)),  # 運河（#114）は青緑（色相 186）
          "maglev": ((214, 40, 72), (120, 16, 36)),  # リニア（#371）は紅（色相 349。モノレールの 285・路面軌道の 45 から 20 度以上離す）
          "narrow": ((210, 70, 40), (130, 40, 20)),  # 狭軌（#370）は赤（色相 11。路面軌道 44・モノレール 285 から 20 度以上離す。黄緑は盛土 102 に近い）
          "air": ((200, 60, 160), (120, 30, 96)),  # 空港（#689。ADR 0025）はマゼンタ（色相 316。リニア 349・モノレール 285 から 20 度以上離す）
          "power": ((112, 88, 208), (56, 40, 128))}  # 送電線（#1523）は青紫（色相 252。高速道路 230・モノレール 285 から 20 度以上離す）
VERSION_MARK = {"single": "単", "back": "後", "center": "中", "front": "前", "twin": "双"}
LANE_MARK = "1"  # 見た目だけ 1 車線の高速道路（#802）の版の字の後ろに付ける車線の数（アイコンの右下とカーソルの札。#1127）
ROAD_LIGHT_MARK = "道"  # 道路の属性の歩道の街灯（#1182）の、版の字の後ろに付ける字
LIGHT_MARK = "灯"  # 中央分離帯の街灯つきの版（#1143）の、版の字（6 車線用は車線の数）の後ろに付ける字（版の無い物もカーソルの札に足す）
PYRAMID_MARK = "錐"  # 角を四角錐にした盛土（ami_embankment_*_pyramid。#853）のアイコンの右下の札。閉じた斜め用の版と絵が同じなので字で見分ける（カーソルの札には足さない）
CLOSED_MARK = "閉"  # 閉じた斜め用の盛土（ami_embankment_*_closed。#800）のアイコンの右下の札（#974。カーソルの札には足さない）
TORII_MARKS = {"red": "朱", "stone": "石", "wood": "木"}  # 鳥居の標識（#1595）の右下の材の字（カーソルの札にも足す）
WEEDS_MARKS = {"sparse": "少", "dense": "多"}  # 草の生えた歩道（#1517）の右下の字
ROAD_WALK_MARK = "道"  # 道路の属性の歩道（catalog.SIDEWALK_ROADS。#1180）のアイコンの右下の字。絵が歩道と同じなので字で見分ける（カーソルの札にも足す）
NOPILLAR_MARK = "無"  # 柱なしの新交通の軌道（#1702）
SCENIC_MARK = "景"  # 景観用の送電線と鉄塔（#1767）
HIGH_MARK = "高"  # 景観用の送電線の高架越え用（#1767）
UNDER_MARK = "地"  # 地下の way（地下道・FFU）のトンネルのアイコンの右下の札（#478・#746）
DOUBLE_MARK = "複"  # 1 マス複線（catalog.RAIL_DOUBLE。#1103）のアイコンの右下の字。カーソルの札にも足す
REVERSE_MARK = "逆"  # 逆向きの跨線橋（catalog.RAIL_FOOTBRIDGE_REVERSE。#1379）と料金所（catalog.TOLLGATES_REVERSE。#1500）の右下の字。カーソルの札にも足す
# 都市型の上屋つきのホーム（#1451。#1452 の階段・エスカレーターのある物も）の右下の字（折板・明かり取り）。左上は catalog の mark（屋根だけは木の上屋と同じ「屋」、階段は「階」、エスカレーターは「エ」）。カーソルの札にも足す
CANOPY_MARKS = {catalog.RAIL_CANOPY_FOLDED: "折", catalog.RAIL_CANOPY_SKYLIGHT: "明",
                **{n: {"folded": "折", "skylight": "明"}[r] for n, (_, r) in catalog.RAIL_STAIR_PLATFORMS.items()}}
POWER_MARKS = {"66p": "柱", "500r": "赤"}  # 送電線（#1523）の、電圧の数字が同じ物の右下の字（鋼管の柱・赤白。段階は catalog.POWER_LINES）。カーソルの札にも足す
TRUSS_MARK = "ト"  # 下路トラスの鉄橋（catalog.TRUSS_BRIDGE。#1329）の右下の字。カーソルの札にも足す
# 4・6 車線向けの信号機（catalog.ROADSIGN_MAST_LIGHTS。#1144）の右下の札（柱の側 → 字）と、柱の無い物の左上の字。カーソルの札にも足す（見分けないと置く列を間違える）
# T 字の突き当たりの物（#1167）は、左上「突」と、右下に突き当たる道が来る側（t_se は北か西、t_nw は南か東）
MAST_MARK = {"nw": "西北", "se": "東南", "t_se": "北西", "t_nw": "南東", None: "無"}
MAST_T_LABEL = "突"
MAST_NONE_LABEL = "柱"
CASCADE_MARK = "段"  # 段の滝の谷川（ami_ravine_cascade。#1512）の右下の字。滝の谷川と平らな所の絵が同じなので字で見分ける（カーソルの札にも足す）
SIGN_TAG = "標"  # 鳥居の標識（#1595）の右上の字
LEAD_TAG = "引"  # 景観用の送電線の引き込み（#1950）の右上の字。左上と右下の字は鉄塔の標識と同じなので、ここで見分ける
OLD_MARK = "旧"  # 旧描画位置の物のアイコンの印（右上。稲妻があるときはその左）
YARD_LABEL = "操"  # 操車場のアイコンの左上の字と、カーソルの札（#115）
DEPOT_LABEL = "庫"  # 車庫のアイコンの左上の字と、カーソルの札（#112）

FONT_BDF = os.path.join(_HERE, "icon_font.bdf")  # M+ 10px の使う字だけ。字を足すときはここに足す（docs/objects/icons.md）
WORD_RUNS = r"\d{2,}|."  # 字の並びの分け方。2 桁以上の数字は icons.py の DIGITS、ほかは FONT_BDF の 1 字
_glyphs = {}


def glyphs():
    """FONT_BDF の字 → (点の集まり, 送り幅)。icons.py の word() は字の外形だけを使い、下をそろえる"""
    if _glyphs:
        return _glyphs
    code = None
    with open(FONT_BDF, encoding="utf8") as f:
        lines = iter(f.read().split("\n"))
    for line in lines:
        t = line.split()
        if t[:1] == ["ENCODING"]:
            code = int(t[1])
        elif t[:1] == ["DWIDTH"]:
            advance = int(t[1])
        elif t[:1] == ["BBX"]:
            w, h, ox, oy = map(int, t[1:5])
        elif t[:1] == ["BITMAP"]:
            points = []
            for r, row in enumerate(iter(lambda: next(lines).strip(), "ENDCHAR")):
                bits = bin(int(row, 16))[2:].zfill(len(row) * 4)
                points += [(ox + c, r - oy - h) for c in range(w) if bits[c] == "1"]
            _glyphs[chr(code)] = (points, advance)
    return _glyphs


def read_dat(path):
    d = {}
    for line in open(path, encoding="utf8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        d[k.strip().lower()] = v.strip()
    return d


HELIPORT_MARKS = {"a": "地", "b1": "屋", "c": "島"}
DIAG_SIDE_MARKS = {"nw": "上", "ne": "右", "se": "下", "sw": "左"}   # 斜めの誘導路の路肩の側（#1865）: 画面で見た、誘導路のどちら側か


def describe(d):
    """dat から、アイコンの決まりに使う中身を取る"""
    name, obj = d["name"], d["obj"]
    m = re.search(r"_(single|back|center|front|twin)(_arc|_ell)?(_catenary|_divider|_planter|_pole)?(_light|_road)?$", name)
    info = dict(name=name, version=m.group(1) if m else None, speed=None, struct=None, label=None,
                old=catalog.is_old(name))  # old: 旧描画位置（SIS に合う。#26）の物。アイコンの右上に「旧」
    info["curve"] = catalog.ROAD_WALL_CURVED.get(name) or catalog.ROAD_GUARDS.get(name, (None,) * 3)[2] or catalog.TUNNEL_WALL_CURVED.get(name, (None, None))[1]
    kind = catalog.name_kind(name)  # 地の色・字など、名前で決まる中身（知らない名前は失敗する。#751）
    info["way"] = kind.way
    if obj == "way-object" and not kind.icon:  # 電柱（ami_sidewalk_pole_<版>・柵つきの電柱 #120）などは右下に版
        info["kind"] = "catenary" if d.get("own_waytype") == "electrified_track" else "wall"
        info["label"] = kind.mark
        if name in catalog.ROAD_MEDIAN_PLANTS.values():  # 6 車線の分離帯用（#1091）は、版の代わりに右下へ車線の数
            info["icon_mark"] = "6"
        if name in catalog.SIDEWALK_LIGHT_ROADS:  # 絵が水路の版と同じなので字で見分ける（#1182）
            info["lane_mark"] = ROAD_LIGHT_MARK
        if name in catalog.ROAD_MEDIAN_LIGHTS or name in catalog.ROAD_LIGHT_TWINS:  # 街灯つき（#1143）は、版（6 車線用は車線の数）の後に「灯」
            info["lane_mark"] = LIGHT_MARK
            if not info["version"]:
                info["icon_mark"] = "6" + LIGHT_MARK
    elif kind.icon == "marking":  # 路面表示（#187）: 左上に catalog.MARK_LABELS の字。速度は出さない。高架版（#664）は下の帯
        info.update(kind="marking", label=catalog.MARK_LABELS[name], struct="elev" if name in catalog.MARKINGS_ELEV else None)
        lanes = re.match(r"(?:lane|junction)([46])", catalog.MARKINGS.get(name, ""))
        if lanes:  # 4・6 車線用の表示（#543）: 字が同じ物があるので、アイコンだけ右下の札に車線の数（カーソルの札には足さない）
            info["icon_mark"] = lanes.group(1)
        if name in catalog.ROAD_WEARS and catalog.ROAD_WEARS[name].mark:  # 傷んだ路面（#1517）: 右下に傷みの重さ（カーソルの札にも足す）
            info["icon_mark"] = info["plate_mark"] = catalog.ROAD_WEARS[name].mark
    elif kind.icon:  # 斜張橋・橋脚・歩道・転車台・盛土・絵の無い床と壁。速度は出さない
        info.update(kind=kind.icon, label=kind.mark, struct="elev" if kind.elev else None)
        if kind.icon == "embankment" and name.endswith(catalog.PYRAMID_SUFFIX):
            info["icon_mark"] = PYRAMID_MARK
        elif kind.icon == "embankment" and name.endswith(catalog.CLOSED_SUFFIX):
            info["icon_mark"] = CLOSED_MARK
        elif name in catalog.SIDEWALK_WEEDS:
            info["icon_mark"] = info["plate_mark"] = WEEDS_MARKS[catalog.SIDEWALK_WEEDS[name]]
        elif name in catalog.SIDEWALK_ROADS or name in catalog.ONSEN_BRIDGE_ROADS:
            info["icon_mark"] = info["plate_mark"] = ROAD_WALK_MARK
        elif kind.icon == "heliport":   # ヘリポート（#1858）: 右下に 地・屋（屋上風）・島
            info["icon_mark"] = info["plate_mark"] = HELIPORT_MARKS[catalog.HELIPORTS[name]]
        elif catalog.WAVE_STOPS.get(name) in ("left", "right") or name in catalog.QUAY_END_STOPS or name in catalog.GUIDEWAY_FOOTBRIDGE_STAIRS:  # 出角の隣の端の版（#1650・#1681）の右下の 左・右 は陸から海を向いて。新交通の駅の橋の階段（#1766）は橋を出て降りる向き
            info["icon_mark"] = info["plate_mark"] = "左" if name.endswith("_left") else "右"
        elif name == catalog.RAIL_FOOTBRIDGE_REVERSE or name in catalog.TOLLGATES_REVERSE:
            info["icon_mark"] = info["plate_mark"] = REVERSE_MARK
        elif name in CANOPY_MARKS:
            info["icon_mark"] = info["plate_mark"] = CANOPY_MARKS[name]
    elif obj == "building" and d.get("type") == "stop":  # 操車場（#115）。速度は無く、左上に「操」
        info.update(kind="yard", label=YARD_LABEL)
    elif obj == "building":  # 車庫（#112）。速度は無く、左上に「庫」
        info.update(kind="depot", label=DEPOT_LABEL)
    elif obj == "roadsign":  # 道路標識（#122）: 字も札も無く、標識の板を 2 倍にした絵だけ（板の模様で見分ける。背の高い標識〔信号機〕は等倍で上端を切る絵。#893）
        info.update(kind="sign", label=kind.mark)  # 字があるのは歩行者デッキの灯（#1453）だけ
        info["icon_mark"] = catalog.ROADSIGN_TRAFFIC_LIGHTS.get(name)  # 信号機は通行の向きの字（左・右。#890）
        if name in catalog.POWER_SCENIC_TOWERS or name in catalog.POWER_SCENIC_LEADS:  # 景観用の送電線の鉄塔・引き込み（#1767・#1933）: way と同じ右下の字
            info["icon_mark"] = info["plate_mark"] = HIGH_MARK if "_scenic_275_high" in name else SCENIC_MARK
        if name in catalog.POWER_SCENIC_LEADS:
            info["tag"] = LEAD_TAG
        if name in catalog.SIGN_TORII:  # 鳥居の標識（#1595）: 右下に材の字
            info["icon_mark"] = info["plate_mark"] = TORII_MARKS[catalog.SIGN_TORII[name][0]]
            info["tag"] = SIGN_TAG  # 道の版の鳥居（#1822 で消した）と見分けていた頃からの字
        if name in catalog.ROADSIGN_MAST_LIGHTS:  # 4・6 車線向けの信号機（#1144）: 柱の立つ側。柱の無い物は左上「柱」と右下「無」（カーソルの札にも出す）
            side = catalog.ROADSIGN_MAST_LIGHTS[name]
            info["icon_mark"] = info["plate_mark"] = MAST_MARK[side]
            if side is None:
                info["label"] = MAST_NONE_LABEL
            elif side.startswith("t_"):
                info["label"] = MAST_T_LABEL
    else:
        info["kind"] = {"bridge": "bridge", "tunnel": "tunnel"}.get(obj, "way")
        info["speed"] = d["topspeed"]
        # 地下の way（catalog.UNDERGROUND_WAYS。#477）はトンネルと同じ記号。新交通の高架の軌道は名前に _elev_ が無いが高架の記号を付ける（地上の軌道と見分ける。#1968）
        way_struct = "tunnel" if name in catalog.UNDERGROUND_WAYS or name == catalog.POWER_UNDER else "elev" if "_elev_" in name or name in (catalog.ROAD_CONSTRUCTION_ELEV, catalog.RAIL_CONSTRUCTION_ELEV, catalog.GUIDEWAY_WAY, catalog.GUIDEWAY_NOPILLAR) else None
        info["struct"] = {"bridge": "bridge", "tunnel": "tunnel"}.get(obj, way_struct)
        if name == catalog.RAIL_DOUBLE:
            info["icon_mark"] = info["plate_mark"] = DOUBLE_MARK
        if catalog.RAVINES.get(name) == "cascade":
            info["icon_mark"] = info["plate_mark"] = CASCADE_MARK
        if name in catalog.AIRPORT_SIDE_SHOULDERS:  # 間が 1 升の列の路肩（#1953）: 両脇は「両」、口の端は「口」
            info["tag"] = info["plate_mark"] = "口" if catalog.AIRPORT_SIDE_SHOULDERS[name] == "sides_mouth" else "両"
        if name in catalog.AIRPORT_EDGE_SHOULDERS:  # 斜めの誘導路の路肩（#1865）: 誘導路の画面の上・右・下・左。端の 1 升の物は右上に角の「鋭」「鈍」（右下は版の 後・前）
            shape, side = catalog.AIRPORT_EDGE_SHOULDERS[name]
            if shape == "diag":
                info["icon_mark"] = info["plate_mark"] = DIAG_SIDE_MARKS[side]
            elif shape == "end":
                info["icon_mark"] = info["plate_mark"] = DIAG_SIDE_MARKS[side]
                info["tag"] = "端"
            else:
                info["tag"] = "鈍" if shape.endswith("obtuse") else "短" if "short" in shape else "鋭"
                info["plate_mark"] = ("滑" if shape.startswith("rw_") else "") + info["tag"]
        if name == catalog.TRUSS_BRIDGE:  # 同じ速さの桁の橋と、右下の字で見分ける（#1329）
            info["icon_mark"] = info["plate_mark"] = TRUSS_MARK
        if name in catalog.POWER_KV:  # 送電線は、topspeed（1000 + 電圧）でなく電圧を出す
            info["speed"] = catalog.POWER_KV[name]
        if name in catalog.POWER_SCENIC:  # 景観用（#1767）は、今の送電線と右下の字で見分ける
            info["icon_mark"] = info["plate_mark"] = HIGH_MARK if "_scenic_275_high" in name else SCENIC_MARK
        if catalog.POWER_LINES.get(name) in POWER_MARKS:
            info["icon_mark"] = info["plate_mark"] = POWER_MARKS[catalog.POWER_LINES[name]]
        if name == catalog.POWER_UNDER:  # 坑口（ami_power_275_tunnel）と絵も記号も同じになるので、右下の字で見分ける
            info["icon_mark"] = UNDER_MARK
        # 1 車線の高速道路（#1127）: 版の字だけだと基盤つきの高速道路と同じになるので、車線の数を続ける（カーソルの札にも足す）
        if name in catalog.LANE_ROADS:
            info["lane_mark"] = LANE_MARK
        # 地下の way のトンネル（地下道 #478、FFU #746）: 中の way と絵がほぼ同じなので、アイコンだけ右下の札に「地」（カーソルの札には足さない）
        if obj == "tunnel" and d.get("way") in catalog.UNDERGROUND_WAYS:
            info["icon_mark"] = UNDER_MARK
    if name == catalog.GUIDEWAY_NOPILLAR:  # 柱なしの軌道（#1702）は柱つきと絵がほぼ同じなので、右下の字で見分ける
        info["icon_mark"] = info["plate_mark"] = NOPILLAR_MARK
    return info


def icon_parts(info):
    """アイコン（32px）の四隅に置く中身。head = 左上の字、bolt = 右上の稲妻、old = 右上の「旧」、struct・curve = 左下の記号、
    mark = 右下の字、tag = 右上の種類の字（無いものは None か False）"""
    return dict(head=info["speed"] or info["label"], bolt=info["kind"] == "catenary", old=info["old"],
                struct=info["struct"], curve=info["curve"], tag=info.get("tag"),
                mark=VERSION_MARK[info["version"]] + info.get("lane_mark", "") if info["version"] else info.get("icon_mark"))


def restore_hidden_icon(d):
    """建てるメニューに出さない旧の建物（catalog.MENU_HIDDEN_BUILDINGS。#1795）は dat に icon= が無いが、シートはアイコンとカーソルの
    絵を持ち続ける（cursor= はカーソルのセルを指す）。icons.py が描き直しで同じ絵を書けるように、落とした icon を補う（#1971。
    アイコンのセルは行 0・カーソルと同じ列。blender/ami_dat.py が落とす前の値）"""
    if "icon" in d or d.get("name") not in catalog.MENU_HIDDEN_BUILDINGS:
        return d
    sheet, _row, col = d["cursor"].split(",")[0].rsplit(".", 2)
    return {**d, "icon": f"> {sheet}.0.{col}"}


def plate_label(info):
    """カーソルの札の字（稲妻は icon_parts の bolt）"""
    return (info["speed"] or info["label"] or "") + VERSION_MARK.get(info["version"], "") + info.get("lane_mark", "") + info.get("plate_mark", "")


def missing_glyphs(parts, plate):
    """札に使う字のうち FONT_BDF に無い 1 字の並び（並びの順・重複なし）。2 桁以上の数字は icons.py の DIGITS を使うので数えない。
    parts は icon_parts の結果、plate は plate_label の結果"""
    words = (parts["head"], parts["mark"], parts.get("tag"), plate, OLD_MARK if parts["old"] else None)
    seen = []
    for w in words:
        for run in re.findall(WORD_RUNS, w or ""):
            if len(run) == 1 and run not in glyphs() and run not in seen:
                seen.append(run)
    return seen


def stop_on_missing_glyphs(dats):
    """dat（read_dat の結果の並び）の札に FONT_BDF に無い字があれば、物ごとに挙げて止まる（描く前に呼ぶ。#896）。
    icons.py の word() は描いた後の最後に止まるので、長い描画をやり直さないよう先に確かめる"""
    bad = []
    for d in dats:
        d = restore_hidden_icon(d)
        if "icon" not in d:
            continue
        info = describe(d)
        miss = missing_glyphs(icon_parts(info), plate_label(info))
        if miss:
            bad.append(f"  {d.get('name')}: {' '.join(miss)}")
    if bad:
        raise SystemExit(f"[icon] {FONT_BDF} に無い字が札にある。描く前に止める（docs/objects/icons.md の「字を足す」）:\n" + "\n".join(bad))
