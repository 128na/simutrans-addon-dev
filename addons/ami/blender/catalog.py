"""AMI の軌道の種類の表（Blender を使わない）。blender/render.py・ami_dat.py・addon_config.py・ingame/catalog.py が、ここから名前を展開する。

軌道の種類を足すときは TRACKS に 1 件足し、render.py の TRACK_SETTINGS に描き分けを足す（値は ami_dat.py の VALUES）。
共有の壁・架線・橋脚（ami_wall_rail_*・ami_pier_rail*）は軌道の種類に属さないので、ここには持たない。
道路の種類は ROADS に足し、render.py の ROAD_SETTINGS に描き分けを足す（線路の Track と同じ考え方）。
"""
import os
import re
import sys
from collections import namedtuple
from dataclasses import dataclass

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import landmark_names  # noqa: E402  名所の建物の名前の対応表（#1823）
import marking_kinds  # noqa: E402  路面表示の種類ごとの表（Blender を使わない。#352）

PREFIX = "ami_"
VARIANTS = ("single", "back", "center", "front")  # 基盤・高架の版（並びは iss・SIS と同じ）


@dataclass(frozen=True)
class Track:
    """軌道の種類 1 つ。key は way の名前から PREFIX を除いたもの（render.py の TRACK_PROFILES の名前の元）。"""
    key: str
    old: bool = True  # 旧描画位置の版（OLD_TRACKS）も作る
    crossing: bool = True  # 専用の踏切（CROSSINGS・CANAL_CROSSINGS）を作る。作らない種類は、本体が速さで選ぶほかの種類の踏切が出る

    @property
    def way(self):
        return PREFIX + self.key

    def base(self, variant):
        return f"{self.way}_base_{variant}"

    def elev(self, variant):
        return f"{self.way}_elev_{variant}"

    @property
    def bridge(self):
        return f"{self.way}_bridge"

    @property
    def tunnel(self):
        return f"{self.way}_tunnel"


def system_type(name):
    """way の名前 → dat の system_type（1 は高架、UNDERGROUND_SYSTEM_TYPE は地下、ほかは 0）"""
    if name in UNDERGROUND_WAYS:
        return UNDERGROUND_SYSTEM_TYPE
    return 1 if name in ELEVATED_WAYS else 0


def profile(name):
    """way・シートの名前 → TRACK_PROFILES の名前（PREFIX を除く）。"""
    return name[len(PREFIX):]


@dataclass(frozen=True)
class Road:
    """道路の種類 1 つ。key は way の名前から PREFIX を除いたもの（render.py の ROAD_PROFILES の名前の元）。
    通常の版の way・地上の基盤の版と高架の 4 版・橋・トンネル（#21・#22）。基盤の版は 2026-11-19 にユーザーが確定（
    docs/objects/road.md の「道路の壁・高架・橋脚・橋・トンネルの作り」）"""
    key: str
    variants: tuple = VARIANTS  # 基盤・高架を作る版（一般道路・生活道路は single だけ。#260）

    @property
    def way(self):
        return PREFIX + self.key

    def base(self, variant):
        return f"{self.way}_base_{variant}"

    def elev(self, variant):
        return f"{self.way}_elev_{variant}"

    @property
    def bridge(self):
        return f"{self.way}_bridge"

    @property
    def tunnel(self):
        return f"{self.way}_tunnel"


RAIL_BALLAST = Track("rail_ballast")  # 在来線（バラスト軌道）
RAIL_SLAB = Track("rail_slab")  # 高速線（スラブ軌道）
RAIL_CONCRETE = Track("rail_concrete")  # 弾性まくらぎ直結軌道（240 km/h。#62）
RAIL_LADDER = Track("rail_ladder")  # フローティング・ラダー軌道（360 km/h。#67）
# 木まくらぎ軌道（120 km/h。#476）。専用の踏切（本体は速さで踏切を選び、絵は道路ごとで線路に依らない）は作らない。旧描画位置の版は作る（#1957）
RAIL_WOOD = Track("rail_wood", crossing=False)
TRACKS = (RAIL_BALLAST, RAIL_CONCRETE, RAIL_LADDER, RAIL_SLAB, RAIL_WOOD)
WALL_TRACK = RAIL_BALLAST  # 共有の壁・架線のシートを描く元の軌道（ほかの種類の基盤の版は、壁のシートを書かない）

# 旧描画位置（SIS に合う。#26。ADR 0011）の線路: 新と同じ 5 種を、基準面を動かさない描き方で作る。名前は way・基盤・高架・橋・トンネルとも
# 新の名前の種類の後に _old を入れる（ami_rail_ballast_old・ami_rail_ballast_old_base_<版>）。旧用の壁・架線・橋脚も同じ（wall_rail・pier_rail）。
# 踏切（CROSSINGS）・水路の踏切は新の線路だけ（旧の線路には作らない）ので、TRACKS には旧を入れない
OLD = "_old"
OLD_TRACKS = tuple(Track(_t.key + OLD) for _t in TRACKS if _t.old)
ALL_TRACKS = TRACKS + OLD_TRACKS
WALL_TRACK_OLD = Track(WALL_TRACK.key + OLD)  # 旧用の壁・架線のシートを描く元の軌道


def catenary_track(name):
    """架線・電化のアイコンで、下に見せる軌道の物の名前（#549）。無ければ None（近い斜めの twin は架線が斜めなので、直線の軌道を重ねない）。
    blender/icons.py と check_icons.py が使う"""
    if name.startswith(("ami_wall_rail_", "ami_tunnel_")) and name.endswith("_catenary") and not name.endswith("_twin_catenary"):
        return "ami_rail_ballast_old" if is_old(name) else "ami_rail_ballast"
    return {"ami_tram_catenary": "ami_tram", "ami_monorail_power": "ami_monorail_straddle",
            "ami_monorail_suspended_power": "ami_monorail_suspended_center", "ami_monorail_suspended_pillar": "ami_monorail_suspended_center",
            "ami_monorail_suspended_power_pillar": "ami_monorail_suspended_center", "ami_maglev_guide": "ami_maglev_beam"}.get(name)


def is_old(name):
    """名前（way・way-object・シート）が旧描画位置の物か。ami_rail_<種類>_old…・ami_wall_rail_old_…・ami_pier_rail_old…"""
    return re.match(r"(rail_[a-z]+_old(_|$)|wall_rail_old_|pier_rail_old|tunnel_[a-z]+_rail_old)", name[len(PREFIX):]) is not None


def wall_rail(variant, old=False):
    """線路の壁の way-object の名前（ami_wall_rail_<版>。旧は ami_wall_rail_old_<版>）"""
    return f"{PREFIX}wall_rail_{'old_' if old else ''}{variant}"


# 下路トラスの鉄橋と、橋の中間の升に敷く架線（壁と柱が無い way-object。#1329）。砕石の単線だけ
TRUSS_BRIDGE = f"{PREFIX}rail_ballast_truss_bridge"
TRUSS_CATENARY = f"{PREFIX}wall_rail_truss_catenary"

# 壁の無い地上の線路の架線（#1499。ADR 0054）。片持ちの柱は奥・手前の版と、近い斜めの分け合うタイル用の twin（奥の版と手前の版のシートを借りる）。
# 柱なし（線だけ）は踏切や高架の分かれ目で柱つきから張り替える物。旧描画位置の版は無い
POLE_CATENARY = {_v: f"{PREFIX}wall_rail_pole_{_v}_catenary" for _v in ("back", "front")}
POLE_TWIN_CATENARY = f"{PREFIX}wall_rail_pole_twin_catenary"
# 片持ちの、柱だけを木にした版（#1535）。値と形はコンクリートの版と同じ。門型と柱なしの木の版は作らない
WOODPOLE_CATENARY = {_v: f"{PREFIX}wall_rail_woodpole_{_v}_catenary" for _v in ("back", "front")}
WOODPOLE_TWIN_CATENARY = f"{PREFIX}wall_rail_woodpole_twin_catenary"
WIRE_CATENARY = f"{PREFIX}wall_rail_wire_catenary"
# 門型（梁で線路をまたぐ）の奥・中（梁だけ）・手前の版と、近い斜め用の twin。複線で奥と手前を並べると 1 本の門になる
GATE_CATENARY = {_v: f"{PREFIX}wall_rail_gate_{_v}_catenary" for _v in ("back", "center", "front")}
GATE_TWIN_CATENARY = f"{PREFIX}wall_rail_gate_twin_catenary"


TUNNEL_WALL_KINDS = ("box", "shield")  # トンネルの内壁の way-object の形（開削・シールド。#688）


def tunnel_wall_rail(kind, old=False, catenary=False):
    """線路のトンネルの内壁の way-object の名前（ami_tunnel_<形>_rail。旧の描画位置は _old、架線つきは _catenary）"""
    return f"{PREFIX}tunnel_{kind}_rail{'_old' if old else ''}{'_catenary' if catenary else ''}"


def tunnel_wall_road(kind, shape=None):
    """道路のトンネルの内壁の way-object の名前（ami_tunnel_<形>_road。円弧・L 字のカーブ用は _arc・_ell）"""
    return f"{PREFIX}tunnel_{kind}_road{'_' + shape if shape else ''}"


def pier_rail(gate=False, old=False, elev=False):
    """線路用の橋脚の way の名前（ami_pier_rail・ami_pier_rail_gate。旧は ami_pier_rail_old・ami_pier_rail_old_gate。
    高架属性の版（#661。門型は無い）は後ろに _elev）"""
    return f"{PREFIX}pier_rail{'_old' if old else ''}{'_gate' if gate else ''}{'_elev' if elev else ''}"

# 路面軌道（tram で道路に重ねる。ADR 0002。80 km/h の TRAM と、床を石畳にした 40 km/h の TRAM_STONE。#475）。通常の版だけ（壁・基盤・高架・橋・トンネルを作らない）ので、TRACKS に入れない
# （TRACKS の種類は基盤・高架・橋・トンネルの名前を導き、カーブを斜めの絵にする。路面軌道のカーブは曲線のまま。docs/objects/rail.md の「路面軌道の作り」）
TRAM = "ami_tram"
TRAM_STONE = "ami_tram_stone"  # 40 km/h。名前の頭 ami_tram で build.py・icons.py が路面軌道として扱う
TRAMS = (TRAM, TRAM_STONE)
# 路面軌道の架線の way-object（#376。waytype=tram_track・電化）。名前の頭 ami_tram で build.py が ami_tram.pak に入れる
TRAM_CATENARY = "ami_tram_catenary"

# 跨座式モノレール（150 km/h、monorail_track。#113。名前は ADR 0008）。物の並びは iss の跨座式（地上・高架の front・center・back・トンネル）に合わせる
# （2026-11-21、ユーザーの決定）。線路と違い基盤・橋を作らないので、TRACKS に入れない（TRACKS の種類は基盤・高架・橋の名前を導く）
MONORAIL = "ami_monorail_straddle"
MONORAIL_ELEV_VARIANTS = ("front", "center", "back")  # 高架の版（iss と同じ 3 版。柱を立てる側。single は作らない）


def monorail_elev(variant):
    """跨座式モノレールの高架の版の名前（ami_monorail_elev_<版>）"""
    return f"{MONORAIL}_elev_{variant}"


MONORAIL_ELEVS = tuple(monorail_elev(_v) for _v in MONORAIL_ELEV_VARIANTS)
MONORAIL_TUNNEL = f"{MONORAIL}_tunnel"

# 懸垂式モノレール（150 km/h、monorail_track。#116。名前は ADR 0008）。物の並びは iss の懸垂式に合わせる（2026-11-22、進捗管理の決定。
# 支柱は way の絵に持たせる案 A）: 地上・高架とも柱の側で front・center・back の 3 版。トンネルは作らない（docs/objects/monorail.md の「懸垂式モノレールの作り」）
MONORAIL_SUSPENDED = "ami_monorail_suspended"
MONORAIL_SUSPENDED_VARIANTS = MONORAIL_ELEV_VARIANTS


def monorail_suspended(variant, elevated=False):
    """懸垂式モノレールの名前（地上は ami_monorail_suspended_<版>、高架は ami_monorail_suspended_elev_<版>）"""
    return f"{MONORAIL_SUSPENDED}_{'elev_' if elevated else ''}{variant}"


MONORAIL_SUSPENDEDS = tuple(monorail_suspended(_v) for _v in MONORAIL_SUSPENDED_VARIANTS)
MONORAIL_SUSPENDED_ELEVS = tuple(monorail_suspended(_v, True) for _v in MONORAIL_SUSPENDED_VARIANTS)
# モノレールの電化の way-object（own_waytype=electrified_track。#116）: 電車のモノレールの車両を走らせる。方式ごとに 2 つ
# （2026-11-22、進捗管理の決定）。名前 → 懸垂式用か（絵の作りは sheetlib の monorail_parts の power_*）
MONORAIL_POWERS = {f"{PREFIX}monorail_power": False, f"{PREFIX}monorail_suspended_power": True}
# 懸垂式の柱の way-object（#1831）: 値は給電を持つか。坂と丘の手前で消える奥の柱と梁を描き足す。給電＋柱の名前は電化を兼ねる
MONORAIL_PILLARS = {f"{PREFIX}monorail_suspended_pillar": False, f"{PREFIX}monorail_suspended_power_pillar": True}

# リニア（1200 km/h、maglev_track。#371。範囲は ADR 0017）。iss のリニア 3 種を、形で名前を付けて作る（2026-11-26、ユーザーの判断 75・案 a）。
# 橋・留置線は作らない。トンネルの中の way は地上の way（超電導は center の版）。docs/objects/maglev.md の「リニアの作り」
#   超電導 ami_maglev_guideway_<版>（地上 4 版。防音壁は way の絵）・ami_maglev_guideway_elev_<版>（高架 4 版）・
#     ami_maglev_guide（U 字の側壁の way-object。電化を兼ねる）・ami_maglev_guideway_tunnel
#   常電導 ami_maglev_beam（地上）・ami_maglev_beam_elev_<front|center|back>・ami_maglev_beam_tunnel
#   チューブ式 ami_maglev_tube_<版>（地上 4 版）・ami_maglev_tube_elev_<版>（高架 4 版）・ami_maglev_tube_cover（チューブの way-object。
#     電化しない）・ami_maglev_tube_tunnel。作りは marine_express（ユーザーのアドオン）に合わせた（2026-11-27、ユーザーの指示）
MAGLEV_GUIDEWAY = f"{PREFIX}maglev_guideway"
MAGLEV_GUIDEWAYS = tuple(f"{MAGLEV_GUIDEWAY}_{_v}" for _v in VARIANTS)
MAGLEV_GUIDEWAY_ELEVS = tuple(f"{MAGLEV_GUIDEWAY}_elev_{_v}" for _v in VARIANTS)
MAGLEV_GUIDEWAY_TUNNEL = f"{MAGLEV_GUIDEWAY}_tunnel"
MAGLEV_GUIDEWAY_TUNNEL_WAY = f"{MAGLEV_GUIDEWAY}_center"  # トンネルの中の way（側壁の無い版）
MAGLEV_GUIDE = f"{PREFIX}maglev_guide"
MAGLEV_BEAM = f"{PREFIX}maglev_beam"
MAGLEV_TUBE = f"{PREFIX}maglev_tube"
MAGLEV_TUBES = tuple(f"{MAGLEV_TUBE}_{_v}" for _v in VARIANTS)
MAGLEV_TUBE_ELEVS = tuple(f"{MAGLEV_TUBE}_elev_{_v}" for _v in VARIANTS)
MAGLEV_TUBE_TUNNEL_WAY = f"{MAGLEV_TUBE}_center"  # トンネルの中の way（側壁の無い版）
MAGLEV_TUBE_COVER = f"{MAGLEV_TUBE}_cover"
MAGLEV_BEAMS = (MAGLEV_BEAM,)  # 跨座式モノレールと同じ並び（地上 1・高架 3 版・トンネル）
MAGLEV_ELEV_VARIANTS = MONORAIL_ELEV_VARIANTS


def maglev_elev(way, variant):
    """常電導の高架の版の名前（<地上の名前>_elev_<版>）"""
    return f"{way}_elev_{variant}"


MAGLEV_BEAM_ELEVS = {_w: tuple(maglev_elev(_w, _v) for _v in MAGLEV_ELEV_VARIANTS) for _w in MAGLEV_BEAMS}
MAGLEV_TUNNELS = {MAGLEV_GUIDEWAY_TUNNEL: MAGLEV_GUIDEWAY_TUNNEL_WAY, f"{MAGLEV_BEAM}_tunnel": MAGLEV_BEAM,
                  f"{MAGLEV_TUBE}_tunnel": MAGLEV_TUBE_TUNNEL_WAY}  # トンネルの名前 → 中の way

# 運河（60 km/h、water。#114。名前は ADR 0008）。物の並びは iss の運河（地上だけ。高架・橋・トンネルは無い）に合わせる
# （2026-11-22、ユーザーの決定）。歩道（ami_sidewalk）と同じ waytype なので、突き当てるとつながる（docs/objects/canal.md の「運河の作り」）
CANAL = "ami_canal"
CANAL_SCENIC = "ami_canal_scenic"  # 景観の運河（#161）。実用の運河と同じ値（速さ 60 で #117 の跳ね橋を共用）。水面が 13px 下（iss と同じ）

# 狭軌（narrowgauge_track。#370）: iss の狭軌（../refs/iss/src/way/rail/narrow.dat の iss_wng_0030・iss_wng_0060）と同じく地上の版だけで、
# 速さ 30（木のまくらぎ・土の道床）と 60（PC まくらぎ・砕石）の 2 種。部品は在来線の物を使い回し、軌間だけを内へ寄せる（render.py の
# 「狭軌」）。waytype が線路と違い、線路の壁・架線（waytype=track の way-object）も踏切も載らないので、TRACKS に入れない（TRACKS の種類は
# 基盤・高架・橋・旧描画位置の版・踏切の名前を導く）。トンネルは 60 だけ（iss の iss_tn_0060 と同じ）。名前の頭 ami_narrow_ で build.py が ami_narrow.pak に入れる
NARROW_WOOD = "ami_narrow_wood"  # 30 km/h（軽便）
NARROW_BALLAST = "ami_narrow_ballast"  # 60 km/h
NARROWS = (NARROW_WOOD, NARROW_BALLAST)
NARROW_TUNNEL = f"{NARROW_BALLAST}_tunnel"

# 1 マスに 2 本の線路を描いた複線のバラスト軌道（#1103）。OTRP の車両の寄せ（車両オフセット）で、上下の列車が 1 マスの中ですれ違う。寄せの無い
# ゲーム（本家）では 2 本の間を走るので OTRP 専用。地上の線路だけ（基盤・高架・橋・トンネル・壁・踏切・旧描画位置の版は作らない）なので、TRACKS に入れない。
# 分岐の絵も持たない（2 本を重ねた T字・十字だけ。寄せのある分岐では対向の列車が同時に通れず、切り替えを見せる場面が少ない）
RAIL_DOUBLE = "ami_rail_ballast_double"
RAIL_DOUBLE_OFFSET = 13  # 絵の 2 本の線路に合う車両の寄せの値（1/64 マス。相対の方式。右側通行は 13、左側通行は -13）

# 床が砕石の線路（電車区の留置線など。#2128）。在来線の基盤の版（center）の床を砕石に替えた物で、地上だけ（壁・高架・橋・トンネル・旧描画位置の版は作らない）
RAIL_BALLAST_YARD = "ami_rail_ballast_yard"

# 造成中の線路（まくらぎもレールも無い砕石の路盤。#2142）。完成した線路を上に引いて敷き替える。地上だけ
RAIL_CONSTRUCTION = "ami_rail_construction"
# 造成中の高架の線路（桁が途中で切れて鉄筋の出た高架。#2154）。完成した高架を上に引いて敷き替える
RAIL_CONSTRUCTION_ELEV = f"{RAIL_CONSTRUCTION}_elev"

# ---------------------------------------------------------------- 地下の way（トンネルの中だけで使う way。#477）
# 本体に system_type 64 の扱いは無い（simtypes.h の systemtype_t は 0・1・7・255）。建設メニューは system_type が一致する way だけを並べるので、
# 64 の way はメニューに出ず、プレイヤーはトンネルの dat の way= を通してだけ敷ける（bauer/wegbauer.cc の fill_menu、bauer/tunnelbauer.cc。
# iss の iss_wtu_0360_ffu と同じ作り）。TRACKS には入れない（基盤・高架・橋・旧描画位置の版・踏切は作らない）
FFU = "ami_rail_ffu"  # FFU（合成まくらぎ）の線路
UNDERGROUND_SYSTEM_TYPE = 64
UNDERGROUND_WAYS = {FFU: f"{FFU}_tunnel"}  # 唯一の定義: 地下の way の名前 → その way を中に敷くトンネルの名前（足す物はここに 1 行）

