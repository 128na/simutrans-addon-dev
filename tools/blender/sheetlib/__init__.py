"""Blender から Simutrans 用のタイル画像シートを作る共通の道具（blender-poc と AMI が使う）。

アドオンのディレクトリで、そのアドオンの入口（`blender/render.py`）を Blender で動かす。入口はこのパッケージを import し、
アドオンごとの設定（`TRACK_PROFILES`・`ROAD_PROFILES` への登録、シート名と描く関数の対応）を渡して `run_targets` を呼ぶ。
設定の分け方は tools/README.md を参照。

モジュール（import の向きは下から上へ。逆はしない。関数の中の import は別）:
    layout_colors レイアウト検証用モード（SHEET_LAYOUT=1）の部品ごとの色
    core         設定値・シーン・材質・形の部品・基準面と部品の型
    elev_looks   高架の側面の段と橋脚の影（#1328。`from sheetlib import elev_looks` で引く。concrete_parts・core を import する）
    wall_parts   壁・基盤・橋・高架の橋脚（線路と道路で共通）
    concrete_parts コンクリートの構造物の材質と部品（型枠・笠石・草・雪・桁の色、坑口の笠石と縁、橋脚の形。`from sheetlib import concrete_parts` で引く。#1215）
    bridge_parts 橋の鋼の桁・端の台の桁座・柱の太さ（描き分けの bridge_dress。`from sheetlib import bridge_parts` で引く。#1220）
    through_bridge 下路トラスの橋（奥と手前の主構・開いた床）と、橋の中間の架線。`from sheetlib import through_bridge` で引く。#1329
    catenary_parts 架線（柱・梁・吊り金具・トロリ線。線路の壁の way-object の電化の版）
    catenary_ground 壁の無い地上の線路の、柱つきの架線（片持ち・門型）の部品。`from sheetlib import catenary_ground` で引く。#1499
    track_parts  線路の部品（道床・まくらぎ・レール・車止め・汚れ）
    slab_parts   スラブ軌道の部品（コンクリート道床・てん充層・スラブ・突起・締結装置。track_parts を import する）
    tram_parts   路面軌道の部品（コンクリートの床・縁の帯・レールの頭・溝・さび。track_parts を import する）
    monorail_parts 跨座式・懸垂式モノレールの部品（軌道桁と、柱・腕。wall_parts・track_parts を import する）
    maglev_parts リニアの部品（超電導の床・ガイド、常電導の T 字の桁、チューブ式の床とチューブの骨組み。monorail_parts を import する）
    endstop_parts モノレール・リニアの行き止まりの車止め（track_parts を import する）
    vegetation   歩道・中央分離帯の植生（街路樹・低木・生け垣）の部品（road_parts・sidewalk が使う）
    deck_track   桁・床の板の上に載せる線路（まくらぎとレール）の部品（turntable・canal_crossing が使う）
    road_parts   道路の部品（路面・縁石・歩道・白線・車線・汚れ・雪）
    road_ex      道路の分岐の追加画像（ex 画像）の白線と轍の経路（sheetlib の road_sheet が使う）
    assemble     部品を経路ごとに組み立てる
    cells        セルの描画・特殊色・シート化
    sheetlib     シートの組み立て（線路・道路・トンネル・アイコン）と run_targets
    sidewalk     歩道の way（地上・高架）と歩道の柵・電柱の way-object のシート（sheetlib の render_icon を使う）
    roadpole     道路の片側の電柱の way-object のシート（sidewalk の電柱の部品を路面に下ろす。名前が road_pole・ROAD_POLE で始まるものだけを出す）
    crossing     踏切（線路 × 道路）のシート（道路の way のシートのセルを下地に写す）
    narrow_road  細い田舎道（舗装の里道・土の道）のシート（生活道路のシートの形を下地に塗る。numpy だけで、使う所が読み込む。#1331）
    construction_road 造成中の道路（均した土の路床）のシート（narrow_road の形の塗り方を使う。numpy だけで、使う所が読み込む。#2141）
    canal        運河の way のシート（水面・護岸・笠石。sheetlib の render_icon を使う。名前が canal・CANAL で始まるものだけを出す）
    canal_crossing 水路の踏切（線路・道路 × 運河。跳ね橋）のシート（運河・道路の way のシートのセルを下地に写す。名前が canal_crossing で始まるものだけを出す）
    depot        車庫（building の depot）など 1 タイルの建物のシートで共通に使う寸法・床の塗り方・描く口
    depot_model  車庫を種類ごとの立体で描くシート（AMI。#1231。入れ物と描く流れ。depot の寸法・床の塗り方を使う。名前が depot_model で始まるものだけを出す）
    depot_kinds  車庫 7 種の形（depot_model が使う）
    yard         操車場（building の stop。線路の脇の構内通路）のシート（8 layout × 夏・雪。depot の描き方を使う）
    turntable    転車台・遷車台の way（道路の waytype。つながりの無い 1 タイルが転車台、直線が遷車台）のシート（名前が turntable で始まるものだけを出す）
    marking_turn 十字の中心の印「右左折の方向」の形（bpy を使わない。marking が板にする）
    marking      多車線と交差点の路面表示の way のシート（道路に重ねる白線と路面。名前が marking・MARKING で始まるものだけを出す）
    rotary_stop  駅前ロータリーの停留所（building の type=stop・waytype=road）の停車枠のシート（名前が rotary_stop・ROTARY_STOP で始まるものだけを出す）
    shelter_stop 屋根つきのバス停・タクシー乗り場（building の type=stop・waytype=road）のシート（2 向き × 奥・手前の側 × 夏・雪。名前が shelter_stop・SHELTER_STOP で始まるものだけを出す）
    airport_curbside 大型空港の中央棟の前の道に置く車寄せの停留所（building の type=stop・waytype=road）のシート（端の形 × 2 向き × 奥・手前の側 × 夏・雪。名前が airport_curbside・AIRPORT_CURBSIDE で始まるものだけを出す）
    viaduct     高架の下に建てる小さい建物（店・改札口・駐輪場。#1183。viaduct_sheet だけを出す）
    tile_paving  高架下・エレベーター棟・駅舎の地面の舗装を、歩道の升の画素にする共通の処理（#1597）
    elevator     歩行者デッキのエレベーター棟（ガラス・灰色の壁。#1453。deck_elevator_sheet だけを出す）
    riverbed     河原の建物（葦原・丸石の河原・草むら。#1332。riverbed_sheet だけを出す）
    parking      送迎の駐車場とタクシー待機場（アスファルトの枠・車・奥の縁の生け垣。#1457。parking_sheet だけを出す）
    parking_tower 自走式の立体駐車場（鉄骨 2×1・RC 造 2×2。parking の車と材質を使う。#2097。parking_tower_sheet だけを出す）
    parking_truck 大型車の駐車場（1 マスに 3 台の枠・トラック・照明の柱。parking の生け垣と舗装を使う。#2109。parking_truck_sheet だけを出す）
    greenery     公園や広場の植え込み（草花・つつじ・丸刈りと下草。5 季節。riverbed の部品を使う。#1461。greenery_sheet だけを出す）
    flowerstrip  歩道の草花の帯の way-object（低い縁石の花壇。sidewalk の生け垣と同じ並び、greenery の花。#1463。sidewalk_flower_sheet だけを出す）
    stone_alley  幅の狭い石段の路地の way（道路の属性。並びは歩道のシートと同じ。#2099。stone_alley_sheet だけを出す）
    stone_bridge_crossing 運河を渡る低い桁橋の踏切（石段の路地・歩道・土の道・里道。桁は動かない。#2126・#2136。stone_bridge_crossing_sheet だけを出す）
    grove        郊外の広い公園の木立（雑木と下草。5 季節。greenery の部品を使う。#1462。grove_sheet だけを出す）
    playground   児童遊園（すべり台・ブランコ・砂場。1×1 の建物、植え込みと同じ並び。#2067。playground_sheet だけを出す）
    ravine_parts 谷川の滝と岩場の部品（岩・落ちる水・泡・低木・松。低木と松は grove の作りを使う。ravine が使う。#1512）
    ravine       谷川の滝の way と岩の建物（canal の水面・持ち分を使う。#1512。ravine_sheet・rock_sheet だけを出す）
    ditch        細い用水路の way と暗渠の踏切（numpy で画素を計算する。#1802。名前が ditch_ で始まり _sheet で終わるものだけを出す）
    tollgate     料金所（building の type=stop・waytype=road）のシート（2 layout × 夏・雪 × 奥・手前。名前が tollgate・TOLLGATE で始まるものだけを出す）
    rail_platform プラットホーム（building の stop。OTRP の斜め・坂に建つ 112 layout × 夏・雪。depot の描き方を使う。名前が platform・PLATFORM で始まるものだけを出す）
    tram_platform 路面電車の低床ホーム（rail_platform の描き方を寸法と曲線の形だけ変えて使う。名前が tram_platform で始まるものだけを出す）
    station_parts 駅の上屋・駅舎・跨線橋（#1330）で共通の色と材質（`from sheetlib import station_parts` で引く）
    station_canopy 上屋つきのホーム（building の stop。低いホームと同じ 112 layout × 夏・雪。rail_platform の床を使う。station_canopy_sheet だけを出す）
    station_canopy_city 都市型の上屋 2 物（#1451）の屋根・柱・灯り。station_canopy の描き方を使う。station_canopy_city_sheet だけを出す
    station_canopy_stairs 都市型の上屋つきのホームの床の開口と、階段・エスカレーター（#1452。平地の直線だけ）。station_canopy_city の屋根を使う。station_canopy_stairs_sheet だけを出す
    station_house 木造の駅舎（building の extension。4 向き × 夏・雪。station_house_sheet だけを出す）
    station_building 都市の駅の建物 3 種（building の extension。4 向き × 夏・雪と、足元の光。station_building_sheet だけを出す）
    station_building_large 大きい駅の建物 3 種（#1467。station_building の部品で 2×2・4×1・2×1 の 4〜6 階を作る。station_building_large_sheet だけを出す）
    station_bridge 跨線橋つきのホーム（building の stop。平地の直線 16 layout × 夏・雪 × 奥・手前。station_bridge_sheet だけを出す）
    footbridge_kind 跨線橋の配置と絵の形（橋だけ・折り返し・まっすぐ）の対応。bpy を使わないのでテストから読む
    roadsign     道路標識（roadsign）のシート（柱と板を立体で描く。板は roadsign3d.py）
                 信号機（trafficlight_sheet。柱・腕・灯器・歩行者用を立体で描く。trafficlight3d.py。#824）、
                 腕の長い信号機（trafficlight_mast_sheet。4・6 車線向け。#1144）
    roadsign3d   道路標識の板の立体（roadsign の roadsign_sheet が使う）
    trafficlight3d 道路の信号機の立体（roadsign の trafficlight_sheet・trafficlight_mast_sheet が使う）
    embankment_parts 盛土の way と建物で共通の、法枠の向き（align_lattice）と上の平らな面（paved_top）。road_parts を import する（#1352）
    embankment_building 盛土の建物の版のシート（盛土の way の形を使う。名前が embankment_building・EMBANKMENT_BUILDING で始まるものだけを出す）
    stayed       斜張橋に見せる補助の way のシート（高架の本線の脇に敷く主塔・ケーブル・桁。名前が stayed・STAYED で始まるものだけを出す）
    airport      空港の way（誘導路・路肩・滑走路・エプロン）と滑走路の端の建物のシート（名前が airport・AIRPORT で始まるものだけを出す）
    airport_large 大型の駐機場と 3×3 の格納庫（建物と口の升の車庫）のシート（airport の色の関数を読む。名前が airport で始まるものだけを出す）
    airport_terminal 地方空港の建物（旅客ターミナルの部品・管制塔 2 物・搭乗待合・貨物上屋）のシート（airport_terminal_sheet だけを出す）
    airport_concourse 大型空港の棟（両側が駐機場）と中央棟（airport_hall_sheet だけを出す。棟は airport_terminal_sheet が描く）
    airport_diagonal 大型空港の斜めの棟（airport_terminal_sheet が描く）
    airport_diagonal_stand 斜めの棟の脇の、曲がりの升の駐機場と、固定橋つきの隅の半分（#1935。airport_terminal_sheet もここの版を出し、固定橋の影を書き足す）

アドオンの入口と判定の道具からは `import sheetlib as R` で、下の `globals().update` で出している名前を `R.名前` で引ける
（出していないモジュールの名前は、使うモジュールが直に import する）。
モジュールを足したら上の一覧にも足す（tools/ci/test_doc_lists.py が突き合わせる）。
"""
from . import core, wall_parts, catenary_parts, track_parts, slab_parts, tram_parts, monorail_parts, maglev_parts, endstop_parts, road_parts, assemble, cells
from . import sheetlib as _sheets
from . import sidewalk
from . import crossing
from . import depot
from . import depot_model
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
from . import airport_large
from . import tollgate
from . import rail_platform
from . import tram_platform
from . import rotary_stop
from . import shelter_stop
from . import airport_curbside
from . import viaduct
from . import elevator
from . import riverbed
from . import parking
from . import parking_tower
from . import parking_truck
from . import greenery
from . import flowerstrip
from . import stone_alley
from . import stone_bridge_crossing
from . import grove
from . import playground
from . import ravine
from . import ditch
from . import station_canopy, station_canopy_city, station_canopy_stairs, station_house, station_bridge, station_building, station_building_large
from . import airport_terminal, airport_concourse, airport_diagonal, airport_diagonal_stand

