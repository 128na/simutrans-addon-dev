"""Blender から Simutrans 用のタイル画像シートを作る共通の道具（blender-poc と AMI が使う）。

アドオンのディレクトリで、そのアドオンの入口（`blender/render.py`）を Blender で動かす。入口はこのパッケージを import し、
アドオンごとの設定（`TRACK_PROFILES`・`ROAD_PROFILES` への登録、シート名と描く関数の対応）を渡して `run_targets` を呼ぶ。
設定の分け方は tools/README.md を参照。

モジュール（import の向きは下から上へ。逆はしない。track_parts は wall_parts・catenary_parts も import する）:
    core         設定値・シーン・材質・形の部品・基準面と部品の型
    track_parts  線路の部品（道床・まくらぎ・レール・車止め・汚れ）
    slab_parts   スラブ軌道の部品（コンクリート道床・てん充層・スラブ・突起・締結装置。track_parts を import する）
    tram_parts   路面軌道の部品（コンクリートの床・縁の帯・レールの頭・溝・さび。track_parts を import する）
    monorail_parts 跨座式・懸垂式モノレールの部品（軌道桁と、柱・腕。track_parts を import する）
    maglev_parts リニアの部品（超電導の床・ガイド、常電導の T 字の桁、チューブ式の床とチューブの骨組み。monorail_parts を import する）
    endstop_parts モノレール・リニアの行き止まりの車止め（track_parts・maglev_parts を import する）
    wall_parts   壁・基盤・橋・高架の橋脚（線路と道路で共通）
    catenary_parts 架線（柱・梁・吊り金具・トロリ線。線路の壁の way-object の電化の版）
    road_parts   道路の部品（路面・縁石・歩道・白線・車線・汚れ・雪）
    road_ex      道路の分岐の追加画像（ex 画像）の白線と轍の経路（sheetlib の road_sheet が使う）
    assemble     部品を経路ごとに組み立てる
    cells        セルの描画・特殊色・シート化
    sheetlib     シートの組み立て（線路・道路・トンネル・アイコン）と run_targets
    sidewalk     歩道の way（地上・高架）と歩道の柵・電柱の way-object のシート（sheetlib の render_icon を使う）
    roadpole     道路の片側の電柱の way-object のシート（sidewalk の電柱の部品を路面に下ろす。名前が road_pole・ROAD_POLE で始まるものだけを出す）
    crossing     踏切（線路 × 道路）のシート（道路の way のシートのセルを下地に写す）
    canal_crossing 水路の踏切（線路・道路 × 運河。跳ね橋）のシート（運河・道路の way のシートのセルを下地に写す。名前が canal_crossing で始まるものだけを出す）
    canal        運河の way のシート（水面・護岸・笠石。sheetlib の render_icon を使う。名前が canal・CANAL で始まるものだけを出す）
    depot        車庫（building の depot）など 1 タイルの建物のシート（4 方向 × 奥・手前 × 夏・雪）
    yard         操車場（building の stop。線路の脇の構内通路）のシート（8 layout × 夏・雪。depot の描き方を使う）
    turntable    転車台・遷車台の way（道路の waytype。つながりの無い 1 タイルが転車台、直線が遷車台）のシート（名前が turntable で始まるものだけを出す）
    marking      多車線と交差点の路面表示の way のシート（道路に重ねる白線と路面。名前が marking・MARKING で始まるものだけを出す）
    tollgate     料金所（building の type=stop・waytype=road）のシート（2 layout × 夏・雪 × 奥・手前。名前が tollgate・TOLLGATE で始まるものだけを出す）
    rail_platform プラットホーム（building の stop。OTRP の斜め・坂に建つ 112 layout × 夏・雪。depot の描き方を使う。名前が platform・PLATFORM で始まるものだけを出す）
    roadsign     道路標識（roadsign）のシート（柱と板を立体で描く。板は roadsign3d.py）
                 信号機（trafficlight_sheet。柱・腕・灯器・歩行者用を立体で描く。trafficlight3d.py。#824）
    embankment_building 盛土の建物の版のシート（盛土の way の形を使う。名前が embankment_building・EMBANKMENT_BUILDING で始まるものだけを出す）
    stayed       斜張橋に見せる補助の way のシート（高架の本線の脇に敷く主塔・ケーブル・桁。名前が stayed・STAYED で始まるものだけを出す）

アドオンの入口と判定の道具からは `import sheetlib as R` で、どのモジュールの名前も `R.名前` で引ける（下で全部をここに出す）。
"""
from . import core, wall_parts, catenary_parts, track_parts, slab_parts, tram_parts, monorail_parts, maglev_parts, endstop_parts, road_parts, assemble, cells
from . import sheetlib as _sheets
from . import sidewalk
from . import crossing
from . import depot
from . import yard
from . import turntable
from . import canal
from . import canal_crossing
from . import roadsign
from . import marking
from . import embankment_building
from . import stayed
from . import roadpole
from . import airport
from . import tollgate
from . import rail_platform

for _m in (core, track_parts, slab_parts, tram_parts, monorail_parts, maglev_parts, endstop_parts, wall_parts, catenary_parts, road_parts, assemble, cells, _sheets, sidewalk, crossing, depot, yard, roadsign):
    globals().update({_k: _v for _k, _v in vars(_m).items() if not _k.startswith("__")})
# 運河は、ほかのモジュールと同じ名前の _jobs・_own などを持つので、名前が canal・CANAL で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(canal).items() if _k.lower().startswith("canal")})
# 水路の踏切も、crossing と同じ名前の部品を持つので、名前が canal_crossing で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(canal_crossing).items() if _k.lower().startswith("canal_crossing")})
# 転車台・遷車台も同じく、名前が turntable・TURNTABLE で始まるものだけを出す（_own・_build などの名前がぶつかる）
globals().update({_k: _v for _k, _v in vars(turntable).items() if _k.lower().startswith("turntable")})
# 路面表示も同じく、名前が marking・MARKING で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(marking).items() if _k.lower().startswith("marking")})
# 盛土の建物の版
globals().update({_k: _v for _k, _v in vars(embankment_building).items() if _k.lower().startswith("embankment_building")})
# 斜張橋に見せる way
globals().update({_k: _v for _k, _v in vars(stayed).items() if _k.lower().startswith("stayed")})
# 道路の電柱は、sidewalk と同じ名前の部品を持つので、名前が road_pole で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(roadpole).items() if _k.lower().startswith("road_pole")})
# 空港の way（誘導路・路肩）は、cells などと同じ名前の部品（_jobs・_own・_build）を持つので、名前が airport・AIRPORT で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(airport).items() if _k.lower().startswith("airport")})
# 料金所（停留所の作り）は、cells などと同じ名前の部品（C・build・mat など）を持つので、名前が tollgate・TOLLGATE で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(tollgate).items() if _k.lower().startswith("tollgate")})
# プラットホーム（#691）も、名前が platform・PLATFORM で始まるものだけを出す（モジュール名を platform にしないのは、sheetlib のフォルダを sys.path に入れるテスト（addons/ami/tests/test_marking_turn.py）で標準ライブラリの platform を隠すため）
globals().update({_k: _v for _k, _v in vars(rail_platform).items() if _k.lower().startswith("platform")})