ROAD_LOCAL = Road("road_local", ("single",))  # 生活道路（40 km/h、中央線なし）
ROAD_GENERAL = Road("road_general", ("single",))  # 一般道路（120 km/h、中央線は白の実線）
ROAD_TRUNK = Road("road_trunk")  # 幹線道路（#257。最高速度 240 km/h（確定）、中央線は白の破線（直線 4・斜め 3 で高速道路より細かい）。4 車線は道路を 2 本並べる。カーブは高速道路と同じ斜めの直線）
ROAD_EXPRESSWAY = Road("road_expressway")  # 高速道路（360 km/h、中央線は白の広い破線。線 8m・すき間 12m の割り方。#257）
ROADS = (ROAD_LOCAL, ROAD_GENERAL, ROAD_TRUNK, ROAD_EXPRESSWAY)
# 細い田舎道（#1331）: 舗装の里道と土の道。路肩を持つ細い帯の絵で、通常の版だけ（基盤・高架・橋・トンネル・壁を作らない）。ROADS には入れない。
# 絵は道路の形の部品でなく、生活道路のシートの形を下地に sheetlib の narrow_road.py が塗る（名前 → 塗り方）。narrow は狭軌（NARROWS）にも使う語
STREETS = {f"{PREFIX}road_narrow_paved": "paved", f"{PREFIX}road_narrow_dirt": "dirt"}
STREET_SOURCE = ROAD_LOCAL.way  # 塗りの下地（形と坂の明るさ）を読むシート
# 造成中の道路（#2141。ADR 0080）: 工事の途中の路盤。上に完成した道を引くと敷き替わる（速さ 20 はどの道より遅い側）。通常の版だけで、
# 専用の踏切は作らない（本体は速さで踏切を選ぶので、土の道の踏切の絵が出る）。絵は sheetlib の construction_road.py が塗る
ROAD_CONSTRUCTION = f"{PREFIX}road_construction"
ROAD_CONSTRUCTION_ELEV = f"{ROAD_CONSTRUCTION}_elev"  # 造成中の高架の道路（#2154）。線路は RAIL_CONSTRUCTION_ELEV
# 踏切の相手（#1348）。踏切は速さで選ばれるので、舗装の里道（30 km/h・第 3 種）と土の道（20 km/h・第 4 種）で別の組を持つ
STREET_ROAD = Road("road_narrow_paved", ())
STREET_ROAD_DIRT = Road("road_narrow_dirt", ())
STREET_ROADS = (STREET_ROAD, STREET_ROAD_DIRT)
# 歩道の踏切の相手（#1373）。道路の属性の歩道 4 物（SIDEWALK_ROADS。1 km/h）と石段の路地（2 km/h）で共通の 1 組（本体は way の名前を見ない）。
# 名前の語にするだけで ami_road_sidewalk という way は無い。値は SIDEWALK_CROSSING_WAY の物で、道の速さだけ FOOT_CROSSING_SPEED
SIDEWALK_CROSSING_ROAD = Road("road_sidewalk", ())
# 地下の道路（#478。案 A）: way の名前 → 元の道路。路面・白線・値は元の道路と同じで、両端に点検用の縁石を足し、雪は積もらない。ROADS には入れない（基盤・高架・橋・壁を作らない）
UNDERGROUND_ROADS = {f"{_r.way}_under": _r for _r in (ROAD_GENERAL, ROAD_EXPRESSWAY)}
UNDERGROUND_WAYS.update({_w: f"{_w}_tunnel" for _w in UNDERGROUND_ROADS})
# 隣どうしに並べて掘ると 1 つの広い坑口につながるトンネル（#1102。dat に l・r・m の絵のキーを持ち、シートは 16 行）:
# 線路（旧描画位置と FFU も）と、4・6 車線にする地上の道路（生活道路は除く）
BROAD_RAIL_TUNNELS = tuple(_t.tunnel for _t in ALL_TRACKS) + (UNDERGROUND_WAYS[FFU],)
BROAD_ROAD_TUNNELS = tuple(_r.tunnel for _r in ROADS if _r is not ROAD_LOCAL)
BROAD_TUNNELS = frozenset(BROAD_RAIL_TUNNELS + BROAD_ROAD_TUNNELS)
# 見た目だけ 1 車線の高速道路（#802）: ふつうの高速道路と規則（速さ・費用・つながり方）は同じで、絵だけが片側 1 車線の帯。手前側（front）と奥側（back）の 2 物。
# 並べて 2 車線（外寄せはすき間にジャンクション、内寄せは白線 2 本）にする。地上の直線・坂・行き止まり・カーブ・T 字・十字・斜め・つながりなしを描く（分岐の絵は持たない。JCT は別の issue）。
# ROADS には入れない（基盤・高架・橋・踏切を作らない。壁は LANE_WALLS の way-object）。docs/objects/road.md の「見た目だけ 1 車線の高速道路」
LANE_SIDES = ("front", "back")
LANE_ROADS = {f"{ROAD_EXPRESSWAY.way}_lane_{_s}": ROAD_EXPRESSWAY for _s in LANE_SIDES}  # way の名前 → 元の道路
# 道路のカーブの形（#259。#209 の 2 本目）: 種類 → "arc"（円弧。路面軌道と同じ）か "ell"（L 字。直角）。ここに無い種類（高速道路・幹線道路）は斜めの絵。
# 速さで描き分ける（一般は円弧、生活道路は L 字）。カーブの絵は way のシートの行 2 の列 5〜8 に描き、dat の image[sw] などがそれを指す。
# 基盤・高架の single と壁（ROAD_WALL_CURVED）も同じ形にそろえた（3 本目の #260）
ROAD_CURVE_SHAPES = {ROAD_LOCAL.key: "ell", ROAD_GENERAL.key: "arc"}
# 多車線と交差点の路面表示の way（#187。ADR 0012）: 道路に重ねて敷く tram_track の way。名前 → 種類（tools/blender/marking_kinds.py の KINDS。
# 種類の一覧・セル・アイコンの字はそこに 1 か所だけ置く。#352）。
# 一般道路（ROAD_GENERAL）に重ね、白線と路面を描く（下の道路の線と、帯・交差点の中の雪を覆う）。
# lane4 は 4 車線の直線（2 列とも）、junction2 は 2 車線の腕と中心（4 車線 × 2 車線の中心も）、
# junction2_t は 2 車線の T字路の中心、junction4_in・junction4_out は 4 車線の腕の入る側・出る側と中心（出る側の中心はスクランブル）。
# junction4_c は 4 車線どうしのふつうの中心の 4 枚（junction4_in の曲がりに、4 枚が接する角の中心の印を足した物。#313）と、T 字路の閉じた側（#687）。
# 6 車線（#189。外のタイルの直線は lane4、中心の角は junction4_in の曲がりを使う）: lane6_m は真ん中のタイルの直線、junction6_in・junction6_out は
# 腕の入る側・出る側の外の列、junction6_m は腕の真ん中の列（右折車線）、junction6_c は中心 3×3 の角を除く 5 枚（路面で覆うだけ）
# 6 車線の T 字路（#687）: junction6_in_t・junction6_in_tb・junction6_m_tb は役割の違う腕の 1 マス目、junction6_e は閉じた側の中央タイル（1 タイルも持つ。#832）、junction6_cl_n/e/s/w は 2 車線の通りの T 字の閉じた側の縁の真ん中の 1 タイル（#832）
# 旧 4 種類（diverge_main・diverge_ramp・merge_main・merge_ramp）は、本線の列だけの 5 部品（#795）の絵の元のセルとして marking_kinds に残すだけで、
# 物としては出さない（#795 段 (3)。旧 7 部品の削除）
RETIRED_MARKING_KINDS = ("diverge_main", "diverge_ramp", "merge_main", "merge_ramp")
MARKINGS = {f"{PREFIX}mark_{_k}": _k for _k in marking_kinds.KINDS if _k not in RETIRED_MARKING_KINDS}
# 高速道路の分岐・合流（#795）: 高速道路（ROAD_EXPRESSWAY）に重ねる、本線の列だけの 5 部品。地上にも高架にも同じ絵（高架用: 床の側面と側壁つき）を使う
MARKINGS_EXPWY = {f"{PREFIX}mark_{_k}": _k for _k in marking_kinds.EXPWY_PARTS}
MARKINGS_ELEV = dict(MARKINGS_EXPWY)  # 床の側面と側壁を描く（手前の絵を持つ）部品
# 路面表示のアイコンの左上の字（icons.py が書く。#187）: marking_kinds.KINDS の label
MARK_LABELS = {_n: marking_kinds.KINDS[_k].label for _n, _k in MARKINGS.items()}
# 傷んだ路面と路肩の草（#1517）: 一般道路に重ねる、路面表示と同じ路面軌道の道具の way。絵は worn_road.py が一般道路のシート（ROAD_WEAR_SOURCE）を
# 下地に塗る。MARKINGS（marking_kinds の種類。sheetlib の marking.py が描く）には入れない。
# 名前 → (傷み = worn_road.WEAR のキーか None, 草 = worn_road.WEEDS のキーか None, アイコンの左上の字, 右下の字か None, 半透明か)。
# 半透明の物（ひび。#1674）は路面を描かず、どの道路にも重ねられる（傷み = worn_road.CRACKS のキー）。
# セルは一般道路と同じ並び（ami_dat.py の IMAGES の全部。分岐の絵も自分のセル）で、どの物も同じ。雪の絵は ROAD_WEAR_SNOW_ROWS 行下
RoadWear = namedtuple("RoadWear", "wear weeds label mark see_through", defaults=(False,))
ROAD_WEARS = {
    f"{PREFIX}mark_worn_light": RoadWear("light", None, "傷", "軽"),
    f"{PREFIX}mark_worn_heavy": RoadWear("heavy", None, "傷", "重"),
    f"{PREFIX}mark_worn_weeds_light": RoadWear("light", "sparse", "傷草", "軽"),
    f"{PREFIX}mark_worn_weeds_heavy": RoadWear("heavy", "dense", "傷草", "重"),
    f"{PREFIX}mark_weeds": RoadWear(None, "sparse", "草", None),
    f"{PREFIX}mark_cracks_light": RoadWear("light", None, "裂", "軽", True),
    f"{PREFIX}mark_cracks_heavy": RoadWear("heavy", None, "裂", "重", True),
}
ROAD_WEAR_SOURCE = ROAD_GENERAL.way  # 塗りの下地を読むシート。アイコンの絵の下にも敷く
ROAD_WEAR_SNOW_ROWS = 4
MARK_LABELS.update({_n: _w.label for _n, _w in ROAD_WEARS.items()})
# 急な坂の滑り止め舗装（#2105）: 道路に重ねる路面軌道の道具の way。絵は antislip.py が描き、2 段の坂の 4 向きだけに持つ（平地・1 段の坂は -）
ANTISLIP = f"{PREFIX}mark_antislip"
MARK_LABELS[ANTISLIP] = "滑"
WALL_ROAD = ROAD_GENERAL  # 道路の壁のシートを描く元の道路（壁の形はどの道路も同じ。断面が同じため。カーブの形の違う壁は下の arc・ell）
# カーブの形ごとの壁（#260）: 一般道路（円弧）・生活道路（L 字）の基盤・高架は single だけなので、カーブのセルが円弧・L 字の single の壁を別に持つ。
# 名前 → 形（ROAD_CURVE_SHAPES の値）。直線・T字・十字・坂・端の壁は ami_wall_road_single と同じ絵で、カーブのセル（行 2 の列 5〜8）だけが違う。
# 幹線道路・高速道路と、橋・トンネルは ami_wall_road_single（カーブは斜め）を使う
ROAD_WALL_CURVED = {f"ami_wall_road_single_{_s}": _s for _s in ("arc", "ell")}
# 道路のトンネルの内壁のカーブの形ごとの版（#688）: 名前 → (内壁の形, カーブの形)。ROAD_WALL_CURVED と同じく、カーブのセルだけが違う
TUNNEL_WALL_CURVED = {tunnel_wall_road(_k, _s): (_k, _s) for _k in TUNNEL_WALL_KINDS for _s in ("arc", "ell")}
ROAD_WALL_VARIANTS = ("single", "back", "center", "front")  # 道路の壁の way-object の版（README の名前の表。center は行き止まりの端の壁だけ）
# 近い斜めの分け合うタイル用の道路の壁（名前は 2026-11-19 にユーザーが確定。docs/objects/road.md の「道路の壁・高架・橋脚・橋・トンネルの作り」）
ROAD_WALL_TWIN = "ami_wall_road_twin"
# 絵の無い道路の壁（#706）: 壁の隣の、壁を置きたくないマスに置くと、壁の向きがつながって端の壁（道を横切る蓋）が出なくなる
ROAD_WALL_CLEAR = "ami_wall_road_clear"
# 中央分離帯つきの壁（#118。ADR 0008）: 4 車線（道路を 2 タイル並べる）の手前のタイルに重ね、奥の側壁の位置に縁石の帯とガードレールを立てる。
# front_divider は手前の側壁つき、center_divider は側壁なし（行き止まりの端の壁は持つ）。奥のタイルは今の ami_wall_road_back のまま
# back_divider は逆に、奥の側壁と手前の側の分離帯（4 車線の直角の曲がりで、内側の角が back のタイルに重ねる。#498）
ROAD_DIVIDERS = {_v: f"ami_wall_road_{_v}_divider" for _v in ("front", "center", "back")}
ROAD_PLANTERS = {_v: f"ami_wall_road_{_v}_planter" for _v in ("front", "center", "back")}  # 中央分離帯の植栽つきの壁（#693）。分離帯と同じ作りで、縁石・ガードレールの代わりに生け垣と街路樹
# 6 車線の中央分離帯（路面表示の lane6_m の分離帯。#1091）の真ん中に植える道路の way-object。壁は持たない。
# 真ん中の列の道路に重ね、右折車線の区画の手前で止める。hedge は低い生け垣だけ、planter は生け垣と丸い広葉樹
ROAD_MEDIAN_PLANTS = {"hedge": "ami_wall_road_median_hedge", "tree": "ami_wall_road_median_planter"}
ROAD_PLANTER_TWIN = "ami_wall_road_twin_planter"  # 近い斜めの分け合うタイル用（西の線は back の壁、東の線は front_planter の絵）
# 中央分離帯の街灯（#1143）: 街灯の無い物のシートに、灯柱と夜の光だまりを重ねた版。名前 → (元の物, 版)。2 マスに 1 本になるよう、元の物と交互に置く。
# 描くのは blender/median_lights.py。版 median は 6 車線の生け垣
ROAD_MEDIAN_LIGHTS = {f"{_n}_light": (_n, _v) for _d in (ROAD_DIVIDERS, ROAD_PLANTERS) for _v, _n in _d.items()}
ROAD_MEDIAN_LIGHTS[f"{ROAD_MEDIAN_PLANTS['hedge']}_light"] = (ROAD_MEDIAN_PLANTS["hedge"], "median")
# 近い斜めの分け合うタイル用（西の線は back の壁、東の線は front の街灯つきの絵）。名前 → front の街灯つきの物
ROAD_LIGHT_TWINS = {f"ami_wall_road_twin_{_k}_light": f"ami_wall_road_front_{_k}_light" for _k in ("divider", "planter")}
ROAD_DIVIDER_TWIN = "ami_wall_road_twin_divider"  # 近い斜めの分け合うタイル用（西の線は back の壁、東の線は front_divider の絵）
# 見た目だけ 1 車線の道路の壁（#1089）: 帯の道路（LANE_ROADS）に重ね、帯の両側に壁を立てる。名前 → (帯の寄せ, 残す壁の版)
LANE_WALLS = {f"ami_wall_road_lane_{_s}": (_s, "both") for _s in LANE_SIDES}
# 山道のガードレールと落石防護柵（#1511）: 道路の壁と同じく道路に重ね、道の縁に立てる。名前 → (奥の版の柵, 手前の版の柵, 曲がりの形)。
# 柵の種類は guard（ガードレール）・rock（落石防護柵）。両側の版だけ、道路の壁の single と同じく曲がりの形で分ける。
# 組み合わせの back・front は、落石防護柵（山の側）が立つ側。描くのは blender/road_guards.py
ROAD_GUARDS = {f"ami_wall_road_guardrail_single{_s and '_' + _s}": ("guard", "guard", _s or None) for _s in ("", "arc", "ell")}
for _n, _k in (("guardrail", "guard"), ("rockfall", "rock")):
    ROAD_GUARDS.update({f"ami_wall_road_{_n}_back": (_k, None, None), f"ami_wall_road_{_n}_front": (None, _k, None)})
ROAD_GUARDS.update({"ami_wall_road_rockfall_guardrail_back": ("rock", "guard", None), "ami_wall_road_rockfall_guardrail_front": ("guard", "rock", None)})
# 落石防護柵の両側の版（#2085）。曲がりの升に置く物なので、曲がりの形（円弧・L 字）を持つ版だけ
ROAD_GUARDS.update({f"ami_wall_road_rockfall_single_{_s}": ("rock", "rock", _s) for _s in ("arc", "ell")})
# 工事現場の鋼板の仮囲い（#2143）: 道路と線路に 3 版ずつ。名前 → (奥の版に板があるか, 手前の版に板があるか)。
# 曲がりの升は L 字（曲がりのセルが自分の絵）。線路の版は道路の版のシートを借りる。描くのは blender/hoarding.py
HOARDINGS = {f"ami_wall_{_w}_hoarding_{_v}": _s for _w in ("road", "rail")
             for _v, _s in (("single", (True, True)), ("back", (True, False)), ("front", (False, True)))}
PIER_ROAD = "ami_pier_road"  # 道路用の橋脚の way
PIER_ROAD_ELEV = "ami_pier_road_elev"  # 高架属性の版（2 層の高架の下の段に敷く。#661）
# 高架属性の橋脚の way（線路・旧・道路の単柱）: 名前 → 真下に敷く地上の橋脚の way
ELEV_PIERS = {pier_rail(elev=True): pier_rail(), pier_rail(old=True, elev=True): pier_rail(old=True), PIER_ROAD_ELEV: PIER_ROAD}
SIDEWALK = "ami_sidewalk"  # 歩道の way（道路の隣のタイルに敷く、別の waytype の way。ADR 0003）
# 空港の way（air。ADR 0025・#689）: 大型の誘導路（中央の升）と、誘導路の路肩（絵のための別の道。back = 北・西の脇、front = 南・東の脇）。
# 形と寸法の元は pak256 の大型空港（docs/objects/airport.md）
AIRPORT_TAXIWAY = "ami_taxiway_large"
# エプロンの中で使う版（#1792）: 曲がりの外側を草でなくエプロンの舗装にする。ほかの形は大型の誘導路と同じ絵で、値も同じ
AIRPORT_TAXIWAY_APRON = f"{PREFIX}taxiway_large_apron"
# 片側版（#1982）: 斜めの誘導路の、片側だけがエプロンの升。手順の道具（ami_place_taxiway_shoulder）が選ぶ
AIRPORT_TAXIWAY_APRON_SIDE = f"{PREFIX}taxiway_large_apron_side"
AIRPORT_SHOULDER_SIDES = ("back", "front")
AIRPORT_SHOULDERS = {f"{PREFIX}taxiway_shoulder_{_s}": _s for _s in AIRPORT_SHOULDER_SIDES}
# 曲がりの外側の路肩の端（pak256 #613）: 曲がりの升の外側の脇の 2 升に 1 升ずつ引き、外側の弧に路肩をつなぐ
AIRPORT_OUTERS = {f"{PREFIX}taxiway_shoulder_outer_{_s}": _s for _s in AIRPORT_SHOULDER_SIDES}
# 曲がりの片方の脇がエプロン・建物の升の、外側の端（#2060）: 元の外側の端の「その向きだけ」の絵を、つながりの無い 1 升の絵にした dat だけの道
# （絵は増やさない。メニューには出さず、手順の道具が敷く）。名前 → (元の路肩, 腕の向き)
AIRPORT_OUTER_SOLOS = {f"{PREFIX}taxiway_shoulder_outer_solo_{_s}_{_a}": (f"{PREFIX}taxiway_shoulder_outer_{_s}", _a)
                       for _s in AIRPORT_SHOULDER_SIDES for _a in "nesw"}
# 間が 1 升の列の路肩（#1953）: 両脇が誘導路の升に敷く。誘導路の口に当たる端だけは、口の側にも路肩を敷く版を使う。名前は、メニューで今の路肩（back・front）の後に並ぶように sides
AIRPORT_SIDE_SHOULDERS = {f"{PREFIX}taxiway_shoulder_sides": "sides", f"{PREFIX}taxiway_shoulder_sides_mouth": "sides_mouth"}
# エプロン 2 種（#829）: コンクリートの舗装（升いっぱい）と、誘導線付き（舗装に誘導路と同じ黄色の線）。舗装はつながり方にかかわらず同じ
AIRPORT_APRON = f"{PREFIX}apron"
AIRPORT_APRON_LINE = f"{PREFIX}apron_line"
# 大型の滑走路と滑走路の路肩 4 種（#830）: 滑走路は system_type=1（中央の升）。路肩は向き違いの 4 物（東西の滑走路の北・南、南北の滑走路の西・東）で、
# 値は (滑走路の向き, 寄せる側)。路肩は舗装を中央の升の側へ寄せるので、向きに合わない所に敷くと絵が合わない
AIRPORT_RUNWAY = f"{PREFIX}runway_large"
AIRPORT_RW_SHOULDERS = {f"{PREFIX}runway_shoulder_{_n}": _v for _n, _v in
                        (("ew_n", ("ew", "back")), ("ew_s", ("ew", "front")), ("ns_w", ("ns", "back")), ("ns_e", ("ns", "front")))}
# 滑走路の端の脇の 1 マス（#1931・#1982）: 誘導路の口が端のマスの隣にあると滑走路の向きにつながらず、口の丸みの絵にならないので、
# 1 マスだけの向きのセルに、滑走路の路肩の曲がりのセルを指す dat だけの道（絵は増やさない。メニューには出さず、手順の道具が敷く）。
# 名前 → (元の路肩, 元の路肩の脇の向き, 曲がりのセルのキー)。端の向きは名前の末尾
AIRPORT_RW_GAPS = {f"{PREFIX}runway_shoulder_gap_{_sh}_{_end}": (f"{PREFIX}runway_shoulder_{_sh}", _side, _bend)
                   for _sh, _side, _end, _bend in (
                       ("ew_n", "n", "w", "nw"), ("ew_n", "n", "e", "ne"), ("ew_s", "s", "w", "sw"), ("ew_s", "s", "e", "se"),
                       ("ns_w", "w", "n", "nw"), ("ns_w", "w", "s", "sw"), ("ns_e", "e", "n", "ne"), ("ns_e", "e", "s", "se"))}
AIRPORT_RW_GAPS.update({f"{PREFIX}runway_shoulder_turn_{_sh}_{_key}": (f"{PREFIX}runway_shoulder_{_sh}", _key, _bend)
                        for _sh, _key, _bend in (("ew_n", "w", "nw"), ("ew_n", "e", "ne"), ("ew_s", "w", "sw"), ("ew_s", "e", "se"),
                                                 ("ns_w", "n", "nw"), ("ns_w", "s", "sw"), ("ns_e", "n", "ne"), ("ns_e", "s", "se"))})