for _m in (core, track_parts, slab_parts, tram_parts, monorail_parts, maglev_parts, endstop_parts, wall_parts, catenary_parts, road_parts, assemble, cells, _sheets, sidewalk, crossing, depot, yard, roadsign):
    globals().update({_k: _v for _k, _v in vars(_m).items() if not _k.startswith("__")})
# 種類ごとの立体の車庫（#1231）は、box・flat・Model などの短い名前を持つので、名前が depot_model で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(depot_model).items() if _k.lower().startswith("depot_model")})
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
# 大型の駐機場と 3×3 の格納庫（airport_large。#1079）も、名前が airport で始まるものだけを出す（airport_stand_sheet・airport_hangar_sheet・airport_hangar_bay_sheet）
globals().update({_k: _v for _k, _v in vars(airport_large).items() if _k.lower().startswith("airport")})
# 料金所（停留所の作り）は、cells などと同じ名前の部品（C・build・mat など）を持つので、名前が tollgate・TOLLGATE で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(tollgate).items() if _k.lower().startswith("tollgate")})
# プラットホーム（#691）も、名前が platform・PLATFORM で始まるものだけを出す（モジュール名を platform にしないのは、sheetlib のフォルダを sys.path に入れるテスト（addons/ami/tests/test_marking_turn.py）で標準ライブラリの platform を隠すため）
globals().update({_k: _v for _k, _v in vars(rail_platform).items() if _k.lower().startswith("platform")})
# 路面電車の低床ホーム（#1092）は、名前が tram_platform で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(tram_platform).items() if _k.lower().startswith("tram_platform")})
# 駅前ロータリーの停留所（#1181）も、名前が rotary_stop で始まるものだけを出す
globals().update({_k: _v for _k, _v in vars(rotary_stop).items() if _k.lower().startswith("rotary_stop")})
# 屋根つきのバス停・タクシー乗り場（#1454）も、名前が shelter_stop で始まるものだけを出す（Kit・GLOW などの名前がぶつかる）
globals().update({_k: _v for _k, _v in vars(shelter_stop).items() if _k.lower().startswith("shelter_stop")})
# 空港の車寄せの停留所（#2009）も同じ
globals().update({_k: _v for _k, _v in vars(airport_curbside).items() if _k.lower().startswith("airport_curbside")})
# 高架の下の建物（#1183）も、名前が viaduct_sheet だけを出す（Kit・MATS などの名前がぶつかる）
globals().update({"viaduct_sheet": viaduct.viaduct_sheet})
# 歩行者デッキのエレベーター棟（#1453）も、deck_elevator_sheet だけを出す
globals().update({"deck_elevator_sheet": elevator.deck_elevator_sheet})
# 河原の建物（#1332）も、riverbed_sheet だけを出す（Mesh・Tile などの短い名前を持つ）
globals().update({"riverbed_sheet": riverbed.riverbed_sheet})
# 送迎の駐車場とタクシー待機場（#1457）も、parking_sheet だけを出す（Kit・KINDS などの名前がぶつかる）
globals().update({"parking_sheet": parking.parking_sheet})
# 立体駐車場（#2097）も、parking_tower_sheet だけを出す
globals().update({"parking_tower_sheet": parking_tower.parking_tower_sheet})
# 大型車の駐車場（#2109）も、parking_truck_sheet だけを出す
globals().update({"parking_truck_sheet": parking_truck.parking_truck_sheet})
# 公園や広場の植え込み（#1461）も、greenery_sheet だけを出す
globals().update({"greenery_sheet": greenery.greenery_sheet})
# 歩道の草花の帯（#1463）も、sidewalk_flower_sheet だけを出す
globals().update({"sidewalk_flower_sheet": flowerstrip.sidewalk_flower_sheet})
# 石段の路地（#2099）も、stone_alley_sheet だけを出す
globals().update({"stone_alley_sheet": stone_alley.stone_alley_sheet})
globals().update({"stone_bridge_crossing_sheet": stone_bridge_crossing.stone_bridge_crossing_sheet})
# 木立（#1462）も、grove_sheet だけを出す
globals().update({"grove_sheet": grove.grove_sheet})
# 児童遊園（#2067）も、playground_sheet だけを出す
globals().update({"playground_sheet": playground.playground_sheet})
# 谷川の滝と岩の建物（#1512）も、ravine_sheet・rock_sheet だけを出す
globals().update({"ravine_sheet": ravine.ravine_sheet, "rock_sheet": ravine.rock_sheet})
# 細い用水路と暗渠の踏切（#1802）も、シートを描く関数だけを出す
globals().update({"ditch_sheet": ditch.ditch_sheet, "ditch_crossing_sheet": ditch.ditch_crossing_sheet})
# 駅の上屋・駅舎・跨線橋（#1330）も、シートを描く関数だけを出す
globals().update({"station_canopy_sheet": station_canopy.station_canopy_sheet, "station_canopy_city_sheet": station_canopy_city.station_canopy_city_sheet,
                  "station_canopy_stairs_sheet": station_canopy_stairs.station_canopy_stairs_sheet,
                  "station_house_sheet": station_house.station_house_sheet,
                  "station_bridge_sheet": station_bridge.station_bridge_sheet,
                  "station_building_sheet": station_building.station_building_sheet,
                  "station_building_large_sheet": station_building_large.station_building_large_sheet})
# 地方空港の建物（#1692）も、シートを描く関数だけを出す
globals().update({"airport_hall_sheet": airport_concourse.airport_hall_sheet})
globals().update({_k: getattr(airport_diagonal_stand, _k) for _k in ("airport_diagonal_stand_sheet", "airport_terminal_sheet")})