# 短い斜めの角の先（#2013）: 斜めの路肩の「外の升の端」の絵は、直線の路肩の角の先を隣の升に描く。斜めが短く、その升が滑走路の脇の路肩のときは
# 敷けないので、滑走路の路肩の絵に、角の先だけを手前の絵として重ねた dat だけの道を使う（絵は増やさない。メニューには出さず、手順の道具が敷く）。
# 名前 → (元の路肩, 角の先を持つ斜めの路肩, そのセルのキー)。名前の末尾は画面の側の斜めの向き
AIRPORT_RW_TIPS = {f"{PREFIX}runway_shoulder_tip_{_sh}_{_d}": (f"{PREFIX}runway_shoulder_{_sh}", f"{PREFIX}taxiway_shoulder_diag_{_d}", _key)
                   for _sh, _d, _key in (
                       ("ew_n", "sw", "e"), ("ew_n", "se", "w"), ("ew_s", "nw", "e"), ("ew_s", "ne", "w"),
                       ("ns_w", "ne", "s"), ("ns_w", "se", "n"), ("ns_e", "nw", "s"), ("ns_e", "sw", "n"))}
# 十字の角の先（#2013）: 十字から斜めが出る角の升には、本体の十字の絵に舗装の三角が無く、路肩の端が灰色のとがりになる。角の升の路肩の道に、
# 舗装の三角を手前の絵として重ねた道を使う。名前 → (元の路肩, 三角の向き)。向きは、三角を出す斜めの帯の画面の向き（十字から見て、角の升のある側）
AIRPORT_TW_CORNERS = {f"{PREFIX}taxiway_shoulder_corner_{_b}_{_d}": (f"{PREFIX}taxiway_shoulder_{_b}", _d)
                      for _b in ("back", "front") for _d in ("sw", "nw", "ne", "se")}
# 横へ 1 升だけずれる斜め（#2023）の欠けを埋める道: まっすぐの路肩の道に、斜めの路肩の帯を手前の絵として重ねた dat だけの道（nw・se は斜めの路肩の絵を借り、sw・ne は端を切った専用のセルを使う。#2060。
# メニューには出さず、手順の道具が敷く）。名前 → (元の路肩, 帯の向き)。向きの付け方は corner_* と同じ
AIRPORT_TW_JOGS = {f"{PREFIX}taxiway_shoulder_jog_{_b}_{_d}": (f"{PREFIX}taxiway_shoulder_{_b}", _d)
                   for _b, _ds in (("back", ("sw", "nw", "ne")), ("front", ("sw", "ne", "se"))) for _d in _ds}
# 滑走路の端の建物 2 種（#831。type=extension・waytype=air）: 過走帯（3 × 4 升）と進入灯（1 × 4 升）。値は sheetlib の airport.py の AIRPORT_BUILDINGS のキー
AIRPORT_BUILDINGS = {f"{PREFIX}runway_overrun": "overrun", f"{PREFIX}runway_approach_lights": "approach_lights"}
# 空港の way の名前 → (種類, 寄せる側。寄せない種類は None)。種類と側は sheetlib の airport_sheet に渡す値で、dat の値（ami_dat.py の
# AIRPORT_NAME_VALUES）も種類で引く。描く側（render.py）と dat を書く側（ami_dat.py）の両方がこの表だけを読む。ami_dat.py は表に無い名前を引くと KeyError で止まる
AIRPORT_WAYS = {
    AIRPORT_TAXIWAY: ("taxiway", None),
    AIRPORT_TAXIWAY_APRON: ("taxiway_apron", None),
    AIRPORT_TAXIWAY_APRON_SIDE: ("taxiway_apron_side", None),
    **{_n: ("shoulder", _s) for _n, _s in AIRPORT_SHOULDERS.items()},
    **{_n: ("outer", _s) for _n, _s in AIRPORT_OUTERS.items()},
    **{_n: (_k, None) for _n, _k in AIRPORT_SIDE_SHOULDERS.items()},
    AIRPORT_APRON: ("apron", None),
    AIRPORT_APRON_LINE: ("apron_line", None),
    AIRPORT_RUNWAY: ("runway", None),
    **{_n: ("rw_shoulder", _s) for _n, _s in AIRPORT_RW_SHOULDERS.items()},
}
AIRPORTS = tuple(AIRPORT_WAYS)
# 斜めの大型の誘導路の路肩の道（#1865）: 名前 → (種類, 側)。種類と側は sheetlib の airport_edge_shoulder_sheet に渡す値。diag の側は、誘導路のどちら側に敷くか
# （nw・ne・se・sw = 画面の上・右・下・左）。acute は直線の路肩の、rw_acute・rw_obtuse は滑走路の路肩の、端の 1 升
AIRPORT_EDGE_SHOULDERS = {
    **{f"{PREFIX}taxiway_shoulder_diag_{_s}": ("diag", _s) for _s in ("nw", "ne", "se", "sw")},
    **{f"{PREFIX}taxiway_shoulder_acute_{_s}": ("acute", _s) for _s in AIRPORT_SHOULDER_SIDES},
    **{f"{PREFIX}runway_shoulder_{_k}_{_s}": (f"rw_{_k}", _s) for _k in ("acute", "obtuse") for _s in AIRPORT_SHOULDER_SIDES},
    # 横へ 1 升だけずれる斜めの脇の鋭い角（#2023）: 鋭い角の版から、斜めの先の升へ伸びる舌を除いたもの（手順の道具だけが敷く）
    **{f"{PREFIX}taxiway_shoulder_acute_bare_{_s}": ("bare_acute", _s) for _s in AIRPORT_SHOULDER_SIDES},
    # 直線が 1 升の所の鋭い角（#1928）
    **{f"{PREFIX}taxiway_shoulder_short_{_s}": ("short_acute", _s) for _s in AIRPORT_SHOULDER_SIDES},
    **{f"{PREFIX}runway_shoulder_short_{_s}": ("rw_short_acute", _s) for _s in AIRPORT_SHOULDER_SIDES},
    # 滑走路から直に斜めの、斜めの端（#1928）
    **{f"{PREFIX}taxiway_shoulder_end_{_s}": ("end", _s) for _s in ("nw", "ne", "se", "sw")},
}
# 大型の駐機場と 3×3 の格納庫（#1046。ADR 0032。形の元は pak256 の pak256_airport_large・pak256_hangar_3x3・pak256_hangar_3x3_bay）:
# 停留所（type=stop・1 升。周りの 8 升にエプロンを敷いて 3×3 にする）、格納庫の建物（type=extension・3×3。口の升は空き）、
# 口の升に置く車庫（type=depot・1 升）。描くのは sheetlib の airport_large.py の airport_stand_sheet・airport_hangar_sheet・airport_hangar_bay_sheet
AIRPORT_STAND = f"{PREFIX}air_stop_large"
AIRPORT_HANGAR = f"{PREFIX}hangar_3x3"
AIRPORT_HANGAR_BAY = f"{PREFIX}hangar_3x3_bay"
AIRPORT_LARGE_BUILDINGS = (AIRPORT_STAND, AIRPORT_HANGAR, AIRPORT_HANGAR_BAY)
# 地方空港の建物（#1692。ADR 0060）: 固定橋つきの大型の駐機場（停留所）と、旅客ターミナル・管制塔・搭乗待合（付属の建物）。
# 名前 → 描く種類（sheetlib の airport_terminal.py）。固定橋つきの駐機場は airport_large.py
AIRPORT_STAND_BRIDGE = f"{PREFIX}air_stop_large_bridge"
# 横から固定橋を出す大型の駐機場（#1783）: 名前 → 橋の出る側（機首の向きから見て右・左）。待合が機体の横にある腕の側で使う
AIRPORT_STAND_SIDE_BRIDGES = {f"{AIRPORT_STAND_BRIDGE}_right": "right", f"{AIRPORT_STAND_BRIDGE}_left": "left"}
# 斜めの搭乗棟の脇の、曲がりの升に建つ大型の駐機場（停留所。OTRP の 48 配置。#1935。sheetlib の airport_diagonal_stand.py）
AIRPORT_STAND_DIAGONAL = f"{PREFIX}air_stop_large_diagonal"
AIRPORT_TERMINALS = {f"{PREFIX}airport_terminal_main": "main", f"{PREFIX}airport_terminal_annex": "annex",
                     f"{PREFIX}airport_terminal_annex_solar": "annex_solar", f"{PREFIX}airport_terminal_deck": "deck",
                     f"{PREFIX}airport_terminal_corner": "corner", f"{PREFIX}airport_terminal_corridor": "corridor",
                     f"{PREFIX}control_tower": "tower", f"{PREFIX}airport_lounge": "lounge",
                     f"{PREFIX}control_tower_tall": "tower_tall",   # 大型空港の高い管制塔（60m。#2008）
                     f"{PREFIX}airport_cargo_shed": "cargo_shed",   # 貨物上屋（#2020。貨物だけを受け付ける）
                     # 大型空港の、両側が駐機場の棟（#1768。ADR 0064。sheetlib の airport_concourse.py）
                     f"{PREFIX}airport_concourse": "concourse", f"{PREFIX}airport_concourse_end": "concourse_end",
                     f"{PREFIX}airport_concourse_t": "concourse_t", f"{PREFIX}airport_concourse_corner": "concourse_corner",
                     # 斜めの棟（sheetlib の airport_diagonal.py）
                     f"{PREFIX}airport_concourse_diagonal": "concourse_diagonal", f"{PREFIX}airport_concourse_diagonal_fill": "concourse_diagonal_fill",
                     # 隅の半分に、隣の斜めの駐機場の扉までの固定橋を足した版（#1935）
                     f"{PREFIX}airport_concourse_diagonal_fill_bridge": "concourse_diagonal_fill_bridge",
                     f"{PREFIX}airport_concourse_diagonal_joint": "concourse_diagonal_joint",
                     f"{PREFIX}airport_concourse_diagonal_joint_left": "concourse_diagonal_joint_left", f"{PREFIX}airport_concourse_diagonal_end": "concourse_diagonal_end"}
AIRPORT_HALL = f"{PREFIX}airport_terminal_hall"    # 大型空港の中央棟（4×3 升。#1768）
# 駅前ロータリーの停留所（#1181。停車枠の絵だけのバス停。OTRP の 48 配置で曲がりにも建つ）: 名前 → 枠の種類
ROTARY_STOPS = {f"{PREFIX}stop_rotary_bus": "bus", f"{PREFIX}stop_rotary_taxi": "taxi"}
# 屋根つきのバス停・タクシー乗り場（#1454）: 名前 → (上屋の形, 標柱の種類)。形は sheetlib の shelter_stop.py の DESIGNS のキー
SHELTER_STOPS = {f"{PREFIX}stop_shelter_{_d}_{_k}": (_d, _k) for _d in ("flat", "vault", "wood") for _k in ("bus", "taxi")}
# 大型空港の中央棟の前の道に置く車寄せの停留所（#2009。ADR 0071。道の上に浅い庇。描くのは sheetlib の airport_curbside.py）
AIRPORT_CURBSIDE_STOP = f"{PREFIX}airport_curbside_stop"
# 料金所（#690。ADR 0026）: 道路の停留所の作り（building の type=stop・waytype=road）。6 通り = ブース（有人・ETC 専用）× 車線の使い方（opposite = 1 車線ずつ、same = 同じ向きの 2 車線、same_reverse = same の逆向き。#1500）。
# 値は sheetlib の tollgate.py の VARIANTS と同じ（ブースと車線の使い方は ami_dat.py が名前から読む）
TOLLGATE_VARIANTS = ("staffed_opposite", "staffed_same", "etc_opposite", "etc_same", "staffed_same_reverse", "etc_same_reverse")
TOLLGATES = tuple(f"{PREFIX}tollgate_{_v}" for _v in TOLLGATE_VARIANTS)
TOLLGATES_REVERSE = tuple(n for n in TOLLGATES if n.endswith("_reverse"))  # アイコンとカーソルに「逆」（#1500）
# 盛土の way（#123。ADR 0008 の景観 6）: 高架の脇の地面に敷く法面の楔。front は法面が手前（南・東）、back は奥（北・西）を向く
EMBANKMENT_SIDES = ("front", "back")
EMBANKMENTS = {f"{PREFIX}embankment_{_s}": _s for _s in EMBANKMENT_SIDES}
# 閉じた斜め用の版（#800。ADR 0024）: 名前は通常の物に CLOSED_SUFFIX を付ける。絵は通常の物のシートを指し、曲がり（内の角）と横向きの斜め（#1396）のセルだけを
# 平らな面の無い絵に替える（小さなシート <名前>.png）。名前 → 通常の物の名前
CLOSED_SUFFIX = "_closed"
EMBANKMENTS_CLOSED = {f"{_n}{CLOSED_SUFFIX}": _n for _n in EMBANKMENTS}
# 角を四角錐にした版（#853）: 名前は通常の物に PYRAMID_SUFFIX を付ける。曲がり 4 セルだけを四角錐の絵に替えた小さなシートを持つ（閉じた斜めの版と同じ作り）。名前 → 通常の物の名前
PYRAMID_SUFFIX = "_pyramid"
EMBANKMENTS_PYRAMID = {f"{_n}{PYRAMID_SUFFIX}": _n for _n in EMBANKMENTS}
# 盛土の建物の版（#372。ADR 0018）: type=cur の建物。名前 → 種類（straight = 4 辺のどれかを向く法面、corner = 台の外の角）。
# #1139 で足した種類: inner = 内の角、low = 1 段の直線、ramp_* = 2 マスで 2 段下る坂の脇（1x2）、ramp1_* = 1 段の坂の脇（1x1）。
# fill = 外が低い、edge = 上の側が崖、cut = 外が高い。left・right は坂を下る人から見て道路のどちら側に置くか（別の物。1 物にすると layout が 8 になる）
# 4 向きずつ（layout 0〜3）に分けるのは、建物の layout が 8 だと地図の回転で向きが崩れるため
EMBANKMENT_BUILDINGS = {f"{PREFIX}embankment_building": "straight", **{f"{PREFIX}embankment_building_{_k}": _k for _k in (
    "corner", "inner", "low", *(f"{_r}_{_s}" for _r in ("ramp_fill", "ramp_edge", "ramp_cut", "ramp1_fill", "ramp1_cut") for _s in ("left", "right")))}}
# 盛土の建物の 8 向きの版（#1174。ADR 0034）: 名前 → (layout 0〜3 に入れる物, layout 4〜7 に入れる物)。名所の一覧にはこの 7 物だけが出る。
# EMBANKMENT_BUILDINGS の 4 向きの 14 物は v1.6 と同じ名前・向きで pak に残し（絵は上の平らな部分だけ #1172 で変えた）、実在しない気候の名前で一覧から隠す（保存データからは読める）。
# 7 物は自分のシートを持たず、14 物のシートを指す
EMBANKMENT_BUILDING_SETS = {f"{PREFIX}embankment_building_{_new}": (f"{PREFIX}embankment_building{_a}", f"{PREFIX}embankment_building{_b}")
                            for _new, _a, _b in (("slope", "", "_low"), ("angle", "_corner", "_inner"),
                                                *((_r, f"_{_r}_left", f"_{_r}_right")
                                                  for _r in ("ramp_fill", "ramp_edge", "ramp_cut", "ramp1_fill", "ramp1_cut")))}
# 高架の下に建てる小さい建物（#1183。ADR 0036）: type=cur の建物。名前 → 描く種類（sheetlib の viaduct.py の kind）。向きは sheet_rows.VIADUCT_LAYOUTS
VIADUCT_BUILDINGS = {f"{PREFIX}viaduct_{_k}": _k for _k in ("shop_a", "shop_b", "gate", "bicycle", "bicycle_open")}
# 歩行者デッキのエレベーター棟（#1453）: type=cur の 1x1。名前 → 描く種類（sheetlib の elevator.py の kind）。デッキの隣のマスに建てる。向きは sheet_rows.DECK_ELEVATOR_LAYOUTS
DECK_ELEVATORS = {f"{PREFIX}deck_elevator_{_k}": _k for _k in ("glass", "wall")}
# 河原の建物（#1332。ADR 0039）: type=cur の 1x1。名前 → 描く種類（sheetlib の riverbed.py の kind）。向きは絵の版の違い
RIVERBED_BUILDINGS = {f"{PREFIX}riverbed_{_k}": _k for _k in ("reed", "gravel", "grass")}
RIVERBED_LAYOUTS = 4
# 種類 → 本体の季節の番号の順に並べた、シートの行。5 つなら夏・秋・冬・春・雪、2 つなら夏・雪（本体の決まり）。
# 行は先に作った夏・雪が 0・1 で、秋・冬・春（#1471）はその下（sheetlib の riverbed.py の ROWS）
RIVERBED_SEASON_ROWS = {"reed": (0, 2, 3, 4, 1), "gravel": (0, 1), "grass": (0, 2, 3, 4, 1)}
# 谷川の way（#1512。waytype=water）: 名前 → 描く種類（sheetlib の ravine.py の kind）。平らな所は 2 つとも岩の岸の谷川で、坂の 1 段・2 段で滝になる。
# セルの並びは景観の運河と同じで、斜めの絵・分岐の絵・手前の絵は持たない
RAVINES = {f"{PREFIX}ravine_fall": "fall", f"{PREFIX}ravine_cascade": "cascade"}
# 岩の建物（#1512）: type=cur の 1x1。名前 → 描く種類（sheetlib の ravine.py の kind）。向きは 4 つ（cliff は高い壁の側、field は石の並びの違い）
ROCK_BUILDINGS = {f"{PREFIX}rock_cliff": "cliff", f"{PREFIX}rock_field": "field"}
ROCK_LAYOUTS = 4
# 送迎の駐車場とタクシー待機場（#1457。ADR 0051）: type=cur の 1x1。名前 → 描く版（sheetlib の parking.py の kind。用途_版）。
# 4 向きは枠の向き（地図の回転で保たれる）。車の並びの違いは、向きでなく別の物で分ける
PARKING_BUILDINGS = {f"{PREFIX}parking_{_k}": _k for _k in ("car_a", "car_b", "car_c", "car_empty", "taxi_a", "taxi_b", "taxi_empty")}
PARKING_LAYOUTS = 4
# 大型車の駐車場（#2109。ADR 0078）: 普通車の駐車場と同じ 1x1。名前 → 描く版（sheetlib の parking_truck.py の KINDS）。a・b・c は 3・2・1 台、light は照明の柱
PARKING_TRUCK_BUILDINGS = {f"{PREFIX}plaza_parking_truck_{_k}": _k for _k in ("a", "b", "c", "empty", "light")}
# 立体駐車場（#2097。ADR 0075）: type=cur の 2 マスと 4 マス。名前 → (parking_tower.py の kind, (幅, 奥行き), 1 マスの費用〔cost の値。100 が 1 cr〕)。
# 向きは 4 つ（出入口が南・東・北・西）。向きが奇数なら幅と奥行きが入れ替わる
PARKING_TOWERS = {f"{PREFIX}plaza_parking_tower_steel": ("steel", (2, 1), 60000), f"{PREFIX}plaza_parking_tower_rc": ("rc", (2, 2), 90000)}
# 草花の植え込みと低木の寄せ植え（#1461。ADR 0049）: type=cur の 1x1。名前 → (形, 色)。形と色は sheetlib の greenery.py の kind。向きは絵の版の違い
GREENERY_BUILDINGS = {**{f"{PREFIX}flowerbed_{_s}_{_c}": (_s, _c) for _s in ("mix", "block", "tall") for _c in ("pink", "yellow")},
                      **{f"{PREFIX}shrubbery_{_s}": (_s, None) for _s in ("azalea", "grass")}}
GREENERY_LAYOUTS = 4
GREENERY_SEASONS = 5   # 本体の並び: 夏・秋・冬・春・雪
# 木立（雑木と下草。#1462。ADR 0049）: type=cur の 1x1。名前 → sheetlib の grove.py の style。向き・季節の並びは植え込みと同じ
GROVE_BUILDINGS = {**{f"{PREFIX}grove_{_k}": _k for _k in ("bright", "deep", "open")},
                   "ami_nature_grove_sakura": "sakura"}  # 桜の並木（#2066）。新しい物なので群の語を初めから付ける
# 児童遊園（すべり台・ブランコ・砂場。#2067。ADR 0073）: type=cur の 1x1。名前 → sheetlib の playground.py の kind。並びは植え込みと同じ
PLAYGROUND_BUILDINGS = {f"{PREFIX}civic_playground": "a"}
# 杉林（#1800）: type=cur の 1x1。名前 → blender/cedar.py の style（plantation = 植林、shrine = 社寺林）。向き・季節の並びは木立と同じ
CEDAR_BUILDINGS = {f"{PREFIX}cedar_{_k}": _k for _k in ("plantation", "shrine")}
# ベンチを囲む大きな木（#2065。ADR 0073）: type=cur の 1x1。名前 → blender/bench_tree.py の kind（plaza = 敷石のケヤキ、park = 土のクスノキ）。向き・季節の並びは木立と同じ
BENCH_TREE_BUILDINGS = {f"{PREFIX}nature_bench_tree_zelkova": "plaza", f"{PREFIX}nature_bench_tree_camphor": "park"}
# 雪囲い（裏庭用。#2188）: type=cur の 1x1。名前 → blender/yukigakoi.py の kind（rope = 雪つり、frame = 三角の囲い、screen = 屏風、mix = 組み合わせ）。向き・季節の並びは植え込みと同じ（向きは地図の向き）
YUKIGAKOI_BUILDINGS = {f"{PREFIX}nature_yukigakoi_{_k}": _k for _k in ("rope", "frame", "screen", "mix")}
# 除雪の雪の山（道端用。#2188）: type=cur の 1x1。名前 → blender/snow_pile.py の kind（single = 単独の山、strip = 続く帯）。向きは山が寄る辺（南・東・北・西）、季節の並びは植え込みと同じ
SNOW_PILE_BUILDINGS = {f"{PREFIX}nature_snow_pile_{_k}": _k for _k in ("single", "strip")}
# 空港の外周の柵（#2083。ADR 0074）: type=cur の 1x1。名前 → (blender/airport_fence.py の kind, 向きの数)。行は夏・雪の 2 つ
AIRPORT_FENCE_BUILDINGS = {f"{PREFIX}civic_airport_fence_straight": ("straight", 2), f"{PREFIX}civic_airport_fence_corner": ("corner", 4),
                           f"{PREFIX}civic_airport_fence_end": ("end", 4)}
# 空港の吹き流し（#2092。ADR 0074）: type=cur の 1x1。向き 4 つ（筒が南・東・北・西へ流れる）、行は夏・雪。描くのは blender/airport_windsock.py
AIRPORT_WINDSOCK = f"{PREFIX}civic_airport_windsock"
AIRPORT_WINDSOCK_LAYOUTS = 4
# 鉄道の資材置き場（#2123）: type=cur の 1x1。名前 → blender/rail_material_yard.py の版（車輪・レール・まくらぎ）。向き 2 つ、行は夏・雪
RAIL_MATERIAL_BUILDINGS = {f"{PREFIX}civic_rail_material_{_k}": _k for _k in ("wheel", "rail", "sleeper")}
RAIL_MATERIAL_LAYOUTS = 2
# 工事現場の重機の区画（#2152）: type=cur の 1x1。名前 → blender/construction_yard.py の版（土工・クレーン・ローラーとダンプ）。向き 4 つ、行は夏・雪の奥と投光器の光（手前）
WORKSITE_BUILDINGS = {f"{PREFIX}civic_worksite_{_k}": _k for _k in ("earth", "crane", "roller")}
WORKSITE_LAYOUTS = 4
# 工事現場の土砂の山と現場事務所（#2153）: 名前 → blender/worksite_office.py の版。向きは重機の区画と同じ。夜の灯があるのは事務所だけ
WORKSITE_OFFICE_BUILDINGS = {f"{PREFIX}civic_worksite_{_k}": _k for _k in ("spoil", "office")}
# 鉄道の信号扱所（#2124）: type=cur の 1x1。向き 4 つ（連続窓の正面が南・東・北・西）、行は夏・雪。描くのは blender/signal_box.py
RAIL_SIGNAL_BOX = f"{PREFIX}civic_rail_signal_box"
RAIL_SIGNAL_BOX_LAYOUTS = 4
# 田んぼ（#1761。ADR 0063）: type=cur の 1x1。名前 → blender/paddy.py の kind。向き 0・2 は畦が南北の辺（田は東西に長い）、1・3 は東西の辺。
# end は外周の 3 辺に畦がある版（向き 0・1・2・3 で閉じる辺は 西・南・東・北）。hasa は秋だけ刈った田に稲架が立つ版。行は夏・秋・冬・春・雪
PADDY_BUILDINGS = {f"{PREFIX}paddy": "paddy", f"{PREFIX}paddy_end": "end", f"{PREFIX}paddy_hasa": "hasa"}
PADDY_LAYOUTS = 4
# 畑と茶畑（#1786。ADR 0063）: 田の隣に敷く type=cur の 1x1。名前 → blender/field.py の kind。向き 0・2 は畝が東西に長い、1・3 は南北。
# 並び・季節は田んぼと同じで、端の版は無い
FIELD_BUILDINGS = {f"{PREFIX}field_leaf": "leaf", f"{PREFIX}field_negi": "negi", f"{PREFIX}field_soil": "soil", f"{PREFIX}tea_field": "tea"}
# 和風の旅館（#1508。ADR 0053）: type=cur の建物。名前 → (ryokan.py の kind, (向き 0 の横, 縦), 1 マスの費用〔cost の値。100 が 1 cr〕)。
# 向きは 4 つ（正面が南・東・北・西）。2 マスの garden は向きごとに横と縦が入れ替わる
RYOKAN_BUILDINGS = {f"{PREFIX}ryokan_2f": ("a", (1, 1), 60000), f"{PREFIX}ryokan_3f": ("b", (1, 1), 90000),
                    f"{PREFIX}ryokan_garden": ("c", (2, 1), 80000), f"{PREFIX}ryokan_copper": ("d", (1, 1), 80000)}
RYOKAN_LAYOUTS = 4
# 高速道路の休憩所の建物（#2110）: type=cur。名前 → (rest_area.py の kind, 向き 0 の (横, 縦) のマス, 1 マスの費用〔cost の値。100 が 1 cr〕)
REST_AREA_BUILDINGS = {f"{PREFIX}civic_rest_area": ("rest", (3, 2), 20000)}
# 給油所（#2111）: type=cur。名前 → (gas_station.py の kind, 向き 0 の (横, 縦) のマス, 1 マスの費用〔cost の値。100 が 1 cr〕)
GAS_STATION_BUILDINGS = {f"{PREFIX}civic_gas_station_2x1": ("a", (2, 1), 20000), f"{PREFIX}civic_gas_station_2x2": ("b", (2, 2), 20000)}
# 昭和の交番（#2202）: type=cur の 1x1。名前 → (koban.py の kind, 向き 0 の (横, 縦) のマス, 1 マスの費用〔cost の値。100 が 1 cr〕)。登場年は KOBAN_INTRO_YEAR
KOBAN_BUILDINGS = {f"{PREFIX}civic_koban": ("koban", (1, 1), 30000)}
KOBAN_INTRO_YEAR = 1950
# 火の見やぐら（#2265）: type=cur の 1x1。名前 → (fire_tower.py の kind, 費用〔cost の値。100 が 1 cr〕, 登場年)。1900 は AMI の「昔からある物」の値（形は江戸の時代からある）、
# 1926 は大正15年竣工の鉄骨の櫓（鉄骨造としては最初期。ja.wikipedia「火の見櫓」）
FIRE_TOWER_BUILDINGS = {f"{PREFIX}civic_fire_tower_steel": ("steel", 20000, 1926), f"{PREFIX}civic_fire_tower_wood": ("wood", 15000, 1900)}
# 盆踊りのやぐら（#2285）: type=cur の 1x1。名前 → (費用〔cost の値。100 が 1 cr〕, 登場年)。絵は festival_yagura.py。1900 は AMI の「昔からある物」の値
BON_YAGURA_BUILDINGS = {f"{PREFIX}civic_bon_yagura": (20000, 1900)}
# ダムの堤体（#2296）: type=cur の 1x1。名前 → (dam.py の kind, 費用〔cost の値。100 が 1 cr〕)。登場年 1900 は日本初の近代コンクリートダム（布引ダム）の完成の年
DAM_BUILDINGS = {f"{PREFIX}civic_dam_wall": ("mid", 30000), f"{PREFIX}civic_dam_end_left": ("left", 30000), f"{PREFIX}civic_dam_end_right": ("right", 30000),
                 f"{PREFIX}civic_dam_spillway": ("spill", 30000), f"{PREFIX}civic_dam_penstock": ("pipes", 30000)}
DAM_INTRO_YEAR = 1900
# ごみの集積所（#2269）: type=cur の 1x1。名前 → (費用〔cost の値。100 が 1 cr〕, 登場年)。1964 は東京で容器による定時収集が全域に広がった年（袋と網が広まった年の資料は無く、便宜の値）
GARBAGE_BUILDINGS = {f"{PREFIX}civic_garbage_net": (5000, 1964)}
# 消防団の詰所（#2270）: type=cur の 1x1。名前 → (fire_post.py の kind, 向き 0 の (横, 縦) のマス, 1 マスの費用〔cost の値。100 が 1 cr〕)。
# 登場年 FIRE_POST_INTRO_YEAR は昭和 22 年の消防団令で消防団が組織された年（ja.wikipedia「消防団」）
FIRE_POST_BUILDINGS = {f"{PREFIX}civic_fire_post_gable": ("gable", (1, 1), 25000), f"{PREFIX}civic_fire_post_side": ("side", (1, 1), 25000)}
FIRE_POST_INTRO_YEAR = 1947
# 水力発電所の建屋（#2298）: type=cur の 1x1。名前 → (hydro.py の kind, 向き 0 の (横, 縦) のマス, 1 マスの費用〔cost の値。100 が 1 cr〕)。
# 登場年 HYDRO_INTRO_YEAR は、コンクリートの大井ダムと大井発電所ができた年（ja.wikipedia「大井ダム」）
HYDRO_BUILDINGS = {f"{PREFIX}civic_hydro_hall": ("hall", (1, 1), 60000), f"{PREFIX}civic_hydro_control": ("control", (1, 1), 60000)}
HYDRO_INTRO_YEAR = 1924
# 縁日の屋台（#2283）: type=cur の 1x1。名前 → (festival_stall.py の kind, 向き 0 の (横, 縦) のマス, 1 マスの費用〔cost の値。100 が 1 cr〕)。
# 登場年 STALL_INTRO_YEAR は、屋台の裸電球が使える頃の便宜の値
STALL_BUILDINGS = {f"{PREFIX}civic_stall_grill": ("grill", (1, 1), 5000), f"{PREFIX}civic_stall_goldfish": ("goldfish", (1, 1), 5000),
                   f"{PREFIX}civic_stall_candy": ("candy", (1, 1), 5000)}
STALL_INTRO_YEAR = 1926
# 山の小さな神社の社殿と手水舎（#1510）: type=cur の 1x1。名前 → (shrine.py の kind, 1 マスの費用〔cost の値。100 が 1 cr〕)。向きは 4 つ（正面が南・東・北・西）
SHRINE_BUILDINGS = {f"{PREFIX}shrine_wood": ("shrine_a", 60000), f"{PREFIX}shrine_red": ("shrine_b", 80000),
                    f"{PREFIX}chozuya_wood": ("chozu_a", 15000), f"{PREFIX}chozuya_red": ("chozu_b", 20000)}
# 町の寺の本堂（#1716。ADR 0062）: type=cur の 3x2。名前 → 1 マスの費用（cost の値。100 が 1 cr）。向きは 4 つ（正面が南・東・北・西）。
# 足元は白砂で、#1715 の白砂の境内に置く
TEMPLE_BUILDINGS = {f"{PREFIX}temple_main_hall": 27000}
# 寺の鐘楼（#1719。ADR 0062）: type=cur の 1x1。名前 → 費用（同じ単位）。向きは 4 つ（正面が南・東・北・西）。足元は本堂と同じ白砂。描くのは blender/belfry.py
BELFRY_BUILDINGS = {f"{PREFIX}temple_belfry": 20000}
# 町家と、茶屋・土産物屋（#1718。ADR 0062）: type=cur の 1x1。名前 → machiya.py の kind。向きは 4 つ（正面が南・東・北・西）。横に並べると軒がつながる
MACHIYA_BUILDINGS = {**{f"{PREFIX}machiya_{_k}": _k for _k in ("plaster", "board", "low")}, f"{PREFIX}town_machiya_gangi": "gangi", f"{PREFIX}town_machiya_gangi_plaster": "gangi_plaster", **{f"{PREFIX}shop_{_k}": _k for _k in ("teahouse", "souvenir")}}
MACHIYA_COST = 60000   # cost の値（100 が 1 cr）。素木の社殿・2 階建ての旅館と同じ
# 土蔵（#1788。ADR 0063）: type=cur の 1x1。名前 → dozo.py の kind。向きは 4 つ（正面が南・東・北・西）
DOZO_BUILDINGS = {f"{PREFIX}dozo_{_k}": _k for _k in ("namako", "yakisugi")}
DOZO_COST = 30000   # cost の値（100 が 1 cr）
# 坂の宅地の掘り込み車庫と玄関階段（#2106。ADR 0079）: 下の段の平らな升に建てる 1x1。名前 → (slope_garage.py の kind, cost, 登場年)。
# 向きは 4 つ（正面が南・東・北・西。壁は反対の辺）
SLOPE_BUILDINGS = {f"{PREFIX}town_slope_garage": ("garage", 30000, 1960), f"{PREFIX}town_slope_steps": ("steps", 10000, 1900)}
# 農家の母屋（#1789。ADR 0065）: type=cur。名前 → (farmhouse.py の kind, 向き 0 の (横, 縦) のマス)。向きは 4 つ（正面が南・東・北・西）
FARMHOUSE_BUILDINGS = {f"{PREFIX}farmhouse_irimoya": ("irimoya", (2, 1)), f"{PREFIX}farmhouse_tsushi": ("tsushi", (1, 1))}
FARMHOUSE_COST = 60000   # 1 マスの費用（cost の値。100 が 1 cr）。町家と同じ
# 漁港の荷さばき場（#1645）: type=cur の 1x1。名前 → market.py の荷の版。向きは 4 つ（海の側が南・東・北・西）。同じ絵を並べると 1 棟につながる
MARKET_BUILDINGS = {f"{PREFIX}market_{_k}": _k for _k in ("fish", "cart", "empty")}
MARKET_COST = 15000   # cost の値（100 が 1 cr）
# 海水浴場の区画（#2219）: type=cur の 1x1。名前 → (beach_plots.py の kind, 費用〔cost の値。100 が 1 cr〕, 登場年)。
# 向き 4 つは回さず並びを書き分ける。季節の絵は 5 枚（夏だけ人が出る）で、シートの行は 夏・夏の外・雪
BEACH_PLOTS = {f"{PREFIX}beach_parasol": ("parasol", 1000, 1930), f"{PREFIX}beach_tower": ("tower", 3000, 1930),
               f"{PREFIX}beach_hut": ("hut", 5000, 1930)}
# 海の家（#2234）: type=cur の 2x2。名前 → (向き 0 の (横, 縦) のマス, 1 マスの費用〔cost の値。本体がマスの数を掛けて 320 cr〕, 登場年)。絵は beach_house.py。季節の絵は区画と同じ 5 枚
BEACH_HOUSES = {f"{PREFIX}beach_house": ((2, 2), 8000, 1955)}
# 河川敷のグラウンド（#2251）: type=cur の 3x3。名前 → 全面が土か（False は内野だけ土で外野は草地に続く）。向き 4 つは本塁の角が画面の上・左・下・右。
# 描くのは blender/riverside_ground.py。費用は 1 マスの cost の値（本体がマスの数を掛けて 900 cr）
RIVERSIDE_GROUNDS = {f"{PREFIX}civic_riverside_ground": True, f"{PREFIX}civic_riverside_ground_grass": False}
RIVERSIDE_GROUND_COST = 10000
# バックネット（#2251）: type=cur の 1x1。グラウンドの本塁の角の斜め外の升に、同じ向きの番号で建てる
BACKSTOP = f"{PREFIX}civic_backstop"
BACKSTOP_COST = 3000
# 移動式のサッカーゴールと、簡易テントとベンチ（#2262）: type=cur の 1x1。向き 4 つは口（テントはベンチの側）が右下・右上・左上・左下。描くのは blender/riverside_props.py
SOCCER_GOAL = f"{PREFIX}civic_soccer_goal"
SOCCER_GOAL_COST = 3000
SPORTS_TENT = f"{PREFIX}civic_sports_tent"
SPORTS_TENT_COST = 5000
RIVERSIDE_INTRO_YEAR = 1950
RIVERSIDE_LAYOUTS = 4

# 湯けむり・足湯・源泉のやぐら（#1509。ADR 0053）: type=cur の 1x1。名前 → (onsen.py の kind, 費用〔cost の値。100 が 1 cr〕)。
# 湯気は手前の絵のコマで動かす。向きは 4 つ
ONSEN_BUILDINGS = {f"{PREFIX}footbath_gable": ("ashiyu_a", 15000), f"{PREFIX}footbath_pavilion": ("ashiyu_b", 15000),
                   f"{PREFIX}onsen_derrick": ("yagura_a", 15000), f"{PREFIX}onsen_wellhouse": ("yagura_b", 20000),
                   f"{PREFIX}onsen_spring": ("yukemuri_a", 1000)}
ONSEN_LAYOUTS = 4
ONSEN_FRAMES = 8          # 湯気のコマの数
ONSEN_FRAME_MS = 200      # 1 コマの時間

# 高圧の送電線の地上の 5 種（#1523。ADR 0055）: waytype=power。名前 → power.py の段階（SPECS の鍵）
POWER_LINES = {f"{PREFIX}power_{k}": k for k in ("66p", "66", "275", "500", "500r")}
# 2 段の上り坂（北・西が高い）のマスは、500kV の地線がセルの上端を 4px はみ出て切れるので、絵を下げて置き、dat の位置合わせで戻す。(行, 列) → px（128）
POWER_LINE_LOWER = {(3, 4): 8, (3, 5): 8}
# 送電線の橋（川や谷を越える径間）・トンネル（地下への坑口）・その中の洞道の way（#1523。ADR 0055）。どれも 275kV の 1 種。
# 洞道の way は道具を持たない（アイコンが無い。pak128 の PowerConduits と同じ）。トンネルの道具で掘る。UNDERGROUND_WAYS は線路・道路の並びの表なので入れない（検証用の敷き方の表は下の TUNNEL_ONLY_WAYS）
POWER_BRIDGE, POWER_TUNNEL, POWER_UNDER = (f"{PREFIX}power_275_{k}" for k in ("bridge", "tunnel", "under"))
TUNNEL_ONLY_WAYS = {**UNDERGROUND_WAYS, POWER_UNDER: POWER_TUNNEL}  # 地上に敷かず、トンネルを掘って確かめる way → そのトンネル（ingame の beta_check・checkmap）
# 変電設備（#1523。ADR 0055）: type=cur の、見た目だけの建物。電気はつながない。名前 → (power_yard.py の kind, 1 辺のマスの数, 費用〔cost の値。本体がマスの数を掛ける〕)。
# 向きは 4 つ（門が南・東・北・西）
POWER_YARDS = {f"{PREFIX}power_substation_1x1": ("small", 1, 40000), f"{PREFIX}power_substation_2x2": ("large", 2, 40000)}
POWER_YARD_LAYOUTS = 4
# 景観用の送電線（#1767。ADR 0055）: monorail_track の高架の way と、直線に立てる鉄塔の標識。電気はつながない。名前 → power.py の段階（SPECS の鍵。高架越え用は鍵の末尾に high）
POWER_SCENIC = {f"{PREFIX}power_scenic_{_k.replace('high', '_high')}": _k for _k in ("66", "275", "275high")}
POWER_SCENIC_TOWERS = {f"{_n}_tower": _k for _n, _k in POWER_SCENIC.items()}
# 末端の鉄塔から隣の変電設備（1×1・2×2）の鉄構へ電線を引き込む標識（#1933）。行き止まりのマスに立てる
POWER_SCENIC_LEADS = {f"{_n}_lead": _k for _n, _k in POWER_SCENIC.items()}
POWER_SCENIC_ALL = {**POWER_SCENIC, **POWER_SCENIC_TOWERS, **POWER_SCENIC_LEADS}
POWER_KV = {**{_n: _k.rstrip("pr") for _n, _k in POWER_LINES.items()}, POWER_BRIDGE: "275", POWER_TUNNEL: "275", POWER_UNDER: "275",
            **{_n: _k.removesuffix("high") for _n, _k in POWER_SCENIC_ALL.items()}}  # 名前 → 電圧（アイコンの数字）
# 斜張橋に見せる補助の way（#382。ADR 0019）: 高架の線路・道路の脇の列に敷く maglev_track の高架の way。名前 → (本線, 側)。
# front は南・東の列、back は北・西の列に敷く（2 つで 1 本の橋）。名前の頭 ami_stayed_ で build.py が ami_scenery.pak に入れる
STAYEDS = {f"{PREFIX}stayed_{_h}_{_s}": (_h, _s) for _h in ("rail", "road") for _s in ("front", "back")}
# 歩道の種類（#119。ADR 0008 の ami_sidewalk_<舗装>）: 舗装の名前。ami_sidewalk（灰色の敷石）は名前を変えずに残す
SIDEWALK_PAVINGS = ("asphalt", "brick", "tile", "concrete")  # concrete は岸壁の護岸（下の QUAY_BUILDINGS）の天端と同じ色と目地（#1638。絵は quay.py）
SIDEWALK_GROUNDS = ("gravel", "gravel_white", "path", "soil", "beach", "beach_wave")  # 寺社の境内の玉砂利と白砂（#1715。絵は temple_ground.py）、公園の土の園路（#2064。絵は park_path.py）、工事現場の土の地面（#2166。絵は works_ground.py）、海水浴場の砂と波打ち際（#2218。絵は beach_ground.py。波打ち際は坂の絵が波）。道路の属性の版は soil だけ
# 海岸の角の升（way が敷けない）を埋める地面の置物（obj=ground_obj。#2218）。絵の列は角の坂の値の順
BEACH_CORNER = f"{PREFIX}sidewalk_beach_corner"  # シートと dat のファイル名
# 物の名前は名前順で最後に来る zz_ にする（名前を ami_ に変えない）。v64_3_1 以前は地図の生成の抽選が、重み 0 でも名前順の先頭の置物を選ぶ（ADR 0081）
BEACH_CORNER_NAME = f"zz_{PREFIX}beach_corner"
BEACH_CORNER_SLOPES = (1, 3, 9, 27, 13, 31, 37, 39)  # 坂の値 = sw*1 + se*3 + ne*9 + nw*27。前の 4 つは島の出っ張り、後の 4 つは池のへこみ
SIDEWALK_ELEV = "ami_sidewalk_elev"  # 高架の歩道（system_type=1。敷石は ami_sidewalk と同じ）
SIDEWALK_WALL_VARIANTS = ("single", "back", "front")  # 歩道の柵（way-object）の版。center は柵が無くなるので作らない


def sidewalk(paving):
    """歩道の種類の名前（ami_sidewalk_<舗装>）"""
    return f"{SIDEWALK}_{paving}"


def sidewalk_wall(variant):
    """歩道の柵の way-object の名前（ami_wall_sidewalk_<版>。build.py の ami_wall_ で付属の pak に入る）"""
    return f"{PREFIX}wall_sidewalk_{variant}"


# 人の訪れる建物の旅客（#1765。名前は PREFIX を除いた物。ここに無い名所の建物は 0 = 行き先にならない）。値は 1 升あたりで、郵便も同じ値になる。
# 町家は住む家で何十も並べて置くので 0。値の理由と測定は docs/records/2026-12-28_ami-visitor-passengers.md
# 給油所（#2111）は 1（2x1 は重み 4、2x2 は 16。車で寄るだけの場所なので小さくする）
# 休憩所（#2110）は 1（6 升で重み 36 = 寺の本堂）: 客は高速の車で来て町からは主に働く人で、停留所が無い所に建つことが多く、大きいと「行けない」旅客が増える
VISITOR_PASSENGERS = {
    "civic_rest_area": 1, "civic_gas_station_2x1": 1, "civic_gas_station_2x2": 1,
    "ryokan_2f": 4, "ryokan_3f": 6, "ryokan_copper": 4, "ryokan_garden": 3,
    "temple_main_hall": 1, "shrine_red": 4, "shrine_wood": 4,
    "shop_teahouse": 3, "shop_souvenir": 3,
    "footbath_gable": 2, "footbath_pavilion": 2, "market_fish": 2, "market_cart": 2,
    "viaduct_shop_a": 1, "viaduct_shop_b": 1,
    "civic_riverside_ground": 1, "civic_riverside_ground_grass": 1,
    # 働く人だけ
    "fishing_banya": 1, "fishing_banya_grass": 1, "fishing_gear_shed": 1, "fishing_gear_shed_grass": 1,
    # 海水浴場の区画（#2219）: パラソルは何十も並べるので 0。数の少ない監視台と休憩所だけで呼ぶ
    "beach_tower": 1, "beach_hut": 2,
    # 海の家（#2234）: 2x2 なので重みは 1 × 4 × 4 = 16
    "beach_house": 1,
    "fire_station": 1, "civic_koban": 1, "civic_fire_post_gable": 1, "civic_fire_post_side": 1, "onsen_wellhouse": 1, "market_empty": 1,
    # 盆踊りのやぐら（#2285）: 広場に 1 つだけ置き、客が集まる
    "civic_bon_yagura": 2,
}


def visitor_lines(name):
    """名所の建物 name（ami_ つき）の dat の passengers。値のある建物は maintenance=0 も書く（書かないと値に応じた維持費が付く）"""
    n = VISITOR_PASSENGERS.get(name.removeprefix(PREFIX), 0)
    return [f"passengers={n}", "maintenance=0"] if n else ["passengers=0"]


# 岸壁の護岸（#1638。ADR 0059）: 絵は quay.py。向き（layout）は水の側で、真っすぐは 南・東・北・西、出角と入り隅は 南東・北東・北西・南西。
# 建物の版（type=cur。名前 → quay.py の種類）と、真っすぐの岸に置く 1×1 の船の停留所の版（type=harbour。荷を扱わない）
QUAY_BUILDINGS = {f"{PREFIX}quay_{_k}": _k for _k in ("straight", "corner", "inner")}
QUAY_STOP = f"{PREFIX}quay_stop"
QUAY_LAYOUTS = 4
QUAY_PAVING = sidewalk("concrete")
# 胸壁つきの岸壁（#1646。絵は breakwater.py）: 外海の側に置く、水際に波返しを立てた版。直線は船の停留所の版だけで、建物の版は出角と入り隅
QUAY_WALL_BUILDINGS = {f"{PREFIX}quay_wall_{_k}": _k for _k in ("corner", "inner")}
QUAY_WALL_STOP = f"{PREFIX}quay_wall_stop"
# 出角の隣に置く端の版（#1681）: 名前 → (元の停留所の版, 版)。角の升は空けて、絵を角の升まるごとへ張り出す。left・right は WAVE_STOPS と同じ向きの決まり
QUAY_END_STOPS = {f"{_b}_{_v}": (_b, _v) for _b in (QUAY_STOP, QUAY_WALL_STOP) for _v in ("left", "right")}
# 岸壁の照明（#1659。絵は quay_lights.py）: 同じ柱（鋼管と腕木に投光器 2 灯）の、舗装に張る way-object（水路。下の QUAY_LIGHT）と、
# 真っすぐの岸に置く 1×1 の船の停留所の版（QUAY_STOP に柱を載せた物。向きの並びは同じ）
QUAY_LIGHT_STOP = f"{PREFIX}quay_light_stop"
# 堤の先端の小さな灯台（#1646。名所の建物 1x1、4 向き）。名前 → breakwater.py の塗り
LIGHTHOUSES = {f"{PREFIX}lighthouse_{_p}": _p for _p in ("red", "white")}
# 消波ブロックの船の停留所（#1650）: 絵は wave_blocks.py。向き（layout）は岸壁の停留所の版と同じ（水が南・東・北・西）。
# 名前 → 版。left・right は出角の隣に置く端の版で、陸から海を向いて左・右の角の升へ絵を張り出す
WAVE_STOPS = {f"{PREFIX}wave_stop": "mid", f"{PREFIX}wave_stop_left": "left", f"{PREFIX}wave_stop_right": "right"}
# 漁港の飾り（#1643。ADR 0058）: 絵は fishing.py。1×1 の名所の建物で 4 向き。名前 → (fishing.py の作り, 足元)。
# 足元は pave（明るいコンクリートの舗装の絵。舗装の上に置く）か grass（透かし。草の上に置く）
FISHING_BUILDINGS = {f"{PREFIX}fishing_{_n}": _v for _n, _v in {
    "net": ("net_a", "pave"), "net_grass": ("net_a", "grass"), "pots": ("gear_b", "pave"), "boxes": ("gear_a", "pave"),
    "wooden_boat": ("boat_a", "pave"), "wooden_boat_grass": ("boat_a", "grass"), "boat": ("boat_c", "pave"),
    # 軽トラックとフォークリフト（#1691）: 絵は harbor_work.py
    "kei_truck": ("kei_truck", "pave"), "forklift": ("forklift", "pave"),
    # 番屋と漁具倉庫（#1658）: 絵は fishing_sheds.py。夜は窓が灯る
    "banya": ("banya", "pave"), "banya_grass": ("banya", "grass"), "gear_shed": ("gear_shed", "pave"), "gear_shed_grass": ("gear_shed", "grass")}.items()}
FISHING_LAYOUTS = 4
# 荷と客を扱う岸壁の停留所の版（#1691）。絵は harbor_work.py
QUAY_CARGO_STOP = f"{PREFIX}quay_cargo_stop"
# 小さな漁船が横付けしている岸壁の停留所の版（#1691）。水の升に建物は建てられないので、停留所の絵を海へ張り出す。値は岸壁の停留所の版と同じ
QUAY_BOAT_STOP = f"{PREFIX}quay_boat_stop"
# 歩道の way の全部（地上の種類と高架）。dat・シート・アイコンの決まりは同じ
SIDEWALKS = (SIDEWALK,) + tuple(sidewalk(_p) for _p in SIDEWALK_PAVINGS + SIDEWALK_GROUNDS) + (SIDEWALK_ELEV,)
# 草の生えた歩道（#1517）: 敷石の歩道の way の版。絵は weeds_walk.py が敷石の歩道のシートに草を重ねて描く。名前 → 草の量（weeds_walk の name）
SIDEWALK_WEEDS = {f"{SIDEWALK}_weeds_{_k}": _k for _k in ("sparse", "dense")}
SIDEWALK_WALLS = tuple(sidewalk_wall(_v) for _v in SIDEWALK_WALL_VARIANTS)
# 祭りの提灯の列（#2282）: 歩道の way-object。版は歩道の柵と同じ。絵は blender/festival_lantern.py。名前 → 版
FESTIVAL_LANTERNS = {sidewalk_wall(f"chochin_{_v}"): _v for _v in SIDEWALK_WALL_VARIANTS}
# 道路の属性の歩道（#1180）: 地上の歩道 4 種の絵をそのまま指す道路の way。橋脚の way（tram_track）と同じマスに敷けるので、高架の下を舗装にできる。
# 自分のシートはアイコンとカーソルの 2 セルだけ。名前 → 絵を指す歩道
SIDEWALK_ROAD_SUFFIX = "_road"
SIDEWALK_ROADS = {f"{_n}{SIDEWALK_ROAD_SUFFIX}": _n for _n in (SIDEWALK,) + tuple(sidewalk(_p) for _p in SIDEWALK_PAVINGS + ("soil",))}
# 幅の狭い石段の路地（#2099。ADR 0076）: 道路の属性の way（道につながる）。地上の平らな所と坂だけで、坂は 1 段も 2 段も石段。値は ami_sidewalk_road と同じ（速さだけ 2。#2126）。
# 手すりは坂の升の奥側だけで、way の絵（backimage）に描き込む（手前の絵は車両と歩行者の後に描かれる）。絵は sheetlib の stone_alley.py。
# 並びは歩道のシートと同じ
STONE_ALLEY = f"{PREFIX}road_stone_steps"
# 道路のスノーポール（#2175）: 道路に重ねる way-object（ガードレールと同じ作り）。両側の路肩の紅白の柱。曲がりは円弧の絵。絵は blender/snow_pole.py
SNOW_POLE = f"{PREFIX}wall_road_snow_pole"
# 商店街のすずらん灯（#2199）: 道路に重ねる way-object。道の両側の縁に灯が立つ。曲がりと斜めは別の絵。絵は blender/suzuran_lamp.py
SUZURAN_LAMP = f"{PREFIX}wall_road_suzuran_lamp"
# 商店街の入口の門（#2200）: 道路に重ねる way-object。直線と行き止まりは道をまたぐ門、向きの決まらない 1 升は角の標柱。絵は blender/shotengai_gate.py
SHOTENGAI_GATE = f"{PREFIX}wall_road_shotengai_gate"
# 防雪柵（#2174）: 道路・線路の隣のマスに敷く、waytype=water の way。絵は blender/snow_fence.py。並びは歩道のシートと同じで、斜めの絵も持つ
SNOW_FENCE = f"{PREFIX}snow_fence"
# 防球ネット（#2256）: 河川敷の運動場や校庭の縁に引く、waytype=water の way。絵は blender/ball_net.py
BALL_NET = f"{PREFIX}ball_net"
# 温泉街の橋（#1505）: 幅の狭い川を渡る橋（obj=bridge。#1594。前の版の高架の way も同じ名前で残す）。歩道用（水路）と、同じ形で床の広い道路用（歩行者が欄干の内側を歩く。#1564）。
# 絵は blender/onsen_bridge.py。名前 → 形（arch は朱塗りの反り橋と行灯、wood は木の小橋）
ONSEN_BRIDGES = {f"{SIDEWALK}_bridge_{_k}": _k for _k in ("arch", "wood")}
ONSEN_BRIDGE_ROADS = {f"{_n}{SIDEWALK_ROAD_SUFFIX}": _n for _n in ONSEN_BRIDGES}
# 歩行者の吊り橋（#1514。obj=bridge、水路の属性の歩道用）: 木の主塔が両端に立つ。絵は blender/suspension_bridge.py
SUSPENSION_BRIDGE = f"{SIDEWALK}_bridge_suspension"
# 歩道橋（#1596。obj=bridge、水路の属性の歩道用）: 地上から高架の歩道へ階段で上がる。絵は blender/sidewalk_stairs_bridge.py
SIDEWALK_STAIRS_BRIDGE = f"{SIDEWALK}_bridge_stairs"
SIDEWALK_CROSSING_WAY = f"{SIDEWALK}{SIDEWALK_ROAD_SUFFIX}"  # 歩道の踏切の値（速さ・登場年）を引く道の属性の歩道（#1373）
# 電柱（#120。ADR 0008 の ami_sidewalk_pole）: 歩道の way-object。柱はタイルのわき（back は北西、front は南東）に立てる。
# 柵の無い ami_sidewalk_pole_<版> と、柵の版に電柱を足した ami_wall_sidewalk_<版>_pole（1 タイルに water の way-object は 1 つだけなので、
# まとめた物にする）。タイルの中心に立てる版（ami_sidewalk_pole・ami_wall_sidewalk_single_pole）は作らない（歩道の中央に電柱は立たない。
# 2026-11-22、ユーザーの指定で進捗管理が決めた）。名前 → (柱を寄せる版, 柵があるか)
SIDEWALK_POLE_VARIANTS = ("back", "front")
SIDEWALK_POLES = {
    **{f"{SIDEWALK}_pole_{_v}": (_v, False) for _v in SIDEWALK_POLE_VARIANTS},
    **{f"{sidewalk_wall(_v)}_pole": (_v, True) for _v in SIDEWALK_POLE_VARIANTS},
}
# 歩道の生け垣（#693。ami_sidewalk_hedge_<版>）: 歩道の車道側の縁に沿う生け垣の帯の way-object（水路。柵の版 back・front と同じ辺の決め方）。
# 1 タイルに water の way-object は 1 つだけなので、柵・電柱と同じタイルには重ならない。木のバリエーションは下の SIDEWALK_TREES（#825）
SIDEWALK_HEDGES = {f"{SIDEWALK}_hedge_{_v}": _v for _v in SIDEWALK_POLE_VARIANTS}
# 歩道の草花の帯（#1463。ami_sidewalk_flowers_<花の色>_<版>）: 低い縁石の細い花壇の way-object（水路。生け垣と同じ辺の決め方）。
# 花の色は草花の植え込み（GREENERY_BUILDINGS）と同じ 2 色。名前 → (版, 花の色)
SIDEWALK_FLOWERS = {f"{SIDEWALK}_flowers_{_c}_{_v}": (_v, _c) for _c in ("pink", "yellow") for _v in SIDEWALK_POLE_VARIANTS}
# 歩道の街路樹（#825。ami_sidewalk_tree_<種類>_<版>）: 歩道の車道側の縁に立つ木の way-object（水路。生け垣と同じ辺の決め方）。
# 実在の落葉樹 3 種の夏の姿（イチョウ・モミジバフウ・ハナミズキ。way-object に季節の絵は無い）。種類 → (木の形, 1 タイルの本数, 生け垣の上に立てるか)。
# 名前の hedge 付きは、木と生け垣を 1 枚に描いた版（1 タイルに水路の way-object は 1 つだけなので、併用は別の物にする）
SIDEWALK_TREE_KINDS = {
    "ginkgo": ("ginkgo", 1, False), "ginkgo_hedge": ("ginkgo", 1, True),
    "sweetgum": ("sweetgum", 1, False), "sweetgum_hedge": ("sweetgum", 1, True),
    "dogwood": ("dogwood", 1, False), "dogwood_hedge": ("dogwood", 1, True),
}
SIDEWALK_TREES = {f"{SIDEWALK}_tree_{_k}_{_v}": (_v, _k) for _k in SIDEWALK_TREE_KINDS for _v in SIDEWALK_POLE_VARIANTS}
# 歩道の街灯（#1182。ami_sidewalk_light_<版>）: 歩道の way-object（水路）。back・front は歩道の縁の低い灯（柵・街路樹と同じ辺の決め方）、
# center はマスの真ん中に立つ広場の灯（3 灯）。描くのは blender/sidewalk_lights.py
SIDEWALK_LIGHTS = {f"{SIDEWALK}_light_{_v}": _v for _v in ("back", "front", "center")}
# 岸壁の照明の舗装の版（#1659）: 歩道の way-object（水路）で、どのセルもマスの真ん中に同じ 1 本。描くのは blender/quay_lights.py
QUAY_LIGHT = f"{SIDEWALK}_light_quay"
# ヘリポートの見た目の駐機場（#1858。OTRP v65 の垂直離着陸で使う 1×1 の停留所）: 名前 → 見た目の案（描くのは blender/heliport.py。a = 地上、b1 = 屋上風、c = 島や山）
HELIPORTS = {f"{PREFIX}heliport": "a", f"{PREFIX}heliport_roof": "b1", f"{PREFIX}heliport_island": "c"}
# 駐機場の照明塔（#1694）: 空港の道（waytype=air）に重ねる way-object。どのつながり方でも同じ、升の奥の角の 1 本。描くのは blender/apron_light.py
APRON_LIGHT = f"{PREFIX}apron_light"
# 駐機場の地面の表示（#2007）: 作業車の通路・通路の横断部・駐機位置の番号。空港の道に重ねる way-object。描くのは blender/apron_marking.py
APRON_LANE = f"{PREFIX}apron_lane"
APRON_LANE_CROSS = f"{PREFIX}apron_lane_cross"
APRON_SPOTS = {f"{PREFIX}apron_spot_{_n}": _n for _n in ("11", "12", "13")}
# 空港の地上の作業車と消防車庫（#1693）: エプロンの地面つきの 1×1 の建物。作業車は駅の付属の建物、消防車庫は名所の建物。描くのは blender/apron_vehicles.py
GROUND_VEHICLES = {f"{PREFIX}ground_{_n}": _w for _n, _w in (("stairs", "タラップ車"), ("carts", "手荷物の台車"), ("fuel", "給油車と電源車"))}
FIRE_STATION = f"{PREFIX}fire_station"
# 空港の燃料タンク（#2022）: 防油堤つきの 2×2 の名所の建物、向き 4（積み込み場の辺が 0 = 南・1 = 東・2 = 北・3 = 西）。描くのは blender/fuel_farm.py
AIRPORT_FUEL_FARM = f"{PREFIX}civic_airport_fuel_farm"
AIRPORT_FUEL_LAYOUTS = 4
GROUND_VEHICLE_LAYOUTS = 4
# エプロンの way に建てる停留所の版（#1795）: 舗装を絵に持たず、下のエプロンの way を見せる。付属の建物の版は舗装が機首と翼を切るので、新しい名前で足して残す。
# 名前 → 元の付属の建物。dat は 16 配置（ホームと同じ。blender/ami_dat.py の stop_column）
GROUND_VEHICLE_STOPS = {f"{_n}_stop": _n for _n in GROUND_VEHICLES}
# 貨物地区の停留所（#2021）: 付属の建物の版は作らない。GROUND_VEHICLE_STOPS では自分の名前を指す
GROUND_CARGO_STOPS = {f"{PREFIX}ground_loader_stop": "貨物の積み込み車", f"{PREFIX}ground_uld_stop": "航空コンテナの置き場"}
GROUND_VEHICLE_STOPS.update({_n: _n for _n in GROUND_CARGO_STOPS})
ULD_STOP = f"{PREFIX}ground_uld_stop"
# 置き場の列の端（停留所の 16 向きの 2・4 の位。本体の hausbauer.cc が隣の停留所を見て立てる）: 2 = 南・東の端、4 = 北・西の端、6 = 両端（1 升だけ）。
# この順にシートの行の組（夏・雪）を並べる
ULD_END_BITS = (6, 2, 4, 0)
AIRPORT_LOUNGE_STOP = f"{PREFIX}airport_lounge_stop"
AIRPORT_SIDE_LOUNGES = {f"{AIRPORT_LOUNGE_STOP}_{s}": f"lounge_stop_{s}" for s in ("right", "left")}   # #1934
# 停留所の版に置き換わった付属の建物（#1795）。dat に icon を書かず、建てるメニューに出さない（本体 hausbauer.cc の register_desc）。名前・絵は保存データのために残す
MENU_HIDDEN_BUILDINGS = (*GROUND_VEHICLES, f"{PREFIX}airport_lounge")
# 和風の歩道の灯（#1506）: 春日形の石灯籠と行灯の街灯。低い街灯と同じ辺に立てる。名前 → (形, 版)。描くのは blender/wa_lamps.py
SIDEWALK_WA_LAMPS = {f"{SIDEWALK}_{_n}_{_v}": (_k, _v) for _n, _k in (("lantern_kasuga", "kasuga"), ("light_andon", "andon")) for _v in ("back", "front")}
# 和風の歩道の柵（#1507）: 石の欄干・丸太の柵・石の欄干と行灯。歩道の柵と同じ辺に立てる。名前 → (種類, 版)。描くのは blender/wa_railings.py
SIDEWALK_WA_RAILS = {sidewalk_wall(f"{_k}_{_v}"): (_k, _v) for _k in ("stone", "log", "stone_andon") for _v in ("back", "front")}
# 寺社の塀（#1715）: 築地塀と板塀。歩道の柵と同じ辺に立てる（曲がり角は版にかかわらず外側の 2 辺）。名前 → (種類, 版)。描くのは blender/temple_wall.py
TEMPLE_WALLS = {sidewalk_wall(f"{_k}_{_v}"): (_k, _v) for _k in ("tsuiji", "itabei") for _v in ("back", "front")}
# 丹頂形の電話ボックス（#2203）: 値は置き方。walk = 歩道（waytype=water）で、もう一度押すと反対側へ移る。back・front = 道路で、奥（北・西）と手前（南・東）の側。
# 道路は向きを選べる標識の旗（single_way・free_route）が車の動きを変えるので、側ごとに別の物にする。描くのは blender/phone_booth.py
PHONE_BOOTHS = {f"{PREFIX}sign_phone_booth": "walk", f"{PREFIX}sign_phone_booth_road_back": "back",
                f"{PREFIX}sign_phone_booth_road_front": "front"}
# 歩行者デッキの灯（#1453）: 歩道（水路）に置く信号（roadsign）。柵・街路樹と同じマスに置けて、置く間隔を選べる。描くのは blender/deck_lamps.py。
# DECK_LAMP_SOURCES は、光を置く床と、光を除く柵の画素を読むシート
DECK_LAMP = f"{PREFIX}sign_deck_lamp"
DECK_LAMP_SOURCES = (SIDEWALK_ELEV, f"{PREFIX}wall_sidewalk_single")
# 道路の属性の歩道（橋脚の下の舗装。#1180）に重ねる版（waytype=road）。絵は元の物のシートを指す。名前 → 元の物
SIDEWALK_LIGHT_ROADS = {f"{_n}_road": _n for _n in SIDEWALK_LIGHTS}
# 道路の電柱（#662。ami_road_pole_<版>）: 道路の way-object（飾り。電化はしない）。柱は道路の片側（back は北西、front は南東。
# 画面で縦の斜めは南北の道の側）。壁と一体の版は作らない（2026-12-13、ユーザーの決定）。名前 → 柱を寄せる版
ROAD_POLES = {f"{PREFIX}road_pole_{_v}": _v for _v in SIDEWALK_POLE_VARIANTS}


def crossing(track, road):
    """線路 × 道路の踏切の名前（#111。ami_crossing_<線路>_<道路>。例 ami_crossing_rail_ballast_road_general）"""
    return f"{PREFIX}crossing_{track.key}_{road.key}"


def crossing_sheet(road):
    """踏切のシートの名前。絵は道路の種類ごとに 1 枚で、線路の 4 種で同じ（踏切の中は道床が見えない。2026-11-21、#111 で進捗管理が決定）"""
    return f"{PREFIX}crossing_{road.key}"


CROSSINGS = {crossing(_t, _r): (_t, _r) for _t in TRACKS if _t.crossing for _r in ROADS}  # 踏切の名前 → (線路, 道路)。16 個
STREET_CROSSINGS = {crossing(_t, _r): (_t, _r) for _t in TRACKS if _t.crossing for _r in STREET_ROADS}  # 細い道の踏切（#1331・#1348）: 名前 → (線路, 道)
SIDEWALK_CROSSINGS = {crossing(_t, SIDEWALK_CROSSING_ROAD): (_t, SIDEWALK_CROSSING_ROAD) for _t in TRACKS if _t.crossing}  # 歩道の踏切（#1373）


# 水路の踏切（#117。ADR 0008 の軌道 6）: 線路 4 種・道路 3 種 × 運河の 7 個。跳ね橋（2026-11-22、ユーザーの決定。#117 のコメント）。
# 名前は ami_crossing_<線路|道路>_canal（例 ami_crossing_rail_ballast_canal）。絵は道路の種類ごとに 1 枚と、線路の 4 種で共通の 1 枚
CANAL_CROSSING_RAIL_SHEET = f"{PREFIX}crossing_canal_rail"


def canal_crossing(way):
    """水路の踏切の名前（way は Track か Road）"""
    return f"{PREFIX}crossing_{way.key}_canal"


def canal_crossing_sheet(way):
    """水路の踏切のシートの名前（道路は種類ごと、線路は 4 種で共通）"""
    return f"{PREFIX}crossing_canal_{way.key}" if isinstance(way, Road) else CANAL_CROSSING_RAIL_SHEET


CANAL_ROADS = tuple(_r for _r in ROADS if _r is not ROAD_TRUNK)  # 水路の踏切を作る道路（幹線道路の版は #257 の範囲外）
CANAL_CROSSINGS = {canal_crossing(_w): _w for _w in tuple(_t for _t in TRACKS if _t.crossing) + CANAL_ROADS}  # 水路の踏切の名前 → 線路か道路。7 個

# 細い用水路（#1802）: 歩道・運河と同じ waytype=water の way と、道・線路の下をくぐる暗渠の踏切。
# 本体は踏切を速さだけで選ぶので、用水路の速さ DITCH_SPEED は、ほかの water の way（最高 60）より上にする（docs/objects/ditch.md）
DITCH = f"{PREFIX}canal_ditch"
DITCH_SPEED = 61
DITCH_ROADS = ROADS + STREET_ROADS + (SIDEWALK_CROSSING_ROAD,)  # 暗渠を作る道。7 個（速さがそれぞれ違う）
DITCH_TRACKS = tuple(_t for _t in TRACKS if _t.crossing)  # 暗渠を作る線路。4 個


def ditch_crossing(way):
    """暗渠の踏切の名前。シートの名前も同じ（道・線路の種類ごとに 1 枚）"""
    return f"{PREFIX}crossing_{way.key}_ditch"


DITCH_CROSSINGS = {ditch_crossing(_w): _w for _w in DITCH_TRACKS + DITCH_ROADS}  # 暗渠の名前 → 線路か道。11 個
# 運河の踏切の写し（#1802）: 暗渠を足すと運河の交わりまで暗渠に替わる速さの組に、今の絵を置いて防ぐ。名前 → (道か線路, 絵を借りる方, 水の速さ)
CANAL_CROSSING_FAST_SPEED = DITCH_SPEED + 1
CANAL_CROSSING_COPIES = {
    # 運河の踏切の無い道の速さ（60 km/h 以下の water の way 用）
    **{canal_crossing(_w): (_w, _as, None) for _w, _as in (
        (STREET_ROAD_DIRT, ROAD_LOCAL), (STREET_ROAD, ROAD_LOCAL), (ROAD_TRUNK, ROAD_EXPRESSWAY))},
    # 用水路より速い water の way 用（水の速さ CANAL_CROSSING_FAST_SPEED）
    **{f"{_n}_fast": (_w, _w, CANAL_CROSSING_FAST_SPEED) for _n, _w in CANAL_CROSSINGS.items()},
}

# 里道・土の道の運河の踏切（#2136）: 上の写しの名前と値のまま、絵は生活道路の跳ね橋でなく低いコンクリートの桁橋。名前はシートの名前も同じ → 道
LANE_CANAL_CROSSINGS = {canal_crossing(_w): _w for _w in STREET_ROADS}

# 歩道・石段の路地の水路の踏切（#2126）: 専用の石の橋。名前はシートの名前も同じ → 石段の路地用か。道の側の速さは ami_dat が決める（路地 2、歩道 1）
FOOT_CANAL_CROSSINGS = {f"{PREFIX}crossing_road_sidewalk_canal": False, f"{PREFIX}crossing_road_stone_steps_canal": True}

# AMI では配らない物（#680。2026-12-16、ユーザーの決定）。dat を作らず、pak にも入れない。
# 残っているのは水面がマスいっぱいの運河 ami_canal だけ。景観の運河と船の車庫は #1138（2026-12-22、ADR 0033）、水路の踏切 7 個は #1056（ADR 0031）で配布に戻した。
# ami_canal の絵（src/ami_canal.png。dat が無く、pak に入らない）は、水路の踏切の下地と車庫の床の水の色として描く（render.py の SHEETS）。
# 名前と定義・描く道具（ami_dat の dat を作る関数、sheetlib の canal.py）は、
# pak256 の tools/ami_way.py が自分の運河を作るのに読むので残す。消す・変えるときは pak256 への影響を確かめる
NOT_DISTRIBUTED = frozenset((CANAL,))


def narrow_crossing(narrow, other):
    """狭軌の踏切の名前（#663。ami_crossing_<狭軌>_<道路|線路>。例 ami_crossing_narrow_wood_road_local・ami_crossing_narrow_ballast_rail_slab）。
    narrow は狭軌の way の名前、other は Road か Track"""
    return f"{PREFIX}crossing_{narrow[len(PREFIX):]}_{other.key}"


def narrow_crossing_sheet(road):
    """狭軌 × 道路の踏切のシートの名前。絵は道路の種類ごとに 1 枚で、狭軌の 2 種で同じ"""
    return f"{PREFIX}crossing_narrow_{road.key}"


# 狭軌 × 道路の 8 個と、狭軌 × 線路の 8 個（#663。2026-12-15、ユーザーの決定）。線路の相手は踏切を作る 4 種（木まくらぎは作らない）
NARROW_ROAD_CROSSINGS = {narrow_crossing(_n, _r): (_n, _r) for _n in NARROWS for _r in ROADS + STREET_ROADS + (SIDEWALK_CROSSING_ROAD,)}
NARROW_RAIL_CROSSINGS = {narrow_crossing(_n, _t): (_n, _t) for _n in NARROWS for _t in TRACKS if _t.crossing}
NARROW_CROSSING_RAIL_SHEET = f"{PREFIX}crossing_narrow_rail"  # 狭軌 × 線路の絵は、組によらず共通の 1 枚
# 狭軌 × 水路（#1952）。水（waytype の番号 3）は狭軌（8）より小さいので、水路の側が waytype[0]（crossing_logic.cc の get_crossing の前提）。
# 運河の跳ね橋は、運河の速さと、用水路より速い水路の速さ（CANAL_CROSSING_FAST_SPEED）の 2 通り。暗渠と合わせて、狭軌 1 種につき 3 個
NARROW_CANAL_CROSSINGS = {f"{narrow_crossing_base}_canal{_suffix}": (_n, _speed)  # 名前 → (狭軌, 水の速さ。None は運河の値)
                          for _n in NARROWS for narrow_crossing_base in (f"{PREFIX}crossing_{_n[len(PREFIX):]}",)
                          for _suffix, _speed in (("", None), ("_fast", CANAL_CROSSING_FAST_SPEED))}
NARROW_DITCH_CROSSINGS = {f"{PREFIX}crossing_{_n[len(PREFIX):]}_ditch": _n for _n in NARROWS}  # 名前（シートも同じ）→ 狭軌
# 歩道（水の速さ 1）の上は跳ね橋にせず、道路の属性の歩道の踏切の絵を使う（#1952。跳ね橋は列車が居ない間、舗装の代わりに水の色が出る）
NARROW_SIDEWALK_CROSSINGS = {f"{PREFIX}crossing_{_n[len(PREFIX):]}_water_sidewalk": _n for _n in NARROWS}  # 名前 → 狭軌
CANAL_CROSSING_NARROW_RAIL_SHEET = f"{PREFIX}crossing_canal_narrow_rail"  # 狭軌の跳ね橋は、狭軌の 2 種で共通の 1 枚


class Depot:
    """車庫（building の depot。#112）。名前は ami_<種類>_depot（ADR 0008）で、build.py の名前の頭の振り分けでその waytype の pak に入る。
    kind は sheetlib の depot.DEPOT_SHAPES のキー（寸法）、waytype は dat の waytype"""

    def __init__(self, kind, waytype):
        self.kind, self.waytype = kind, waytype
        self.name = f"{PREFIX}{kind}_depot"


# 斜面を登るロープウェイ（#1513。ADR 0056）。pak は ami_ropeway.pak だけ（全部入りの ami.pak には入れない。build.py の belongs）
ROPEWAY_CABLE = f"{PREFIX}ropeway_cable"  # 索の way（monorail_track の地上。車両オフセット量で 1 マス複線）
ROPEWAY_TOWERS = (f"{PREFIX}ropeway_tower_tube", f"{PREFIX}ropeway_tower_truss")  # 旧い支柱の way-object（鋼管・鉄塔）。道具には出さない（#1675）
ROPEWAY_MASTS = (f"{PREFIX}ropeway_mast_tube", f"{PREFIX}ropeway_mast_truss")  # 支柱の way（鋼管・鉄塔。索の way を支柱のマスだけ敷き直す。#1675）
ROPEWAY_ROPE = f"{PREFIX}ropeway_rope"  # 索の way-object（ゴンドラの上に重ねる。#1675）
ROPEWAY_STATIONS = (f"{PREFIX}ropeway_base", f"{PREFIX}ropeway_summit")  # 山麓・山頂の駅（stop）
ROPEWAY_HALL = f"{PREFIX}ropeway_hall"  # 駅舎（extension）
ROPEWAY_GONDOLAS = (f"{PREFIX}ropeway_tram", f"{PREFIX}ropeway_cabin")  # 交走式・循環式のゴンドラ（AMI で車両を持つのはこれだけ）


# 新交通（#1702。1 マス複線の軽い高架）。pak は ami_guideway.pak だけ（全部入りの ami.pak に入れない）
GUIDEWAY_WAY = f"{PREFIX}guideway_way"  # 高架の way（中央の 1 本柱つき）
GUIDEWAY_NOPILLAR = f"{PREFIX}guideway_nopillar"  # 柱なし（交差点の上などに敷き分ける）
GUIDEWAY_CAR = f"{PREFIX}guideway_car"  # 車両（長さ 8。自由に連結できる）
GUIDEWAY_STATION = f"{PREFIX}guideway_station"  # 高架駅（相対式。屋根は両側のホーム。#1703・#1730）
GUIDEWAY_SIGNAL = f"{PREFIX}guideway_signal"  # 信号機（進む向きの左の側壁の上に立つ小さな柱。#1734・#2159）
GUIDEWAY_FOOTBRIDGE = f"{PREFIX}guideway_footbridge"  # 駅の橋。道路の升のバス停（#1766）
# 駅の橋の階段。歩道の升の停留所で、橋を出て右へ降りる物と左へ降りる物（#1766）
GUIDEWAY_FOOTBRIDGE_STAIRS = (f"{PREFIX}guideway_footbridge_stairs_right", f"{PREFIX}guideway_footbridge_stairs_left")
GUIDEWAY_GROUND = f"{PREFIX}guideway_ground"  # 地上の軌道（低い側壁つき。#1954）
GUIDEWAY_BRIDGE = f"{PREFIX}guideway_bridge"  # 橋（#1954）
GUIDEWAY_TUNNEL = f"{PREFIX}guideway_tunnel"  # トンネル。中の軌道は地上の版（#1954）

DEPOTS = (Depot("rail", "track"), Depot("tram", "tram_track"), Depot("road", "road"), Depot("monorail", "monorail_track"),
          Depot("canal", "water"), Depot("maglev", "maglev_track"),  # リニア（#371）
          Depot("narrow", "narrowgauge_track"))  # 狭軌（#370）
# 昼の絵のアイコン・カーソル（icons.py の cell_rgba）で夜の光（半透明の灯り）を抜くシート（光を持つ物の全部ではない）:
# 街灯の夜の光だまり（#1143・#1182）と車庫の口の中の灯り（#1231）は、昼の絵に要らない（不透明に重ねると灰色の円になる）。料金所の屋根の下の光（#1245）も同じ
NIGHT_LIGHT_SHEETS = frozenset(ROAD_MEDIAN_LIGHTS) | frozenset(SIDEWALK_LIGHTS) | frozenset(SIDEWALK_WA_LAMPS) | frozenset(FESTIVAL_LANTERNS) | frozenset(_n for _n, (_k, _v) in SIDEWALK_WA_RAILS.items() if _k == "stone_andon") | frozenset(PHONE_BOOTHS) | frozenset((DECK_LAMP, QUAY_LIGHT, APRON_LIGHT, SUZURAN_LAMP, SHOTENGAI_GATE)) | frozenset(d.name for d in DEPOTS) | frozenset(TOLLGATES)
# 車庫の戸口の奥の床を抜くのに使う way（種類ごとに 1 つ。#500）。render.py がそのシートを読むので、render_after.py が先に描く対象にする
DEPOT_FLOOR_WAYS = {"rail": "ami_rail_ballast", "tram": "ami_tram", "road": "ami_road_general", "monorail": "ami_monorail_straddle",
                    "maglev": "ami_maglev_guideway_single", "canal": CANAL, "narrow": "ami_narrow_ballast"}

# 操車場（building の stop。#115。ADR 0008 の ami_rail_yard）: 荷を扱わない線路の駅の建物。線路の脇の構内通路（2026-11-22、ユーザーの決定）。
# 名前の頭 ami_rail_ で、build.py が線路の pak（ami_rail.pak）に入れる
RAIL_YARD = f"{PREFIX}rail_yard"

# プラットホーム（building の stop。#691）: 乗客・郵便を扱う線路の低いホーム。OTRP の斜め・坂に建つ 112 配置（dims=1,1,112）。
# 名前の頭 ami_rail_ で、build.py が線路の pak（ami_rail.pak）に入れる。作りは docs/objects/platform.md
RAIL_PLATFORM = f"{PREFIX}rail_platform"
# 駅の上屋・駅舎・跨線橋（#1330。ADR 0038）: 上屋つきのホーム（stop）・木造の駅舎（extension）・跨線橋つきのホーム（stop）。上屋つきのホームは斜め・坂にも建つ 112 配置（#1354。ADR 0041）、ほかは平地の直線だけ。
# 描くのは sheetlib の station_canopy.py・station_house.py・station_bridge.py。作りは docs/objects/station.md
RAIL_CANOPY = f"{PREFIX}rail_platform_canopy"
RAIL_CANOPY_FOLDED = f"{PREFIX}rail_platform_canopy_folded"      # 都市型の上屋（#1451）: 折板の平屋根
RAIL_CANOPY_SKYLIGHT = f"{PREFIX}rail_platform_canopy_skylight"  # 同: 勾配と明かり取り
# 下へ降りる所のある都市型の上屋つきホーム（#1452）: 名前 → (描く種類, 屋根)。階段・エスカレーターは平地の直線（配置 0〜15）だけに描き、斜め・坂は同じ屋根の上屋の絵
RAIL_STAIR_PLATFORMS = {f"{PREFIX}rail_platform_{_k}_{_r}": (_k, _r) for _k in ("stairs", "escalator") for _r in ("folded", "skylight")}
RAIL_CANOPIES = (RAIL_CANOPY, RAIL_CANOPY_FOLDED, RAIL_CANOPY_SKYLIGHT, *RAIL_STAIR_PLATFORMS)
RAIL_STATION = f"{PREFIX}rail_station"
# 都市の駅の建物（#1455。大きい block・slab・tower は #1467。ADR 0045・0052）: 名前 → 描く種類（sheetlib の station_building.py・station_building_large.py の kind）。平地の付属の建物（extension）。大きさと向きは sheet_rows の STATION_BUILDING_*
RAIL_STATION_BUILDINGS = {f"{PREFIX}rail_station_{_k}": _k for _k in ("glass", "vault", "colonnade", "block", "slab", "tower")}
RAIL_FOOTBRIDGE = f"{PREFIX}rail_footbridge"
RAIL_FOOTBRIDGE_REVERSE = f"{PREFIX}rail_footbridge_reverse"  # 橋と階段を線路の向きに反転した物（#1379）
RAIL_FOOTBRIDGES = {RAIL_FOOTBRIDGE: 1, RAIL_FOOTBRIDGE_REVERSE: -1}  # 名前 → station_bridge_sheet の way

# 路面電車の低床ホーム（#1092）: 名前 → 曲線か。曲線の物は、配置 16〜47（直角カーブと斜めは本体が同じ配置にする）を弧に沿わせた別の建物。
# 名前の頭 ami_tram で、build.py が路面軌道の pak（ami_tram.pak）に入れる。寸法は sheetlib の tram_platform.py。作りは docs/objects/platform.md
TRAM_PLATFORMS = {f"{PREFIX}tram_platform": False, f"{PREFIX}tram_platform_curve": True}

# 転車台・遷車台（#314）: iss の転車台とトラバーサー（../refs/iss/src/util/rail_misc/table.dat）と同じく、道路（waytype=road）の way 1 つ。
# 1 タイルで転車台、直線に敷くと遷車台。線路の 4 種で共通（桁・台車の上の線路は線路の基準面にそろえる）。名前の頭 ami_rail_ で線路の pak に入る
RAIL_TURNTABLE = f"{PREFIX}rail_turntable"


# 道路標識（roadsign。#122）。名前は ami_sign_<名前>（ADR 0008）で、build.py の振り分けで ami_scenery.pak に入る。
# 値は 6 種（2026-11-21、ユーザーの決定。#122 の案 A）。キーは sheetlib の roadsign3d.PLATES のキー（板の立体）
ROADSIGN_KEYS = ("one_way", "stop", "speed_40", "speed_60", "speed_80", "min_50")
ROADSIGNS = {f"{PREFIX}sign_{_k}": _k for _k in ROADSIGN_KEYS}
# 路面の横断歩道（#162）: 柱の無い路面の標示。両方向と一方通行（single_way は物ごとの設定で、1 マスに標識は 1 つしか置けないので分ける）
ROADSIGN_CROSSWALKS = {f"{PREFIX}sign_crosswalk": False, f"{PREFIX}sign_crosswalk_one_way": True}  # 名前 → 一方通行か
# 道路の信号機（#824。ADR 0028）: 絵が 32 枚（4 組 × 8 の向きの番号）の自動で切り替わる信号。柱から腕を出して灯を横に並べ、歩行者用が付く（日本風）。左側通行用と、灯の並びを左右反対にした右側通行用（#890。ADR 0030）の 2 つ。
# 128 向け。作りは sheetlib の trafficlight3d.py、本体の決まりは docs/reference/traffic-light.md の 13 章
ROADSIGN_TRAFFIC_LIGHT = f"{PREFIX}sign_traffic_light"
ROADSIGN_TRAFFIC_LIGHT_RHD = f"{ROADSIGN_TRAFFIC_LIGHT}_rhd"  # 右側通行用（#890）
ROADSIGN_TRAFFIC_LIGHTS = {ROADSIGN_TRAFFIC_LIGHT: "左", ROADSIGN_TRAFFIC_LIGHT_RHD: "右"}  # 名前 → アイコンの右下の字（通行の向き）
# 4・6 車線（道を 2・3 本並べた道路）向けの信号機（#1144。左側通行だけ）: 腕の長い柱を、交差点を出てすぐの直線のマスの外の列に 1 本ずつ立て、
# 西・北の側の列と東・南の側の列で別の物。交差点の中のマスには、何も描かない信号を置く（T 字の突き当たりの 1 マスは下の物）。名前 → 柱の側（sheetlib の trafficlight_mast_sheet の side。None は柱が無い）
ROADSIGN_TRAFFIC_LIGHT_MAST_NW = f"{ROADSIGN_TRAFFIC_LIGHT}_mast_nw"
ROADSIGN_TRAFFIC_LIGHT_MAST_SE = f"{ROADSIGN_TRAFFIC_LIGHT}_mast_se"
ROADSIGN_TRAFFIC_LIGHT_STOP = f"{ROADSIGN_TRAFFIC_LIGHT}_stop"
# T 字の突き当たり（#1167）: 突き当たりの奥の縁のマス（交差点の中）に置く、入ってくる車へ向く柱 1 本。t_se は柱が東・南の側（北か西から来る道）、t_nw は西・北の側（南か東から来る道）
ROADSIGN_TRAFFIC_LIGHT_MAST_T_SE = f"{ROADSIGN_TRAFFIC_LIGHT}_mast_t_se"
ROADSIGN_TRAFFIC_LIGHT_MAST_T_NW = f"{ROADSIGN_TRAFFIC_LIGHT}_mast_t_nw"
ROADSIGN_MAST_LIGHTS = {ROADSIGN_TRAFFIC_LIGHT_MAST_NW: "nw", ROADSIGN_TRAFFIC_LIGHT_MAST_SE: "se", ROADSIGN_TRAFFIC_LIGHT_MAST_T_SE: "t_se",
                       ROADSIGN_TRAFFIC_LIGHT_MAST_T_NW: "t_nw", ROADSIGN_TRAFFIC_LIGHT_STOP: None}
# 歩道・広場の小物（#1456）: 歩道の way（waytype=water）に置く roadsign で、もう一度押すと向きが変わる（free_route=1）。描くのは blender/plaza_items.py。名前 → 種類
PLAZA_ITEMS = {f"{PREFIX}sign_plaza_{_k}": _k for _k in ("clock", "bench", "board")}
# 空港の門（上がった遮断機の道路の標識）と守衛所（type=cur の 1x1。#2090、ADR 0074）。絵は blender/airport_gate.py・airport_guard.py
AIRPORT_GATE_SIGN = f"{PREFIX}sign_airport_gate"
AIRPORT_GUARDHOUSE = f"{PREFIX}civic_airport_guardhouse"
# 工事の通行止めの柵（道路の標識。#2155）。絵は blender/worksite_barrier.py
WORKSITE_BARRIER_SIGN = f"{PREFIX}sign_worksite_barrier"
# 祭りののぼり旗（#2284）: 歩道（waytype=water）の標識で、直線の道の両側に 1 本ずつ立つ。絵は blender/festival_nobori.py
FESTIVAL_NOBORI = f"{PREFIX}sign_nobori"
# 鳥居の標識（#1595）: 下の路面を選べる版。歩道用（waytype=water）と、柱の間を広げた道路用（road）。絵は blender/torii.py。名前 → (材, 道路用か)
SIGN_TORII = {f"{PREFIX}sign_torii_{_k}{_s}": (_k, bool(_s)) for _s in ("", "_road") for _k in ("red", "stone", "wood")}
# 楼門の標識（#1822・#1859）: 歩道（waytype=water）に置き、下の路面を選べる。升の 1 つの辺に二層の楼門と脇の塀が立ち、single_way なので
# もう一度押すと反対の辺へ移る。描くのは blender/temple_gate.py
SIGN_GATES = (f"{PREFIX}sign_gate_romon",)
GATE_SIDES = "nswe"  # 立てる辺。image[0]〜[3]（本体の calc_image の 北・南・西・東）の順で、シートの列もこの順
NIGHT_LIGHT_SHEETS |= frozenset(SIGN_GATES)
# カーブを斜めの絵で表すシート（pak128 標準の線路と同じ。dat の image[sw]・[nw]・[ne]・[se] が diagonal と同じセルを指す）。
# 唯一の定義。dat を書く ami_dat.py（DIAG_CURVES）と、判定・比較の道具が読む addon_config.py（DIAG_CURVE_SHEETS）がここから引く（#227。別々に書いて片方を直し忘れた）
# 基盤の版・高架の版（線路・道路）はカーブを斜めの形の別のセル（基盤の壁の無い側を削らない）に描くので、ここには入れない。render.py の diag_curves と同じにする。curve_bend のあるリニアの桁・ガイドは別（カーブのセルを描いて、dat も自分のセルを指す。#1882）
DIAG_CURVE_WAYS = {_t.way for _t in ALL_TRACKS} | {_r.way for _r in ROADS if _r.key not in ROAD_CURVE_SHAPES}  # 高速道路・幹線道路もカーブは斜めの絵（一般道路は円弧、生活道路は L 字。#259。docs/objects/road.md の「道路の作り」）
DIAG_CURVE_WAYS |= {MONORAIL, *MONORAIL_ELEVS}  # 跨座式モノレールは高架の版もカーブを斜めの絵（#113。手本の iss の跨座式の dat と同じ）
DIAG_CURVE_WAYS.add(CANAL)  # 運河もカーブは斜めの絵（#114）
DIAG_CURVE_WAYS |= {*MONORAIL_SUSPENDEDS, *MONORAIL_SUSPENDED_ELEVS}  # 懸垂式（#116）も跨座式と同じ
# リニア（#371）は入れない。超電導・チューブ式・常電導とも、カーブは自分のカーブのセル（辺から直線で入って折れる形。render.py の MAG_CURVE_BEND。#1882）
# 地下の way（#477・#478）も斜めの絵。ただし地下の道路は元の道路のカーブの形（一般道路は円弧）
DIAG_CURVE_WAYS |= {_w for _w in UNDERGROUND_WAYS if _w not in UNDERGROUND_ROADS or UNDERGROUND_ROADS[_w].key not in ROAD_CURVE_SHAPES}
DIAG_CURVE_WAYS.add(RAIL_DOUBLE)  # 1 マス複線（#1103）も在来線と同じ
DIAG_CURVE_WAYS |= set(NARROWS)  # 狭軌（#370）も線路と同じく斜めの絵（iss の narrow.dat も image[sw] などが斜めと別のセルだが、AMI の線路にそろえる）
DIAG_CURVE_WAYS.add(RAIL_CONSTRUCTION)  # 造成中の線路（#2142）も在来線と同じ


# ---------------------------------------------------------------- way の絵の並びの性質（#242）
# 唯一の定義。dat を書く ami_dat.py と、判定・比較の道具が読む addon_config.py がここから引く（別々に書いて片方を直し忘れた。#227・#242）。
# 絵を作った way（dat と pak を作る。名前 = シート名）の並び。まだ絵を作っていない way は入れない
BUILT_WAYS = []
NO_CLOSE_WAYS = set()  # 近い斜めの絵を持たない way
ELEVATED_WAYS = set()  # 高架（system_type=1）の way
FRONT_WAYS = set()  # 手前の絵（frontimage）を持つ way。シートは 奥の絵 4 行 → 手前の絵 4 行 → 雪の奥 4 行 → 雪の手前 4 行（懸垂式の柱・梁）
for _t in ALL_TRACKS:
    BUILT_WAYS.append(_t.way)
    BUILT_WAYS += [_t.base(_v) for _v in VARIANTS]  # 基盤の版（カーブは斜めの形の別のセル。近い斜め無し）
    NO_CLOSE_WAYS.update(_t.base(_v) for _v in VARIANTS)
BUILT_WAYS += TRAMS  # 路面軌道（通常の版だけ）
for _r in ROADS:
    BUILT_WAYS.append(_r.way)
BUILT_WAYS += list(LANE_ROADS)  # 見た目だけ 1 車線の高速道路（#802）
NO_CLOSE_WAYS.update(LANE_ROADS)
BUILT_WAYS += list(STREETS)  # 細い田舎道（#1331）
NO_CLOSE_WAYS.update(STREETS)  # 近い斜めの絵は持たない（塗る絵は斜めの 1 組だけ）
BUILT_WAYS.append(ROAD_CONSTRUCTION)  # 造成中の道路（#2141）
NO_CLOSE_WAYS.add(ROAD_CONSTRUCTION)
for _r in ROADS:
    BUILT_WAYS += [_r.base(_v) for _v in _r.variants]  # 道路の地上の基盤の版（線路と同じ並び）
    NO_CLOSE_WAYS.update(_r.base(_v) for _v in _r.variants)
for _t in ALL_TRACKS:
    BUILT_WAYS += [_t.elev(_v) for _v in VARIANTS]  # 高架の 4 版
    NO_CLOSE_WAYS.update(_t.elev(_v) for _v in VARIANTS)
    ELEVATED_WAYS.update(_t.elev(_v) for _v in VARIANTS)
for _r in ROADS:
    BUILT_WAYS += [_r.elev(_v) for _v in _r.variants]
    NO_CLOSE_WAYS.update(_r.elev(_v) for _v in _r.variants)
    ELEVATED_WAYS.update(_r.elev(_v) for _v in _r.variants)
BUILT_WAYS += [MONORAIL, *MONORAIL_ELEVS]  # 跨座式（近い斜め無し。高架は system_type=1）
NO_CLOSE_WAYS.update((MONORAIL, *MONORAIL_ELEVS))
ELEVATED_WAYS.update(MONORAIL_ELEVS)
for _v in MONORAIL_SUSPENDED_VARIANTS:  # 懸垂式（#116）: 並びは跨座式と同じで、柱・梁は手前の絵
    for _elev in (False, True):
        _n = monorail_suspended(_v, _elev)
        BUILT_WAYS.append(_n)
        NO_CLOSE_WAYS.add(_n)
        FRONT_WAYS.add(_n)
        if _elev:
            ELEVATED_WAYS.add(_n)
BUILT_WAYS += [CANAL, CANAL_SCENIC]  # 運河（近い斜めの絵は持つ）
BUILT_WAYS += list(RAVINES)  # 谷川（#1512。景観の運河と同じく斜めの絵を持たない）
# リニア（#371）: どれも近い斜めの絵を持たない。超電導は防音壁を way の絵に焼き込み、手前の側の壁を手前の絵に描く。
# チューブ式も超電導と同じく側壁を way の絵に焼き込む（チューブは way-object）
for _n in MAGLEV_GUIDEWAYS + MAGLEV_GUIDEWAY_ELEVS + MAGLEV_TUBES + MAGLEV_TUBE_ELEVS:
    BUILT_WAYS.append(_n)
    NO_CLOSE_WAYS.add(_n)
    FRONT_WAYS.add(_n)
ELEVATED_WAYS.update(MAGLEV_GUIDEWAY_ELEVS + MAGLEV_TUBE_ELEVS)
for _w in MAGLEV_BEAMS:
    BUILT_WAYS += [_w, *MAGLEV_BEAM_ELEVS[_w]]
    NO_CLOSE_WAYS.update((_w, *MAGLEV_BEAM_ELEVS[_w]))
    ELEVATED_WAYS.update(MAGLEV_BEAM_ELEVS[_w])
BUILT_WAYS += list(NARROWS)  # 狭軌（#370。線路の通常の版と同じく近い斜めの絵を持つ）
BUILT_WAYS.append(RAIL_DOUBLE)  # 1 マス複線（#1103。近い斜めの絵を持つ）
BUILT_WAYS += list(UNDERGROUND_WAYS)  # 地下の way（#477）
BUILT_WAYS.append(RAIL_BALLAST_YARD)  # 床が砕石の線路（#2128）
BUILT_WAYS.append(RAIL_CONSTRUCTION)  # 造成中の線路（#2142。線路の通常の版と同じく近い斜め・分岐の絵を持つ）
BUILT_WAYS += [ROAD_CONSTRUCTION_ELEV, RAIL_CONSTRUCTION_ELEV]  # 造成中の高架（#2154。完成した高架と同じく近い斜め無し）
NO_CLOSE_WAYS.update((ROAD_CONSTRUCTION_ELEV, RAIL_CONSTRUCTION_ELEV))
ELEVATED_WAYS.update((ROAD_CONSTRUCTION_ELEV, RAIL_CONSTRUCTION_ELEV))
BUILT_WAYS = tuple(BUILT_WAYS)
NO_CLOSE_WAYS.add(RAIL_BALLAST_YARD)  # 床が砕石の線路（#2128。基盤の版と同じ並び）
NO_CLOSE_WAYS = frozenset(NO_CLOSE_WAYS)  # 書き換えられないようにする（ami_dat.py などが別名で持つ）
ELEVATED_WAYS = frozenset(ELEVATED_WAYS)
# 床の下の物を切らない（dat の clip_below=0）way。在来線の高架と、桁の細い跨座式・懸垂式モノレール・常電導リニアの高架（#1207。2026-12-24、
# ユーザーが撮り比べで決めた）。ほかの高架・地上の way・橋には書かない（書かないと切る）。決まりは docs/reference/way-addon.md の「床の下の切り取り」
NO_CLIP_BELOW_WAYS = frozenset([_t.elev(_v) for _t in ALL_TRACKS for _v in VARIANTS]
                               + list(MONORAIL_ELEVS) + list(MONORAIL_SUSPENDED_ELEVS)
                               + [_n for _w in MAGLEV_BEAMS for _n in MAGLEV_BEAM_ELEVS[_w]]
                               + [GUIDEWAY_WAY, GUIDEWAY_NOPILLAR, RAIL_CONSTRUCTION_ELEV])  # 新交通の高架も桁が細い（#1702）
FRONT_WAYS = frozenset(FRONT_WAYS)

# ---------------------------------------------------------------- 名前から引く種類（#751）
@dataclass(frozen=True)
class NameKind:
    """物の名前から決まる、アイコン（blender/icons.py）と物の一覧（pack/lineup.py）の中身"""
    way: str  # アイコンの地の色（icon_info.py の WAY_BG のキー）
    label: str = None  # 一覧の種類の名前（{wt} は waytype の呼び方）。None は obj と waytype から決める
    speed: bool = True  # False は一覧の速度の欄を空ける
    icon: str = None  # アイコンの描き方（icons.py の kind）。None は obj から決める
    mark: str = None  # アイコンの左上の字
    elev: bool = False  # アイコンの左下に高架の記号


# 唯一の定義: 名前の正規表現（頭から当てる）→ NameKind。上から順に当て、どれにも当たらない名前は失敗する（name_kind）
NAME_KINDS = tuple((re.compile(PREFIX + _p), _k) for _p, _k in (
    # 斜張橋に見せる way（#382）: リニアの高架の一覧に出る。左上は本線の「線」「道」。速さ 1
    ("stayed_rail_", NameKind("maglev", "斜張橋の飾り", speed=False, icon="stayed", mark="線")),
    ("stayed_road_", NameKind("maglev", "斜張橋の飾り", speed=False, icon="stayed", mark="道")),
    # 盛土と路面表示の地の色は路面軌道と同じ。一覧の速度の欄は空ける
    ("embankment_building", NameKind("tram", "盛土の建物", speed=False)),  # 盛土の建物の版（#372・#1139）
    ("embankment_", NameKind("tram", "盛土", speed=False, icon="embankment", mark="盛")),
    ("riverbed_", NameKind("rail", "河原の建物", speed=False)),  # 河原の葦原・丸石・草むら（#1332）
    ("rock_", NameKind("rail", "岩の建物", speed=False)),  # 岩壁・岩場（#1512）
    ("parking_", NameKind("road", "送迎の駐車場とタクシー待機場", speed=False)),  # #1457
    ("plaza_parking_tower_", NameKind("road", "立体駐車場", speed=False)),  # #2097
    ("plaza_parking_truck_", NameKind("road", "大型車の駐車場", speed=False)),  # #2109
    ("flowerbed_", NameKind("rail", "草花の植え込み", speed=False)),  # 草花の植え込み（#1461）
    ("shrubbery_", NameKind("rail", "低木の寄せ植え", speed=False)),  # 低木の寄せ植え（#1461）
    ("grove_", NameKind("rail", "木立", speed=False)),  # 雑木と下草の木立（#1462）
    ("nature_grove_", NameKind("rail", "木立", speed=False)),  # 群の語を初めから付けた木立（桜の並木。#2066）
    ("civic_playground$", NameKind("rail", "児童遊園", speed=False)),  # #2067
    ("civic_rest_area$", NameKind("road", "高速道路の休憩所", speed=False)),  # #2110
    ("civic_gas_station_", NameKind("road", "給油所", speed=False)),  # #2111
    ("beach_", NameKind("road", "海水浴場の区画", speed=False)),  # #2219
    ("civic_koban$", NameKind("road", "交番", speed=False)),  # #2202
    ("civic_fire_tower_", NameKind("road", "火の見やぐら", speed=False)),  # #2265
    ("civic_garbage_", NameKind("road", "ごみの集積所", speed=False)),  # #2269
    ("civic_dam_", NameKind("road", "ダム", speed=False)),  # #2296
    ("civic_bon_yagura$", NameKind("road", "盆踊りのやぐら", speed=False)),  # #2285
    ("civic_fire_post_", NameKind("road", "消防団の詰所", speed=False)),  # #2270
    ("civic_hydro_", NameKind("road", "水力発電所", speed=False)),  # #2298
    ("civic_stall_", NameKind("road", "屋台", speed=False)),  # #2283
    ("cedar_", NameKind("rail", "杉林", speed=False)),  # 杉林（#1800）
    ("nature_yukigakoi_", NameKind("rail", "雪囲い", speed=False)),  # 雪囲い（#2188）
    ("nature_snow_pile_", NameKind("rail", "雪の山", speed=False)),  # 除雪の雪の山（#2188）
    ("nature_bench_tree_", NameKind("rail", "ベンチの木", speed=False)),  # ベンチを囲む大きな木（#2065）
    ("paddy", NameKind("rail", "田んぼ", speed=False)),  # 季節で替わる田んぼ（#1761）
    ("field_", NameKind("rail", "畑", speed=False)),  # 季節で替わる畑（#1786）
    ("tea_field$", NameKind("rail", "茶畑", speed=False)),  # 茶畑（#1786）
    ("quay_stop(_left|_right)?$", NameKind("canal", "岸壁の護岸（船の停留所）", speed=False, icon="quay_stop", mark="岸")),  # #1638
    ("quay_light_stop$", NameKind("canal", "灯つきの岸壁（船の停留所）", speed=False, icon="quay_stop", mark="灯")),  # #1659
    ("quay_cargo_stop$", NameKind("canal", "荷役の岸壁（船の停留所）", speed=False, icon="quay_stop", mark="荷")),  # #1691
    ("quay_boat_stop$", NameKind("canal", "漁船の着いた岸壁（船の停留所）", speed=False, icon="quay_stop", mark="船")),  # #1691
    ("quay_wall_stop(_left|_right)?$", NameKind("canal", "胸壁つきの岸壁（船の停留所）", speed=False, icon="quay_stop", mark="波")),  # #1646
    ("quay_", NameKind("canal", "岸壁の護岸", speed=False)),
    ("lighthouse_", NameKind("canal", "小さな灯台", speed=False)),  # #1646
    ("wave_stop", NameKind("canal", "消波ブロック（船の停留所）", speed=False, icon="quay_stop", mark="消")),  # #1650
    ("fishing_", NameKind("canal", "漁港の飾り", speed=False)),  # #1643
    ("ryokan_", NameKind("road", "旅館", speed=False)),  # 和風の旅館（#1508）
    ("shrine_", NameKind("road", "社殿", speed=False)),  # 山の小さな神社の社殿（#1510）
    ("temple_belfry$", NameKind("road", "鐘楼", speed=False)),  # 寺の鐘楼（#1719）
    ("temple_", NameKind("road", "本堂", speed=False)),  # 町の寺の本堂（#1716）
    ("machiya_", NameKind("road", "町家", speed=False)),  # 町家（#1718）
    ("dozo_", NameKind("road", "土蔵", speed=False)),  # 土蔵（#1788）
    ("town_machiya_", NameKind("road", "町家", speed=False)),  # 雁木の町家（#2173。描く側の名前も town_）
    ("town_slope_", NameKind("road", "坂の宅地の物", speed=False)),  # 掘り込み車庫と玄関階段（#2106）
    ("farmhouse_", NameKind("road", "母屋", speed=False)),  # 農家の母屋（#1789）
    ("shop_", NameKind("road", "店", speed=False)),  # 茶屋と土産物屋（#1718）
    ("chozuya_", NameKind("road", "手水舎", speed=False)),  # 手水舎（#1510）
    ("market_", NameKind("road", "荷さばき場", speed=False)),  # 漁港の荷さばき場（#1645）
    ("footbath_", NameKind("road", "足湯", speed=False)),  # 足湯（#1509）
    ("onsen_", NameKind("road", "温泉の物", speed=False)),  # 源泉のやぐら・湯けむり（#1509）
    ("power_66p$", NameKind("power", "送電線（鋼管柱）")),  # #1523。左上の数字は電圧（icon_info）
    ("power_275_bridge$", NameKind("power", "送電線の橋（長い径間）")),
    ("power_275_tunnel$", NameKind("power", "地中送電線の坑口")),
    ("power_275_under$", NameKind("power", "地中送電線の洞道")),
    ("power_substation_", NameKind("power", "変電設備", speed=False)),
    ("power_scenic_66_tower$", NameKind("power", "送電線の鉄塔（景観用）", speed=False, mark="66")),  # #1767
    ("power_scenic_275_tower$", NameKind("power", "送電線の鉄塔（景観用）", speed=False, mark="275")),
    ("power_scenic_275_high_tower$", NameKind("power", "送電線の鉄塔（景観用・高架越え用）", speed=False, mark="275")),
    ("power_scenic_66_lead$", NameKind("power", "送電線の引き込み（景観用）", speed=False, mark="66")),  # #1933
    ("power_scenic_275_lead$", NameKind("power", "送電線の引き込み（景観用）", speed=False, mark="275")),
    ("power_scenic_275_high_lead$", NameKind("power", "送電線の引き込み（景観用・高架越え用）", speed=False, mark="275")),
    ("power_scenic_275_high$", NameKind("power", "送電線（景観用・高架越え用）")),
    ("power_scenic_", NameKind("power", "送電線（景観用）")),
    ("power_", NameKind("power", "送電線")),
    ("viaduct_", NameKind("rail", "高架下の建物", speed=False)),  # 高架の下の店・改札口・駐輪場（#1183）
    ("deck_elevator_", NameKind("road", "歩行者デッキのエレベーター", speed=False)),  # デッキの隣に建てるエレベーター棟（#1453）
    # ロープウェイ（#1513）: 地の色はモノレール。駅と駅舎は下の行
    ("ropeway_cable$", NameKind("monorail", "ロープウェイの索")),
    ("ropeway_tower_", NameKind("monorail", "ロープウェイの支柱", speed=False, mark="柱")),
    ("ropeway_mast_", NameKind("monorail", "ロープウェイの支柱")),
    ("ropeway_rope$", NameKind("monorail", "ロープウェイの索（重ねる）", speed=False, mark="重")),
    ("ropeway_(tram|cabin)$", NameKind("monorail", "ロープウェイのゴンドラ")),
    ("ropeway_hall$", NameKind("monorail", "ロープウェイの駅舎", speed=False, icon="station", mark="舎")),
    ("ropeway_", NameKind("monorail", "ロープウェイの駅", speed=False, icon="station", mark="駅")),
    ("mark_", NameKind("tram", "路面表示", speed=False, icon="marking")),  # 左上の字は MARK_LABELS
    ("tram_platform_curve$", NameKind("tram", "{wt}の曲線のプラットホーム", speed=False, icon="platform", mark="曲")),  # #1092
    ("tram_platform$", NameKind("tram", "{wt}のプラットホーム", speed=False, icon="platform", mark="駅")),
    ("tram_catenary$", NameKind("tram", "路面軌道の架線")),  # #376。道具は線路の way-object の一覧に出る（本体が tram_track を track として読む）
    ("guideway_way$", NameKind("monorail", "新交通の軌道")),
    ("guideway_nopillar$", NameKind("monorail", "新交通の軌道（柱なし）")),
    ("guideway_ground$", NameKind("monorail", "新交通の地上の軌道")),  # #1954
    ("guideway_bridge$", NameKind("monorail", "新交通の橋")),
    ("guideway_tunnel$", NameKind("monorail", "新交通のトンネル")),
    ("guideway_car$", NameKind("monorail", "新交通の車両", speed=False)),
    ("guideway_station$", NameKind("monorail", "新交通の高架駅", speed=False, icon="platform", mark="駅")),
    ("guideway_signal$", NameKind("monorail", "新交通の信号機", speed=False, mark="信")),  # #1734
    ("guideway_footbridge$", NameKind("road", "新交通の駅の橋", speed=False, icon="guideway_footbridge", mark="橋")),  # #1766
    ("guideway_footbridge_stairs_(right|left)$", NameKind("canal", "新交通の駅の橋の階段", speed=False, icon="guideway_footbridge", mark="段")),  # #1766
    ("tram", NameKind("tram")),
    ("road_expressway", NameKind("expwy")),
    ("road_pole_", NameKind("road", "道路の電柱", mark="柱")),  # #662（電化はしない）
    ("road_stone_steps$", NameKind("road", "石段の路地", speed=False, icon="sidewalk", mark="段")),  # #2099
    ("road_", NameKind("road")),
    # モノレールの電化（#116）。見た目が合うのは、それぞれの方式の way の上
    ("monorail_suspended_pillar$", NameKind("monorail", "懸垂式モノレールの柱（坂用）", mark="柱")),
    ("monorail_suspended_power_pillar$", NameKind("monorail", "モノレールの電化と柱（懸垂式の坂用）", mark="柱")),
    ("monorail_suspended_power$", NameKind("monorail", "モノレールの電化（懸垂式用）")),
    ("monorail_power$", NameKind("monorail", "モノレールの電化（跨座式用）")),
    # 跨座式と見分ける（#116）。way だけ（懸垂式のトンネル・車庫などは、下の monorail_ の行で obj から呼ぶ）
    ("monorail_suspended_(elev_)?(front|center|back)$", NameKind("monorail", "懸垂式モノレール")),
    ("monorail_", NameKind("monorail")),
    ("canal", NameKind("canal")),
    ("ravine_", NameKind("canal")),  # 谷川（#1512）。船の道なので運河と同じ地の色
    ("maglev_guide$", NameKind("maglev", "リニアのガイド（電化）")),  # 超電導のガイド（#371）
    ("maglev_tube_cover$", NameKind("maglev", "リニアのチューブ")),  # チューブ式のチューブ（#371）。電化しない
    ("maglev_", NameKind("maglev")),
    ("narrow_", NameKind("narrow")),
    # 橋脚: 高架属性の版（#661。下の段の高さに敷く）は「高」で、地上の橋脚の「脚」と分ける
    ("pier_rail.*_gate$", NameKind("rail", "線路の橋脚", speed=False, icon="pier", mark="門", elev=True)),
    ("pier_rail.*_elev$", NameKind("rail", "線路の橋脚", speed=False, icon="pier", mark="高", elev=True)),
    ("pier_rail", NameKind("rail", "線路の橋脚", speed=False, icon="pier", mark="脚", elev=True)),
    ("pier_road.*_gate$", NameKind("road", "道路の橋脚", speed=False, icon="pier", mark="門", elev=True)),
    ("pier_road.*_elev$", NameKind("road", "道路の橋脚", speed=False, icon="pier", mark="高", elev=True)),
    ("pier_road", NameKind("road", "道路の橋脚", speed=False, icon="pier", mark="脚", elev=True)),
    # 空港の way（ADR 0025・#689・#829）: 大型の誘導路・路肩・曲がりの外側の路肩の端・エプロン。waytype は air。アイコンの地はマゼンタ。一覧の速度の欄は空ける
    ("taxiway_", NameKind("air", "空港の道", speed=False, mark="空")),
    ("heliport", NameKind("air", "ヘリポート", speed=False, icon="heliport", mark="駅")),  # #1858
    ("ground_[a-z]+_stop$", NameKind("air", "空港の作業車", speed=False, icon="ground_vehicle", mark="駅")),  # 停留所の版（#1795）
    ("ground_", NameKind("air", "空港の作業車", speed=False, icon="ground_vehicle")),  # #1693
    ("fire_station$", NameKind("air", "空港の建物", speed=False)),  # #1693
    ("civic_airport_fuel_farm$", NameKind("air", "空港の建物", speed=False)),  # #2022
    ("apron_light$", NameKind("air", "駐機場の照明塔", speed=False, mark="灯")),  # #1694
    ("apron_lane$", NameKind("air", "駐機場の地面の表示", speed=False, mark="通")),  # #2007
    ("apron_lane_cross$", NameKind("air", "駐機場の地面の表示", speed=False, mark="横")),  # #2007
    ("apron_spot_11$", NameKind("air", "駐機場の地面の表示", speed=False, mark="11")),  # #2007
    ("apron_spot_12$", NameKind("air", "駐機場の地面の表示", speed=False, mark="12")),  # #2007
    ("apron_spot_13$", NameKind("air", "駐機場の地面の表示", speed=False, mark="13")),  # #2007
    ("apron", NameKind("air", "空港の道", speed=False, mark="空")),  # エプロン 2 種（#829）
    ("runway_overrun", NameKind("air", "空港の建物", speed=False, icon="airport_overrun")),  # 滑走路の端の建物 2 種（#831）
    ("runway_approach_lights", NameKind("air", "空港の建物", speed=False, icon="airport_lights")),
    ("runway_", NameKind("air", "空港の道", speed=False, mark="空")),  # 大型の滑走路と滑走路の路肩 4 種（#830）
    # 大型の駐機場と 3×3 の格納庫（#1046）。格納庫は建物も車庫も 3×3 を組んだ全体のアイコン（icons.py の hangar_picture）。車庫は左上に「庫」
    # 駅前ロータリーの停留所（#1181）
    ("stop_rotary_bus$", NameKind("road", "停留所", speed=False, icon="rotary_stop", mark="バ")),
    ("stop_rotary_taxi$", NameKind("road", "停留所", speed=False, icon="rotary_stop", mark="タ")),
    # 屋根つきのバス停・タクシー乗り場（#1454）
    ("stop_shelter_[a-z]+_bus$", NameKind("road", "停留所", speed=False, icon="shelter_stop", mark="バ")),
    ("stop_shelter_[a-z]+_taxi$", NameKind("road", "停留所", speed=False, icon="shelter_stop", mark="タ")),
    ("civic_airport_fence_", NameKind("air", "空港の外周の柵", speed=False)),  # #2083
    ("civic_airport_windsock$", NameKind("air", "空港の吹き流し", speed=False)),  # #2092
    ("civic_riverside_ground", NameKind("road", "河川敷のグラウンド", speed=False)),  # #2251
    ("civic_backstop$", NameKind("road", "バックネット", speed=False)),  # #2251
    ("civic_soccer_goal$", NameKind("road", "サッカーゴール", speed=False)),  # #2262
    ("civic_sports_tent$", NameKind("road", "運動場のテント", speed=False)),  # #2262
    ("civic_rail_material_", NameKind("rail", "鉄道の資材置き場", speed=False)),  # #2123
    ("civic_worksite_spoil$", NameKind("road", "工事現場の土砂の山", speed=False)),  # #2153
    ("civic_worksite_office$", NameKind("road", "工事現場の事務所", speed=False)),  # #2153
    ("civic_worksite_", NameKind("road", "工事現場の重機", speed=False)),  # #2152
    ("civic_rail_signal_box$", NameKind("rail", "鉄道の信号扱所", speed=False)),  # #2124
    ("airport_curbside_stop$", NameKind("road", "停留所", speed=False, icon="shelter_stop", mark="空")),  # 空港の車寄せ（#2009）
    ("air_stop_large$", NameKind("air", "空港の駅", speed=False, icon="airport_stand")),
    ("air_stop_large_diagonal$", NameKind("air", "空港の駅", speed=False, icon="airport_stand", mark="斜")),  # #1935
    ("air_stop_large_bridge$", NameKind("air", "空港の駅", speed=False, icon="airport_stand", mark="橋")),  # #1692
    ("air_stop_large_bridge_right$", NameKind("air", "空港の駅", speed=False, icon="airport_stand", mark="右")),  # #1783
    ("air_stop_large_bridge_left$", NameKind("air", "空港の駅", speed=False, icon="airport_stand", mark="左")),
    # 地方空港の建物（#1692）。左上の字で見分ける
    ("airport_terminal_main$", NameKind("air", "空港の建物", speed=False, icon="station", mark="本")),
    ("airport_terminal_annex$", NameKind("air", "空港の建物", speed=False, icon="station", mark="別")),
    ("airport_terminal_annex_solar$", NameKind("air", "空港の建物", speed=False, icon="station", mark="陽")),
    ("airport_terminal_deck$", NameKind("air", "空港の建物", speed=False, icon="station", mark="展")),
    ("airport_terminal_corner$", NameKind("air", "空港の建物", speed=False, icon="station", mark="角")),
    ("airport_terminal_corridor$", NameKind("air", "空港の建物", speed=False, icon="station", mark="廊")),
    ("airport_concourse$", NameKind("air", "空港の建物", speed=False, icon="station", mark="直")),  # #1768
    ("airport_concourse_end$", NameKind("air", "空港の建物", speed=False, icon="station", mark="突")),
    ("airport_concourse_t$", NameKind("air", "空港の建物", speed=False, icon="station", mark="丁")),
    ("airport_concourse_corner$", NameKind("air", "空港の建物", speed=False, icon="station", mark="曲")),
    ("airport_concourse_diagonal$", NameKind("air", "空港の建物", speed=False, icon="station", mark="斜")),
    ("airport_concourse_diagonal_fill$", NameKind("air", "空港の建物", speed=False, icon="station", mark="隅")),
    ("airport_concourse_diagonal_fill_bridge$", NameKind("air", "空港の建物", speed=False, icon="station", mark="橋")),  # #1935
    ("airport_concourse_diagonal_joint$", NameKind("air", "空港の建物", speed=False, icon="station", mark="右")),
    ("airport_concourse_diagonal_joint_left$", NameKind("air", "空港の建物", speed=False, icon="station", mark="左")),
    ("airport_concourse_diagonal_end$", NameKind("air", "空港の建物", speed=False, icon="station", mark="先")),
    ("airport_terminal_hall$", NameKind("air", "空港の建物", speed=False, icon="station", mark="中")),
    ("control_tower$", NameKind("air", "空港の建物", speed=False, icon="station", mark="塔")),
    ("control_tower_tall$", NameKind("air", "空港の建物", speed=False, icon="station", mark="高")),
    ("airport_cargo_shed$", NameKind("air", "空港の建物", speed=False, icon="station", mark="荷")),  # #2020
    ("airport_lounge$", NameKind("air", "空港の建物", speed=False, icon="station", mark="待")),
    ("airport_lounge_stop$", NameKind("air", "空港の建物", speed=False, icon="station", mark="駅")),  # #1795
    ("airport_lounge_stop_right$", NameKind("air", "空港の建物", speed=False, icon="station", mark="右")),  # #1934
    ("airport_lounge_stop_left$", NameKind("air", "空港の建物", speed=False, icon="station", mark="左")),
    ("hangar_3x3_bay$", NameKind("air", "空港の車庫", speed=False, icon="airport_hangar", mark="庫")),  # アイコンは建物と同じ 3×3 の全体（icons.py）
    ("hangar_3x3$", NameKind("air", "空港の建物", speed=False, icon="airport_hangar")),
    # 料金所（ADR 0026・#690）: 道路の停留所の作りの建物。アイコンは道路の色で、左上は「料」。一覧の速度の欄は空ける
    ("tollgate_", NameKind("road", "料金所", speed=False, icon="tollgate", mark="料")),
    ("sidewalk_pole_", NameKind("road", "電柱", speed=False, mark="柱")),  # 歩道の電柱（#120）
    ("sidewalk_hedge_", NameKind("road", "歩道の生け垣", speed=False, mark="緑")),  # #693
    ("sidewalk_flowers_", NameKind("road", "歩道の草花", speed=False, mark="緑")),  # #1463
    ("sidewalk_tree_", NameKind("road", "歩道の街路樹", speed=False, mark="緑")),  # #825（生け垣と同じ「緑」）
    ("sidewalk_light_.*_road$", NameKind("road", "歩道の街灯（道路用）", speed=False, mark="灯")),  # #1182
    ("sidewalk_light_", NameKind("road", "歩道の街灯", speed=False, mark="灯")),  # #1182
    ("sidewalk_lantern_", NameKind("road", "歩道の石灯籠", speed=False, mark="灯")),  # #1506
    ("sidewalk_weeds_", NameKind("road", "草の生えた歩道", speed=False, icon="sidewalk", mark="草")),  # #1517（右下の少・多は icon_info.py）
    ("sidewalk_bridge_suspension$", NameKind("road", "歩行者の吊り橋", speed=False)),  # #1514
    ("sidewalk_bridge_stairs$", NameKind("road", "歩道橋（階段）", speed=False)),  # #1596
    ("sidewalk_bridge_.*_road$", NameKind("road", "道路用の温泉街の橋", speed=False, icon="sidewalk", mark="橋", elev=True)),  # #1505
    ("sidewalk_bridge_", NameKind("road", "温泉街の橋", speed=False, icon="sidewalk", mark="橋", elev=True)),
    ("sidewalk_beach$", NameKind("road", "歩道", speed=False, icon="sidewalk", mark="砂")),  # #2218
    ("sidewalk_beach_wave$", NameKind("road", "歩道", speed=False, icon="sidewalk", mark="波")),
    ("sidewalk_beach_corner$", NameKind("road", "地面の置物（海岸の角）", speed=False)),  # #2218。シートの名前
    ("sidewalk(_[a-z]+)?_road$", NameKind("road", "道路用の歩道", speed=False, icon="sidewalk", mark="歩")),  # #1180
    ("sidewalk_elev$", NameKind("road", "歩道", speed=False, icon="sidewalk", mark="歩", elev=True)),
    ("sidewalk", NameKind("road", "歩道", speed=False, icon="sidewalk", mark="歩")),
    ("snow_fence$", NameKind("road", "防雪柵", speed=False, icon="snow_fence", mark="雪")),  # #2174
    ("ball_net$", NameKind("road", "防球ネット", speed=False, icon="ball_net", mark="網")),  # #2256
    ("wall_sidewalk_chochin_", NameKind("road", "祭りの提灯の列", speed=False, mark="祭")),  # #2282
    ("wall_sidewalk_.*_pole", NameKind("road", "柵つきの電柱", speed=False, mark="柱")),  # #120
    ("wall_sidewalk_", NameKind("road", "歩道の柵", speed=False)),
    ("wall_road_clear$", NameKind("road", "{wt}の壁", icon="floor", mark="透")),  # 絵の無い道路の壁（#706）: 絵は置かない
    ("wall_road_median_hedge_light$", NameKind("road", "中央分離帯の生け垣と街灯", mark="垣")),  # #1143
    ("wall_road_.*_divider_light$", NameKind("road", "中央分離帯と街灯", mark="分")),  # #1143
    ("wall_road_.*_planter_light$", NameKind("road", "中央分離帯の植栽と街灯", mark="緑")),  # #1143
    ("wall_road_median_hedge$", NameKind("road", "中央分離帯の生け垣", mark="垣")),  # #1091
    ("wall_road_.*_divider$", NameKind("road", "中央分離帯", mark="分")),  # #118
    ("wall_road_.*_planter$", NameKind("road", "中央分離帯の植栽", mark="緑")),  # #693
    ("wall_road_lane_", NameKind("road", "1 車線の{wt}の壁", mark="1")),  # 見た目だけ 1 車線の道路の壁（#1089）
    ("wall_road_hoarding_", NameKind("road", "工事の仮囲い", mark="囲")),  # #2143
    ("wall_road_snow_pole$", NameKind("road", "スノーポール", speed=False, mark="雪")),  # #2175
    ("wall_road_suzuran_lamp$", NameKind("road", "すずらん灯", speed=False, mark="灯")),  # #2199
    ("wall_road_shotengai_gate$", NameKind("road", "商店街の門", speed=False, mark="門")),  # #2200
    ("wall_road_guardrail_", NameKind("road", "ガードレール", mark="柵")),  # #1511
    ("wall_road_rockfall_guardrail_", NameKind("road", "落石防護柵とガードレール", mark="落柵")),  # #1511
    ("wall_road_rockfall_", NameKind("road", "落石防護柵", mark="落")),  # #1511
    ("wall_road_", NameKind("road", "{wt}の壁")),
    ("wall_rail_hoarding_", NameKind("rail", "線路の工事の仮囲い", mark="囲")),  # #2143
    ("wall_rail_truss_catenary$", NameKind("rail", "鉄橋の架線", mark="橋")),  # #1329
    ("wall_rail_pole_", NameKind("rail", "線路の架線柱", mark="柱")),  # #1499
    ("wall_rail_woodpole_", NameKind("rail", "線路の架線の木柱", mark="木")),  # #1535
    ("wall_rail_gate_", NameKind("rail", "線路の架線柱（門型）", mark="門")),  # #1499
    ("wall_rail_wire_", NameKind("rail", "線路の架線（柱なし）", mark="線")),  # #1499
    ("wall_rail_", NameKind("rail", "{wt}の壁")),
    # トンネルの内壁（#688）: 左上に「開」（開削）・「盾」（シールド）
    ("tunnel_box_rail", NameKind("rail", "{wt}のトンネルの内壁", mark="開")),
    ("tunnel_box_road", NameKind("road", "{wt}のトンネルの内壁", mark="開")),
    ("tunnel_shield_rail", NameKind("rail", "{wt}のトンネルの内壁", mark="盾")),
    ("tunnel_shield_road", NameKind("road", "{wt}のトンネルの内壁", mark="盾")),
    # 転車台・遷車台（#314）: 道路の way だが線路の色。速さ 65535 は自動で選ばれないための値なので、速度は出さない
    ("rail_turntable(_|$)", NameKind("rail", "転車台・遷車台", speed=False, icon="turntable", mark="転")),
    # プラットホーム（#691）: 乗客の駅の建物。アイコンは線路の色で、左上に「駅」（操車場の「操」と見分ける）。速度は出さない
    ("rail_platform_canopy$", NameKind("rail", "{wt}の上屋つきのプラットホーム", speed=False, icon="platform", mark="屋")),  # #1330
    ("rail_platform_canopy_(folded|skylight)$", NameKind("rail", "{wt}の上屋つきのプラットホーム", speed=False, icon="platform", mark="屋")),  # #1451
    ("rail_platform_stairs_(folded|skylight)$", NameKind("rail", "{wt}の階段のある上屋つきのプラットホーム", speed=False, icon="platform", mark="階")),  # #1452
    ("rail_platform_escalator_(folded|skylight)$", NameKind("rail", "{wt}のエスカレーターのある上屋つきのプラットホーム", speed=False, icon="platform", mark="エ")),  # #1452
    ("rail_station$", NameKind("rail", "{wt}の駅舎", speed=False, icon="station", mark="舎")),
    ("rail_station_(glass|vault|colonnade|block|slab|tower)$", NameKind("rail", "{wt}の駅の建物", speed=False, icon="station", mark="舎")),  # #1455・#1467
    ("rail_footbridge_reverse$", NameKind("rail", "{wt}の跨線橋つきのプラットホーム（逆向き）", speed=False, icon="footbridge", mark="跨")),  # #1379
    ("rail_footbridge$", NameKind("rail", "{wt}の跨線橋つきのプラットホーム", speed=False, icon="footbridge", mark="跨")),
    ("rail_platform$", NameKind("rail", "{wt}のプラットホーム", speed=False, icon="platform", mark="駅")),
    ("rail_ballast_double$", NameKind("rail", "{wt}（1 マス複線・OTRP 専用）")),  # #1103
    ("rail_", NameKind("rail")),
    ("sign_deck_lamp$", NameKind("road", "歩行者デッキの灯", speed=False, mark="灯")),  # #1453
    ("sign_phone_booth", NameKind("road", "電話ボックス", speed=False)),  # #2203
    ("sign_plaza_", NameKind("road", "歩道・広場の小物", speed=False)),  # 時計・ベンチ・案内板（#1456）
    ("sign_airport_gate$", NameKind("road", "空港の門", speed=False, mark="空")),  # #2090
    ("sign_worksite_barrier$", NameKind("road", "工事の通行止めの柵", speed=False, mark="工")),  # #2155
    ("civic_airport_guardhouse$", NameKind("air", "空港の守衛所", speed=False)),  # #2090
    ("sign_gate_", NameKind("road", "楼門の標識", speed=False, mark="門")),  # #1822
    ("sign_torii_", NameKind("road", "鳥居の標識", speed=False, mark="鳥")),  # #1595
    ("sign_nobori$", NameKind("road", "祭りののぼり旗", speed=False, mark="祭")),  # #2284
    ("sign_", NameKind("road")),  # 道路標識（#122）
    # 踏切（#111・#117・#663）はアイコンを持たない
    ("crossing_", NameKind("road")),
))

# 名前順の最後に置くために PREFIX で始まらない物（#2218）
NAME_KINDS += ((re.compile(BEACH_CORNER_NAME + "$"), NameKind("road", "地面の置物（海岸の角）", speed=False)),)


def name_kind(name):
    """物の名前 → NameKind。表に無い名前は ValueError"""
    drawn = landmark_names.drawn_name(name)  # 表は描く側の名前で書く（#1823）
    for pattern, kind in NAME_KINDS:
        if pattern.match(drawn):
            return kind
    raise ValueError(f"{name}: 名前の種類が分からない。blender/catalog.py の NAME_KINDS に足す")


def _src_names(ext):
    """pak128 の src/ にある、拡張子 ext のファイルの名前（拡張子なし）。src/ は blender/ の隣"""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "src")
    return sorted(os.path.splitext(_f)[0] for _f in os.listdir(src) if _f.endswith(ext) and _f.startswith(PREFIX))


# render.py の描く対象（SHEETS のキー）でない絵: 壁の単独の名前（基盤の版を描くと一緒に書かれる）
WALL_SINGLES = tuple(wall_rail(_v, _old) for _old in (False, True) for _v in VARIANTS)
# pak128 の絵（src/<名前>.png）がある描く対象。並びは名前順。render_after.py がアイコンの描く順を引く
PICTURED_TARGETS = tuple(_n for _n in _src_names(".png") if _n not in WALL_SINGLES)
# 踏切のシート（道路の種類ごとと、線路で共通の水路のもの、狭軌 × 線路で共通のもの）。dat を持たず、踏切の dat が指す
CROSSING_SHEETS = (tuple(crossing_sheet(_r) for _r in ROADS) + tuple(canal_crossing_sheet(_w) for _w in CANAL_ROADS)
                   + (CANAL_CROSSING_RAIL_SHEET, CANAL_CROSSING_NARROW_RAIL_SHEET) + tuple(DITCH_CROSSINGS) + tuple(NARROW_DITCH_CROSSINGS) + tuple(FOOT_CANAL_CROSSINGS) + tuple(LANE_CANAL_CROSSINGS) + tuple(crossing_sheet(_r) for _r in STREET_ROADS)
                   + tuple(narrow_crossing_sheet(_r) for _r in ROADS + STREET_ROADS) + (NARROW_CROSSING_RAIL_SHEET,)
                   + (crossing_sheet(SIDEWALK_CROSSING_ROAD), narrow_crossing_sheet(SIDEWALK_CROSSING_ROAD)))
