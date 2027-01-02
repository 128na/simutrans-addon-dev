"""AMI のシートの入口。アドオンのディレクトリで Blender から動かす:

    blender -b --factory-startup --python-exit-code 1 --python blender/render.py [-- 対象名 ...]

`--` を付けなければ全部を描く。`--` の後に置けるのは対象の名前だけで、ほかの指定は環境変数で渡す（SHEET_ONLY・SHEET_LAYOUT など）。
`--` の後が空・名前でない引数・知らない名前は、何も描かずに終了コード 0 以外で止まる（pak の大きさによらず同じ。#573）。
`--python-exit-code 1` は `--python` より前に置く（無いと、描く途中の例外で終了コードが 0 になる）。

描画の道具は tools/blender/sheetlib/。ここには AMI のシートの設定（描き分け・シート名）だけを置く
（共通とアドオンの設定の分け方は tools/README.md）。dat は blender/ami_dat.py、pak は build.py。
軌道の種類ごとの名前は blender/catalog.py から展開する。種類を足すときは catalog.TRACKS と、下の TRACK_SETTINGS に足す（旧描画位置の版 catalog.OLD_TRACKS は TRACKS から導かれ、TRACK_SETTINGS も新の設定から導く）。

出力（在来線の名前で書く。高速線 ami_rail_slab も、壁・架線・橋脚を除いて同じ並び）:
    src/ami_rail_ballast.png  在来線（バラスト軌道）の通常の版。形は blender-poc の線路と同じで、夏の道床を砕石のまだらにした
    src/ami_rail_ballast_base_<版>.png  基盤の版（single・back・center・front）の way。基盤は壁の位置で止まる
    src/ami_wall_rail_<版>.png  壁の way-object（4 版。center は行き止まりの端の壁だけ）。上 4 行が奥（back）、下 4 行が手前（front）の絵
    src/ami_wall_rail_<版>_catenary.png  架線つきの壁の way-object（4 版。center は架線と行き止まりの端の壁だけ）。行の並びは壁と同じ
    src/ami_wall_rail_twin_catenary_<back|front>.png  近い斜めの分け合うタイル用の架線つきの壁の絵（back・front の版で、斜めの梁を短くした）
    src/ami_rail_ballast_elev_<版>.png  高架の版（4 版）の way。基盤の版の絵の下に躯体を足す（橋脚・壁は描かない）
    src/ami_pier_rail.png     高架の真下の地面に敷く橋脚の way（直線・坂・分岐は柱をタイルの端に立てる。#659）
    src/ami_pier_rail_gate.png  門型の橋脚の way（柱をタイルの角の近くに立て、直下に道路を通せる）
    src/ami_rail_ballast_bridge.png  橋（欄干なし。床の縁の下に青い鋼の桁、端はコンクリートの台。壁は way-object を重ねる）。並びは blender-poc の橋と同じ
    src/ami_rail_ballast_truss_bridge.png  下路トラスの鉄橋（手前の主構は 8 行下。#1329）。中間の架線は src/ami_wall_rail_truss_catenary.png
    src/ami_rail_ballast_tunnel.png  トンネルの坑口（覆いは blender-poc のトンネル、道床・レールは在来線の通常の版）
    src/ami_road_<種類>.png    道路の通常の版（local・general・trunk・expressway）。断面は blender-poc の高速道路で、中央線と路面の色が種類ごとに違う
    src/ami_mark_<種類>.png  多車線と交差点の路面表示の way（一般道路に重ねる白線と路面。#187）
    src/ami_wall_road_<版>.png  道路の壁の way-object（single・back・center・front。道路の種類で共有。center は行き止まりの端の壁だけ）。上 4 行が奥、下 4 行が手前の絵
    src/ami_wall_road_<front|center|back>_divider.png  中央分離帯つきの壁の way-object（壁の版に、側壁の位置の縁石の帯とガードレールを足した。front・center は奥の側、back は手前の側）
    src/ami_wall_road_median_<hedge|planter>.png  6 車線の中央分離帯（路面表示 lane6_m）の真ん中の植栽の way-object（生け垣だけ・生け垣と木。壁は無い。median_plants.py。#1091）
    src/ami_wall_road_<版>_<divider|planter>_light.png・ami_wall_road_median_hedge_light.png  中央分離帯の街灯（元の物のシートに灯柱と光だまりを重ねる。median_lights.py。#1143）
    src/ami_road_<種類>_base_<版>.png  道路の地上の基盤の版（幹線道路・高速道路は 4 版、生活道路・一般道路は single だけ。catalog.py の Road.variants。4 版は 2026-11-19 にユーザーが確定）。壁の外を削り、カーブを斜めの形のセルに描く
    src/ami_road_<種類>_elev_<版>.png  道路の高架の版（基盤と同じ版）。床（路面と基盤）と躯体だけ（橋脚・壁は描かない）
    src/ami_road_<種類>_bridge.png  道路の橋（欄干なし。桁と端の台は線路の橋と同じ作り）
    src/ami_road_<種類>_tunnel.png  道路のトンネルの坑口（覆いは blender-poc の高速道路のトンネル、路面・白線は道路の種類ごと）
    src/ami_pier_road.png     道路の高架の真下の地面に敷く橋脚の way
    src/ami_tram_catenary.png  路面軌道の架線の way-object（#376。上 4 行が奥、下 4 行が手前。片側の柱と腕・線）
    src/ami_tram.png          路面軌道（tram_track）の通常の版。道路の上に重ねて敷く想定で、コンクリートの床・縁の帯・レールの頭・溝だけ（段も壁も無い）
    src/ami_sidewalk.png      歩道の way（道路の隣のタイルに敷く。敷石と、つながらない辺の縁石）
    src/ami_embankment_<front|back>.png  盛土の way（高架の脇の地面に敷くコンクリートの法枠の法面の楔。#123・#675）
    src/ami_sign_<名前>.png   道路標識（roadsign）。柱と板の 4 向きの絵（#122）
    src/ami_sidewalk_light_<版>.png  歩道の街灯の way-object（back・front は低い灯、center は広場の灯。上 4 行が奥、下 4 行が手前。sidewalk_lights.py。#1182）
    src/ami_sidewalk_lantern_kasuga_<版>.png・ami_sidewalk_light_andon_<版>.png  和風の歩道の灯の way-object（春日形の石灯籠・行灯の街灯。版は back・front。wa_lamps.py。#1506）
    src/ami_wall_sidewalk_<種類>_<版>.png  和風の歩道の柵の way-object（種類は stone・log・stone_andon、版は back・front。wa_railings.py。#1507）
    src/ami_wall_road_<guardrail|rockfall|rockfall_guardrail>_<版>.png  山道のガードレール・落石防護柵の way-object（並びは道路の壁と同じ。road_guards.py。#1511）
    src/ami_wall_road_hoarding_<版>.png  工事現場の仮囲いの way-object（道路と線路で同じシート。hoarding.py。#2143）
    src/ami_sign_deck_lamp.png  歩行者デッキの灯（歩道に置く信号。行 0 が直線の 4 枚、行 1・2 が斜めの 8 枚。deck_lamps.py。#1453）
    src/ami_sidewalk_flowers_<色>_<版>.png  歩道の草花の帯の way-object（低い縁石の花壇。色は pink・yellow、版は back・front。#1463）
    src/ami_sidewalk_<舗装>.png  歩道の種類（asphalt・brick・tile・concrete。形は ami_sidewalk と同じで敷石の材質だけ違う。#119・#1638）
    src/ami_road_stone_steps.png  幅の狭い石段の路地の way（道路の属性。平地と坂。坂の奥側に手すりと足元の灯。#2099）
    src/ami_sidewalk_elev.png  高架の歩道（板の下に道路の高架と同じ深さの基盤と躯体。#119）
    src/ami_wall_road_snow_pole.png  道路のスノーポールの way-object（並びは道路の壁と同じ。曲がりは円弧。snow_pole.py。#2175）
    src/ami_snow_fence.png      防雪柵の way（道路・線路の隣のタイルに敷く。夏・雪、斜めも。snow_fence.py。#2174）
    src/ami_wall_sidewalk_<版>.png  歩道の柵の way-object（single・back・front。#119）
上は主な種類の例。ほかに次の物もシートを持つ（全部の名前は `python -X utf8 tools/blender/render_parallel.py --list` か、下の SHEETS）:
    src/ami_rail_ballast_double.png  1 マス複線のバラスト軌道（OTRP 専用。#1103）
    src/ami_rail_ballast_yard.png  床が砕石の線路（電車区用。#2128）
    src/ami_rail_construction.png  造成中の線路（砕石の路盤。rail_construction.py。#2142）
    src/ami_road_construction_elev.png・ami_rail_construction_elev.png  造成中の高架（elev_construction.py。#2154）
    src/ami_narrow_*.png・ami_monorail_*.png・ami_maglev_*.png・ami_rail_ffu*.png  狭軌・モノレール・リニア・FFU の way・橋・トンネル・架線の類
    src/ami_tunnel_<box|shield>_*.png  トンネルの内壁の way-object（#688）
    src/ami_taxiway_*・ami_apron*・ami_runway_*.png  空港の誘導路・エプロン・滑走路と、路肩・端の建物
    src/ami_tollgate_*.png    料金所
    src/ami_stop_*.png        停車枠の停留所（rotary）と、屋根つきのバス停・タクシー乗り場（shelter。#1454）
    src/ami_sign_plaza_<種類>.png  歩道・広場の小物（clock・bench・board。4 向きの絵。plaza_items.py。#1456）
    src/ami_footbath_*.png・ami_onsen_*.png  足湯・源泉のやぐら・湯けむり（向き 4 つ、夏・雪の奥の絵と湯気 8 コマ。onsen.py。#1509）
    src/ami_ropeway_<物>.png         ロープウェイの索・支柱・ゴンドラ・駅（ropeway.py・ropeway_models.py。#1513）
    src/ami_fishing_<物>.png         漁港の飾り（網干し場・漁具・引き揚げた船・番屋・漁具倉庫・軽トラック・フォークリフト。4 向き、夏・雪。fishing.py・fishing_sheds.py・harbor_work.py。#1643・#1658・#1691）
    src/ami_quay_stop_<端>.png・ami_quay_wall_stop_<端>.png
                                     出角の隣に置く端の版（left・right。直線の停留所の絵に角の升まるごとを足す。quay.py の end_sheet。#1681）
    src/ami_quay_wall_<形>.png       胸壁つきの岸壁（stop・corner・inner。並びは岸壁と同じ。breakwater.py。#1646）
    src/ami_lighthouse_<色>.png      小さな灯台（red・white。列 = 向き 4 つ、行 = 夏・雪の奥の絵と、夏・雪の灯。breakwater.py。#1646）
    src/ami_quay_cargo_stop.png・ami_quay_boat_stop.png
                                     荷と客を扱う停留所の版（魚箱の山）と、漁船が横付けした停留所の版（並びは ami_quay_stop と同じ。harbor_work.py。#1691）
    src/ami_quay_<形>.png            岸壁の護岸（straight・corner・inner の建物と、stop の船の停留所。水の側 4 向き、夏・雪。quay.py。#1638）
    src/ami_wave_stop*.png           消波ブロックの船の停留所（真っすぐと、出角の隣の left・right。並びは ami_quay_stop と同じ。wave_blocks.py。#1650）
    src/ami_plaza_parking_truck_<版>.png  大型車の駐車場（a・b・c・empty・light。列 = 枠の向き 4 つ、行 = 夏の奥・夏の手前〔夜の光〕・雪の奥・雪の手前。parking_truck.py。#2109）
    src/ami_plaza_parking_tower_<steel|rc>.png  立体駐車場（鉄骨 2×1・RC 造 2×2。列 = 向き 4 つ × マス、行 = 夏・雪と夜の光の夏・雪。sheetlib の parking_tower.py。#2097）
    src/ami_ryokan_<版>.png          和風の旅館（2f・3f・garden・copper。向き 4 つ、夏・雪と足元の光。ryokan.py・wa_parts.py。#1508）
    src/ami_civic_rest_area.png  高速道路の休憩所の建物（3×2・向き 4 つ、夏・雪と看板の光。rest_area.py・wa_parts.py。#2110）
    src/ami_civic_gas_station_<2x1|2x2>.png  給油所（向き 4 つ、夏・雪と足元の光。gas_station.py・wa_parts.py。#2111）
    src/ami_beach_<parasol|tower|hut>.png  海水浴場の区画（向き 4 つ、夏・夏の外・雪。beach_plots.py。#2219）
    src/ami_beach_house.png  海の家（2x2・向き 4 つ、夏・夏の外・雪。beach_house.py。#2234）
    src/ami_civic_koban.png  昭和の交番（向き 4 つ、夏・雪と足元の光。koban.py・wa_parts.py。#2202）
    src/ami_civic_garbage_net.png  ごみの集積所（向き 4 つ、夏・雪。garbage_station.py。#2269）
    src/ami_civic_fire_post_<gable|side>.png  消防団の詰所（向き 4 つ、夏・雪と灯。fire_post.py・wa_parts.py。#2270）
    src/ami_civic_hydro_<hall|control>.png  水力発電所の建屋（向き 4 つ、夏・雪と灯。hydro.py・wa_parts.py。#2298）
    src/ami_civic_stall_<grill|goldfish|candy>.png  縁日の屋台（向き 4 つ、夏・雪と灯。festival_stall.py。#2283）
    src/ami_civic_bon_yagura.png  盆踊りのやぐら（向き 4 つ、夏・雪と夜の灯。festival_yagura.py・wa_parts.py。#2285）
    src/ami_civic_dam_<wall|end_left|end_right|spillway|penstock>.png  ダムの堤体と放流の升・鉄管の升（向き 4 つ、夏・雪。dam.py・weathered_concrete.py。#2296・#2297）
    src/ami_civic_fire_tower_<steel|wood>.png  火の見やぐら（向き 4 つ、夏・雪。fire_tower.py。#2265）
    src/ami_civic_rail_material_<wheel|rail|sleeper>.png  鉄道の資材置き場（向き 2 つ、夏・雪。rail_material_yard.py。#2123）
    src/ami_civic_rail_signal_box.png  鉄道の信号扱所（向き 4 つ、夏・雪と窓の灯。signal_box.py。#2124）
    src/ami_civic_worksite_<earth|crane|roller>.png  工事現場の重機の区画（向き 4 つ、夏・雪と投光器の光。construction_yard.py・worksite.py。#2152）
    src/ami_civic_worksite_<spoil|office>.png  工事現場の土砂の山と現場事務所（向き 4 つ、夏・雪。事務所は投光器の光も。worksite_office.py。#2153）
    src/ami_shrine_<版>.png・ami_chozuya_<版>.png  社殿と手水舎（向き 4 つ、夏・雪と足元の光。shrine.py・wa_parts.py。#1510）
    src/ami_temple_main_hall.png  町の寺の本堂（正面 3 × 奥行き 2。列 = 向き × マス、夏・雪と足元の光。temple.py。#1716）
    src/ami_temple_belfry.png  寺の鐘楼（向き 4 つ、夏・雪。belfry.py。#1719）
    src/ami_machiya_<版>.png・ami_shop_<版>.png  町家（plaster・board・low と、雁木の ami_town_machiya_gangi・_gangi_plaster）と茶屋・土産物屋（向き 4 つ、夏・雪と足元の光。machiya.py・wa_parts.py。#1718）
    src/ami_dozo_<版>.png  土蔵（namako・yakisugi。向き 4 つ、夏・雪。dozo.py。#1788）
    src/ami_town_slope_<版>.png  石積みに掘り込んだ車庫 garage（2 段用）と玄関階段 steps（1 段用）。向き 4 つ、夏・雪。slope_garage.py。#2106
    src/ami_nature_bench_tree_<樹種>.png  ベンチを囲む大きな木（zelkova = 広場、camphor = 公園。版の違い 4 つ、夏・秋・冬・春・雪。bench_tree.py。#2065）
    src/ami_cedar_<版>.png  杉林（plantation・shrine。版の違い 4 つ、夏・秋・冬・春・雪。cedar.py。#1800）
    src/ami_nature_yukigakoi_<版>.png  裏庭の雪囲い（rope・frame・screen・mix。向き 4 つ、夏・秋・冬・春・雪と半透明の影。yukigakoi.py。#2188）
    src/ami_nature_snow_pile_<版>.png  道端の雪の山（single・strip。版 4 つ、5 季節。snow_pile.py。#2188）
    src/ami_farmhouse_<版>.png  農家の母屋（irimoya・tsushi。向き 4 つ、夏・秋・冬・春・雪。farmhouse.py。#1789）
    src/ami_sidewalk_bridge_<形>.png・…_road.png 温泉街の橋（arch・wood。南北と東西、夏・雪と手前の絵。_road は床の広い道路用。onsen_bridge.py。#1505・#1564）
    src/ami_sidewalk_bridge_suspension.png   歩行者の吊り橋（木の主塔。中間と端の坂 4 種、夏・雪と手前の絵。suspension_bridge.py。#1514）
    src/ami_sidewalk_bridge_stairs.png       歩道橋（階段で高架の歩道へ上がる。中間と端 4 種、夏・雪と手前の絵。sidewalk_stairs_bridge.py。#1596）
    src/ami_taxiway_shoulder_{diag,acute,short,end}_<側>.png・src/ami_runway_shoulder_{acute,obtuse,short}_<側>.png  斜めの誘導路の路肩の道（夏・雪と手前の絵。sheetlib の airport.py。#1865）
    src/ami_sign_gate_romon.png             楼門の標識（4 辺の絵を 1 枚のシートに。temple_gate.py。#1822・#1859）
    src/ami_sign_traffic_light.png  道路の信号機（ほかの標識と同じ src/ami_sign_*）。右側通行用は ami_sign_traffic_light_rhd.png（#890）、4・6 車線向けは …_mast_nw・_mast_se・_stop（#1144）と T 字の突き当たりの …_mast_t_se・_mast_t_nw（#1167）
    src/ami_crossing_*.png    踏切
    src/ami_*_depot.png・ami_rail_yard.png・ami_rail_platform.png・ami_rail_turntable.png  車庫・ヤード・ホーム・転車台
    src/ami_stayed_*.png      斜張橋に見せる way（主塔とケーブル。#382）
    src/ami_sidewalk_<pole|hedge|tree>_*・ami_road_pole_*.png  歩道と道路の電柱・生け垣・街路樹
    work/                    セルごとの生の描画結果（確認用）
"""
import dataclasses
import functools
import math
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "..", "..", "tools", "blender"))
sys.path.insert(0, _HERE)  # Blender の --python は、スクリプトのディレクトリを探す先に入れない
AMI_DIR = os.path.dirname(_HERE)
import ami_dat  # noqa: E402  車庫の床の way の dat（配らない運河は dat を書かないので中身を作る）
import close_upper  # noqa: E402  舗装の奥の辺（#1780）
import catalog  # noqa: E402
import check_lib  # noqa: E402  dat とセルの指定の読み方（車庫の床が下の way の絵を引く。#500）
import run_checks  # noqa: E402  対象の引数の確かめ（#573）
import shared_parts  # noqa: E402  同じ見た目の部品の値（#1617）
import sheet_rows  # noqa: E402  行の並び（手前の絵の行など）。dat を書く ami_dat.py も同じ定義を読む（#302）
import sheetlib as R  # noqa: E402
from sheet_dims import UNIT_M, VALUES, dim  # noqa: E402  寸法の設定（#496。環境変数 SHEET_DIMS）
import road_grain  # noqa: E402  路面の骨材の濃淡（#1350）
import turf_grain  # noqa: E402  ラウンドアバウトの芝の、地面の草・雪と同じ粒（#1443）
import level_greys  # noqa: E402  灰色の段をそろえる後処理（#1218）
import portal_turf  # noqa: E402  坑口の屋根の草と雪の粒（#1459）
import deck_lamps  # noqa: E402  歩行者デッキの灯（#1453）
import median_lights  # noqa: E402  中央分離帯の街灯の way-object（#1143）
import median_plants  # noqa: E402  6 車線の中央分離帯の植栽の way-object（#1091）
import portal_median  # noqa: E402  6 車線の広い坑口の中の分離帯と柱（#1102）
import onsen  # noqa: E402  足湯・源泉のやぐら・湯けむり（#1509）
import paddy  # noqa: E402  季節で替わる田んぼ（#1761）
import field  # noqa: E402  季節で替わる畑と茶畑（#1786）
import power  # noqa: E402  高圧の送電線（#1523）
import power_scenic  # noqa: E402  景観用の送電線（#1767）
import power_portal  # noqa: E402  地中の送電線の坑口と洞道（#1523）
import power_yard  # noqa: E402  見た目だけの変電設備（#1523）
import phone_booth  # noqa: E402  丹頂形の電話ボックス（#2203）
import plaza_items  # noqa: E402  歩道・広場の小物（#1456）
import ropeway  # noqa: E402  斜面を登るロープウェイ（#1513）
import guideway  # noqa: E402  新交通（#1702）
import guideway_station  # noqa: E402  新交通の高架駅（#1703）
import guideway_signal  # noqa: E402  新交通の信号機（#1734）
import guideway_footbridge  # noqa: E402  新交通の駅の橋（#1766）
import guideway_ground  # noqa: E402  新交通の地上の軌道・橋・坑口（#1954）
import fishing  # noqa: E402  漁港の飾り（#1643）
import fishing_sheds  # noqa: E402,F401  漁港の番屋と漁具倉庫（#1658。fishing.KINDS に足す）
import market  # noqa: E402  漁港の荷さばき場（#1645）
import breakwater  # noqa: E402  胸壁つきの岸壁と灯台（#1646）
import quay  # noqa: E402  岸壁の護岸と明るいコンクリートの舗装（#1638）
import harbor_work  # noqa: E402  荷役の岸壁・漁船の着いた岸壁・軽トラック・フォークリフト（#1691）
import quay_lights  # noqa: E402  岸壁の照明（#1659）
import apron_vehicles  # noqa: E402  空港の作業車と消防車庫（#1693）
import heliport  # noqa: E402  ヘリポート（#1858）
import fuel_farm  # noqa: E402  空港の燃料タンク（#2022）
import apron_light  # noqa: E402  駐機場の照明塔（#1694）
import apron_marking  # noqa: E402  駐機場の地面の表示（#2007）
import wave_blocks  # noqa: E402  消波ブロックの船の停留所（#1650）
import rest_area  # noqa: E402  高速道路の休憩所の建物（#2110）
import gas_station  # noqa: E402  給油所（#2111）
import beach_plots  # noqa: E402  海水浴場の区画（#2219）
import beach_house  # noqa: E402  海の家（#2234）
import koban  # noqa: E402  昭和の交番（#2202）
import fire_tower  # noqa: E402  火の見やぐら（#2265）
import garbage_station  # noqa: E402  ごみの集積所（#2269）
import fire_post  # noqa: E402  消防団の詰所（#2270）
import festival_stall  # noqa: E402  縁日の屋台（#2283）
import dam  # noqa: E402  ダムの堤体（#2296）
import hydro  # noqa: E402  水力発電所の建屋（#2298）
import festival_yagura  # noqa: E402  盆踊りのやぐら（#2285）
import ryokan  # noqa: E402  和風の旅館（#1508）
import shrine  # noqa: E402  山の小さな神社の社殿と手水舎（#1510）
import temple  # noqa: E402  町の寺の本堂（#1716）
import belfry  # noqa: E402  寺の鐘楼（#1719）
import machiya  # noqa: E402  町家と茶屋・土産物屋（#1718）
import dozo  # noqa: E402  土蔵（#1788）
import slope_garage  # noqa: E402  石積みに掘り込んだ車庫と玄関階段（#2106）
import farmhouse  # noqa: E402  農家の母屋（#1789）
import cedar  # noqa: E402  杉林（#1800）
import yukigakoi  # noqa: E402  裏庭の雪囲い（#2188）
import bench_tree  # noqa: E402  ベンチを囲む大きな木（#2065）
import airport_fence  # noqa: E402  空港の外周の柵（#2083）
import riverside_ground  # noqa: E402  河川敷のグラウンドとバックネット（#2251）
import riverside_props  # noqa: E402  運動場のサッカーゴールとテント（#2262）
import airport_windsock  # noqa: E402  空港の吹き流し（#2092）
import rail_material_yard  # noqa: E402  鉄道の資材置き場（#2123）
import construction_yard  # noqa: E402  工事現場の重機の区画（#2152）
import worksite_office  # noqa: E402  工事現場の土砂の山と現場事務所（#2153）
import rail_construction  # noqa: E402  造成中の線路（#2142）
import elev_construction  # noqa: E402  造成中の高架（#2154）
import signal_box  # noqa: E402  鉄道の信号扱所（#2124）
import onsen_bridge  # noqa: E402  温泉街の橋（#1505）
import sidewalk_stairs_bridge  # noqa: E402
import suspension_bridge  # noqa: E402
import torii  # noqa: E402  鳥居の標識（#1595）
import sidewalk_lights  # noqa: E402  歩道の街灯の way-object（#1182）
import tunnel_walls  # noqa: E402  トンネルの内壁の way-object（#688）
import wa_lamps  # noqa: E402  和風の歩道の灯の way-object（#1506）
import wa_railings  # noqa: E402  和風の歩道の柵の way-object（#1507）
import park_path  # noqa: E402  公園の土の園路（#2064）
import temple_ground  # noqa: E402  寺社の玉砂利の地面（#1715）
import works_ground  # noqa: E402  工事現場の土の地面（#2166）
import beach_ground  # noqa: E402  海水浴場の砂と波打ち際（#2218）
import temple_gate  # noqa: E402  楼門の標識（#1822）
import temple_wall  # noqa: E402  寺社の塀の way-object（#1715）
import airport_gate  # noqa: E402  空港の門の標識（#2090）
import worksite_barrier  # noqa: E402  工事の通行止めの柵の標識（#2155）
import airport_guard  # noqa: E402  空港の守衛所（#2090）
import hoarding  # noqa: E402  工事現場の仮囲いの way-object（#2143）
import ball_net  # noqa: E402  防球ネットの way（#2256）
import snow_fence  # noqa: E402  防雪柵の way（#2174）
import snow_pile  # noqa: E402  除雪の雪の山（#2188）
import suzuran_lamp  # noqa: E402  商店街のすずらん灯（#2199）
import festival_lantern  # noqa: E402  祭りの提灯の列（#2282）
import festival_nobori  # noqa: E402  祭りののぼり旗（#2284）
import shotengai_gate  # noqa: E402  商店街の入口の門（#2200）
import snow_pole  # noqa: E402  道路のスノーポール（#2175）
import road_guards  # noqa: E402  山道のガードレールと落石防護柵の way-object（#1511）
import sheetlib.road_parts as RP  # noqa: E402  路面の走行跡の色（色の舗装の走行跡。#331）
import sheetlib.slab_parts as SP  # noqa: E402  スラブの道床の幅（狭軌との交差の雪。#1414）
from sheetlib import elev_looks  # noqa: E402  高架の側面の段と橋脚の影（#1328）
from sheetlib.track_parts import SwitchBranch  # noqa: E402  分岐の絵の斜めの枝の印（#1266）
from sheetlib import bridge_parts, catenary_ground, concrete_parts, through_bridge  # noqa: E402  壁の無い線路の架線（#1499）・橋の桁と台・坑口と橋脚のコンクリートの形と色（#1215・#1220）・下路トラスの橋（#1329）
from sheetlib.monorail_parts import MONO_PIER_RGB, mono_concrete  # noqa: E402  橋脚・橋の柱の材質（#659）

_p = catalog.profile  # way・シートの名前 → TRACK_PROFILES の名前


def _way_flags(way):
    """way の絵の並びの性質（catalog.py の集まり。dat を書く ami_dat.py も同じ集まりを読む。#302）を、TRACK_PROFILES の値にする:
    diag_curves（カーブを斜めの絵で表す）・close（近い斜めの絵を描く）・front_row（手前の絵を持つ way の、手前の絵の行）"""
    flags = {"diag_curves": way in catalog.DIAG_CURVE_WAYS, "close": way not in catalog.NO_CLOSE_WAYS}
    if way in catalog.FRONT_WAYS:
        flags["front_row"] = sheet_rows.WAY_FRONT_ROW
    return flags

# ---------------------------------------------------------------- 線路の描き分け
# 新描画位置（レールが低い。今の pak128・iss）。旧描画位置（SIS に合う）は、catalog.OLD_TRACKS の名前で、下の TRACK_SETTINGS が新の設定から導く（#26。ADR 0011）。
# datums: 基準面ごとの下げ幅。決め方は blender-poc の README の「描画位置の描き分け」。label は描いた直後の仮の字（配る絵は icons.py が dat の topspeed から書く）
_DATUMS = {"bed": R.Datum(2 * R.SCALE, 1 * R.SCALE), "rail": R.Datum(4 * R.SCALE, 1 * R.SCALE)}  # px は pak の大きさに比例（R.SCALE）

# 在来線のバラスト（砕石）: 道床を 2 色のまだらにして、石の粒に見せる（夏の絵だけ）。
# 元の 2 色の平均は blender-poc の道床の一色 (0.42, 0.40, 0.37)。そこから明暗差を BALLAST_CONTRAST 倍に広げ（#56）、BALLAST_DARK・BALLAST_TINT で暗く青みの灰にした（#70）。
# 汚れの帯の色は blender-poc の道床の色から混ぜてある。坂の測り方（slope_measure.py）はレールを「赤 − 青」の大きい行で探すので、赤みを足さない
BALLAST_STONE_LO = (0.32, 0.305, 0.28)
BALLAST_STONE_HI = (0.52, 0.495, 0.46)
BALLAST_GRAIN = 12.0  # まだらの細かさ（ノイズの Scale。部品の座標 1 単位 ≈ 9px なので、粒は約 1px）
# 精細化（#56）で決めた描き分け。値の決め方は docs/records/2026-11-20_ami-refine-round1.md〜round7.md（ラウンド 8 で本番に入れた）
BALLAST_CONTRAST = 2.4  # まだらの明暗差を、平均の色（sheetlib の _BALLAST_RGB）から何倍離すか（ラウンド 1）
# 砕石の暗さと色合い: 弾性まくらぎ直結軌道（明るい中立の灰の道床）と見分けるため、暗く青みの灰にした（#70。2026-11-21、ユーザーの決定。
# 試した 4 案と値は記録 docs/records/2026-11-21_ami-ballast-color.md）。#56 のラウンド 5 は DARK 0.82・色合いなし。
# 色合いは R・G・B ごとの倍率。赤み（R − B を上げる）と緑み（地面と見なされる）は足せない（slope_measure.py）。汚れの帯の色は変えない
BALLAST_DARK = 0.66     # 砕石の色の倍率。使い込んだ砕石は床のコンクリートより暗い
BALLAST_TINT = (0.88, 0.97, 1.14)


def _away(c, w, mean=R._BALLAST_RGB):
    """色 c を平均の色 mean から w 倍離す（0〜1 に収める）。"""
    return tuple(min(1.0, max(0.0, m + w * (x - m))) for x, m in zip(c, mean))


def _stone(c):
    return tuple(min(1.0, x * BALLAST_DARK * t) for x, t in zip(_away(c, BALLAST_CONTRAST), BALLAST_TINT))


_BALLAST_STONE = R.track_noise("ami_ballast_stone", _stone(BALLAST_STONE_LO), _stone(BALLAST_STONE_HI), BALLAST_GRAIN)

# 形の差し替え（blender-poc の線路から変えたもの。ユーザーの指摘、2026-11-17）:
#   ballast: 行き止まりで、道床をレールの末端より奥（タイルの端）まで敷く
#   oil: レールの間の油の帯を中心をまたぐ 1 本にする（2 本に分けた形は、行き止まりで切り抜きにより消え、まくらぎが白く見えた）
OIL_U = R.RAIL_IN - 0.12           # 油の帯の半幅（blender-poc の oil と同じ）
OIL_Z, OIL_TH = R.BALLAST_H + 0.0015 * 3, 0.001  # 高さは blender-poc の 3 層目と同じ
_REPLACE = {
    "ballast": dataclasses.replace(next(p for p in R.TRACK_PARTS if p.name == "ballast"), shape=R.bed_to_edge_shape),
    "oil": dataclasses.replace(next(p for p in R.TRACK_EXTRAS if p.name == "oil"), shape=R.centre_strip_shape(OIL_U, OIL_Z, OIL_TH)),
}

# ---- 在来線の精細化（#56）。在来線（TRACK_SETTINGS の RAIL_BALLAST）と、その部品を使い回す弾性まくらぎ直結軌道（RAIL_CONCRETE。下）に効く。
# ここを変えると両方の絵が変わるので、両方のシートの差分を見る（ADR 0006）
# まくらぎ: 間隔 SLEEPER_PITCH（タイル 1 辺 10 に 16 本。直線のセルの画面で 4px おき）。直線の経路はタイルの辺の外へ PATH_EXT 延びるので、
# まくらぎをタイルの辺の上にそろえ、タイルの継ぎ目でも同じ間隔にする（向きを逆にした経路でも同じ位置）。色は明るい PC（コンクリート）の
# くすみのまだら（ラウンド 4）。1/2 の画面（本体がタイルの原点にそろえた 2×2 で平均する）で粒に見えないよう、18 本（約 3.56px おき。
# 2×2 の格子とずれて、むらのある粒になった）から 16 本にし、位置を辺から半ピッチから辺の上へ動かした（#89、2026-11-21、ユーザーの決定。
# 記録 docs/records/2026-11-21_ami-half-zoom-grain.md）
SLEEPER_PITCH = dim("rail.sleeper_pitch", 10 / 16)


def _sleeper_fit(path, pitch, phase=0.0):
    """経路 path に置くまくらぎの (間隔, 経路の始点から最初の 1 本まで)。phase は通り抜ける直線で、タイルの辺から 1 本目までの距離（#658）。
    始点から数えると隣の直線とそろわない経路は、タイルの辺から数える: 行き止まり（片方の端だけがタイルの中）は開いた側の辺から
    直線と同じ間隔で、斜め（どちらの端もタイルの外）は辺から辺までを整数本に割る。ほかの経路は今までどおり始点から数える。
    行き止まりのレールの末端に 1 本来るのは、今の寸法では辺から末端まで（7.5）が間隔の倍数だから（END_FROM_EDGE か間隔を変えると離れる）。"""
    if len(path) == 2:
        inner = [R._inner(p) for p in path]
        d = path[1] - path[0]
        s0, s1, _ = R._tile_span(path)
        if inner[0] != inner[1]:
            first = ((s1 - phase) if inner[0] else (s0 + phase)) % pitch
            return pitch, 0.0 if pitch - first < 1e-4 else first
        if not inner[0] and abs(d.x) > 1e-3 and abs(d.y) > 1e-3:
            fit = (s1 - s0) / max(1, round((s1 - s0) / pitch))
            return fit, (s0 + phase * fit / pitch) % fit
    return pitch, (R.PATH_EXT + phase) % pitch


def _sleeper_shape(path, k):
    return R.sleeper_shape(*_sleeper_fit(path, SLEEPER_PITCH))(path, k)


def _sleeper_rust_shape(path, k):
    return R._sleeper_patch_shape(R.RAIL_IN - 0.16, R.RAIL_OUT + 0.16, *_sleeper_fit(path, SLEEPER_PITCH))(path, k)


SLEEPER_RGB = ((0.66, 0.65, 0.62), (0.78, 0.77, 0.74))
# レール: 側面を暗いさび色の 1px にし（幅 0.14、高さは元の 0.30）、頭頂面に車輪で磨かれた明るい帯を載せる（ラウンド 2・3）
RAIL_IN, RAIL_OUT, RAIL_Z1 = dim("rail.in", 0.41), dim("rail.out", 0.55), dim("rail.top", 0.30)
RAIL_SIDE_RGB = shared_parts.TRACK["rail_side"]
RAIL_HEAD_RGB = (0.92, 0.91, 0.88)
# まくらぎの間を、まくらぎの上面の少し下まで砕石で埋める（ラウンド 2）。汚れの帯はその上に出す
# AMI の道床の上面の高さ（寸法の設定 rail.ballast_h。指定が無ければまくらぎの上面の少し下）
EMBED_TOP = dim("rail.ballast_h", R.SLEEPER_Z + R.SLEEPER_H / 2 - 0.012)
# 汚れの帯（sheetlib の TRACK_WEAR）の色: 道床の色からの寄せ具合（無ければ sheetlib の値）と、道床の色から離す倍率。
# 離す倍率 1.8 はラウンド 1、油（レールの間）の 0.5・1.0 はラウンド 4（黒い梯子に見えた）
WEAR_T = {"oil": 0.5}
WEAR_K = {"rust0": 1.8, "rust1": 1.8, "oil": 1.0}
# 道床の肩: まくらぎの上面の高さの平らな肩を ±BALLAST_SHOULDER まで延ばし、そこから床（±1.9）まで斜面（ラウンド 5）
BALLAST_SHOULDER = dim("rail.ballast_top_half", 1.45)
_BALLAST_BOTTOM = dim("rail.ballast_bottom_half", 1.9)
# 雪の絵: 積もったばかりの雪（汚れの帯もまくらぎも雪。レールだけが出る。ラウンド 6）。道床の雪は地面の雪と同じ青みで明るく（ラウンド 7）
SNOW_BED_RGB = shared_parts.TRACK["snow_bed"]

_snow_bed = ("ami_snow_bed", SNOW_BED_RGB) + tuple(R.SNOW_SKIN["ballast"][2:])
_wear = {}
for _n, _u, (_lo, _hi), _t, _ in R.TRACK_WEAR:
    _t = WEAR_T.get(_n, _t)
    _wear[_n] = R.track_noise(f"ami_track_{_n}", _away(R._mix(R._BALLAST_RGB, _lo, _t), WEAR_K[_n]),
                              _away(R._mix(R._BALLAST_RGB, _hi, _t), WEAR_K[_n]), 3.0)


def _lifted(shape, dz):
    """形 shape を dz だけ上げる（汚れの帯を、まくらぎの間を埋めた砕石の上に出す）。"""
    def lifted(path, k):
        geo = shape(path, k)
        if geo is None:
            return None
        verts, faces = geo
        return [v + type(v)((0, 0, dz)) for v in verts], faces
    return lifted


def _rail_shape(side):
    def shape(path, k):
        a, b = RAIL_IN * k, RAIL_OUT * k
        prof = [(a, R.RAIL_Z0), (b, R.RAIL_Z0), (b, RAIL_Z1), (a, RAIL_Z1)]
        return R.sweep(path, [(side * u, v) for u, v in prof][::side])
    return shape


_FILL_HALF = R.SLEEPER_LEN / 2 + 0.05
_rail_mat = ("rail_side", RAIL_SIDE_RGB) + tuple(next(p for p in R.TRACK_PARTS if p.name == "railL").material[2:])
_old = {p.name: p for p in R.TRACK_PARTS + R.TRACK_EXTRAS}
_BALLAST_SECTION = [(-_BALLAST_BOTTOM, 0.0), (_BALLAST_BOTTOM, 0.0), (BALLAST_SHOULDER, EMBED_TOP - 0.001), (-BALLAST_SHOULDER, EMBED_TOP - 0.001)]
_BALLAST_REPLACE = dict(
    _REPLACE,
    ballast=dataclasses.replace(_old["ballast"], shape=R.bed_to_edge(_BALLAST_SECTION)),
    sleeper=dataclasses.replace(_old["sleeper"], shape=_sleeper_shape),
    sleeper_rust=dataclasses.replace(_old["sleeper_rust"], shape=_sleeper_rust_shape),
    railL=R.Part("railL", "rail", "gauge", _rail_mat, _rail_shape(-1)),
    railR=R.Part("railR", "rail", "gauge", _rail_mat, _rail_shape(1)),
    **{_n: R.Part(_n, _old[_n].datum, _old[_n].width, _m, _lifted(_REPLACE.get(_n, _old[_n]).shape, EMBED_TOP - R.BALLAST_H),
                  _old[_n].group) for _n, _m in _wear.items()})
_BALLAST_PARTS = (
    R.Part("rail_head", "rail", "gauge", ("rail_head", RAIL_HEAD_RGB, 0.4, 0.0),
           R._strip_shape(RAIL_IN + 0.01, RAIL_OUT - 0.01, RAIL_Z1 + 0.001, 0.004)),
    R.Part("ballast_fill", "rail", "gauge", _old["ballast"].material,
           # 道床（rail.ballast_h）が下面より低いときは作らない（断面が裏返る）
           lambda path, k: None if EMBED_TOP <= R.BALLAST_H - 0.01 else R.sweep(
               path, [(-_FILL_HALF * k, R.BALLAST_H - 0.01), (_FILL_HALF * k, R.BALLAST_H - 0.01),
                      (_FILL_HALF * k, EMBED_TOP), (-_FILL_HALF * k, EMBED_TOP)])),
)
_BALLAST_SKIN = {"ballast": _BALLAST_STONE, "ballast_fill": _BALLAST_STONE,
                 "sleeper": R.track_noise("ami_track_sleeper", *SLEEPER_RGB, 5.0)}
_BALLAST_SNOW_SKIN = dict({_n: _snow_bed for _n in ("ballast", "ballast_fill", "base", "oil", "rust0", "rust1", "sleeper_rust", "sleeper")})

# ---- 弾性まくらぎ直結軌道（ami_rail_concrete。#62）。在来線の部品（まくらぎ・レール・汚れ・車止め）と寸法をそのまま使い、
# 道床だけを砕石からコンクリートの平らな面にする（在来線とは道床で見分ける。2026-11-21、ユーザーの決定）。道床の高さ・底の幅は
# 在来線の道床と同じ（壁・架線・基盤と噛み合う）。まくらぎのゴムの靴（防振材）の縁は、画面で 1px 未満（docs/reference/way-detail-measures.md の 12 章）で、
# 0.12 まで広げてもまくらぎの間が暗くなるだけで靴に見えなかったので描かない。中央の排水溝も描かない（くどさ。11 章）
# 道床の上面の半幅。在来線の肩（BALLAST_SHOULDER）と同じで、そこから底（±1.9）まで同じ斜面。外形は在来線と同じになる。
# 1.75（ほぼ垂直の縁）では奥の縁が在来線より 1px 外まで塗られ、坂の寄り・継ぎ目のずれが在来線より 0.5px 大きかった。
# 1.55〜1.65 でもシートの塗りが在来線より外へ出たので、在来線と同じ所で止めた（2026-11-21、ユーザーの決定）
CONC_BED_HALF = BALLAST_SHOULDER
CONC_BED_RGB = ((0.47, 0.47, 0.46), (0.56, 0.56, 0.55))  # 道床のコンクリート（まくらぎより暗い。赤みを足さない: slope_measure.py がレールを「赤 − 青」で探す）
CONC_BED_GRAIN = 25.0  # まだらの細かさ（打ち放しの肌。壁・基盤のコンクリートと同じ Scale）
_CONC_BED = R.track_noise("ami_conc_bed", *CONC_BED_RGB, CONC_BED_GRAIN)
# 精細化のラウンド 1（#922。2026-12-19、ユーザー「おすすめの組」。値の決め方は docs/records/2026-12-19_ami-rail-variants-refine-round1.md）:
#   2a: 道床を上面の長方形（_CONC_TOP_SECTION）と左右ののり面の三角（部品 conc_slope）に分け、のり面の色を CONC_SLOPE_DARK 倍にする
#       （在来線の 5shdark と同じく、道床の側の暗い縁で地面・床と分ける）。外形は前と同じ。直結・ラダー・FFU の全部の版（基盤・高架・橋も。「そろえる」）。
#       のり面の部品は bed_fills にも入れる（分岐の絵では bed_fills の名前の部品だけが走行面の経路で作られ、入れないと T字の経路の斜めの延長に沿って
#       のり面が輪郭の外へ伸びた。すき間埋めの板は中心の幅 0.1・地面すれすれにして道床の下に隠す）。法線の向きで材質を暗くする作りは、
#       2 段の坂で上面も暗くなったので採らなかった
#   3b: 直結の道床だけを CONC_DIRECT_DARK 倍に暗くして、まくらぎを浮かせる（ラダー・FFU の道床は今のまま）。のり面はその色にさらに 2a の暗さを掛ける
CONC_SLOPE_DARK = 0.55
CONC_DIRECT_DARK = 0.70
_CONC_TOP = EMBED_TOP - 0.001
_CONC_TOP_SECTION = [(-CONC_BED_HALF, 0.0), (CONC_BED_HALF, 0.0), (CONC_BED_HALF, _CONC_TOP), (-CONC_BED_HALF, _CONC_TOP)]


def _scaled(rgbs, f):
    return tuple(tuple(min(1.0, x * f) for x in c) for c in rgbs)


def _conc_slope_shape(beyond=0.5):
    """道床ののり面（肩 CONC_BED_HALF から底 _BALLAST_BOTTOM）の左右の三角。行き止まりは道床と同じく beyond まで延ばす（R.bed_to_edge）"""
    sides = [R.bed_to_edge([(s * CONC_BED_HALF, 0.0), (s * _BALLAST_BOTTOM, 0.0), (s * CONC_BED_HALF, _CONC_TOP)][::s], beyond) for s in (1, -1)]

    def shape(path, k):
        geos = [g for g in (f(path, k) for f in sides) if g is not None]
        return R.merge(geos) if geos else None
    return shape


CONC_DIRECT_BED_RGB = _scaled(CONC_BED_RGB, CONC_DIRECT_DARK)
_CONC_SLOPE_PART = R.Part("conc_slope", "bed", "bed", ("conc_slope", _scaled(CONC_BED_RGB, CONC_SLOPE_DARK)[0]), _conc_slope_shape())
_CONC_PARTS = _BALLAST_PARTS + (_CONC_SLOPE_PART,)
_CONC_BED_FILLS = dict(R.BED_FILLS, conc_slope=(0.1, 0.0002, 0.0006))
_CONC_SLOPE = R.track_noise("ami_conc_slope", *_scaled(CONC_BED_RGB, CONC_SLOPE_DARK), CONC_BED_GRAIN)
_DIRECT_BED = R.track_noise("ami_conc_direct_bed", *CONC_DIRECT_BED_RGB, CONC_BED_GRAIN)
_DIRECT_SLOPE = R.track_noise("ami_conc_direct_slope", *_scaled(CONC_DIRECT_BED_RGB, CONC_SLOPE_DARK), CONC_BED_GRAIN)
_CONC_REPLACE = dict(_BALLAST_REPLACE, ballast=dataclasses.replace(_old["ballast"], shape=R.bed_to_edge(_CONC_TOP_SECTION)))
_CONC_SKIN = dict(_BALLAST_SKIN, ballast=_CONC_BED, ballast_fill=_CONC_BED, conc_slope=_CONC_SLOPE)
_CONC_SNOW_SKIN = dict(_BALLAST_SNOW_SKIN, conc_slope=_snow_bed)
_DIRECT_SKIN = dict(_BALLAST_SKIN, ballast=_DIRECT_BED, ballast_fill=_DIRECT_BED, conc_slope=_DIRECT_SLOPE)

# ---- フローティング・ラダー軌道（ami_rail_ladder。#67）。路盤は弾性まくらぎ直結軌道のコンクリートの道床（形・塗りの範囲は在来線と同じ）。
# 横に並ぶまくらぎの代わりに、レールの下に PC の縦梁を 2 本通し、梁の間を暗い帯（路盤が低く見える所）にし、鋼管の継材を
# タイル 1 辺に 4 本（LADDER_TIE_PITCH。タイルの継ぎ目でそろう）渡す。在来線・直結軌道（まくらぎ 16 本）とは、途切れない 2 本の梁と梁の間の
# 暗い帯で、スラブ（幅の広い板と黒い締結装置）とは梁の細さで見分ける（2026-11-21、ユーザーの決定）。本物の梁の幅・継材の間隔は
# 確かめていない（鉄道総研のページの本文に無い）ので、画面の見え方から決めた（docs/reference/way-detail-measures.md の 12 章: 1 単位 ≈ 7.2px）。
# 本物で 1px 未満の継材は太らせる。T字・十字・分岐の絵の斜めの部分（分岐の側）は、梁ではなく在来線のまくらぎにする（LADDER_DIAG）。
# 雪の絵は在来線・直結軌道と同じく、積もったばかりの雪（梁・継材も雪）で、雪では見分けない（#70 の決定に合わせる）
# 縦梁の、経路の中心からの横の範囲（幅約 3.1px、梁の間は約 4.3px）。梁の間は 1/2 の画面でほぼ 2px になり、2×2 の平均で縁が
# 粒にならない（#89 で内側の縁を 0.23 → 0.30。梁の間が約 1.65px だと、縁が 1 画素ごとに明暗に割れた）
# 外の縁は精細化のラウンド 1（#922。4a）で 0.73 → 0.84 に太らせた（内の縁 0.30 は #89 の値のまま）。画面での効きは小さく、効いているのは梁の間の暗さ
LADDER_BEAM = (dim("rail.ladder_beam_in", 0.30), dim("rail.ladder_beam_out", 0.84))
LADDER_TIE_PITCH = 2.5        # 継材の間隔（タイル 1 辺 10 に 4 本）
LADDER_TIE_W = 0.2            # 継材の線路に沿う幅（約 1.4px。本物の鋼管は 1px 未満）
LADDER_TIE_RGB = ((0.50, 0.50, 0.50), (0.58, 0.58, 0.58))  # 継材（鋼管の灰）。暗い帯の上で明るく見える
LADDER_GAP_RGB = ((0.04, 0.04, 0.04), (0.07, 0.07, 0.07))  # 梁の間の暗い帯（赤みを足さない）。#922 の 4a で 0.10〜0.16 から暗くした
_BEAM_Z0, _BEAM_Z1 = R.SLEEPER_Z - R.SLEEPER_H / 2, R.SLEEPER_Z + R.SLEEPER_H / 2  # まくらぎと同じ高さ（上面にレールが載る）
_GAP_Z = OIL_Z + EMBED_TOP - R.BALLAST_H  # 梁の間の帯は、在来線の油の帯と同じ高さ（汚れの帯より上）


def _beam_shape(path, k):
    a, b = LADDER_BEAM[0] * k, LADDER_BEAM[1] * k
    return R.merge([R.sweep(path, [(s * a, _BEAM_Z0), (s * b, _BEAM_Z0), (s * b, _BEAM_Z1), (s * a, _BEAM_Z1)][::s]) for s in (1, -1)])


def _ties(path):
    """経路 path に渡す継材の (位置, 向き角)。直線と同じく辺から半ピッチの位置で、行き止まり（片方の端だけがタイルの中）は
    レールの末端にも 1 本置く（末端の手前は半ピッチに詰まる。#658、2026-12-12、ユーザーの判断 384）。"""
    ties = R.along(path, *_sleeper_fit(path, LADDER_TIE_PITCH, LADDER_TIE_PITCH / 2))
    if len(path) == 2 and R._inner(path[0]) != R._inner(path[1]):
        d = path[1] - path[0]
        ties.append((path[0] if R._inner(path[0]) else path[1], math.atan2(d.y, d.x)))
    return ties


def _tie_shape(path, k):
    z0 = _GAP_Z + 0.0015  # 暗い帯の上から梁の上面まで
    if z0 >= _BEAM_Z1:  # 道床（rail.ballast_h）を梁の上面まで上げると継材は埋まる（高さが負の箱を作らない）
        return None
    boxes = [R.box(p.x, p.y, (z0 + _BEAM_Z1) / 2, LADDER_TIE_W, (LADDER_BEAM[0] + 0.05) * 2 * k, _BEAM_Z1 - z0, rot=ang)
             for p, ang in _ties(path)]
    return R.merge(boxes) if boxes else None


# 部品の名前は在来線のもの（sleeper・sleeper_rust・oil）を使い、雪の差し替え（_BALLAST_SNOW_SKIN）がそのまま効くようにする
_LADDER_REPLACE = dict(
    _CONC_REPLACE,
    sleeper=dataclasses.replace(_old["sleeper"], shape=_beam_shape),
    sleeper_rust=dataclasses.replace(_old["sleeper_rust"], material=R.track_noise("ami_ladder_tie", *LADDER_TIE_RGB, 5.0), shape=_tie_shape),
    oil=dataclasses.replace(_old["oil"], material=R.track_noise("ami_ladder_gap", *LADDER_GAP_RGB, 3.0),
                            shape=R.centre_strip_shape(LADDER_BEAM[0] + 0.02, _GAP_Z, 0.001)),
)
LADDER_DIAG = {n: _BALLAST_REPLACE[n] for n in ("sleeper", "sleeper_rust", "oil")}  # 分岐の側（斜めの部分）は在来線のまくらぎ
_LADDER_SKIN = _CONC_SKIN  # 路盤は直結軌道の道床、梁は PC でまくらぎと同じ色

# 行き止まりのレールの終点（車止めの位置）: 閉じた側のタイルの端から、タイル 1 辺のこの割合の所（ユーザーの指摘、2026-11-17。
# blender-poc はタイルの中心 = 0.5）。道床はタイルの端まで
END_FROM_EDGE = 0.25

# 高速線の基準面: bed・rail は在来線のまま（壁・架線・橋脚と噛み合う）。コンクリート道床（slab_bed）はレールと同じ下げ幅にする
_SLAB_DATUMS = dict(_DATUMS, slab_bed=_DATUMS["rail"])

# 旧描画位置（SIS に合う。#26。ADR 0011）: 基準面を動かさず（絵の位置 = 地面の位置）、持ち分を手前へはみ出させない。blender-poc の旧描画位置
# （TRACK_PROFILES["old"]）と同じ。blender-poc は SIS の新幹線の線路と段なくつながることを確かめてある
_OLD_DATUMS = R.FLAT
# 線路の壁は、分岐・十字で通り道を抜いた残りの短い壁（辺まで 0.4 ほど）を描かない。隣の壁の端に暗い欠片が出た（#1006）
_WALL_STUBS_MIN = 0.5
# 新描画位置は、隣の腕の直線の壁の切れ（長さ 0.71）が角をつなぐ壁の両端に出っ張るので、閾値を上げる（#1259）。0.75 より短い本物の壁は無い
# （ami_rail_ballast_base_single の分岐のセルで数えた切れの長さは、消える側が最大 0.71、残る側が最小 2.54。2026-12-24）
_NEW_WALL_STUBS_MIN = 0.75

# ---- 木まくらぎ軌道（ami_rail_wood。#476）。在来線の部品と砕石の道床のまま、まくらぎだけを焦げ茶の木にする。
# 雪の絵は、雪をかぶったまくらぎを淡く出す（在来線の雪の絵はまくらぎが見えない）
# 色は精細化のラウンド 1（#922。6b）で赤みを足した防腐木（前は 0.11・0.075・0.05 〜 0.19・0.135・0.09）。赤み（R − B）は明るい側で 0.185 と
# レールの側面（0.15）を超えるが、slope_measure.py の測りが狂わないことを確かめた（記録 docs/records/2026-12-19_ami-rail-variants-refine-round1.md）
WOOD_SLEEPER_RGB = ((0.17, 0.075, 0.045), (0.26, 0.12, 0.075))
_WOOD_SKIN = dict(_BALLAST_SKIN, sleeper=R.track_noise("ami_wood_sleeper", *WOOD_SLEEPER_RGB, 5.0))
_WOOD_SNOW = dict(_BALLAST_SNOW_SKIN, sleeper=R.track_noise("ami_wood_sleeper_snow", (0.60, 0.585, 0.575), (0.74, 0.73, 0.725), 5.0))

# 軌道の種類ごとの描き分け（catalog.Track.key → TRACK_PROFILES のキー）。label は描いた直後の仮の字（配る絵は icons.py が dat の topspeed から書く）
TRACK_SETTINGS = {
    catalog.RAIL_WOOD.key: {"label": "120", "skin": _WOOD_SKIN, "snow_skin": _WOOD_SNOW, "replace": _BALLAST_REPLACE,
                            "parts": _BALLAST_PARTS},
    catalog.RAIL_BALLAST.key: {"label": "160", "skin": _BALLAST_SKIN, "snow_skin": _BALLAST_SNOW_SKIN, "replace": _BALLAST_REPLACE,
                               "parts": _BALLAST_PARTS},
    catalog.RAIL_CONCRETE.key: {"label": "240", "skin": _DIRECT_SKIN, "snow_skin": _CONC_SNOW_SKIN, "replace": _CONC_REPLACE,
                                "parts": _CONC_PARTS, "bed_fills": _CONC_BED_FILLS},
    catalog.RAIL_LADDER.key: {"label": "360", "skin": _LADDER_SKIN, "snow_skin": _CONC_SNOW_SKIN, "replace": _LADDER_REPLACE,
                              "parts": _CONC_PARTS, "diag_replace": LADDER_DIAG, "bed_fills": _CONC_BED_FILLS},
    # 高速線（スラブ軌道）: 部品は sheetlib の slab_parts。レール・基準面・カーブや行き止まりの作りは在来線と同じ
    catalog.RAIL_SLAB.key: {"label": "480", "datums": _SLAB_DATUMS, "track_parts": R.SLAB_TRACK_PARTS, "bed_fills": R.SLAB_BED_FILLS,
                            "replace": R.SLAB_WEAR_REPLACE, "snow_skin": R.SLAB_SNOW_SKIN},
}

# 旧描画位置の線路（#26）: 新と同じ部品・材質・寸法で、基準面だけを動かさない（datums・spill を上書きする。坂のタイルだけは slope_spill で新と同じ 1 行。#1961）。下の手前の道床（#1141）は広げる形を写さず、色だけそろえる（#1951）
for _t in catalog.OLD_TRACKS:
    TRACK_SETTINGS[_t.key] = dict(TRACK_SETTINGS[_t.key[:-len(catalog.OLD)]], datums=_OLD_DATUMS, spill=0, slope_spill=1 * R.SCALE)

# スラブの雪の色は、ほかの線路の道床の雪（SNOW_BED_RGB）にそろえる（#1418）。旧描画位置の版は元の色のままにするので、旧の設定を導いた後で差し替える
TRACK_SETTINGS[catalog.RAIL_SLAB.key] = dict(TRACK_SETTINGS[catalog.RAIL_SLAB.key], snow_skin=dict(
    TRACK_SETTINGS[catalog.RAIL_SLAB.key]["snow_skin"], slab_bed=_snow_bed, slab_fill=_snow_bed, slab=_snow_bed, slab_notch=_snow_bed,
    rust0=_snow_bed, rust1=_snow_bed, oil=_snow_bed, sleeper_rust=_snow_bed, base=_snow_bed))

# ---- 手前の道床（#1141）。新描画位置では道床をレールより 2px 少なく下げるので、直線の道床が奥より手前で 1px 狭く、南北の線は手前ののり面が日陰で
# 暗いので、奥のほうが広く見えた。手前の側だけを外へ広げ、夏は日陰の側ののり面を明るくする。雪は広げるだけで明るくしない（ユーザーの決定）。
# 効くのは手前が狭い種類だけ（_NEAR_SLOPES と、下の狭軌・1 マス複線・FFU）。スラブは手前が狭くないので、上の設定のまま変えない。
# 旧描画位置も手前は狭くないので広げないが、のり面の色は新にそろえる（#1951）
NEAR_WIDEN = 0.16      # 手前の肩と裾を外へ出す量（直線の画面の縦で約 1px）
NEAR_LIT_GAIN = 1.32   # 日陰の側ののり面の、夏の色の倍率（砕石・狭軌の土）
NEAR_LIT_GAIN_CONC = 1.65  # 同じくコンクリの道床。のり面の色がもともと暗い（CONC_SLOPE_DARK）ので、奥ののり面と同じ明るさになる所まで上げる
# 手前ののり面に重ねる部品 → 明るくする強さ。near_sun（日の当たる東西の手前と、縦向きの斜めの左）は明るくせず、まだらだけを替える
_NEAR_LITS = {"near_lit": 1.0, "near_lit_half": 0.5, "near_sun": 0.0}
NEAR_SUN_GRAIN = 14.0  # near_sun の砕石のまだらの細かさ。BALLAST_GRAIN のままだと、東西の手前に暗い縦の筋がタイルごとに同じ列へ出た
_NEAR_DIAG_HALF = 0.5  # 狭軌・複線の、縦向きの斜めを広げる量の倍率（_near_sides の diag）
# 分岐の絵でも走行面の経路で作られるように bed_fills に入れる（conc_slope と同じ理由。板は道床の下に隠す）
_NEAR_FILLS = {_n: (0.1, 0.0002, 0.0006) for _n in _NEAR_LITS}


def _near_sides(path, diag=1.0):
    """経路の左右の道床の (断面の u の符号, 広げる量, 明るくする強さ)。側の向き（外向きの法線）だけで決めるので、経路の向きを逆にしても同じ。
    広げる量: 直線と画面で横向きの斜めは手前だけ、縦向きの斜めは左右とも NEAR_WIDEN の diag 倍。
    1 で画面の 1px（斜めの横幅の倍率も掛かる）になり、直線の手前と揃って下の角の出っ張りが 1px で済む。0.5 では届かず 2px 出た。
    1 にすると上の角は出るので、上の角が前の絵より出てしまう狭軌・複線は 0.5（_NEAR_DIAG_HALF）。
    明るくする強さ: 南北の手前（東）と縦向きの斜めの右は 1、横向きの斜めの手前は 0.5、東西は手前に日が当たるので 0"""
    dx, dy = path[-1].x - path[0].x, path[-1].y - path[0].y
    length = math.hypot(dx, dy)
    out = []
    for side in (1, -1):
        nx, ny = side * dy / length, -side * dx / length
        widen = NEAR_WIDEN * min(1.0, max(0.0, 1 + nx - ny) * diag)
        lit = min(1.0, nx * nx + max(0.0, nx * ny)) if nx > 1e-3 else 0.0
        out.append((side, widen, lit))
    return out


def _cut_branch(path):
    """分岐の絵の斜めの枝は、手前を広げた道床を本線の側のタイルの辺で止める。辺の外へ伸ばすと、広げた分が本線の奥の縁から 1〜2px はみ出た（#1266）"""
    return path.cut_at_main() if isinstance(path, SwitchBranch) else path


def _near_bed_shape(top, bottom, beyond, diag):
    """手前を広げた道床。top・bottom は上面・底の半幅（同じ値なら、のり面の無い長方形）"""
    def shape(path, k):
        path = _cut_branch(path)
        (_, right, _), (_, left, _) = _near_sides(path, diag)
        return R.bed_to_edge([(-bottom - left, 0.0), (bottom + right, 0.0), (top + right, EMBED_TOP - 0.001), (-top - left, EMBED_TOP - 0.001)],
                             beyond)(path, k)
    return shape


def _near_slope_shape(top, bottom, beyond, diag, lit=None, widen=NEAR_WIDEN):
    """手前を広げた道床の、左右ののり面の三角。lit を渡すと、手前の側のうち明るくする強さがその値の側だけを、下の面をわずかに覆う大きさで作る。
    widen は手前を広げる量（旧描画位置は 0 で、色だけを重ねる。#1951）"""
    def shape(path, k):
        path = _cut_branch(path)
        over_u, over_z = (0.0, -0.001) if lit is None else (0.004 if lit else 0.0, 0.001)  # near_sun は裾を出さない（坂で縁に点が並ぶ）
        sides = [(s, w * widen / NEAR_WIDEN, side_lit) for s, w, side_lit in _near_sides(path, diag)
                 if lit is None or (w > 0 and abs(side_lit - lit) < 0.2)]
        geos = [R.bed_to_edge([(s * (top + w), 0.0), (s * (bottom + w + over_u), 0.0), (s * (top + w), EMBED_TOP + over_z)][::s], beyond)(path, k)
                for s, w, side_lit in sides]
        return R.merge(geos) if geos else None
    return shape


def _near_beds(top=BALLAST_SHOULDER, bottom=_BALLAST_BOTTOM, conc=False, beyond=0.5, diag=1.0):
    """手前を広げた道床の部品（名前 → 部品）。diag は _near_sides。conc はコンクリの道床（上面の長方形と、のり面の部品 conc_slope に分かれる）"""
    beds = {"ballast": dataclasses.replace(_old["ballast"], shape=_near_bed_shape(top, top if conc else bottom, beyond, diag))}
    if conc:
        beds["conc_slope"] = dataclasses.replace(_CONC_SLOPE_PART, shape=_near_slope_shape(top, bottom, beyond, diag))
    beds.update(_near_lit_parts(top, bottom, beyond, diag))
    return beds


def _near_lit_parts(top=BALLAST_SHOULDER, bottom=_BALLAST_BOTTOM, beyond=0.5, diag=1.0, widen=NEAR_WIDEN):
    """手前ののり面に重ねる部品（_NEAR_LITS）。引数は _near_beds・_near_slope_shape"""
    return {n: R.Part(n, "bed", "bed", _old["ballast"].material, _near_slope_shape(top, bottom, beyond, diag, lit, widen)) for n, lit in _NEAR_LITS.items()}


def _with_near_bed(setting, name, slope_rgb, grain, gain, sun_grain, beds):
    """描き分け setting の道床を beds（_near_beds）にする。slope_rgb・grain・gain・sun_grain は、のり面の色・まだらの細かさ・明るくする倍率・near_sun のまだらの細かさ。name は材質の名前に使う"""
    lit_skin = {n: R.track_noise(f"ami_{n}_{name}", *_scaled(slope_rgb, 1 + (gain - 1) * lit), grain if lit else sun_grain) for n, lit in _NEAR_LITS.items()}
    return dict(setting, replace=dict(setting["replace"], **{n: p for n, p in beds.items() if n not in _NEAR_LITS}),
                parts=setting["parts"] + tuple(beds[n] for n in _NEAR_LITS), skin=dict(setting["skin"], **lit_skin),
                snow_skin=dict(setting["snow_skin"], **{n: _snow_bed for n in _NEAR_LITS}),
                bed_fills=dict(setting.get("bed_fills", R.BED_FILLS), **_NEAR_FILLS))


_STONE_RGB = (_stone(BALLAST_STONE_LO), _stone(BALLAST_STONE_HI))
# のり面の (材質の名前, 色, まだらの細かさ, 明るくする倍率, near_sun のまだらの細かさ)
_NEAR_STONE = ("stone", _STONE_RGB, BALLAST_GRAIN, NEAR_LIT_GAIN, NEAR_SUN_GRAIN)
_NEAR_DIRECT = ("direct", _scaled(CONC_DIRECT_BED_RGB, CONC_SLOPE_DARK), CONC_BED_GRAIN, NEAR_LIT_GAIN_CONC, CONC_BED_GRAIN)
_NEAR_CONC = ("conc", _scaled(CONC_BED_RGB, CONC_SLOPE_DARK), CONC_BED_GRAIN, NEAR_LIT_GAIN_CONC, CONC_BED_GRAIN)
_NEAR_SLOPES = {catalog.RAIL_BALLAST: _NEAR_STONE, catalog.RAIL_WOOD: _NEAR_STONE, catalog.RAIL_CONCRETE: _NEAR_DIRECT, catalog.RAIL_LADDER: _NEAR_CONC}
for _t, _slope in _NEAR_SLOPES.items():
    TRACK_SETTINGS[_t.key] = _with_near_bed(TRACK_SETTINGS[_t.key], *_slope, _near_beds(conc=_slope is not _NEAR_STONE))
    # 旧描画位置は道床の形を変えず、手前ののり面の色だけを新にそろえる（#1951）
    if _t.key + catalog.OLD in TRACK_SETTINGS:
        TRACK_SETTINGS[_t.key + catalog.OLD] = _with_near_bed(TRACK_SETTINGS[_t.key + catalog.OLD], *_slope, _near_lit_parts(widen=0.0))

# ex_switches: 分岐の追加画像（Y字分岐・三方分岐。sheetlib の track_sheet の ex_switches。#57）のセルを描く。基盤・高架の版と架線つきの壁も
# この設定を引き継ぐ（dat は blender/ami_dat.py の EX_WAYS・EX_WAYOBJS、pak への継ぎ足しは ex_graft.py）
for _t in catalog.ALL_TRACKS:
    # diag_curves: カーブを斜めの絵で表す（pak128 標準の線路と同じ。T字・十字・分岐の絵も斜めの直線）。buffer: 行き止まりの車止め
    R.TRACK_PROFILES[_t.key] = dict({"sheet": _t.way, "spill": 1 * R.SCALE, "datums": _DATUMS, "snow": True,
                                     "groups": ("body", "weathering", "buffer"), **_way_flags(_t.way),
                                     "end_from_edge": END_FROM_EDGE, "ex_switches": True}, **TRACK_SETTINGS[_t.key])

# ---------------------------------------------------------------- 狭軌（ami_narrow_*。#370）
# 在来線の部品（まくらぎ・レール・汚れ・車止め・道床）を使い回し、軌間だけを内へ寄せる（少ない物で多くのパーツ）。部品の形は横幅の倍率 k を受けるので、
# 横幅の倍率が gauge の部品（まくらぎ・汚れ・まくらぎの間の砕石・車止め）は k に NARROW_GAUGE_K を掛けて縮める（_narrow_k）。レールと頭頂面の帯は
# 太さを変えずに中心だけ寄せる（縮めると 1px を割って途切れる）。道床（bed）は NARROW_BED_K で細くする。壁・基盤・架線は作らない（catalog.py）。
# 軌間: iss の狭軌は ew のセルでレールの間 4px（標準軌は 6px。../refs/iss/release/pak128/way/rail/narrow_kt.png・standard_kt.png）。
# 1067/1435 ≈ 0.74 と iss の 2/3 の間の 0.7 にした（画面でレールの間 4px）
NARROW_GAUGE_K = 0.7
NARROW_BED_K = 0.75  # 道床の幅の倍率（底 ±1.9 → ±1.43、肩 ±1.45 → ±1.09）
_RAIL_HALF_W = (RAIL_OUT - RAIL_IN) / 2
NARROW_RAIL_C = (RAIL_IN + RAIL_OUT) / 2 * NARROW_GAUGE_K  # レールの中心の、経路の中心からの距離
NARROW_RAIL_IN, NARROW_RAIL_OUT = NARROW_RAIL_C - _RAIL_HALF_W, NARROW_RAIL_C + _RAIL_HALF_W


def _narrow_k(part, f):
    """部品 part の横幅の倍率を f 倍にする（形を作る関数に渡す k を縮める）"""
    shape = part.shape
    return dataclasses.replace(part, shape=lambda path, k: shape(path, k * f))


def _narrow_rail_shape(side):
    """狭軌のレール（在来線の _rail_shape と同じ断面で、横の位置だけ NARROW_RAIL_IN〜OUT）"""
    def shape(path, k):
        a, b = NARROW_RAIL_IN * k, NARROW_RAIL_OUT * k
        prof = [(a, R.RAIL_Z0), (b, R.RAIL_Z0), (b, RAIL_Z1), (a, RAIL_Z1)]
        return R.sweep(path, [(side * u, v) for u, v in prof][::side])
    return shape


_NARROW_BEDS = _near_beds(BALLAST_SHOULDER * NARROW_BED_K, _BALLAST_BOTTOM * NARROW_BED_K, diag=_NEAR_DIAG_HALF)  # 手前を広げる量は在来線と同じ 1px（#1141）
# 在来線で描く部品（差し替えを当てた後）から、gauge の部品を縮めた差し替え表を作る
_NARROW_REPLACE = {p.name: _narrow_k(p, NARROW_GAUGE_K)
                   for p in R.track_sheet_parts({"replace": _BALLAST_REPLACE, "parts": _BALLAST_PARTS}) if p.width == "gauge"}
_NARROW_REPLACE.update(
    railL=R.Part("railL", "rail", "gauge", _rail_mat, _narrow_rail_shape(-1)),
    railR=R.Part("railR", "rail", "gauge", _rail_mat, _narrow_rail_shape(1)),
    rail_head=R.Part("rail_head", "rail", "gauge", ("rail_head", RAIL_HEAD_RGB, 0.4, 0.0),
                     R._strip_shape(NARROW_RAIL_IN + 0.01, NARROW_RAIL_OUT - 0.01, RAIL_Z1 + 0.001, 0.004)))
# 30（軽便）: 木のまくらぎと、土と細かい砂利の道床。赤みを抑える（slope_measure.py がレールを「赤 − 青」の大きい行で探す。汚れの帯と同じ理由）
# 土の道床は在来線の砕石（_stone を掛けた後で 0.21〜0.40）と同じくらいの暗さの黄みの灰、まくらぎはそれより暗い焦げ茶（防腐剤を塗った木）
NARROW_WOOD_SLEEPER_RGB = ((0.05, 0.042, 0.035), (0.10, 0.085, 0.07))
NARROW_EARTH_RGB = ((0.26, 0.24, 0.20), (0.40, 0.37, 0.31))
NARROW_EARTH_GRAIN = BALLAST_GRAIN
_NARROW_EARTH = R.track_noise("ami_narrow_earth", *NARROW_EARTH_RGB, NARROW_EARTH_GRAIN)
_NARROW_WOOD_SKIN = {"ballast": _NARROW_EARTH, "ballast_fill": _NARROW_EARTH,
                     "sleeper": R.track_noise("ami_narrow_sleeper_wood", *NARROW_WOOD_SLEEPER_RGB, 5.0)}
# 30 の雪の絵は、雪をかぶったまくらぎを淡く出す（60 と見分ける。#373 の判断 133）
_NARROW_WOOD_SNOW = dict(_BALLAST_SNOW_SKIN, sleeper=R.track_noise("ami_narrow_sleeper_snow", (0.60, 0.585, 0.575), (0.74, 0.73, 0.725), 5.0))
NARROW_SETTINGS = {catalog.NARROW_WOOD: {"label": "30", "skin": _NARROW_WOOD_SKIN, "snow_skin": _NARROW_WOOD_SNOW},
                   catalog.NARROW_BALLAST: {"label": "60", "skin": _BALLAST_SKIN}}  # 60 は在来線の砕石・PC まくらぎ
_NARROW_SLOPES = {catalog.NARROW_WOOD: ("earth", NARROW_EARTH_RGB, NARROW_EARTH_GRAIN, NEAR_LIT_GAIN, NARROW_EARTH_GRAIN), catalog.NARROW_BALLAST: _NEAR_STONE}
for _n, _s in NARROW_SETTINGS.items():
    # 分岐の追加画像（ex_switches）は描かない: 本体は waytype を問わず ex 画像を選ぶが、AMI が ex 画像を作るのは track・tram・road の way だけ（ami_dat.py の EX_WAYS）
    R.TRACK_PROFILES[_p(_n)] = dict({"sheet": _n, "spill": 1 * R.SCALE, "datums": _DATUMS, "snow": True,
                                     "groups": ("body", "weathering", "buffer"), **_way_flags(_n), "end_from_edge": END_FROM_EDGE},
                                    fill_open=True,
                                    **_with_near_bed(dict({"snow_skin": _BALLAST_SNOW_SKIN, "replace": _NARROW_REPLACE, "parts": _BALLAST_PARTS}, **_s),
                                                     *_NARROW_SLOPES[_n], _NARROW_BEDS))

# ---------------------------------------------------------------- 1 マス複線（ami_rail_ballast_double。#1103）
# 在来線（RAIL_BALLAST）の部品・材質のまま、OTRP の車両の寄せで列車が走る位置に線路を 2 本描く。道床は 2 本の間も砂利が続く 1 つの広い面で、
# 外側ののり面は在来線と同じ。T字・十字は 2 本ずつの直線と斜めを重ね、行き止まりは 2 本とも車止め
_DOUBLE_D = catalog.RAIL_DOUBLE_OFFSET / 64 * R.TILE  # 直線の、経路の中心から線路の中心まで
_DOUBLE_DIAG_EXT = 4.0  # 斜めの線を両端で延ばす長さ（外側の線はタイルの対角線より長く残る。はみ出しは持ち分で切れる）


def _double_path(path, side):
    """経路 path を横（sweep の断面の u の向き）へ side（±1）× 寄せの量だけ動かす。side が 0 なら動かさず、斜めを延ばすだけ。
    斜めの寄せは _DOUBLE_D/√2（タイルの辺で直線と同じ点を通る。本体の vehicle_offset_defined_by_way と同じ量）"""
    d = (path[-1] - path[0]).normalized()
    diag = abs(d.x) > 1e-3 and abs(d.y) > 1e-3
    n = type(d)((d.y, -d.x)) * (side * (_DOUBLE_D / math.sqrt(2) if diag else _DOUBLE_D))
    ext = d * (_DOUBLE_DIAG_EXT if diag else 0.0)
    return [path[0] + n - ext, path[-1] + n + ext]


def _double_part(part):
    """部品 part を 2 本の線路に 1 つずつ作る"""
    def shape(path, k):
        geos = [g for g in (part.shape(_double_path(path, s), k) for s in (1, -1)) if g is not None]
        return R.merge(geos) if geos else None
    return dataclasses.replace(part, shape=shape)


_DOUBLE_REPLACE = {p.name: _double_part(p) for p in R.track_sheet_parts({"replace": _BALLAST_REPLACE, "parts": _BALLAST_PARTS})}
# 道床は 2 本の線路に 1 つ（線路の寄せの分だけ広い）。手前を広げるのも、明るくするのも外側の肩だけ（#1141）
_DOUBLE_REPLACE.update({_n: dataclasses.replace(_part, shape=lambda path, k, shape=_part.shape: shape(_double_path(path, 0), k))
                        for _n, _part in _near_beds(BALLAST_SHOULDER + _DOUBLE_D, _BALLAST_BOTTOM + _DOUBLE_D, diag=_NEAR_DIAG_HALF).items()})
R.TRACK_PROFILES[_p(catalog.RAIL_DOUBLE)] = dict(
    R.TRACK_PROFILES[catalog.RAIL_BALLAST.key], sheet=catalog.RAIL_DOUBLE, replace=_DOUBLE_REPLACE, switches=False, ex_switches=False,
    # T字・十字の道床の埋めは、広げた道床の肩まで
    bed_fills={"ballast": (_DOUBLE_D + R.BED_FILLS["ballast"][0], *R.BED_FILLS["ballast"][1:]), **_NEAR_FILLS})

# ---------------------------------------------------------------- FFU（ami_rail_ffu。#477。トンネルの中だけで使う線路）
# 弾性まくらぎ直結軌道の部品（コンクリートの道床・まくらぎ・レール・汚れ・車止め）をそのまま使い、まくらぎだけを合成まくらぎの茶にする
# 色は精細化のラウンド 1（#922。9b）で濃くした（前は 0.22・0.155・0.105 〜 0.31・0.225・0.155）。明るいコンクリの道床の上で並びが読める
FFU_SLEEPER_RGB = ((0.12, 0.085, 0.058), (0.18, 0.13, 0.09))
_FFU_SKIN = dict(_CONC_SKIN, sleeper=R.track_noise("ami_ffu_sleeper", *FFU_SLEEPER_RGB, 5.0))
R.TRACK_PROFILES[_p(catalog.FFU)] = dict({"sheet": catalog.FFU, "label": "360", "spill": 1 * R.SCALE, "datums": _DATUMS, "snow": True,
                                          "groups": ("body", "weathering", "buffer"), **_way_flags(catalog.FFU),
                                          "end_from_edge": END_FROM_EDGE, "ex_switches": True}, **_with_near_bed(
    {"skin": _FFU_SKIN, "snow_skin": _CONC_SNOW_SKIN, "replace": _CONC_REPLACE, "parts": _CONC_PARTS, "bed_fills": _CONC_BED_FILLS},
    *_NEAR_CONC, _near_beds(conc=True)))

# ---------------------------------------------------------------- 路面軌道（ami_tram。#23）
# tram（waytype=tram_track）で道路の上に重ねて敷く（ADR 0002）。コンクリートで固めた床・縁の明るい帯・レールの頭・溝・さび（sheetlib の
# tram_parts）。床は道路の路面と同じ高さ（基準面は動かさない FLAT）で、絵の基準位置と持ち分は道路と同じ ROAD_CY（spill 0）。
# pak128 標準の Tram_Track_050_A もレールは地面の菱形の位置（ref_measure で直線のずれ +0。AMI の在来線は +2）で、下げていない。
# カーブは曲線のまま（diag_curves を使わない。2026-11-17 のユーザーの指摘。docs/objects/rail.md の「路面軌道の作り」）。行き止まりのレールは在来線と同じく
# 閉じた側の端から END_FROM_EDGE で止め（床はタイルの端まで。2026-11-20 のユーザーの指摘）、車止めは置かない（道路の上に立つので）。雪の絵は道路の車道と同じく除雪された夏の絵（TRAM_SNOW_SKIN）
TRAM_KEY = catalog.profile(catalog.TRAM)
TRAM_DATUMS = R.FLAT  # tram_bed（床と縁の帯）は分岐の絵で作り直さない基準面（スラブ軌道の slab_bed と同じ考え方）
R.TRACK_PROFILES[TRAM_KEY] = {
    "sheet": catalog.TRAM, "label": "80", "spill": 0, "datums": TRAM_DATUMS, "snow": True, "anchor": R.ROAD_CY, "cy": R.ROAD_CY,
    "groups": ("body", "weathering"), "track_parts": R.TRAM_TRACK_PARTS, "replace": R.TRAM_WEAR_REPLACE,
    "snow_skin": R.TRAM_SNOW_SKIN, "end_from_edge": END_FROM_EDGE, "cell_fills": R.TRAM_CELL_FILLS, "ex_switches": True,
    # 256 で、つながる奥の辺の上の帯も塗る。土の上の軌道と道路の上の軌道の境・車庫の前で、道路がつながらない辺に塗った道路の端を覆う（#365）
    "fill_back_band": True,
    **_way_flags(catalog.TRAM),
}
# 40 km/h の版（ami_tram_stone。#475）: レールの位置と形は 80 と同じ（架線・車庫をそのまま使える）。床を石畳にし、さびの帯は敷石の目地を隠すので描かない。
# 雪の絵も同じ石畳（路面軌道は除雪されている想定）
TRAM_STONE_KEY = catalog.profile(catalog.TRAM_STONE)
# 敷石は大きめ（Scale 0.6。#998 の精細化で 0.9 から）
_TRAM_STONE_BED = lambda: R.brick_material("ami_tram_stone_bed", (0.33, 0.27, 0.21), (0.11, 0.095, 0.08), 0.6)
_TRAM_STONE_SKIN = {"tram_bed": _TRAM_STONE_BED, "tram_gore": _TRAM_STONE_BED}
R.TRACK_PROFILES[TRAM_STONE_KEY] = dict(
    R.TRACK_PROFILES[TRAM_KEY], sheet=catalog.TRAM_STONE, label="40", skin=_TRAM_STONE_SKIN,
    snow_skin=dict(R.TRAM_SNOW_SKIN, **_TRAM_STONE_SKIN),
    replace=dict(R.TRAM_WEAR_REPLACE, **{n: dataclasses.replace(R.TRAM_WEAR_REPLACE[n], shape=lambda path, k: None)
                                         for n in ("rust0", "rust1")}),
    **_way_flags(catalog.TRAM_STONE))
TRAM_KEYS = (TRAM_KEY, TRAM_STONE_KEY)

# ---------------------------------------------------------------- 跨座式モノレール（ami_monorail。#113）
# 物の並びは iss の跨座式（地上・高架の 3 版・トンネル）に合わせる（2026-11-21、ユーザーの決定）。部品は sheetlib の monorail_parts（桁と、高架の柱・腕）。
# 桁は走行面（rail）の基準面に乗せ、分岐の絵は分岐の経路の桁を描く。カーブは斜めの絵（iss と同じく dat の image[sw] などが斜めのセルを指す）、
# 近い斜めの絵は描かない（iss の dat にキーが無い）。基準面は動かさない（FLAT）ので、絵の基準位置は地面の高さ（128）。
# 雪の絵は桁の上面だけを雪にする（iss の跨座式は雪の絵を持たない。AMI のほかの way にそろえて足した）
MONORAIL_KEY = catalog.profile(catalog.MONORAIL)
MONORAIL_LABEL = "150"
R.TRACK_PROFILES[MONORAIL_KEY] = {
    "sheet": catalog.MONORAIL, "label": MONORAIL_LABEL, "spill": 1 * R.SCALE, "datums": R.FLAT, "snow": True, "anchor": 128 * R.SCALE,
    "groups": ("body",), "track_parts": R.monorail_parts() + R.monorail_detail_parts(), "snow_skin": dict(R.MONO_SNOW_SKIN, **R.MONO_DETAIL_SNOW_SKIN),
    **_way_flags(catalog.MONORAIL),
}
# 高架の 3 版（ami_monorail_elev_<版>、dat は system_type=1）: 桁を下へ深くし、桁が出入りする辺の角に柱と腕を足す（版で柱の側が違う）。
# 柱は高架の高さ（ELEV_STEPS 段）下の地面まで伸ばし、持ち分も同じだけ下へ広げる。アイコンは下の帯で高架を示す
MONORAIL_ELEV_LOWER = R.ELEV_LOWER + 4 * R.SCALE
for _v in catalog.MONORAIL_ELEV_VARIANTS:
    R.TRACK_PROFILES[catalog.profile(catalog.monorail_elev(_v))] = dict(
        R.TRACK_PROFILES[MONORAIL_KEY], sheet=catalog.monorail_elev(_v),
        track_parts=R.monorail_parts(R.MONO_BEAM_TOP - R.MONO_ELEV_BEAM_D) + R.monorail_detail_parts(True),
        cell_fills=R.monorail_pier_fills(_v, pier_paths=R.beam_pier_paths) + R.monorail_detail_fills(_v),
        lower=MONORAIL_ELEV_LOWER, band="elevated", badge=_v[0].upper(), **_way_flags(catalog.monorail_elev(_v)))

# ---------------------------------------------------------------- 懸垂式モノレール（ami_monorail_suspended。#116）
# 物の並びは iss の懸垂式（地上・高架とも front・center・back）に合わせ、支柱は way の絵に持たせる（2026-11-22、進捗管理の決定・案 A）。
# 部品は sheetlib の monorail_parts の suspended_*（空中の桁と、柱・梁）。どれも高さのある部品で、手前の側の柱・梁は手前の絵（シートの行 4〜7、
# 雪は行 12〜15）、桁と奥の側の柱・梁は奥の絵（行 0〜3、雪は行 8〜11）。並び・斜めのカーブ・近い斜め無しは跨座式と同じ。
# 高架の版は柱を高架の下の地面まで延ばし、持ち分も下へ広げる。
# end_from_edge の 0.5 は経路を動かさない値（始点はタイルの中心のまま）。指定があると、行き止まりの手前/奥をタイルの中心から測る。桁は
# タイルの端の側へ延ばすので（_to_end_wall。#1137）、無いと経路の中ほどから測って、n・w の行き止まりの桁が手前の絵に入る。電化も同じ
for _v in catalog.MONORAIL_SUSPENDED_VARIANTS:
    for _elev in (False, True):
        _n = catalog.monorail_suspended(_v, _elev)
        R.TRACK_PROFILES[catalog.profile(_n)] = dict(
            R.TRACK_PROFILES[MONORAIL_KEY], sheet=_n, track_parts=R.suspended_parts() + R.suspended_detail_parts(), tall_pad=R.MONO_TALL_PAD,
            snow_skin=dict(R.suspended_snow_skin(_elev), **R.SUSP_DETAIL_SNOW_SKIN), junction_no_shadow=tuple(_x.name for _x in R.suspended_detail_parts()), snow_groups=(R.SUSP_SNOW_GROUP,), end_from_edge=0.5,
            cell_fills=R.suspended_pier_fills(_v, _elev) + R.suspended_detail_fills(_v, _elev), rise=R.SUSP_RISE, badge=_v[0].upper(), **_way_flags(_n),
            **(dict(lower=MONORAIL_ELEV_LOWER, band="elevated") if _elev else {}))
# 電化の way-object（ami_monorail_power・ami_monorail_suspended_power。#116）: way-object のシート（奥の絵 4 行 → 手前の絵 4 行。雪の絵は無い）。
# 給電レールと碍子だけを描き、桁は holdout で置いて奥のレールを隠す（sheetlib の monorail_parts の power_*）。並びは跨座式の way と同じ
for _n, _susp in catalog.MONORAIL_POWERS.items():
    R.TRACK_PROFILES[catalog.profile(_n)] = dict(
        R.TRACK_PROFILES[MONORAIL_KEY], sheet=_n, track_parts=R.power_parts(_susp), cell_fills=R.power_insulator_fills(_susp),
        front_row=sheet_rows.WALL_FRONT_ROW, rise=R.POWER_RISE, end_from_edge=0.5, snow=False, snow_skin={}, label="E", badge="S" if _susp else None)
# 跨座式の桁は高さのある部品（monorail_parts の tall）で、持ち分を上へ MONO_RISE 行広げる（#375）。
# 懸垂式は上の dict(R.TRACK_PROFILES[MONORAIL_KEY], ...) が写すので、写し終えた後に跨座式の地上・高架だけに足す（電化は自分の rise を持つ）
for _n in (catalog.MONORAIL, *catalog.MONORAIL_ELEVS):
    # junction_no_shadow: T字・十字のセルでは桁が影を落とさない（曲がりの桁の影が直線の桁の側面に暗い三角で出た。#535）
    R.TRACK_PROFILES[catalog.profile(_n)].update(rise=R.MONO_RISE, tall_pad=R.MONO_TALL_PAD,
                                                  junction_no_shadow=("mono_beam", "mono_top", *(_x.name for _x in R.monorail_detail_parts())))

# ---------------------------------------------------------------- 基盤の版と壁の way-object（ADR 0003。#16）
# 基盤の版の way（ami_rail_ballast_base_<版>）は、通常の版の道床の下に基盤を敷き、基盤は壁の位置で止まる（壁の無い側はタイルの端まで）。
# 壁そのものは way の絵に描かず、同じ版の壁の way-object（ami_wall_rail_<版>）のシートに描く（sheetlib の wall_sheet）。
# 版の値は sheetlib の walls（both = single）。center は側壁が無く、壁の way-object は行き止まりの端の壁だけ
# （ユーザーの指摘、2026-11-17。架線つきの版では center も架線の部品を持つので、壁の way-object も同じ 4 版にそろえる）
BASE_VARIANTS = {_v: "both" if _v == "single" else _v for _v in catalog.VARIANTS}

# 行き止まりの壁はタイルの末端まで（ユーザーの指摘、2026-11-17）: 側壁を閉じた側のタイルの端まで延ばし、端の壁をタイルの端に立てる。
# レールの終点と車止めは END_FROM_EDGE のまま（タイルの中）
_EDGE_WALLS = {n: dataclasses.replace(p, shape=R.to_edge_shape(p.shape))
               for p in R.TRACK_EXTRAS for n in ("wallL", "wallR") if p.name == n}
_EDGE_WALLS["endw"] = dataclasses.replace(next(p for p in R.TRACK_EXTRAS if p.name == "endw"), name="endw_edge",
                                          shape=R.end_wall_edge_shape())


def _stop_at_end_wall(datum, ref=None):
    """行き止まりの道床を、端の壁の内側の面で止める beyond（sheetlib の bed_to_edge・slab_bed_shape に渡す。d は経路の向き）。
    タイルの外まで延ばすと、基準面の分だけ手前へ動いた道床が、端の壁の外の面の下にのぞいた（#44 の 7 番。2026-11-20）。
    壁（bed）と道床（datum）の動きが違うと（高速線のコンクリート道床は壁の 2 倍下げる）、動いた後の道床の端が、動いた後の壁の内側の面に
    来るよう、動きの差の分だけずらす（カメラの側を向く端では内へ、奥を向く端では外へ）"""
    def beyond(d):
        out = lambda m: m.to_2d().dot(-d.to_2d()) if m is not None else 0.0  # 動きのうち、タイルの外向きの分
        return -R.WALL_W + out(R.datum_move(_DATUMS["bed"] if ref is None else ref)) - out(R.datum_move(datum))
    return beyond


# 壁のある版（基盤・高架・橋）の行き止まりの道床
def _edge_beds(stop, slab_stop, near=True):
    """壁のある版の行き止まりの道床（軌道の種類ごと）。stop・slab_stop は _stop_at_end_wall の値（道床・コンクリート道床の基準面ごと）。
    コンクリの道床（直結・ラダー）は上面とのり面の 2 部品で、どちらも同じ所で止める（#922）。near は手前を広げた道床（#1141。旧は偽で、色を重ねる部品だけを足す。#1951）"""
    conc = {"ballast": dataclasses.replace(_old["ballast"], shape=R.bed_to_edge(_CONC_TOP_SECTION, stop)),
            "conc_slope": dataclasses.replace(_CONC_SLOPE_PART, shape=_conc_slope_shape(stop))}
    stone = {"ballast": dataclasses.replace(_old["ballast"], shape=R.bed_to_edge(_BALLAST_SECTION, stop))}
    if near:
        stone, conc = _near_beds(beyond=stop), _near_beds(conc=True, beyond=stop)
    else:
        stone.update(_near_lit_parts(beyond=stop, widen=0.0))
        conc.update(_near_lit_parts(beyond=stop, widen=0.0))
    return {
        # 砕石かコンクリかは、のり面の表（_NEAR_SLOPES）と同じ。木まくらぎは在来線の砕石の道床のまま（#476）なので、砕石（#927）
        **{t.key: dict(stone if slope is _NEAR_STONE else conc) for t, slope in _NEAR_SLOPES.items()},
        catalog.RAIL_SLAB.key: {"slab_bed": dataclasses.replace(next(p for p in R.SLAB_TRACK_PARTS if p.name == "slab_bed"),
                                                            shape=R.slab_bed_shape(slab_stop))},
    }


_EDGE_BED = _edge_beds(_stop_at_end_wall(_DATUMS["bed"]), _stop_at_end_wall(_SLAB_DATUMS["slab_bed"]))
# 旧: 道床も壁と同じ基準面（動かさない）なので、基準面の差は 0
_OLD_STOP = _stop_at_end_wall(_OLD_DATUMS["bed"], _OLD_DATUMS["bed"])
_EDGE_BED.update({_k + catalog.OLD: _v for _k, _v in _edge_beds(_OLD_STOP, _OLD_STOP, near=False).items()})

for _t in catalog.ALL_TRACKS:
    # 壁の way-object は軌道の種類に属さない共有の物なので、シートは catalog.WALL_TRACK（旧は WALL_TRACK_OLD）の基盤の版だけが書く
    _is_old = _t.key.endswith(catalog.OLD)
    _shared = {} if _t == (catalog.WALL_TRACK_OLD if _is_old else catalog.WALL_TRACK) else {"write_walls": False}
    for _v, _walls in BASE_VARIANTS.items():
        R.TRACK_PROFILES[_p(_t.base(_v))] = dict(
            R.TRACK_PROFILES[_t.key], sheet=_t.base(_v), walls=_walls,
            groups=("body", "base", "weathering", "buffer", "wall"),
            replace=dict(R.TRACK_PROFILES[_t.key].get("replace", {}), **_EDGE_WALLS,
                         **_EDGE_BED.get(_t.key, {})), wall_sheet=catalog.wall_rail(_v, _is_old),
            # カーブのセルを斜めの形で描き、基盤の壁の無い側を削らない（複線の直角の曲がりで、内側の線の外側半分を埋める）
            curve_cells=True,
            # 手前の壁の下の面を 1px（pak128）下げて、裾に基盤の上面がのぞくのを隠す（#1287）
            wall_foot=1,
            # 斜めのタイルの側壁は裏面を描かない。タイルの境で取った壁の切り口から壁の中（暗い）が見え、斜めの階段の下の端の角
            # （斜めの手前の壁と行き止まりの奥の壁の角）に暗い縦線が出た（#63）
            cull_diag_wall_ends=True, **_shared)

# ---------------------------------------------------------------- 架線つきの壁の way-object（ADR 0003。#17）
# 壁の way-object に架線（柱・梁・吊り金具・トロリ線。tools/blender/sheetlib/catenary_parts.py）を足した版（ami_wall_rail_<版>_catenary）。
# center は壁が無く、架線（梁・トロリ線）と行き止まりの端の壁だけ。寸法は catenary_parts の CAT_* にまとめた（docs/objects/rail.md の「架線の作り」）。
# 壁は基盤の版と同じ形で描き（groups も同じにする。手前/奥の分け方が本体の重心で決まるため）、way のシートは書かない（wall_only。
# way は基盤の版の対象が書く）。sheet は作業ファイルの名前だけに使い、基盤の版と分ける（同時に描いても work/ のセルが混ざらない）
CATENARY_LABEL = "E"  # 架線つきの壁のアイコンの文字（仮の字。アイコンのセルは blender/icons.py が書き直す。docs/objects/icons.md）
_WALL_TRACKS = ((catalog.WALL_TRACK, False), (catalog.WALL_TRACK_OLD, True))  # 新と旧（#26）
for _w, _wold in _WALL_TRACKS:
    for _v in BASE_VARIANTS:
        _base = R.TRACK_PROFILES[_p(_w.base(_v))]
        # 線路の壁だけ（トンネルの内壁は変えない）。下の架線つきの壁にも写る（高架・橋にも写るが壁を描かない）。
        # 新描画位置は、削った後も手前と奥の分け方を変えない（削ると部品の中心がずれて入れ替わり、分岐の追加画像が空になった。#1259）
        _base["wall_stubs_min"] = _WALL_STUBS_MIN if _wold else _NEW_WALL_STUBS_MIN
        _base["wall_stubs_keep_side"] = not _wold
        # 分岐・十字の、画面で縦向きの角の壁を描かない（1×16px の明るい縦線に見えた。back・front の版だけに効く。#1297）
        _base["wall_corners_drop"] = True
        R.TRACK_PROFILES[f"{_p(_w.base(_v))}_catenary"] = dict(
            _base, sheet=f"{_w.base(_v)}_cat", wall_sheet=catalog.wall_rail(_v, _wold) + "_catenary",
            groups=_base["groups"] + ("catenary", "catenary_support"), snow=False, wall_only=True, rise=R.CAT_RISE,
            wall_label=CATENARY_LABEL)

# 路面軌道の架線の way-object（ami_tram_catenary。#376。docs/objects/rail.md の「路面軌道の架線」）: 路面軌道の経路に、路面の架線の
# 柱・腕（cell_fills。R.tram_cat_fills）と、線路の架線の線を張る。路面軌道の本体は描くが、way のシートは書かない（wall_only。way-object のシートだけ）。
# 路面軌道の T字のすき間埋め（TRAM_CELL_FILLS）と、道路の端を覆う帯（fill_back_band）は way の絵のためのものなので外す。
# 線の色は、線路の架線の暗い茶より明るい灰色（線は路面の道路の上に重なり、暗い色は暗いアスファルトに溶けて見えなかった。#376）
TRAM_CAT_WIRE = ("ami_tram_cat_wire", (0.55, 0.52, 0.48), 0.5, 0.5)
# 腕の下に斜めの吊り材を足す（pak128 の路面の架線の形。#998 の精細化）。値は (柱の上端からの下がり, 柱から軌道の中心までの距離に対する割合, 棒の太さ)
TRAM_CAT_BRACE = (1.1, 0.45, 0.14)
_TRAM_CAT_FILLS = R.tram_cat_fills(extra=(("cat_brace_tram", R.catenary_parts._M_BEAM, R.tram_arm_brace(*TRAM_CAT_BRACE), None,
                                           dict(front=True)),))
R.TRACK_PROFILES[f"{TRAM_KEY}_catenary"] = dict(
    R.TRACK_PROFILES[TRAM_KEY], sheet="ami_tram_cat", wall_sheet=catalog.TRAM_CATENARY, wall_only=True, snow=False,
    groups=R.TRACK_PROFILES[TRAM_KEY]["groups"] + ("catenary",), replace=dict(R.TRAM_WEAR_REPLACE, cat_dropper=R.TRAM_CAT_DROPPER),
    cell_fills=_TRAM_CAT_FILLS, fill_back_band=False, rise=R.CAT_RISE, wall_label=CATENARY_LABEL,
    close=False,  # way-object には近い斜めの絵のキーが無い（makeobj の way_obj_writer）
    skin={n: TRAM_CAT_WIRE for n in ("cat_wire", "cat_messenger", "cat_dropper", "cat_hanger")})

# 壁の無い地上の線路の架線（#1499。ADR 0054。部品は sheetlib の catenary_ground）: 在来線の通常の版の経路・基準面に、柱と腕、線路の架線の線だけを
# 描く（wall_only）。線の部品と高さは架線つきの壁と同じ。柱つきは片持ちの奥・手前と、門型の奥・中・手前の版で、柱なし（WIRE_CATENARY）は線だけ
_GROUND_CATS = {**{_n: catenary_ground.ground_fills(_v) for _t in (catalog.POLE_CATENARY, catalog.WOODPOLE_CATENARY) for _v, _n in _t.items()},
                **{_n: catenary_ground.ground_fills(_v, "gate") for _v, _n in catalog.GATE_CATENARY.items()}, catalog.WIRE_CATENARY: ()}
_GROUND_BASE = R.TRACK_PROFILES[catalog.RAIL_BALLAST.key]
for _n, _fills in _GROUND_CATS.items():
    R.TRACK_PROFILES[_n] = dict(
        _GROUND_BASE, sheet=f"{_n}_work", wall_sheet=_n, wall_only=True, snow=False, groups=_GROUND_BASE["groups"] + ("catenary",),
        close=False,  # way-object には近い斜めの絵のキーが無い（makeobj の way_obj_writer）
        cell_fills=_fills, rise=R.CAT_RISE, wall_label=CATENARY_LABEL)
# 木柱の版（#1535）: 部品は片持ちと同じで、柱の材質だけを替える。色は源泉のやぐらの、雨ざらしで灰色がかった焦げ茶
_WOOD_POLE = ("cat_ground_wood", *onsen.GREY_WOOD_DK[2:4])
for _n in catalog.WOODPOLE_CATENARY.values():
    R.TRACK_PROFILES[_n]["skin"] = dict(R.TRACK_PROFILES[_n].get("skin", {}), cat_pole_ground=_WOOD_POLE)

# 近い斜めの分け合うタイル用の架線つきの壁（ami_wall_rail_twin_catenary）の絵。壁だけの twin と同じく、nw・sw の線は back、ne・se の線は
# front の版の斜めのセルを使う。斜めの梁だけを短くした（CAT_BEAM_REACH_TWIN。分け合うタイルの隣の線の外の壁からはみ出さない）。
# 通常の 4 版の梁は変えない（斜めの線を隣のタイルに並べた複線・3 本並びで、梁をタイルの角でつなぐため）。dat は斜めのキーだけを指す
TWIN_FROM = ("back", "front")
for _w, _wold in _WALL_TRACKS:
    for _v in TWIN_FROM:
        _cat = R.TRACK_PROFILES[f"{_p(_w.base(_v))}_catenary"]
        R.TRACK_PROFILES[f"{_p(_w.base(_v))}_twin_catenary"] = dict(
            _cat, sheet=f"{_w.base(_v)}_twcat", wall_sheet=f"ami_wall_rail_{'old_' if _wold else ''}twin_catenary_{_v}",
            # front の版のシートのアイコンはどの dat も指さない（twin の dat の icon は back の版）。icons.py が書かないので、
            # 仮の絵が配るシートに残っている。画素を変えないよう描き続ける（#753）
            wall_icon_keep=_v == "front",
            replace=dict(_cat["replace"], cat_beam=R.beam_part(R.CAT_BEAM_REACH_TWIN)), ex_switches=False,  # dat は斜めのキーだけ
            switch_wires_all=True)  # 分岐の絵のセルは指されないので、配っている絵の描き方のまま（#1614）

# ---------------------------------------------------------------- 高架の 4 版と橋脚の way（ADR 0003。#18）
# 高架の版の way（ami_rail_ballast_elev_<版>、dat は system_type=1）は、基盤の版と同じ絵（道床・基盤。基盤は壁の位置で止まる）の下に、
# 躯体（桁。sheetlib の ELEV_BODY_*）を足したもの。橋脚は描かない。壁・架線は地上と同じ way-object（ami_wall_rail_*）を重ねるので、
# 壁の way-object のシートは書かない（write_walls）。持ち分は躯体の分だけ下へ広げる（lower）。アイコンは高架の帯
for _t in catalog.ALL_TRACKS:
    for _v in BASE_VARIANTS:
        R.TRACK_PROFILES[_p(_t.elev(_v))] = dict(
            R.TRACK_PROFILES[_p(_t.base(_v))], sheet=_t.elev(_v), write_walls=False, elev_body=True,
            lower=R.ELEV_BODY_LOWER, band="elevated",
            trim_base_ends=True)  # 角の縁の外に基盤の切り口が点に見えた（#2003）。リニアの高架は 1〜2 画素なので切らない

# 橋脚の way（ami_pier_rail）: 高架の真下の地面のタイルに敷く。柱の上端は高架の躯体の下面に合わせる（sheetlib の pier_sheet）。
# 基準面は在来線と同じ（高架の床と同じ動かし方）
PIER_LABEL = "P"  # 橋脚のアイコンの文字（仮の字。アイコンのセルは blender/icons.py が書き直す。docs/objects/icons.md）
PIER_SINGLE_SIDE = 2.4  # 1 タイルだけの橋脚（線路・旧・道路）の正四角柱の一辺（#660。約 6.3 m）
# 門型の橋脚の way（ami_pier_rail_gate。#18 の追加）: 柱をタイルの角の近くに立て、上に梁を渡す（sheetlib の pier_gate_sheet）
PIER_GATE_LABEL = "G"
# 地上の単柱の橋脚の絵に入れる影（#1328）: 足元の影と、床が地面へ落とす影の帯。deck は床の中心から縁までの長さと、斜めの帯の x・y に沿った半分の長さ
PIER_SHADOW = {_k: functools.partial(elev_looks.pier_shadow, deck=_deck) for _k, _deck in (
    ("road", (R.EXPWY_WALL_U, R.EXPWY_WALL_U)), ("rail", (R.WALL_U + R.WALL_W, (R.WALL_U + R.WALL_W) * 2 ** 0.5)))}

# ---------------------------------------------------------------- 橋とトンネル（ADR 0003。#19）
# 橋（ami_rail_ballast_bridge、obj=bridge）: 欄干を描かず、壁・架線は地上と同じ way-object を橋の上に重ねる（橋の 4 版は作らない）。
# 橋は 1 つで、single の壁を重ねる（2026-11-18、ユーザーの決定）。床（基盤）と躯体は高架の single と同じ作りで、壁の外の面で止める
# （壁の外に床の縁が出ない。docs/objects/rail.md の「橋とトンネルの作り」）。端の坂の躯体（rampbody）と坂から始まる端の躯体（build_start_body）も、
# sheetlib の既定で壁の外の面までの幅になる。
# 壁は way-object が描くので、ここでは基盤を削るためだけに置き、シートには書かない（write_walls。高架の版と同じ）。
# セルは blender-poc の橋（track_bridge）と同じ並び: 行 0 の列 2・3 が平らな橋、行 1 が端の坂（Ramp・Ramp2）、行 2 が橋脚、行 3 が坂から始まる端
# （Start・Start2）。手前の絵は無い（欄干が無く、車両より手前に描く物が無い）。雪の絵は 4 行下
# 線路と道路の橋の床の下は、鋼の桁と端の台（bridge_parts。#1220。台の欠きと支承は #2125・#2130 でやめた）。橋の寸法のキーを書いた pakset では使わず、
# 躯体と箱の柱（下の BRIDGE_PIER・ROAD_GIRDER_D・ROAD_BRIDGE_PIER）で描く（橋の形を寸法が決める）
# 箱の柱（横切る向き × 沿う向き）。既定は高架の単柱の橋脚と同じ太さ。橋の柱だけを替えるキーは bridge.box_*（#532）
BRIDGE_PIER = (dim("bridge.box_across", R.PIER_SIZE * R.PIER_ACROSS_K), dim("bridge.box_along", R.PIER_SIZE), R._M_PIER)
BRIDGE_DRESS = not {"bridge.box_across", "bridge.box_along", "bridge.road_box_along", "bridge.road_girder_d", "pier.road_across"} & set(VALUES)
_PX_PER_Z = 16 * R.SCALE / R.H  # 高さ 1 の画面の px
BRIDGE_CELLS = ("ns", "ew", "up12", "up9", "up3", "up6", "up2_12", "up2_9", "up2_3", "up2_6")
for _t in catalog.ALL_TRACKS:
    _bridge_base = R.TRACK_PROFILES[_p(_t.elev("single"))]
    R.TRACK_PROFILES[_p(_t.bridge)] = dict(
        _bridge_base, sheet=_t.bridge, write_walls=False, trim_base_ends=False,  # 橋は高架の版の絵の直しを引き継がない
        groups=_bridge_base["groups"] + ("ramp",), only=BRIDGE_CELLS, starts=True, piers=True, solid=True,
        pier_box=BRIDGE_PIER, band="bridge", badge=None,
        # 端の坂の躯体の上面を基盤の下へ（低い端の角に躯体がのぞき、雪の絵で灰色の小片になった。#44）
        ramp_body_under_base=True)

# トンネル（ami_rail_ballast_tunnel、obj=tunnel）: blender-poc の坑口（sheetlib の tunnel_sheet。躯体はタイル全体の箱、口は低い側の辺）に、
# 在来線の通常の版の道床（砕石のまだら）・まくらぎ・レール・汚れを入れたもの。壁・架線は坑口のタイルにも way-object を重ねる
# （坑口の躯体は way の手前の絵で、way-object の絵より後に描かれるので、躯体の中へ入る壁・架線は躯体に隠れる。docs/objects/rail.md の「橋とトンネルの作り」）

# ---------------------------------------------------------------- 線路の基盤・高架の面のコンクリート（#78）
# 基盤の板（材質の名前 base）と高架の躯体（elev_body）を、一色から打ち放しのコンクリートにする: 元の色を中心に ±12% のまだら（粒は約 4px。
# 道路一式のコンクリート ROAD_CONCRETE と同じ振れ幅）に、約 30px の大きなしみで最大 15% 暗くする。模様はタイルの 1 辺を周期にしてあり、
# pak128 より大きいとき（256）は、粒を画素で 128 の半分の大きさにし（grain 2.5 → 5.0。#355 の「画素で 128 と同じ大きさの粒」はここでは使わない）、
# しみの濃さを最大 7% にする（しみの大きさはタイルに対して 128 と同じ）。128 と同じ粒としみでは、道路のコンクリートよりまだらが目立った
# （ユーザーの決定、2026-11-27。判断 82、#379。記録 docs/records/2026-11-27_ami-256-concrete-mottle.md）。
# タイルの辺で切れない（sheetlib の tiled_concrete_material）。継ぎ目の線は描かない。段 0〜3 と継ぎ目の案を見比べ、ユーザーが段 2・継ぎ目なしに
# 決めた（2026-11-21。リニアの防音壁と桁の上面だけは、2026-12-02 の判断 132 で継ぎ目を入れた。MAG_WALL_JOINT・BEAM_TOP_MAT。橋もそろえることも同じ日にユーザーが決めた。比べた案は blender/refine/surface_calib.py、記録 docs/records/2026-11-21_ami-surface-detail.md）。
# 線路の基盤・高架の版と、橋の床に渡す（橋の桁と台の材質は bridge_parts。寸法のキーを書いた pakset の橋では躯体にも効く）。雪の絵では基盤の上面は雪の材質のまま。
# 線路の壁（材質 wall）も地の色とまだらは同じ段 2 にする（大きな染みは無しで、笠木を付ける。#1221 の TRACK_WALL_SKIN。#83。坑口の躯体も同じだったが、#1215 で PORTAL_DRESS に替えた。今の絵と並べて見比べ、ユーザーがそろえると決めた。2026-11-21。
# 比べた案の道具 blender/wallpier_calib.py は #336 で消した、記録 docs/records/2026-11-21_ami-wall-pier-surface.md）。壁の way-object の
# シートは基盤の版の対象が書くので、基盤の版の表に wall を入れる（way のシートの壁は基盤を削るためだけに置くので、way の絵は変わらない）。
# 道路の壁は道路一式のコンクリート（ROAD_MAT_SKIN）に笠木を足した ROAD_WALL_SKIN（#1221）。
# 橋の柱の材質は bridge_parts の PILLAR（#1220。寸法のキーを書いた pakset の線路の橋は _BRIDGE_PIER_SKIN、道路の橋は道路のコンクリート）。
# 橋脚の way（単柱・門型・道路用）の形と色は、下の PIER_BODY・TRACK_GATE_SKIN（#1220）
TRACK_SURFACE = dict(amp=0.12, grain=2.5 if R.SCALE == 1 else 5.0, stain=0.15 if R.SCALE == 1 else 0.07, stain_scale=0.35)


def _track_concrete(nm, rgb):
    return lambda: R.tiled_concrete_material(f"ami_track_concrete_{nm}", rgb, **TRACK_SURFACE)


# 線路と道路のコンクリート壁の笠木（#1221）: 上の縁 2px を明るい帯に、その下の 1px を影にする。東西の壁は地面との明るさの差が小さく、縁石か床の続きに見えたため。
# 値は (高さの px, 明るさの倍率)。1px は concrete_parts.PX_Z（pak128 の画面の 1px の高さ）
WALL_CAP, WALL_CAP_SHADE = (2, 1.40), (1, 0.68)


def _wall_coping(name, make, top):
    """高さ top の壁の材質 make に、笠木と影の帯を付ける。坂の壁の端でも帯が続くよう、切り抜いた後に坂の高さを書き直す（redo）"""
    (cap, light), (shade, dark) = WALL_CAP, WALL_CAP_SHADE
    z = top - cap * concrete_parts.PX_Z
    return R.height_bands(make, name, ((-1.0, 1.0), (z - shade * concrete_parts.PX_Z, dark), (z, light)), redo=True)


# 線路の壁は、しみ（stain）を付けない。升ごとに同じ場所に出て、長い直線でくり返しが目についた（#1221）
TRACK_WALL_SKIN = {R._M_WALL[0]: _wall_coping(
    "ami_track_wall", lambda: R.tiled_concrete_material("ami_track_wall_base", R._M_WALL[1], **dict(TRACK_SURFACE, stain=0.0)), R.WALL_H)}
_TUBE_WALL_SKIN = {R._M_WALL[0]: _track_concrete(*R._M_WALL)}  # チューブ式リニアの側壁（笠木を付けない）
# 地際の汚れは橋脚の way（地面が z=0）だけ。橋の柱は本体が 1 段の絵を高さの段数だけ積むので、汚れを掛けると段ごとの縞になる
_PIER_DARK = mono_concrete("ami_pier_dark", MONO_PIER_RGB, ground=-R.PIER_FOOT, grime_flat=True)
TRACK_PIER_SKIN = {R._M_PIER[0]: _PIER_DARK}
_BRIDGE_PIER_SKIN = {R._M_PIER[0]: mono_concrete("ami_bridge_pier_dark", MONO_PIER_RGB)}
# 橋脚の way の形と色（#1220）: 張り出した頭と基礎のある柱（concrete_parts）。高架属性の橋脚は、下の段の橋脚の上に立つので基礎と地際の汚れが無い。
# 寸法のキー pier.cap_across（頭の梁）を書いた pakset では使わない（形を寸法が決める）
PIER_BODY = None if R.PIER_CAP_ACROSS is not None else concrete_parts.pier_body("ami_pier", R.PIER_TOP_OVERLAP)
PIER_BODY_ELEV = None if R.PIER_CAP_ACROSS is not None else concrete_parts.pier_body("ami_pier_elev", R.PIER_TOP_OVERLAP, ground=False)
# 門型の橋脚の柱と梁の材質の名前（sheetlib の _gate_parts の角・辺。斜めの片持ちの梁は角の名前）。形は変えず（柱の間を道路が通る）、色だけを単柱とそろえる
_GATE_CONCRETE = concrete_parts.surface("ami_pier_gate", concrete_parts.pier_color(
    R.ELEV_STEPS * R.H - R.BASE_H - R.ELEV_BODY_D, head=R.PIER_GATE_BEAM_SHOW))
TRACK_GATE_SKIN = {f"{spec[0]}_{k}": _GATE_CONCRETE
                   for spec, keys in ((R._M_PIER_POST, ("c", "ne", "nw", "se", "sw")),
                                      (R._M_PIER_BEAM, ("n", "s", "e", "w", "ne", "nw", "se", "sw")))
                   for k in keys}
TRACK_MAT_SKIN = {spec[0]: _track_concrete(*spec) for spec in (R._M_BASE, R._M_ELEV_BODY)} | TRACK_WALL_SKIN | TRACK_PIER_SKIN
for _t in catalog.ALL_TRACKS:
    for _v in BASE_VARIANTS:
        for _name in (_t.base(_v), _t.elev(_v)):
            R.TRACK_PROFILES[_p(_name)]["mat_skin"] = TRACK_MAT_SKIN
    _prof = R.TRACK_PROFILES[_p(_t.bridge)]
    _prof["mat_skin"] = TRACK_MAT_SKIN | _BRIDGE_PIER_SKIN
    if BRIDGE_DRESS:
        _prof.update(bridge_parts.rail_bridge(R.WALL_U + R.WALL_W, _prof["datums"]["bed"], _PX_PER_Z))
        _prof["mat_skin"] = TRACK_MAT_SKIN | {R._M_PIER[0]: bridge_parts.PILLAR}
# 床が砕石の線路（ami_rail_ballast_yard。#2128）: 在来線の基盤の版（center）のまま、床の材質だけを砕石にする。
# 床の模様はタイルの 1 辺を周期にし、タイルの辺で切れない（tiled_concrete_material）。色は道床の砕石の平均の YARD_FLOOR_K 倍
# （道床の明るい肩より明るくしない）、粒は道床（BALLAST_GRAIN）より少し大きくする（同じ細かさだと、引いて見たときに舗装に見えた）。
# むら（stain）は薄く小さめにする（濃いと升ごとのくり返しが見える）。むらが暗くする分だけ YARD_FLOOR_K を 1 より上げてある
YARD_FLOOR_K = 1.05
YARD_FLOOR = dict(amp=0.60, grain=8.5, stain=0.17, stain_scale=1.3, rough=0.9)
# 雪は床・道床・まくらぎを同じ雪の面にし、地面の雪と同じくらいの粒を入れる。光の当たり方による明暗を YARD_SNOW_SHADE 倍に弱め、
# その分を発光 YARD_SNOW_LIT で補う（日陰になる道床の肩が、床との間に暗い縞で見えたため）
YARD_SNOW_RGB = (0.90, 0.90, 1.0)
YARD_SNOW = dict(amp=0.20, grain=9.0, rough=0.9)
YARD_SNOW_SHADE, YARD_SNOW_LIT = 0.4, 0.52


def _yard_snow():
    name = "ami_yard_snow"
    if name in R.bpy.data.materials:
        return R.bpy.data.materials[name]
    m = R.tiled_concrete_material(name, YARD_SNOW_RGB, **YARD_SNOW)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    col = bsdf.inputs["Base Color"].links[0].from_socket
    dim_col = nt.nodes.new("ShaderNodeVectorMath")
    dim_col.operation = "SCALE"
    dim_col.inputs["Scale"].default_value = YARD_SNOW_SHADE
    nt.links.new(col, dim_col.inputs[0])
    nt.links.new(dim_col.outputs[0], bsdf.inputs["Base Color"])
    nt.links.new(col, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = YARD_SNOW_LIT
    return m


_yard_rgb = tuple((a + b) / 2 * YARD_FLOOR_K for a, b in zip(*_STONE_RGB))
_yard_base = R.TRACK_PROFILES[_p(catalog.RAIL_BALLAST.base("center"))]
R.TRACK_PROFILES[_p(catalog.RAIL_BALLAST_YARD)] = dict(
    _yard_base, sheet=catalog.RAIL_BALLAST_YARD, write_walls=False,
    # 床の材質は名前で引く（build_base は材質を組で受ける）ので、実体は mat_skin に置く
    skin=dict(_yard_base["skin"], base=("ami_yard_floor", _yard_rgb)),
    snow_skin={_n: _yard_snow if _m is _snow_bed else _m for _n, _m in _yard_base["snow_skin"].items()} | {"base": ("ami_yard_snow", YARD_SNOW_RGB)},
    mat_skin=_yard_base["mat_skin"] | {"ami_yard_floor": lambda: R.tiled_concrete_material("ami_yard_floor", _yard_rgb, **YARD_FLOOR),
                                       "ami_yard_snow": _yard_snow})  # カーブ・近い斜めの扱いは基盤の版から継ぐ（dat が指すセルも基盤の版と同じ）
# 造成中の線路（ami_rail_construction。#2142）: 在来線の通常の版の道床と同じ裾と高さの、砕石の路盤（rail_construction.py）
R.TRACK_PROFILES[_p(catalog.RAIL_CONSTRUCTION)] = rail_construction.profile(
    R.TRACK_PROFILES[catalog.RAIL_BALLAST.key], catalog.RAIL_CONSTRUCTION, _BALLAST_BOTTOM, EMBED_TOP, _cut_branch, _near_sides)
# 架線つきの壁は基盤の版の描き分けを上で写したもの（mat_skin を持たない）なので、壁の表を渡す
for _w, _ in _WALL_TRACKS:
    for _v in BASE_VARIANTS:
        R.TRACK_PROFILES[f"{_p(_w.base(_v))}_catenary"]["mat_skin"] = TRACK_WALL_SKIN
    for _v in TWIN_FROM:
        R.TRACK_PROFILES[f"{_p(_w.base(_v))}_twin_catenary"]["mat_skin"] = TRACK_WALL_SKIN

# 下路トラスの鉄橋（#1329）: 砕石の単線の橋の描き分けから、桁を主構に替える（sheetlib の through_bridge）。橋脚は 4 マスおきなので、主構の外の面（2.5）を受ける幅にする。
# 橋の中間に敷く架線は、架線つきの壁の single の版から壁と柱を除く。分岐・十字の壁の後始末のキーは、除いた壁を触るので外す
TRUSS_RGB = (0.40, 0.115, 0.075)  # べんがら色
TRUSS_PIER = (5.3, 1.5)  # 橋脚の (横切る長さ, 沿う長さ)
_TRUSS_CAT = "ami_truss_catenary"
R.TRACK_PROFILES[_TRUSS_CAT] = {k: v for k, v in R.TRACK_PROFILES[f"{_p(catalog.WALL_TRACK.base('single'))}_catenary"].items()
                                if k not in ("wall_stubs_min", "wall_stubs_keep_side", "wall_corners_drop")}
R.TRACK_PROFILES[_TRUSS_CAT].update(sheet="ami_truss_cat", wall_sheet=catalog.TRUSS_CATENARY, bridge_dress=through_bridge.strip_supports,
                                     switch_wires_all=True)  # dat は分岐の絵のセルを指さないので、配っている絵の描き方のまま（#1614）

# ---------------------------------------------------------------- リニア（ami_maglev_*。#371。範囲は ADR 0017）
# リニア 3 種を、形で名前を付けて作る（2026-11-26、ユーザーの判断 75・案 a）。手本は超電導・常電導が iss、チューブ式が marine_express
# （2026-11-27 のユーザーの指示）。部品は sheetlib の maglev_parts（寸法は手本の絵から測って、並べて合わせ直した値）。
# 超電導（ami_maglev_guideway_<版>・_elev_<版>）: 線路の基盤の版と同じ基準面・版・基盤・高架の躯体に、床の板と溝を置く。防音壁は iss と同じく
#   way の絵に焼き込み（wall_sheet を渡さない）、手前の側の壁は手前の絵（FRONT_WAYS）。壁の位置は線路の側壁と同じで、高さだけ iss の 1.9 にする。
#   高架の下は線路と同じ橋脚の way（ami_pier_rail）を敷く。在来線の描き分けは写さない（砕石の差し替え・汚れ・車止めが付いてくるため）
# ガイド（ami_maglev_guide）: U 字の側壁とコイルの way-object（電化を兼ねる）。並びはモノレールの電化と同じ（奥の絵 4 行 → 手前の絵 4 行。雪の絵は無い）。
#   基準面と絵の基準位置は超電導の way と同じ（床の上面から立てる）
# 常電導（ami_maglev_beam）: 跨座式モノレールと同じ並び（地上・高架の 3 版・トンネル）。桁の形は maglev_parts、
#   高架の柱と腕は跨座式の monorail_pier_fills に桁の下面の高さを渡す
# チューブ式（ami_maglev_tube_<版>・_elev_<版>）: 手本は marine_express（ユーザーのアドオン。2026-11-27、ユーザーの指示）。超電導と同じ
#   版・基盤・高架の躯体に、床と中央の溝を置き、側壁は線路の側壁と同じ高さ（1.2）で way の絵に焼き込む。
#   チューブ（ami_maglev_tube_cover）は way-object（輪の骨組み。電化しない）。並びはガイドと同じ
MAGLEV_LABEL = "1200"
# 精細化のラウンド（#373。2026-12-02 のユーザーの決定、判断 128〜134）で決めた材質。床・桁の上面・超電導の壁は、線路のコンクリートと同じ段（TRACK_SURFACE）
MAG_FLOOR_FINE = lambda: R.tiled_concrete_material("ami_mag_floor", (0.50, 0.50, 0.485), **TRACK_SURFACE)
MAG_STRIP_MAT = lambda: R.tiled_concrete_material("ami_mag_strip", (0.66, 0.65, 0.62), 0.06, 3.0)
MAG_GUIDE_MAT = lambda: R.tiled_concrete_material("ami_mag_guide", (0.80, 0.80, 0.78), 0.05, 3.0)
MAG_COIL_PLATES = (10 / 16, 0.40)  # コイルの板の (間隔, 長さ)
# 超電導の防音壁だけの材質: 板の継ぎ目（1.25 おきの線。線路の壁の「継ぎ目なし」（#83）を、リニアについて判断 132 で変えた）と、
# 笠木（高さ 1.48 から暗い線、1.62 から明るい帯）。mat_skin の wall はリニアの way の絵だけに効く（線路の壁・チューブ式の壁はそのまま）
MAG_WALL_JOINT = (2.5, 0.16, 0.80)
# 笠木の帯の高さ（(下の高さ, 明るさの倍率)。壁の高さは R.MAG_WALL_H = 1.9）: 壁の上の端（1.9）の下 0.42 から暗い線、0.28 から明るい帯。
# MAG_WALL_H から引き算で導かない（浮動小数点の端数で絵が変わりうる）。代わりに、帯が壁の高さを超えないことを assert で見る
MAG_WALL_BANDS = ((-1.0, 1.0), (1.48, 0.80), (1.62, 1.10))
assert all(h < R.MAG_WALL_H for h, _ in MAG_WALL_BANDS[1:]), "笠木の帯が壁の高さ（MAG_WALL_H）を超えている"
MAG_WALL_MAT = R.height_bands(
    lambda: R.tiled_concrete_material("ami_mag_wall_base", R._M_WALL[1], joint=MAG_WALL_JOINT, **TRACK_SURFACE),
    "ami_mag_wall", MAG_WALL_BANDS)
# 常電導の桁の上面: しみと、5 おきの継ぎ目（#78 の「継ぎ目なし」を、リニアについて判断 132 で変えた）
BEAM_TOP_MAT = lambda: R.tiled_concrete_material("ami_mag_beam_top", (0.62, 0.62, 0.60), joint=(5.0, 0.18, 0.70), tint=(1.04, 1.0, 0.92), **TRACK_SURFACE)
BEAM_EDGE_MAT = ("ami_mag_beam_edge", (0.30, 0.33, 0.37), 0.6)
TUBE_CURB_MAT = lambda: R.tiled_concrete_material("ami_mag_tcurb", (0.66, 0.65, 0.62), 0.06, 3.0)
TUBE_GROOVE_MAT = ("ami_mag_tgroove", (0.12, 0.12, 0.13), 0.9)
TUBE_FRAME_MAT = ("ami_mag_tube_frame", (0.62, 0.65, 0.68), 0.85, 0.0)  # 照り返し（金属）をやめ、輪の白飛びの点の列を消す
_MAG_WALLS = {n: dataclasses.replace(p, shape=R.to_edge_shape(R._wall_shape(s, wh=R.MAG_WALL_H)))
              for p in R.TRACK_EXTRAS for n, s in (("wallL", -1), ("wallR", 1)) if p.name == n}
_MAG_WALLS["endw"] = dataclasses.replace(next(p for p in R.TRACK_EXTRAS if p.name == "endw"), name="endw_edge",
                                         shape=R.end_wall_edge_shape(wh=R.MAG_WALL_H))
# カーブのセルの、辺から折れ点までの長さ（sheetlib の curve_bend。超電導・チューブ式・常電導の way と、ガイド・チューブの way-object。#1882）。
# 0.46875 は画面で 3px。基準面の下げ（bed 2px = 0.3125）で折れ点が辺の外へ出ず、隣の壁の余り（TALL_PAD 0.15）も覆い、縦向きの角の壁の
# 天端（幅 1.4px）が画素の列に載る位置が斜めのセルと同じになる長さ（0.5 では位相がずれて天端の明るい列が消えた）
MAG_CURVE_BEND = 0.46875
_MAG_GUIDEWAY = {"spill": 1 * R.SCALE, "datums": _DATUMS, "snow": True, "label": MAGLEV_LABEL, "groups": ("body", "base", "wall"),
                 "track_parts": R.guideway_parts(MAG_FLOOR_FINE, MAG_STRIP_MAT),
                 "snow_skin": dict(R.GUIDEWAY_SNOW_SKIN, mag_bedstrip=("ami_snow_mag_strip", (0.94, 0.95, 0.98), 0.9)), "replace": _MAG_WALLS,
                 # カーブは斜めの直線の形（ガイド・チューブとそろえる。ユーザーの決定、2026-12-01）。弧の壁は切り口の面が角の縦の線になった。
                 # 画面で縦向きの斜め（斜め・カーブ）の側壁は、切り口の裏面を描かない（#418）
                 # カーブのセルは、辺から直線で入ってから 45 度に折れる（MAG_CURVE_BEND。#1882）
                 # 西の隣の直線の手前の壁の端の切り口は、sw のカーブのセルに壁を 0.2 延ばして覆う（直線のセルの絵は変えない）。折れる前の
                 # 直線の部分は奥の絵に入るので、手前の絵の切り口は覆えず、角の内側に暗い縦線が出る。0.3 以上は延長の先が東の角の外の縁に
                 # 暗い列を足した（256）
                 "diag_curve_cells": True, "cull_diag_wall_ends": True, "curve_bend": MAG_CURVE_BEND, "curve_end_stubs": 0.2,
                 "rise": R.MAG_WALL_RISE, "mat_skin": dict(TRACK_MAT_SKIN, **{R._M_WALL[0]: MAG_WALL_MAT}), "ex_switches": False,
                 "end_from_edge": END_FROM_EDGE,  # 行き止まりの手前/奥をタイルの中心から測る（線路と同じ）
                 "wall_foot": 1}  # 手前の壁の裾に基盤がのぞくのを隠す（#1287。線路の基盤の版と同じ）
# チューブ式: 床と側壁の高さのほかは超電導と同じ。側壁は線路の側壁と同じ高さなので、線路の _EDGE_WALLS をそのまま使う
_MAG_TUBE = dict(_MAG_GUIDEWAY, track_parts=R.tube_track_parts(MAG_FLOOR_FINE, TUBE_GROOVE_MAT, TUBE_CURB_MAT), replace=_EDGE_WALLS,
                 rise=R.WALL_RISE, mat_skin=TRACK_MAT_SKIN | _TUBE_WALL_SKIN,
                 snow_skin=dict(R.TUBE_SNOW_SKIN, mag_tcurb=("ami_snow_tcurb", (0.92, 0.94, 0.97), 0.9),
                                mag_tgroove=("ami_snow_tgroove", (0.74, 0.77, 0.82), 0.9)))
for _kind, _setting in ((catalog.MAGLEV_GUIDEWAY, _MAG_GUIDEWAY), (catalog.MAGLEV_TUBE, _MAG_TUBE)):
    for _v, _walls in BASE_VARIANTS.items():
        for _elev in (False, True):
            _n = f"{_kind}_{'elev_' if _elev else ''}{_v}"
            R.TRACK_PROFILES[_p(_n)] = dict(_setting, sheet=_n, walls=_walls, **_way_flags(_n),
                                            **(dict(elev_body=True, lower=R.ELEV_BODY_LOWER, band="elevated") if _elev else {}))
# トンネルの坑口に描く床（壁・基盤の無い描き分け。坑口の中に防音壁が立たないように）
MAGLEV_TUNNEL_KEY = _p(catalog.MAGLEV_GUIDEWAY_TUNNEL) + "_floor"
R.TRACK_PROFILES[MAGLEV_TUNNEL_KEY] = dict(_MAG_GUIDEWAY, sheet=catalog.MAGLEV_GUIDEWAY_TUNNEL, groups=("body",), replace={})
R.TRACK_PROFILES[_p(catalog.MAGLEV_GUIDE)] = {
    "sheet": catalog.MAGLEV_GUIDE, "label": "E", "spill": 1 * R.SCALE, "datums": _DATUMS, "snow": False, "groups": ("body",),
    "track_parts": R.guide_parts(MAG_GUIDE_MAT, MAG_COIL_PLATES), "front_row": sheet_rows.WALL_FRONT_ROW, "rise": R.GUIDE_RISE,
    "diag_curves": True, "close": False, "ex_switches": False, "curve_bend": MAG_CURVE_BEND,
    # 0.5 は経路を動かさない値（始点はタイルの中心のまま）。指定があると行き止まりの手前/奥をタイルの中心から測る。側壁は端の壁まで
    # 延ばすので（track_parts の _to_end_wall。#684）、無いと経路の中ほどから測って、w・n の行き止まりの奥の側壁が手前の絵に入る
    "end_from_edge": 0.5}
MAGLEV_TUBE_TUNNEL_KEY = _p(catalog.MAGLEV_TUBE) + "_tunnel_floor"
R.TRACK_PROFILES[MAGLEV_TUBE_TUNNEL_KEY] = dict(_MAG_TUBE, sheet=f"{catalog.MAGLEV_TUBE}_tunnel", groups=("body",), replace={})
# チューブのカバー（#443）: ガラスの殻（半透明）と輪（不透明）を、3 つの版で描いて tube_glass.py が 1 枚の RGBA にする（tube_cover_sheet）。
# 本物の版（輪。シート名はカバー）、ガラスの殻だけの版、輪から斜めの枝を除いた版（T字・十字用）。後の 2 つは作業用のシート名で、dat は引かない
TUBE_GLASS_MAT = ("ami_mag_tube_glass", (0.60, 0.80, 0.92), 0.25, 0.0)  # 照り返しは描画の明るさに出て、tube_glass.py が光の筋にする
# end_from_edge=0: 行き止まりのガラスは閉じた側の辺まで通し、口は開けたままにする（ふたは付けない。手本の iss marine・marine_express と同じ。
# #655、ユーザーの判断 366）。無いと経路がタイルの中心で始まり、ガラスが途中で切れて、閉じた辺の輪だけが離れて立った
_TUBE_COVER_BASE = dict(R.TRACK_PROFILES[_p(catalog.MAGLEV_GUIDE)], label="T", rise=R.TUBE_RISE, end_from_edge=0.0)
TUBE_COVER_GLASS = f"{catalog.MAGLEV_TUBE_COVER}__glass"
TUBE_COVER_NODIAG = f"{catalog.MAGLEV_TUBE_COVER}__nodiag"
R.TRACK_PROFILES[_p(catalog.MAGLEV_TUBE_COVER)] = dict(_TUBE_COVER_BASE, sheet=catalog.MAGLEV_TUBE_COVER, track_parts=R.tube_frame_parts(TUBE_FRAME_MAT))
R.TRACK_PROFILES[_p(TUBE_COVER_GLASS)] = dict(_TUBE_COVER_BASE, sheet=TUBE_COVER_GLASS, track_parts=R.tube_glass_parts(TUBE_GLASS_MAT))
R.TRACK_PROFILES[_p(TUBE_COVER_NODIAG)] = dict(_TUBE_COVER_BASE, sheet=TUBE_COVER_NODIAG,
                                               track_parts=R.tube_frame_parts(TUBE_FRAME_MAT, skip_diag=True))
# 桁のカーブのセルは、重ねるガイドと同じ所で折る（MAG_CURVE_BEND。#1882）。T字・十字・分岐の絵の枝は、ガイドと同じく斜めの直線のまま（diag_curves）
_BEAM_CURVES = {"diag_curves": True, "curve_bend": MAG_CURVE_BEND}
_MAG_BEAMS = {catalog.MAGLEV_BEAM: (lambda z0=0.0: R.beam_parts(z0, BEAM_TOP_MAT, BEAM_EDGE_MAT), R.BEAM_TOP,
                                    # 縁の帯の雪は淡くする（雪の上の暗い 2 本線を避ける）
                                    dict(R.BEAM_SNOW_SKIN, **R.MONO_PIER_SNOW_SKIN, mag_beam_edge=("ami_snow_beam_edge", (0.66, 0.68, 0.72), 0.9)))}
for _w, (_parts, _top, _snow) in _MAG_BEAMS.items():
    R.TRACK_PROFILES[_p(_w)] = {
        "sheet": _w, "label": MAGLEV_LABEL, "spill": 1 * R.SCALE, "datums": R.FLAT, "snow": True, "anchor": 128 * R.SCALE,
        "groups": ("body",), "track_parts": _parts(), "snow_skin": _snow, **_way_flags(_w), **_BEAM_CURVES}
    _z = _top - R.BEAM_ELEV_D  # 高架の桁の下面（腕を渡す高さ）
    for _v in catalog.MAGLEV_ELEV_VARIANTS:
        _n = catalog.maglev_elev(_w, _v)
        R.TRACK_PROFILES[_p(_n)] = dict(
            R.TRACK_PROFILES[_p(_w)], sheet=_n, track_parts=_parts(_z), cell_fills=R.monorail_pier_fills(_v, _z, R.beam_pier_paths),
            lower=MONORAIL_ELEV_LOWER, band="elevated", badge=_v[0].upper(), **dict(_way_flags(_n), **_BEAM_CURVES))

# ---------------------------------------------------------------- モノレール・リニアの行き止まりの車止め（#685）
# way の地上・高架の全版に足す（sheetlib の endstop_parts）。電化・ガイド・チューブの way-object と超電導・チューブの坑口の床には
# 付けないので、それらが写した後のここで、名前を挙げて足す（跨座式・常電導の坑口は way の描き分けを写して "endstop" を持つが、
# tunnel_sheet は行き止まりを描かない）。z は置く高さ（超電導・チューブは床の上、懸垂式は桁の下に吊る。チューブの 0.24 は承認された
# 見本の値で、中央の縁石の上面より 0.06 高い）、half は緩衝器の半幅（0.6 で頭打ち）
_ENDSTOPS = (
    ((catalog.MONORAIL, *catalog.MONORAIL_ELEVS),
     dict(z=R.MONO_BEAM_TOP + R.MONO_TOP_T, half=R.MONO_BEAM_W / 2, to_wall=True, tall=True)),
    (tuple(catalog.monorail_suspended(_v, _e) for _v in catalog.MONORAIL_SUSPENDED_VARIANTS for _e in (False, True)),
     dict(z=R.SUSP_BEAM_BOT, half=0.6, hang=True, to_wall=True, tall=True)),
    ((catalog.MAGLEV_BEAM, *catalog.MAGLEV_BEAM_ELEVS[catalog.MAGLEV_BEAM]),
     dict(z=R.BEAM_TOP + R.TOP_T, half=0.85, to_wall=True, tall=True)),
    (catalog.MAGLEV_GUIDEWAYS + catalog.MAGLEV_GUIDEWAY_ELEVS, dict(z=R.MAG_FLOOR_T, half=0.6, datum="bed")),
    (catalog.MAGLEV_TUBES + catalog.MAGLEV_TUBE_ELEVS, dict(z=R.MAG_FLOOR_T + 0.24, half=0.9, datum="bed")),
)
for _names, _kw in _ENDSTOPS:
    for _n in _names:
        _prof = R.TRACK_PROFILES[_p(_n)]
        _prof["groups"] = tuple(_prof["groups"]) + ("endstop",)
        _prof["parts"] = tuple(_prof.get("parts", ())) + R.endstop_parts(**_kw)
# 常電導の桁の上の車止めは、頭が持ち分の上の端で切れるので、跨座式と同じだけ上へ広げる
for _n in (catalog.MAGLEV_BEAM, *catalog.MAGLEV_BEAM_ELEVS[catalog.MAGLEV_BEAM]):
    R.TRACK_PROFILES[_p(_n)]["rise"] = R.MONO_RISE
assert not any("endstop" in R.TRACK_PROFILES[_p(_n)]["groups"] for _n in
               (*catalog.MONORAIL_POWERS, catalog.MAGLEV_GUIDE, catalog.MAGLEV_TUBE_COVER)), "way-object に車止めが付いている"
assert not any("endstop" in R.TRACK_PROFILES[_k]["groups"] for _k in (MAGLEV_TUNNEL_KEY, MAGLEV_TUBE_TUNNEL_KEY)), "坑口の床に車止めが付いている"

# ---------------------------------------------------------------- 道路の通常の版（#21・#257）
# 断面は blender-poc の高速道路（ROAD_PROFILES["expressway"]）と同じ: 片側 1 車線、タイル全面が路面、歩道なし、路側の白線は実線
# （分岐の口は点線）。描くのは sheetlib の road_sheet（expressway=True が歩道なしの作り）。種類ごとに変えるのは中央線・路面の色・アイコン:
#   center: 中央線。生活道路は無し、一般道路は白の実線、高速道路は白の破線（区切りはタイルの辺。sheetlib の tile_dashes）
#   skin・parts: 路面・走行跡・路肩の色と形。下の「道路一式の質感」（#1217）
# カーブの形は道路の種類で違う（catalog.ROAD_CURVE_SHAPES。#259）。道路の壁（#22）は道路の種類で共通の way-object
# （docs/objects/road.md の「道路の作り」）。分岐の絵（switch 画像 1・2）の中身は sheetlib の road_sheet の switch_lines。
# T字の 1・2 は、どちらも枝の無い側を実線でふさいだ T字の形で、違いは轍（走行跡）のカーブの向きだけ（switch_ruts。向きは
# sheetlib の road_parts の SWITCH_RUT_ARCS）。十字の分岐の絵（nsew1・nsew2。固定の道具・詳細ダイアログでだけ選べる）は
# 優先道路のある十字（priority_cross。nsew1 が南北優先、nsew2 が東西優先）。どちらも 2026-11-19、ユーザーの決定
# （docs/objects/road.md の「道路の作り」）。sheetlib の road_sheet に渡す:
#   DRIVE_LEFT: 優先道路の十字の停止線の通行の側。日本は左側通行。右側通行の版を作るときは偽にしたプロファイルを別に作る
#     （停止線が進入する車線の反対の半分へ移る。今は作らない）（drive_left）
DRIVE_LEFT = True

# 道路一式の質感（精細化のラウンド 1〜3 を本番に入れたもの。#56。値の決め方は docs/records/2026-11-20_ami-road-refine-round1.md〜round3.md、
# 入れ方は 2026-11-20_ami-road-refine-production.md）。どれも AMI の道路一式（道路とその版・道路の壁・道路用の橋脚・歩道）にだけ渡し、
# sheetlib の既定（blender-poc・在来線・スラブ軌道も使う）は変えない
#   路面・走行跡・路肩（#1217・#1350）: 中立の灰。材質は無地で、骨材の粒は描いた後に road_grain.py が入れる。白線の外の路肩は車線より明るい帯。
#     生活道路・一般道路・幹線道路・路面表示（ami_mark_*。高速の分岐・合流を除く）は同じ色（"trunk"。つなぎ目で色をずらさない。#665。生活道路は走行跡が弱いぶんだけ車線の地を明るくした "local"）、高速道路は
#     見分けるために 1 段暗い（"expwy"）
#     SURF_TONES: 平らな面を描いた明るさ（0〜255。road_grain.py が 8 段に丸めた後の平均は、この値に近い。24 と 48 で切るので、端に近い値はずれる）→ 材質の色。間は直線で補う（_surf_rgb）。
#       空の光が青いので、材質は青を少し下げる
#     ROAD_SURF: 車線と路肩の明るさ。画面の平均が、無地のとき（#1217）と同じになる値
#     ROAD_WEAR: 走行跡（部品の名前 → 中央線からの (内の縁, 外の縁) の並び, 車線より明るくする量）。1 車線に車輪の跡を 2 本、縁を 2 段で
#       ぼかす（#1395。#1350 では帯 1 本だったが、轍が読めなくなった）。wear2 は線の幅が無い帯で、路面表示の交差点の中心・ラウンドアバウトの塗りの色。道路（生活道路も）の十字・三方分岐の中は、車の動線を描く別の色（JUNCTION_TONES。#1522）
#       （いちばん上の色で塗る）。塗りの明るさは、車線の幅の中の跡を均した量（WEAR_FILL。腕の平均の明るさにそろえる。#1395）。
#       生活道路は、位置と形は一般道路と同じで、明るくする量だけ LOCAL_WEAR 倍（#1598）
SURF_TONES = ((27.0, (0.0154, 0.0152, 0.0149)), (35.5, (0.0245, 0.0242, 0.0236)), (43.0, (0.0350, 0.0345, 0.0337)), (52.0, (0.0498, 0.0492, 0.0480)))
ROAD_SURF = {"trunk": dict(lane=34.0, shoulder=44.0), "expwy": dict(lane=27.5, shoulder=34.0)}
_WEAR_TRACKS = (((0.50, 1.36), (2.04, 2.90)), 8.0), (((0.66, 1.21), (2.19, 2.74)), 16.0)
WEAR_FILL = (0.72 * 8.0 + 1.10 * 16.0) / RP.EDGE_LINE  # ≈ 6.93。進捗管理が画面で腕の平均と同じ明るさと確かめた案の値（帯の幅からの厳密な平均は約 6.7。#1395）
ROAD_WEAR = {"wear0": _WEAR_TRACKS[0], "wear1": _WEAR_TRACKS[1], "wear2": (((0.0, 0.01),), WEAR_FILL)}
# 生活道路の走行跡は、幹線の明るくする量の LOCAL_WEAR 倍（#1598）。車線の地は、跡を弱めた分だけ明るくして、画面の平均を幹線・一般道路とそろえる
LOCAL_WEAR = 0.6
ROAD_SURF["local"] = dict(ROAD_SURF["trunk"], lane=ROAD_SURF["trunk"]["lane"] + (1 - LOCAL_WEAR) * WEAR_FILL)
WEAR_SCALE = {"local": LOCAL_WEAR}  # 走行跡の明るさの差の倍率（無い路面は 1）


# 交差点の車の動線（#1522。road_parts の junction_wear_parts）: 十字の中の地（oil）と、直進の跡の薄まる途中の段（wear2）の、車線の地からの明るさの差
JUNCTION_TONES = {"oil": -0.5, "wear2": 4.0}


def _surf_rgb(tone):
    (g0, c0), (g1, c1) = next((p, q) for p, q in zip(SURF_TONES, SURF_TONES[1:]) if tone <= q[0])
    t = (tone - g0) / (g1 - g0)
    return tuple(a + (b - a) * t for a, b in zip(c0, c1))


def _surf_mat(tag, key):
    """路面の材質（粒の無い無地）。key は lane・shoulder か、ROAD_WEAR の名前"""
    rgb = _surf_rgb(ROAD_SURF[tag]["lane"] + ROAD_WEAR[key][1] * WEAR_SCALE.get(tag, 1.0) if key in ROAD_WEAR else ROAD_SURF[tag][key])
    return lambda: R.noisy_material(f"ami_surf_{tag}_{key}", rgb, rgb, rough=0.9, spec=0.0)


def _road_parts():
    """道路の描き分けに足す部品: 路肩の帯と、走行跡の帯"""
    spans = {n: spans for n, (spans, _) in ROAD_WEAR.items()}
    return RP.shoulder_parts() + RP.junction_wear_parts({n: spans[n] for n in ("wear0", "wear1")})


def _junction_mat(tag, name):
    rgb = _surf_rgb(max(SURF_TONES[0][0], ROAD_SURF[tag]["lane"] + JUNCTION_TONES[name] * WEAR_SCALE.get(tag, 1.0)))
    return lambda: R.noisy_material(f"ami_surf_{tag}_junction_{name}", rgb, rgb, rough=0.9, spec=0.0)


def _road_surf_skin(tag, junction=True):
    """路面・走行跡・路肩の材質。路肩の雪のぼかし（slush）は asphalt_skin が車線の色から作る。junction は、交差点の中に車の動線を描く道路か"""
    rgb = _surf_rgb(ROAD_SURF[tag]["lane"])
    return dict(R.asphalt_skin(f"ami_{tag}", rgb, rgb, spec=0.0),
                asphalt=_surf_mat(tag, "lane"), shoulder=_surf_mat(tag, "shoulder"),
                **dict({n: _surf_mat(tag, n) for n in ROAD_WEAR}, **({n: _junction_mat(tag, n) for n in JUNCTION_TONES} if junction else {})))


def _marking_road(tag):
    """路面表示の板の路面を、下の道路と同じ帯で描く指定（marking_sheet の road。#1350）"""
    return dict(center=_surf_mat(tag, list(ROAD_WEAR)[-1]),
                layers=[(spans, _surf_mat(tag, n)) for n, (spans, _) in ROAD_WEAR.items()]
                + [(((RP.EDGE_LINE + RP.LINE_W / 2, R.TILE / 2 + 1.0),), _surf_mat(tag, "shoulder"))])


#   コンクリート（壁・基盤・高架の躯体）: 元の色を中心に ±12% のまだら（Scale 25）にして、打ち放しの肌を出す。
#     橋脚の way の柱の材質は concrete_parts の pier_body が決め（body を渡すと mat_skin は使わない）、橋の柱は表を渡す所で差し替える。坑口の躯体は PORTAL_DRESS（#1215）。
#     どれも形を作る関数の中で material(*組) を呼ぶので、材質の名前で差し替える（sheetlib の road_sheet・tunnel_sheet・pier_sheet の mat_skin）
ROAD_CONCRETE = (0.12, 25.0)
ROAD_MAT_SKIN = {
    spec[0]: (lambda nm=spec[0], rgb=spec[1]: R.noisy_material(
        f"ami_road_concrete_{nm}", tuple(x * (1 - ROAD_CONCRETE[0]) for x in rgb), tuple(x * (1 + ROAD_CONCRETE[0]) for x in rgb),
        scale=ROAD_CONCRETE[1], rough=0.9))
    for spec in (R._M_WALL, R._M_BASE, R._M_ELEV_BODY, R._M_PIER, R._M_PIER_POST, R._M_PIER_BEAM)}
# 壁の絵を描く対象だけの表（笠木つき。#1221）。道路の坑口は穴を抜く型に壁の材質を使うので、ROAD_MAT_SKIN のほうは変えない
ROAD_WALL_SKIN = ROAD_MAT_SKIN | {R._M_WALL[0]: _wall_coping("ami_road_wall", ROAD_MAT_SKIN[R._M_WALL[0]], R.EXPWY_WALL_H)}
#   雪の歩道・縁石と路肩の雪: 一色の雪（sheetlib の _SNOW）を、地面の雪に合わせて青みの色を中心に ±10% のまだら（Scale 60）と発光 0.15 にする。
#     赤を緑より上にする（青みの明るい粒が透明色 231,255,255 に近づくと sheet_audit の候補になった。docs/reference/render-tools-quirks.md の特殊色）
ROAD_SNOW_RGB, ROAD_SNOW_AMP = (0.88, 0.86, 0.97), 0.10
ROAD_SNOW = lambda: R.noisy_material("ami_road_snow", tuple(x * (1 - ROAD_SNOW_AMP) for x in ROAD_SNOW_RGB),
                                     tuple(min(1.0, x * (1 + ROAD_SNOW_AMP)) for x in ROAD_SNOW_RGB), scale=60.0, rough=0.9, emit=0.15)
# 地上の歩道と路面表示の「歩道の舗装」の雪の絵の、東向き（右下）の縁石の側面（#1578）。ROAD_SNOW のままだと陰で (160,160,170) の灰色の線に見えた。
# ゲームの昼で (200,200,216)（雪の上面 (216,216,232) より 1 段暗い。段があることは残す）
SIDEWALK_SNOW_SIDE = ("ami_sidewalk_snow_side", (0.90, 0.90, 1.0), 0.9, 0.0, 0.42)
AMI_ROAD_SNOW_SKIN = {"curb": ROAD_SNOW, "paving": ROAD_SNOW, "snowbank": ROAD_SNOW}
#   歩道の敷石: 灰色の敷石と暗い目地（Brick テクスチャ。敷石が約 6 x 3px）
SIDEWALK_PAVING = lambda: R.brick_material("ami_sidewalk_paving", (0.30, 0.295, 0.28), (0.12, 0.12, 0.115), 0.6)

_ROAD_LOOK = {"mat_skin": ROAD_MAT_SKIN, "snow_skin": AMI_ROAD_SNOW_SKIN}
ROAD_SETTINGS = {
    # 生活道路は交通が少ないので、走行跡を幹線・一般道路より弱く描く（#1598。"local"）
    catalog.ROAD_LOCAL.key: dict(_ROAD_LOOK, label="40", style="road", center=None,
                                 skin=_road_surf_skin("local")),
    catalog.ROAD_GENERAL.key: dict(_ROAD_LOOK, label="120", style="road", center="solid",
                                   skin=_road_surf_skin("trunk")),
    # 幹線道路（#257）: 高速道路と同じ断面・斜めの直線のカーブ（switch_diag）。中央線は破線（直線 4・斜め 3。pak128 標準の高速と同じ割り方。高速道路は dash_wide でもっと広い）、路面は街路と高速道路の中間の明るさ
    catalog.ROAD_TRUNK.key: dict(_ROAD_LOOK, label="240", style="expressway", center="dash", switch_diag=True,
                                 skin=_road_surf_skin("trunk")),
    catalog.ROAD_EXPRESSWAY.key: dict(_ROAD_LOOK, label="360", style="expressway", center="dash_wide", switch_diag=True,
                                      skin=_road_surf_skin("expwy")),
}
# curve: カーブの形（catalog.ROAD_CURVE_SHAPES。一般道路は円弧、生活道路は L 字、無いのは斜めの絵。#259）。通常の版だけが持つ。
# 壁・基盤・高架・橋・トンネルはこの辞書を写して作るので、写した側は curve=None に戻す（カーブのセルを斜めの形で描く版は curve_cells）
for _r in catalog.ROADS:
    R.ROAD_PROFILES[_r.key] = dict({"sheet": _r.way, "prefix": _r.way + "_", "groups": ("body", "marking", "weathering", "shoulder"),
                                    "parts": _road_parts(),
                                    "expressway": True, "switches": True, "switch_ruts": True, "ex_switches": True,
                                    "priority_cross": True, "open_cross": True, "corner_arcs": True,
                                    "drive_left": DRIVE_LEFT, "curve": catalog.ROAD_CURVE_SHAPES.get(_r.key)}, **ROAD_SETTINGS[_r.key])

# ---------------------------------------------------------------- 道路の壁の way-object・高架の 4 版・橋・トンネル・道路用の橋脚（#22）
# 道路の壁（ami_wall_road_<版>。single・back・center・front。center は側壁が無く、行き止まりの端の壁だけ）: blender-poc の高速道路の壁（sheetlib の road_parts の wallL・wallR・endw。
# iss の都市高速と同じくタイルの端に立つコンクリートの壁）を、way の絵に焼き込まず way-object のシートに分ける（sheetlib の road_sheet の
# wall_sheet）。壁の形はどの道路も同じなので、シートは catalog.WALL_ROAD の道路から 1 回だけ描く（wall_only。way のシートは書かない）。
# 地上は通常の版の way にも重ねられるが、並べた車線の直角の曲がりと近い斜めは、地上の基盤の版（下）と組む
ROAD_WALL_LABEL = "W"  # 道路の壁のアイコンの文字（仮の字。アイコンのセルは blender/icons.py が書き直す。docs/objects/icons.md）
_WR = catalog.WALL_ROAD
for _v in catalog.ROAD_WALL_VARIANTS:
    R.ROAD_PROFILES[f"wall_road_{_v}"] = dict(
        R.ROAD_PROFILES[_WR.key], sheet=f"ami_wall_road_{_v}_way", prefix=f"ami_wall_road_{_v}_", walls=BASE_VARIANTS[_v],
        groups=R.ROAD_PROFILES[_WR.key]["groups"] + ("wall",), wall_sheet=f"ami_wall_road_{_v}", wall_only=True, curve=None,
        wall_label=ROAD_WALL_LABEL, mat_skin=ROAD_WALL_SKIN,
        wall_foot=2)  # 手前の壁の裾に路面の縁がのぞくのを隠す（#1287。長い辺は 1px では点線で残る）
# カーブの形ごとの single の壁（#260。ami_wall_road_single_<arc|ell>）: single の壁と同じ作りで、カーブのセル（行 2 の列 5〜8）だけ円弧・L 字の経路に沿う。
# 一般道路・生活道路の基盤・高架の single と組む
for _name, _shape in catalog.ROAD_WALL_CURVED.items():
    R.ROAD_PROFILES["wall_road_" + _name[len("ami_wall_road_"):]] = dict(
        R.ROAD_PROFILES["wall_road_single"], sheet=f"{_name}_way", prefix=f"{_name}_", wall_sheet=_name, curve=_shape)
# 中央分離帯つきの壁（ami_wall_road_<front|center|back>_divider。#118・#498）: 壁の way-object と同じ作りに、側壁の位置に立つ縁石の帯とガードレール
# （sheetlib の road_parts の median_*）を足す。分離帯は 1 本だけが残る（select_walls。front・center は奥の側で 4 車線の手前のタイルに重ね、
# back は手前の側で、輪の内の北東の角に重ねる）
# 縁石の帯の上に笠木（明るい板。両側へ 0.10 張り出す厚み 0.08。sheetlib の median_cap_parts）を載せる（#875 の精細化のラウンド 1 の 2coping）
ROAD_DIVIDER_LABEL = "D"  # 描画のアイコンの文字（ゲームのアイコンは icons.py が書き直す）
ROAD_DIVIDER_CAP = R.median_cap_parts("median_cap")
for _v, _name in catalog.ROAD_DIVIDERS.items():
    R.ROAD_PROFILES[f"wall_road_{_v}_divider"] = dict(
        R.ROAD_PROFILES[f"wall_road_{_v}"], sheet=f"{_name}_way", prefix=f"{_name}_",
        groups=R.ROAD_PROFILES[f"wall_road_{_v}"]["groups"] + ("median", "median_cap"), wall_sheet=_name, wall_label=ROAD_DIVIDER_LABEL,
        parts=R.ROAD_PROFILES[f"wall_road_{_v}"].get("parts", ()) + ROAD_DIVIDER_CAP,
        median_near=_v == "back")  # 奥の側壁の版は、分離帯を手前の側に残す（#498）

# 中央分離帯の植栽つきの壁（ami_wall_road_<front|center|back>_planter。#693）: 分離帯つきの壁と同じ作りで、縁石・ガードレールの代わりに、同じ位置へ
# 低い生け垣と丸い広葉樹を立てる（sheetlib の road_parts の median_pl_*。group "planter"。影は暗い 1 色）。残し方は分離帯と同じ（select_walls）
# 生け垣は 3 列（歩道の生け垣の写実の段階 3 と同じ並べ方。房はタイル 1 辺に 28。#875 の精細化のラウンド 1 の 4rows3）。
# sheetlib の既定の植栽（group "planter"。2 列・25）は使わず、3 列の部品を別の group で足す
ROAD_PLANTER_LABEL = "緑"
ROAD_PLANTER_HEDGE = dict(rows=3, period=28)
ROAD_PLANTER_PARTS = R.planter_parts("planter_rows3", **ROAD_PLANTER_HEDGE)
for _v, _name in catalog.ROAD_PLANTERS.items():
    R.ROAD_PROFILES[f"wall_road_{_v}_planter"] = dict(
        R.ROAD_PROFILES[f"wall_road_{_v}"], sheet=f"{_name}_way", prefix=f"{_name}_",
        groups=R.ROAD_PROFILES[f"wall_road_{_v}"]["groups"] + ("planter_rows3",), wall_sheet=_name, wall_label=ROAD_PLANTER_LABEL,
        parts=R.ROAD_PROFILES[f"wall_road_{_v}"].get("parts", ()) + ROAD_PLANTER_PARTS,
        median_near=_v == "back", rise=40 * R.SCALE)  # 木の高さ（約 30px）と余りまで持ち分を上へ広げる

# 地上の基盤の版（<道路>_base_<版>。2026-11-19 にユーザーが確定）: 通常の版の路面から壁の外を削り、カーブのセルを斜めの形で描いて
# 壁の無い側をタイルの端まで延ばす（curve_cells。並べた車線の直角の曲がりで、内側の線との間に草の三角が出ない）。
# 近い斜めの絵を持たない（本体が分け合うタイルに way を 2 本置き、ami_wall_road_twin を重ねられる。線路の基盤の版と同じ）。
# 壁は way-object（ami_wall_road_<版>）を重ねるので、壁のシートは書かない
for _r in catalog.ROADS:
    for _v, _walls in ((_v, BASE_VARIANTS[_v]) for _v in _r.variants):
        R.ROAD_PROFILES[_p(_r.base(_v))] = dict(
            R.ROAD_PROFILES[_r.key], sheet=_r.base(_v), prefix=_r.base(_v) + "_", walls=_walls,
            groups=R.ROAD_PROFILES[_r.key]["groups"] + ("wall",), wall_sheet=f"ami_wall_road_{_v}", write_walls=False,
            curve_cells=_r.key not in catalog.ROAD_CURVE_SHAPES, curve=catalog.ROAD_CURVE_SHAPES.get(_r.key),
            snow_recess=True)  # 雪の絵で路面の板の切り口を雪の板で隠す（sheetlib の road_sheet。#360）

# 高架の 4 版（<道路>_elev_<版>、dat は system_type=1）: 床（路面と基盤）と躯体だけ。橋脚は描かない（道路用の橋脚の way が描く）。
# 基盤は壁の外の面で止まり、壁の無い側はタイルの端まで（線路の高架と同じ）。躯体は壁のある側で壁の外の面から ELEV_BODY_INSET 内で止める。
# 壁は地上と同じ way-object（ami_wall_road_<版>）を重ねるので、壁のシートは書かない（write_walls）。
# 持ち分は基盤と躯体の分だけ下へ広げる（道路の基盤は路面の板の下へ ROAD_BASE_DROP 下げてあるので、線路の ELEV_BODY_LOWER より深い）
ROAD_ELEV_LOWER = math.ceil((R.BASE_H + R.ELEV_BODY_D + R.ROAD_BASE_DROP) * 16 * R.SCALE / R.H) + 2
for _r in catalog.ROADS:
    for _v, _walls in ((_v, BASE_VARIANTS[_v]) for _v in _r.variants):
        R.ROAD_PROFILES[_p(_r.elev(_v))] = dict(
            R.ROAD_PROFILES[_r.key], sheet=_r.elev(_v), prefix=_r.elev(_v) + "_", walls=_walls,
            groups=R.ROAD_PROFILES[_r.key]["groups"] + ("wall",), wall_sheet=f"ami_wall_road_{_v}", write_walls=False,
            elevated=True, elev_body=True, lower=ROAD_ELEV_LOWER, band="elevated",
            curve_cells=_r.key not in catalog.ROAD_CURVE_SHAPES, curve=catalog.ROAD_CURVE_SHAPES.get(_r.key))

# 橋（<道路>_bridge）: 欄干を描かず、single の壁の way-object を重ねる（線路の橋と同じ）。床・躯体の高さは高架にそろえる。
# 桁（POC の C6。見せ方は 2026-11-19 にユーザーが確定）: iss の都市高速の橋（../refs/iss/src/bridge/road/bridge.dat の iss_br_0120_bridge1）と同じく、床の縁の下に青い鋼の帯を見せる。
# 今の桁は bridge_parts の桁（明るい青の面と下端の暗い線）と、端のコンクリートの台（#1220。BRIDGE_DRESS）。橋の寸法のキーを書いた pakset では、
# 基盤（BASE_H）と、その下の桁（ROAD_GIRDER_D）を青くし、壁の外の面まで出す（躯体のように内へ下げない）。
# iss の帯は 256px のセルで 4px（../refs/iss/release/pak128/bridge/road/0120_bridge1.png の NS のセル。2026-11-19 に測った）。
# 床の下を描くため、平らなセルは高架と同じだけ持ち分を下へ広げる（端の坂と坂から始まる端は広げない。sheetlib の road_sheet）
ROAD_GIRDER_D = dim("bridge.road_girder_d", 0.15)  # 桁の深さ（基盤の下面から）。基盤と合わせて約 4px
# 橋脚: 道の全幅（両側の壁の下）まで横切る柱（blender-poc の高速道路の橋・高架と同じ考え方。床がタイルいっぱいなので、中央だけの柱は床に隠れる）
ROAD_PIER_ACROSS = dim("pier.road_across", 2 * R.EXPWY_WALL_U)  # 道路の橋の柱と道路用の橋脚の way の、道を横切る向きの長さ
ROAD_BRIDGE_PIER = (ROAD_PIER_ACROSS, dim("bridge.road_box_along", R.PIER_SIZE), R._M_PIER)  # 沿う向きは橋の柱だけ（#532）
for _r in catalog.ROADS:
    _single = R.ROAD_PROFILES[_p(_r.elev("single"))]
    R.ROAD_PROFILES[_p(_r.bridge)] = dict(
        _single, sheet=_r.bridge, prefix=_r.bridge + "_", elevated=False, bridge=True, solid=True, starts=True, piers=True,
        groups=_single["groups"] + ("ramp",), only=BRIDGE_CELLS, base_mat=R._M_GIRDER, body_mat=R._M_GIRDER, body_inset=0.0,
        body_d=ROAD_GIRDER_D, pier_box=ROAD_BRIDGE_PIER, band="bridge")
    if BRIDGE_DRESS:
        R.ROAD_PROFILES[_p(_r.bridge)].update(
            bridge_parts.road_bridge(R.EXPWY_WALL_U + R.EXPWY_WALL_W, R.FLAT["bed"], _PX_PER_Z), base_mat=R._M_BASE,
            mat_skin=ROAD_MAT_SKIN | {R._M_PIER[0]: bridge_parts.PILLAR})

# 地下の道路（#478）: 元の道路の通常の版に、両端の点検用の縁石（group "ledge"）を足す
for _w, _r in catalog.UNDERGROUND_ROADS.items():
    R.ROAD_PROFILES[_p(_w)] = dict(R.ROAD_PROFILES[_r.key], sheet=_w, prefix=_w + "_",
                                   groups=R.ROAD_PROFILES[_r.key]["groups"] + ("ledge",))

# ---------------------------------------------------------------- 高架の側面の段（#1328）
# 高架の版（線路・道路・超電導・チューブ）の床の縁（base）と桁（elev_body）の縦の面を段に塗り分け、桁の面を床の縁にそろえる
# （引っ込めると縁の陰に隠れて画面に出ない）。橋（band="bridge"）は鋼の桁なので変えない。描き分けを作り終えた後に差し替える
for _table, _top, _tag in ((R.TRACK_PROFILES, 0.0, "rail"), (R.ROAD_PROFILES, -R.ROAD_BASE_DROP, "road")):
    for _prof in [_q for _q in _table.values() if _q.get("elev_body") and _q.get("band") != "bridge"]:
        _mats = _prof.get("mat_skin") or {}
        _prof["body_inset"] = VALUES.get("elevated.body_inset", 0.0)  # 寸法のキーを書いた pakset はその値
        _prof["mat_skin"] = dict(_mats, **{_s[0]: elev_looks.side_material(_mats.get(_s[0], _s), f"{_tag}_{_s[0]}", _top)
                                           for _s in (R._M_BASE, R._M_ELEV_BODY)})
        if _table is R.TRACK_PROFILES:  # 線路の雪の絵は基盤の板の材質が別（build_base は材質を名前の組で受けるので、名前で差し替える）
            _snow = (_prof.get("snow_skin") or {}).get("base", R.SNOW_SKIN["base"])
            _prof["snow_skin"] = dict(_prof.get("snow_skin") or {}, base=("elev_snow_base", (0.9, 0.9, 0.9)))
            _prof["mat_skin"]["elev_snow_base"] = elev_looks.side_material(_snow, f"{_tag}_snow_{_snow[0]}", _top)

# 造成中の高架（#2154）: 完成した高架（一般道路・コンクリートまくらぎの single）の床と桁を写す。上の段の塗り分けを含めて写すので、ここに置く
_wip_deck = _track_concrete("elev_wip_deck", elev_construction.DECK_RGB)
R.ROAD_PROFILES[_p(catalog.ROAD_CONSTRUCTION_ELEV)] = elev_construction.profile(
    R.ROAD_PROFILES[_p(catalog.ROAD_GENERAL.elev("single"))], catalog.ROAD_CONSTRUCTION_ELEV, R.EXPWY_WALL_U,
    prefix=catalog.ROAD_CONSTRUCTION_ELEV + "_", groups=("body", "wall"), skin={"asphalt": _wip_deck})
R.TRACK_PROFILES[_p(catalog.RAIL_CONSTRUCTION_ELEV)] = elev_construction.profile(
    R.TRACK_PROFILES[_p(catalog.RAIL_CONCRETE.elev("single"))], catalog.RAIL_CONSTRUCTION_ELEV, R.WALL_U, groups=("base", "wall"))

R.check_profile_keys()  # 登録した描き分けのキーの綴り違いは、ここで止める（#418。後で足すキーは描く関数が見る）

# ---------------------------------------------------------------- 対象（シート名 → 描く関数）
# 基盤の版の対象は、way のシートと壁の way-object のシートを 1 つのプロセスで描く


# トンネルの内壁の way-object（#688。tunnel_walls.py）: 壁・道路の壁の描き分けを写すので、その登録の後に
tunnel_walls.register(catalog, _p)


def _track_target(profile):
    return lambda: R.track_sheet(profile)


def tube_cover_sheet():
    """チューブのカバーのシート: 輪（本物のシート名）・ガラス・輪（斜め無し）を描き、tube_glass.py で RGBA の 1 枚にする。
    ガラスと斜め無しの作業用のシートは、合成の後に消す"""
    import tube_glass
    for name in (TUBE_COVER_GLASS, TUBE_COVER_NODIAG):
        R.track_sheet(_p(name))
    R.track_sheet(_p(catalog.MAGLEV_TUBE_COVER))
    path = {n: os.path.join(R.SRC, n + ".png") for n in (catalog.MAGLEV_TUBE_COVER, TUBE_COVER_GLASS, TUBE_COVER_NODIAG)}
    tube_glass.compose_files(path[TUBE_COVER_GLASS], path[catalog.MAGLEV_TUBE_COVER], path[TUBE_COVER_NODIAG], path[catalog.MAGLEV_TUBE_COVER])
    for n in (TUBE_COVER_GLASS, TUBE_COVER_NODIAG):
        os.remove(path[n])


# 坑口を通る車両の空間（半幅, 高さ。描く道具の単位）: 車庫の入口の寸法。道路は 2 車線の車両が左右に寄るので、車庫の入口より広い 7.5m
def _tunnel_split(kind):
    shape = R.DEPOT_SHAPES[kind]
    half = 7.5 / UNIT_M if kind == "road" else shape.door_w / 2
    return {"clearance": (half, shape.door_h)}


# 隣どうしに並べた坑口を 1 つの広い坑口につなげる絵（#1102）。対象は catalog.BROAD_TUNNELS。
# 線路は、線路と線路の間に口の中の床が広く見えるので暗くする（道路は路面が続くので暗くしない）。(床の RGB, 夏, 雪)。夏と雪は (奥の明るさの倍率, 奥行き)。
# 雪は、白い地面との差で黒い穴に見えないよう、奥へ暗くする度合いを夏より弱くする（床の色は同じ。材質は名前で使い回すので、色は 1 つだけ持つ）
BROAD_DARK_FLOOR = ((0.16, 0.16, 0.168), (0.35, 4.5), (0.55, 6.0))


def _broad(sheet):
    """tunnel_sheet の broad（広い坑口の絵の指定）。対象でないトンネルは None"""
    if sheet in catalog.BROAD_RAIL_TUNNELS:
        return {"dark_floor": BROAD_DARK_FLOOR}
    if sheet in catalog.BROAD_ROAD_TUNNELS:
        return {"middle": lambda d, snow: portal_median.build(d, snow, MARKING_ISLE, ROAD_SNOW)}
    return None


# 坑口の躯体の見た目（#1215。型枠の跡のある打ち放し・笠石・口の縁・上面の草（#1423）。形と色は sheetlib の concrete_parts）。全部のトンネルで同じ
PORTAL_DRESS = concrete_parts.portal_dress(concrete_parts.portal_look())

# 坑口だけの描き分け（#649）。way のシートは変えない。
# 基準面を動かさない（FLAT）床は口の下辺の 1 行に届かず地面が見えたので、基盤の基準面まで下げた床を足す（floor_skirt）。
# 旧描画位置の way は spill=0 だが、坑口も 0 だと覆いの手前の辺が欠けて丘の側面との境に線が見えたので、坑口は 1 行はみ出させる
_SKIRT = {"floor_skirt": _DATUMS["bed"]}
_TUNNEL_EXTRA = {_t.key: dict(_SKIRT, spill=1 * R.SCALE) for _t in catalog.OLD_TRACKS}
_TUNNEL_EXTRA.update({_k: _SKIRT for _k in (MONORAIL_KEY, _p(catalog.MAGLEV_BEAM))})
_TUNNEL_EXTRA[MONORAIL_KEY] = dict(_SKIRT, track_parts=R.monorail_parts())  # 坑口の中は桁だけ（継ぎ目・足元の砕石と草は付けない。#1356）


def _tunnel_profile(key):
    """坑口を描くときの描き分けの名前。足す指定があれば、way の描き分けを描く時に写して足す（描く前に描き分けを重ねる round_* などの変更も写る。跨座式の坑口の track_parts は _TUNNEL_EXTRA が桁だけに固定するので、way に足す部品は写らない。#1356）。"""
    if key not in _TUNNEL_EXTRA:
        return key
    name = f"{key}_mouth"
    R.TRACK_PROFILES[name] = dict(R.TRACK_PROFILES[key], **_TUNNEL_EXTRA[key])
    return name


def _tunnel_target(track):
    return lambda: R.tunnel_sheet("track", profile=_tunnel_profile(track.key), sheet=track.tunnel,
                                  label=R.TRACK_PROFILES[track.key]["label"], dress=PORTAL_DRESS, broad=_broad(track.tunnel),
                                  **_tunnel_split("rail"))


SHEETS = {_t.way: _track_target(_t.key) for _t in catalog.ALL_TRACKS}
for _n, _k in zip(catalog.TRAMS, TRAM_KEYS):
    SHEETS[_n] = _track_target(_k)
SHEETS[catalog.TRAM_CATENARY] = _track_target(f"{TRAM_KEY}_catenary")
SHEETS[catalog.MONORAIL] = _track_target(MONORAIL_KEY)
for _n in catalog.MONORAIL_ELEVS:
    SHEETS[_n] = _track_target(catalog.profile(_n))
for _n in catalog.MONORAIL_SUSPENDEDS + catalog.MONORAIL_SUSPENDED_ELEVS + tuple(catalog.MONORAIL_POWERS):
    SHEETS[_n] = _track_target(catalog.profile(_n))


def _suspended_pillar_sheet(name, power):
    import suspended_pillar  # numpy で画素を直す（Blender では描かず、way のシートから作る）
    def load(n):
        return R.load_rgba8(R.sheet_path(n + ".png"))
    if power:
        out = suspended_pillar.add_power(load(f"{catalog.PREFIX}monorail_suspended_pillar"),
                                         load(f"{catalog.PREFIX}monorail_suspended_power"))
    else:
        out = suspended_pillar.pillar(load(catalog.monorail_suspended("center")), load(catalog.monorail_suspended("front")))
    R.save_rgba(R.sheet_path(name + ".png"), out)


for _n, _power in catalog.MONORAIL_PILLARS.items():
    SHEETS[_n] = (lambda n, w: lambda: _suspended_pillar_sheet(n, w))(_n, _power)
SHEETS[catalog.MONORAIL_TUNNEL] = lambda: R.tunnel_sheet("track", profile=_tunnel_profile(MONORAIL_KEY), sheet=catalog.MONORAIL_TUNNEL,
                                                          label=MONORAIL_LABEL, dress=PORTAL_DRESS, **_tunnel_split("monorail"))
# リニア（#371）: 地上の way を先に、トンネルを後に描く（トンネルのアイコンは中の way の絵を読む）
for _n in (catalog.MAGLEV_GUIDEWAYS + catalog.MAGLEV_GUIDEWAY_ELEVS + (catalog.MAGLEV_GUIDE,)
           + catalog.MAGLEV_TUBES + catalog.MAGLEV_TUBE_ELEVS + (catalog.MAGLEV_TUBE_COVER,)
           + tuple(_x for _w in catalog.MAGLEV_BEAMS for _x in (_w, *catalog.MAGLEV_BEAM_ELEVS[_w]))):
    SHEETS[_n] = _track_target(_p(_n))
SHEETS[catalog.MAGLEV_TUBE_COVER] = tube_cover_sheet
for _n, _way in catalog.MAGLEV_TUNNELS.items():
    SHEETS[_n] = (lambda n, k: lambda: R.tunnel_sheet("track", profile=_tunnel_profile(k), sheet=n, label=MAGLEV_LABEL, dress=PORTAL_DRESS,
                                           **_tunnel_split("maglev")))(
        _n, {catalog.MAGLEV_GUIDEWAY_TUNNEL: MAGLEV_TUNNEL_KEY, f"{catalog.MAGLEV_TUBE}_tunnel": MAGLEV_TUBE_TUNNEL_KEY}.get(_n, _p(_way)))
for _t in catalog.ALL_TRACKS:
    for _v in BASE_VARIANTS:
        SHEETS[_t.base(_v)] = _track_target(_p(_t.base(_v)))
for _w, _wold in _WALL_TRACKS:
    for _v in BASE_VARIANTS:
        SHEETS[catalog.wall_rail(_v, _wold) + "_catenary"] = _track_target(f"{_p(_w.base(_v))}_catenary")
    for _v in TWIN_FROM:
        SHEETS[f"ami_wall_rail_{'old_' if _wold else ''}twin_catenary_{_v}"] = _track_target(f"{_p(_w.base(_v))}_twin_catenary")
for _t in catalog.ALL_TRACKS:
    for _v in BASE_VARIANTS:
        SHEETS[_t.elev(_v)] = _track_target(_p(_t.elev(_v)))
# 橋脚（旧描画位置の物は基準面を動かさない。#26）
for _old_pier, _pier_datums in ((False, _DATUMS), (True, _OLD_DATUMS)):
    SHEETS[catalog.pier_rail(False, _old_pier)] = (lambda n, d: lambda: R.pier_sheet(n, d, label=PIER_LABEL, mat_skin=TRACK_PIER_SKIN, body=PIER_BODY,
                                                                                     end_legs=True, single_side=PIER_SINGLE_SIDE, shadow=PIER_SHADOW["rail"]))(
        catalog.pier_rail(False, _old_pier), _pier_datums)
    # 高架属性の橋脚（#661）: 地上の橋脚と同じ柱で、足を床の厚みの分だけ下へ伸ばす。地際の汚れは掛けない（つなぎ目に色の段が出る）
    SHEETS[catalog.pier_rail(old=_old_pier, elev=True)] = (lambda n, d: lambda: R.pier_sheet(
        n, d, label=PIER_LABEL, mat_skin=_BRIDGE_PIER_SKIN, body=PIER_BODY_ELEV, end_legs=True, single_side=PIER_SINGLE_SIDE, to_lower_pier=True))(
        catalog.pier_rail(old=_old_pier, elev=True), _pier_datums)
    SHEETS[catalog.pier_rail(True, _old_pier)] = (lambda n, d: lambda: R.pier_gate_sheet(n, d, label=PIER_GATE_LABEL, mat_skin=TRACK_GATE_SKIN))(
        catalog.pier_rail(True, _old_pier), _pier_datums)
for _t in catalog.ALL_TRACKS:
    SHEETS[_t.bridge] = _track_target(_p(_t.bridge))
    SHEETS[_t.tunnel] = _tunnel_target(_t)
SHEETS[catalog.TRUSS_BRIDGE] = lambda: through_bridge.truss_bridge_sheet(
    "ami_truss_bridge", _p(catalog.RAIL_BALLAST.bridge), catalog.TRUSS_BRIDGE, TRUSS_RGB, TRUSS_PIER)
SHEETS[catalog.TRUSS_CATENARY] = _track_target(_TRUSS_CAT)
for _n in _GROUND_CATS:  # 壁の無い線路の架線（#1499）
    SHEETS[_n] = _track_target(_n)
# 狭軌（#370）: 地上の 2 種と、60 のトンネル（坑口は線路のトンネル、道床・レールは狭軌の 60）
for _n in catalog.NARROWS:
    SHEETS[_n] = _track_target(_p(_n))
SHEETS[catalog.NARROW_TUNNEL] = lambda: R.tunnel_sheet("track", profile=_p(catalog.NARROW_BALLAST), sheet=catalog.NARROW_TUNNEL,
                                                        label=NARROW_SETTINGS[catalog.NARROW_BALLAST]["label"], dress=PORTAL_DRESS,
                                                        **_tunnel_split("narrow"))
SHEETS[catalog.RAIL_DOUBLE] = _track_target(_p(catalog.RAIL_DOUBLE))  # 1 マス複線（#1103）
SHEETS[catalog.RAIL_BALLAST_YARD] = _track_target(_p(catalog.RAIL_BALLAST_YARD))  # 床が砕石の線路（#2128）
SHEETS[catalog.RAIL_CONSTRUCTION] = _track_target(_p(catalog.RAIL_CONSTRUCTION))  # 造成中の線路（#2142）
SHEETS[catalog.RAIL_CONSTRUCTION_ELEV] = _track_target(_p(catalog.RAIL_CONSTRUCTION_ELEV))  # 造成中の高架（#2154）
# FFU（#477）: 地上の way のシートを先に、坑口が線路のトンネルと同じトンネルを後に描く
SHEETS[catalog.FFU] = _track_target(_p(catalog.FFU))
SHEETS[catalog.UNDERGROUND_WAYS[catalog.FFU]] = lambda: R.tunnel_sheet(
    "track", profile=_p(catalog.FFU), sheet=catalog.UNDERGROUND_WAYS[catalog.FFU], label="360", dress=PORTAL_DRESS,
    broad=_broad(catalog.UNDERGROUND_WAYS[catalog.FFU]), **_tunnel_split("rail"))
_road_target = lambda key: lambda: R.road_sheet(key)
for _r in catalog.ROADS:
    SHEETS[_r.way] = _road_target(_r.key)


# 細い田舎道（#1331）: 生活道路のシートの形（持ち分）を下地に塗る（sheetlib の narrow_road.py）。生活道路の後に描く（render_after.py）
def _street_sheet(name, style):
    from sheetlib import narrow_road  # 読み込むときに numpy で模様を作るので、描くときに読む（テストは numpy を偽物にして render を読む）
    ref = R.load_rgba8(R.sheet_path(catalog.STREET_SOURCE + ".png"))
    R.save_rgba(R.sheet_path(name + ".png"), narrow_road.make_sheet(style, ref, set(R.SPECIAL_COLORS), scale=R.SCALE))


for _name, _style in catalog.STREETS.items():
    SHEETS[_name] = (lambda n, k: lambda: _street_sheet(n, k))(_name, _style)


# 造成中の道路（#2141）: 細い田舎道と同じく生活道路のシートの持ち分を下地に塗る（sheetlib の construction_road.py）
def _construction_sheet():
    from sheetlib import construction_road  # 読み込むときに numpy で模様を作るので、描くときに読む
    ref = R.load_rgba8(R.sheet_path(catalog.STREET_SOURCE + ".png"))
    R.save_rgba(R.sheet_path(catalog.ROAD_CONSTRUCTION + ".png"),
                construction_road.make_sheet(ref, set(R.SPECIAL_COLORS), scale=R.SCALE))


SHEETS[catalog.ROAD_CONSTRUCTION] = _construction_sheet


# 傷んだ路面と路肩の草（#1517）: 一般道路のシートを下地に、重ねる画素だけを塗る（worn_road.py）。一般道路の後に描く（render_after.py）
def _road_wear_sheet(name, wear):
    import worn_road  # numpy で模様を作るので、描くときに読む（_street_sheet と同じ理由）
    ref = R.load_rgba8(R.sheet_path(catalog.ROAD_WEAR_SOURCE + ".png"))
    R.save_rgba(R.sheet_path(name + ".png"), worn_road.make_sheet(wear.wear, wear.weeds, ref, set(R.SPECIAL_COLORS), wear.see_through))


for _name, _wear in catalog.ROAD_WEARS.items():
    SHEETS[_name] = (lambda n, w: lambda: _road_wear_sheet(n, w))(_name, _wear)
# 急な坂の滑り止め舗装（#2105）: 傷んだ路面と同じく、一般道路のシートを下地に描く（antislip.py）
def _antislip_sheet():
    import antislip  # numpy で描くので、描くときに読む（_road_wear_sheet と同じ）
    ref = R.load_rgba8(R.sheet_path(catalog.ROAD_WEAR_SOURCE + ".png"))
    R.save_rgba(R.sheet_path(catalog.ANTISLIP + ".png"), antislip.make_sheet(ref, set(R.SPECIAL_COLORS)))


SHEETS[catalog.ANTISLIP] = _antislip_sheet
# 草の生えた歩道（#1517）: 敷石の歩道のシートに草を重ねる（weeds_walk.py）。敷石の歩道の後に描く（render_after.py）
def _sidewalk_weeds_sheet(name, look):
    import weeds_walk  # numpy で模様を作るので、描くときに読む
    ref = R.load_rgba8(R.sheet_path(catalog.SIDEWALK + ".png"))
    R.save_rgba(R.sheet_path(name + ".png"), weeds_walk.make_sheet(look, ref, set(R.SPECIAL_COLORS)))


for _name, _look in catalog.SIDEWALK_WEEDS.items():
    SHEETS[_name] = (lambda n, k: lambda: _sidewalk_weeds_sheet(n, k))(_name, _look)
# 見た目だけ片側 1 車線の道路（#802）: 高速道路の路面・白線の作りのまま、帯を手前（front）か奥（back）の端へ寄せる。分岐の絵は持たない
# 1 車線の幅は通常の道路と同じ（路側線から中央の車線境界まで EDGE_LINE = 3.37。2 本の路側線の間は 3.37）。路側線の外の路肩も通常の道路と同じ（タイルの端まで 5 - 3.37 = 1.63）
LANE_STRIP = dict(half=R.EDGE_LINE / 2 + (R.TILE / 2 - R.EDGE_LINE), edge=R.EDGE_LINE / 2)
# 1 車線の帯の走行跡（#1395）: 道路の 1 車線分の跡（中央線からの位置）を、帯の中心（= 車線の中心 EDGE_LINE / 2）からの位置に直す。
# 経路の左右に写すので、片側の跡だけを渡す。幅の無い帯（交差点の塗り）は持たない。road_sheet は帯の道路の直線などに走行跡
# （group "weathering"）を描かない（#802）ので、路面の本体（group "body"）として描く
LANE_WEAR = {n: tuple((a - R.EDGE_LINE / 2, b - R.EDGE_LINE / 2) for a, b in spans if a > R.EDGE_LINE / 2) for n, (spans, _) in ROAD_WEAR.items()}
LANE_WEAR = {n: spans for n, spans in LANE_WEAR.items() if spans}
for _side in ("front", "back"):
    _lane = f"ami_road_expressway_lane_{_side}"
    R.ROAD_PROFILES[_lane] = dict(R.ROAD_PROFILES[catalog.ROAD_EXPRESSWAY.key], sheet=_lane, prefix=_lane + "_", groups=("body", "marking", "shoulder"),
                                  parts=RP.shoulder_parts() + tuple(dataclasses.replace(p, group="body") for p in RP.wear_band_parts(LANE_WEAR)),
                                  strip=dict(LANE_STRIP, side=_side), curve=None, switches=False, ex_switches=False, switch_ruts=False,
                                  priority_cross=False, open_cross=False, corner_arcs=False, switch_diag=False, center=None)
    SHEETS[_lane] = _road_target(_lane)
# 見た目だけ 1 車線の道路の壁（#1089）: 帯の両側に、道路の壁（ami_wall_road_*）と同じ形・高さ・材質の壁を立てる way-object。帯の縁との間も通常の道路と同じ。
# 壁だけを描く（路面・白線の部品は作らない）
for _name, (_side, _walls) in catalog.LANE_WALLS.items():
    R.ROAD_PROFILES[_name] = dict(R.ROAD_PROFILES[f"ami_road_expressway_lane_{_side}"], sheet=f"{_name}_way", prefix=f"{_name}_", walls=_walls,
                                  groups=(R.STRIP_WALL,), parts=R.side_wall_parts(R.STRIP_WALL, R.strip_wall_u(LANE_STRIP)),
                                  wall_sheet=_name, wall_only=True, wall_label=ROAD_WALL_LABEL, mat_skin=ROAD_WALL_SKIN, wall_foot=2)
    SHEETS[_name] = _road_target(_name)
# 多車線と交差点の路面表示の way（#187。ADR 0012）: 一般道路に重ねて敷く白線と路面の way（sheetlib の marking_sheet）。
# 路面は一般道路のアスファルトと同じ材質（MARKING_PAVING）で、走行跡・路肩の帯も下の道路と同じ位置に描く（_marking_road）。粒は描いた後に、
# 道路と同じ表を同じ升の座標で入れる（road_grain.py。#1350）ので、板の境が出ない。色の舗装（#313）も、材質は無地で、同じ表の粒を入れる
GRAIN_RAMP = (0.47, 0.53)  # 1〜2 画素の粒にする色の段（noisy_material の ramp）


MARKING_LABEL = "M"  # 描画のアイコンの文字（ゲームのアイコンは icons.py が書き直す）
MARKING_PAVING = _surf_mat("trunk", "lane")
# 高速道路の分岐・合流（#188）は、高速道路のアスファルト（MARKING_EXPWY_PAVING）
MARKING_EXPWY_PAVING = _surf_mat("expwy", "lane")
# 路面表示が路側線の外まで覆う所（左折バイパスの口・高速道路の分岐と合流）に描き直す路肩の帯（#1217）。下の道路の路肩と同じ色
MARKING_SHOULDER, MARKING_EXPWY_SHOULDER = _surf_mat("trunk", "shoulder"), _surf_mat("expwy", "shoulder")
# 路面表示の汚し（#197。ユーザーが「お勧め順で」と決めた、2026-11-23）:
#   白線の擦れ: 一色の白（0.80）でなく、0.77〜0.83 の 2 色の粗いまだら（Scale 12）。平均は元の 0.80（ノイズの値は 0.5 のあたりに集まるので、
#     2 色の平均がほぼそのまま出る）。一色の白線の材質（MARKING_LINE）と同じ自己発光 0.35 を付ける（付けないと灰色に沈み、線が薄く見えた）。
#     細かいまだら（Scale 60）は 1px の路側線が点々に欠けて見えたので、線に沿ってゆるく明暗が変わる粗さにした。
#     下の道路の白線は一色のままなので、差を広げないよう明暗の幅は ±0.03 に抑える（#1395。±0.08 は汚れが強いと指摘があった）
MARKING_WORN = ((0.77, 0.77, 0.79), (0.83, 0.83, 0.85), 12.0)
MARKING_LINE_WORN = lambda: R.noisy_material("ami_marking_line_worn", MARKING_WORN[0], MARKING_WORN[1], scale=MARKING_WORN[2], rough=0.6,
                                             emit=0.35, ramp=GRAIN_RAMP)
# 路面表示の精細化のラウンド 1（#873。ユーザーの選んだ組「曲がる矢印は直進と長さを揃えて縦長に、他はおすすめで」、2026-12-19。
# 記録 docs/records/2026-12-19_ami-marking-refine-round1.md）。どれも sheetlib の marking_sheet の口（arrow・thick_line・boundary_w）で渡す:
#   矢印（観点 1 の bold）: 軸 0.45・矢じり 1.4 × 1.2・曲がる矢じり 1.3 × 0.7。曲がるだけの矢印（左・右）は直進の矢印と同じ長さの縦長（turn_full）
#   塗料の欠け（観点 3 の light）: 太い線（矢印・停止線・縞・図の枠と ×。狭い方の幅が LINE_W の 1.25 倍を超える多角形）だけ、
#     白線の擦れの明るい色と、欠けの灰（0.55。#1395 で 0.30 から）の 2 色。ノイズは世界座標で 1 単位あたり Scale 3（≈ 2px の粒）、段 0.36〜0.39（欠けは #1395 で減らした）。
#     1px の路側線・破線は擦れ（MARKING_LINE_WORN）のまま（前回の 1chip で、1px の線は点々に切れた）
#   本線との境の破線: 車道の白線と同じ幅（LINE_W。#1395。#873 では 0.45 = 画面で 2.8px にしていたが、車道の白線 1.6px より太いと指摘があった）
MARKING_ARROW_STYLE = dict(shaft_w=0.45, head_base=-2.8, head_w=1.4, turn_len=0.6, turn_head=0.7, turn_head_w=1.3, turn_full=True)
MARKING_CHIP = ((0.55, 0.55, 0.57), 3.0, (0.36, 0.39))
MARKING_LINE_CHIP = lambda: R.noisy_material("ami_marking_line_chip", MARKING_CHIP[0], MARKING_WORN[1], scale=MARKING_CHIP[1], rough=0.6,
                                             emit=0.35, ramp=MARKING_CHIP[2], world=True)
MARKING_BOUNDARY_W = R.LINE_W
# 高速道路の分岐・合流の白線（#1395）: つながる車道の白線（road_line。明るさ 0.95・自己発光 0.6）と画面で同じ明るさにする。上の MARKING_LINE_WORN
# （平均 0.80・自己発光 0.35）は、同じ幅でも画面の明るさが車道の 226 に対して 186〜194 に沈み、つなぎ目で線が細く見えた。擦れのまだらは ±0.05 だけ残す
MARKING_EXPWY_LINE = lambda: R.noisy_material("ami_marking_expwy_line", (0.90, 0.90, 0.90), (1.0, 1.0, 1.0), scale=MARKING_WORN[2], rough=0.6,
                                              emit=0.6, ramp=GRAIN_RAMP)
#   雪の板の縁のぼかし: 路面（車線）の色から雪（ROAD_SNOW）の色へ、6 段で寄せる。下の道路の路肩の雪のまだら（SNOW_LAYERS）と同じ作り。
#     6 段の色（外 = 暗い → 内 = 明るい）。帯の雪の板と路肩の雪の段は、位置を SNOW_LAYERS に合わせ、色は 0・2・3 番目を使う（#732。sheetlib/marking.py の emit）。
#     ラウンドアバウトの縁は、幅を別に決めて 6 段を使う（MARKING_RA_SNOW）
MARKING_SLUSH_T = ((0.80, 0.20), (0.67, 0.32), (0.53, 0.44), (0.40, 0.58), (0.27, 0.72), (0.13, 0.86))  # (幅, 路面から雪へ寄せる具合。幅は今は読まない。#732)。4 段から 6 段へ（精細化のラウンド 2 の 2slush6）


def _marking_slush(t):
    mix = lambda a, b: tuple(x + (y - x) * t for x, y in zip(a, b))
    asphalt = (_surf_rgb(ROAD_SURF["trunk"]["lane"]),) * 2
    snow = tuple(tuple(x * (1 + sg * ROAD_SNOW_AMP) for x in ROAD_SNOW_RGB) for sg in (-1, 1))
    return lambda: R.noisy_material(f"ami_marking_slush_{round(t * 100)}", mix(asphalt[0], snow[0]), mix(asphalt[1], snow[1]),
                                    scale=45.0, rough=0.9, emit=0.15 * t)


MARKING_SLUSH = tuple((_d, _marking_slush(_t)) for _d, _t in MARKING_SLUSH_T)
# 路面の色と黄色の中央線（#313）: 色の舗装は、色の無地を路面に渡し（MARKING_COLORS）、道路と同じ粒を後処理で入れる（road_grain.apply_color。#1350）。
#   赤の縞は、路面は敷かず、縞を赤の舗装と同じ材質で描く（accent）。黄色の中央線は、白線の擦れ（MARKING_WORN）と同じ作りの黄の線（MARKING_YELLOW）。
#   色は、アスファルトに近い暗さで色みだけを付けたカラー舗装の色（#313）に、MARKING_COLOR_LIFT を掛けたもの（#331。精細化のラウンド 1 の 1lift。
#   iss の色の舗装と並べると沈んで見えたので明るくした）。
#   色の舗装（赤・青・緑）の帯には、走行跡（#331。ラウンド 1 の 1wp）を重ねる: 帯の色を、灰色（sheetlib の走行跡の色 × MARKING_FADED_LIFT）
#   へ MARKING_COLOR_FADE だけ寄せる。記録は docs/records/2026-11-26_ami-wave5-refine-round1.md
MARKING_COLOR_LIFT = 1.6
MARKING_COLOR_FADE = 0.22
MARKING_COLOR_WEAR = ((1.05, 1.35), (2.05, 2.35))  # 褪せた帯の位置（車輪の通る所だけの細い帯。#1522）
MARKING_FADED_LIFT = 2.0  # 褪せた帯の灰（sheetlib の走行跡の色）の明るさの倍率
MARKING_COLORS = {c: tuple(min(1.0, x * MARKING_COLOR_LIFT) for x in rgb) for c, rgb in {
    "red": (0.24, 0.0425, 0.03), "blue": (0.0375, 0.085, 0.235), "green": (0.06, 0.18, 0.06)}.items()}
MARKING_YELLOW = ((0.74, 0.40, 0.02), (0.88, 0.50, 0.04), 12.0)


def _marking_color(color):
    rgb = MARKING_COLORS[color]
    return lambda: R.noisy_material(f"ami_marking_paving_{color}", rgb, rgb, rough=0.9)


def _marking_faded(color):
    gray = tuple((a + b) / 2 * MARKING_FADED_LIFT for a, b in zip(RP._WEAR_LO, RP._WEAR_HI))
    rgb = tuple(x + (y - x) * MARKING_COLOR_FADE for x, y in zip(MARKING_COLORS[color], gray))
    return lambda: R.noisy_material(f"ami_marking_paving_{color}_faded", rgb, rgb, rough=0.9)


MARKING_LINE_YELLOW = lambda: R.noisy_material("ami_marking_line_yellow", MARKING_YELLOW[0], MARKING_YELLOW[1], scale=MARKING_YELLOW[2],
                                               rough=0.6, emit=0.35, ramp=GRAIN_RAMP)
# 種類 → marking_sheet に渡す材質（無い種類は白線・下の道路のアスファルト）
MARKING_ISLAND = lambda: R.noisy_material("ami_marking_island", (0.19, 0.19, 0.185), (0.28, 0.28, 0.275), scale=60.0, rough=0.9,
                                          ramp=GRAIN_RAMP)  # ラウンドアバウトの中心の島（#372。コンクリート）
# 中心の島の (縁石, 夏の芝, 雪の芝)（#373 の判断 130。iss は灰の円だが、日本の環状交差点の中央島に多い縁石と植栽にした）。芝の色は路面表示専用（盛土は #675 で法枠に替えた）
_marking_isle = lambda nm, spec: lambda: R.noisy_material(nm, spec()[0], spec()[1], scale=spec()[2], rough=0.95)
MARKING_ISLE = (lambda: R.material("ami_marking_isle_curb", (0.55, 0.55, 0.53), 0.9),
                _marking_isle("ami_marking_isle", lambda: EMBANKMENT_GRASS), _marking_isle("ami_marking_isle_snow", lambda: EMBANKMENT_SNOW))
# ラウンドアバウトの四隅と島の芝（#1443）: 色はゲームの地面の草・雪の平均の無地。粒は描いた後に turf_grain.py が入れる（この色は縁石との境の混ざった画素に残る）。
# 6 車線の分離帯は幅が狭く地面と続かないので、MARKING_ISLE のまま
MARKING_RA_GRASS, MARKING_RA_SNOW_TURF = (0.111, 0.421, 0.039), (0.93, 0.93, 1.0)
MARKING_RA_TURF = (MARKING_ISLE[0], lambda: R.noisy_material("ami_marking_ra_grass", MARKING_RA_GRASS, MARKING_RA_GRASS, rough=0.95),
                   lambda: R.noisy_material("ami_marking_ra_snow", MARKING_RA_SNOW_TURF, MARKING_RA_SNOW_TURF, rough=0.95, emit=0.15))
MARKING_COLOR_ARGS = {"lane6_m": dict(isle=MARKING_ISLE), "junction6_m": dict(isle=MARKING_ISLE),  # 6 車線の分離帯（#657）
                      "junction6_m_tb": dict(isle=MARKING_ISLE),
                      "bypass_a": dict(sidewalk=SIDEWALK_PAVING), "bypass_b": dict(sidewalk=SIDEWALK_PAVING),  # 左折バイパスの島（#851）は歩道の敷石
                      **{f"bypass_{_c}": dict(sidewalk=SIDEWALK_PAVING) for _c in ("sw", "nw", "ne", "se")},  # 1 タイルで完結する版（#1166）
                      "roundabout": dict(accent=MARKING_ISLAND, isle=MARKING_RA_TURF),
                      "roundabout_b": dict(accent=MARKING_ISLAND, isle=MARKING_RA_TURF),  # 腕の無い辺の直線を東・南の辺にする 2 物目（#794）
                      # 白線は、T字の枝の口の点だけ（#1522）。下の道路の点と同じ明るさ
                      "paving_red": dict(paving=_marking_color("red"), wear=_marking_faded("red"), line=MARKING_EXPWY_LINE, thick_line=None),
                      "paving_blue": dict(paving=_marking_color("blue"), wear=_marking_faded("blue"), line=MARKING_EXPWY_LINE, thick_line=None),
                      "paving_green": dict(paving=_marking_color("green"), wear=_marking_faded("green"), line=MARKING_EXPWY_LINE, thick_line=None),
                      "paving_red_striped": dict(paving=None, accent=_marking_color("red")),
                      # 黄色の中央線は線が黄なので、太い線（図のセルの枠と ×）にも白の欠けの材質を使わない（#873）
                      "center_yellow": dict(paving=None, line=MARKING_LINE_YELLOW, thick_line=None)}
# 車道の外の歩道の見た目の舗装（#1477）: 敷石は同じ種類の歩道の材質（SIDEWALK_PAVINGS は後で定義するので描くときに引く）
MARKING_COLOR_ARGS |= {
    "verge": dict(sidewalk=SIDEWALK_PAVING),
    **{f"verge_{_pv}": dict(sidewalk=(lambda pv: lambda: SIDEWALK_PAVINGS[pv]())(_pv)) for _pv in catalog.SIDEWALK_PAVINGS},
}
# 高架版のランプの表示（#664）の床の側面: 高架の道路の基盤の下の板（base）と躯体（elev_body）と同じ深さ・同じコンクリート
_DECK_MID = -(R.ROAD_BASE_DROP + R.BASE_H)
MARKING_DECK = tuple((_z, elev_looks.side_material(ROAD_MAT_SKIN[_n], f"mark_{_n}", -R.ROAD_BASE_DROP)) for _z, _n in (
    ((_DECK_MID, R.MARKING_PAVE_Z[0]), "base"), ((_DECK_MID - R.ELEV_BODY_D, _DECK_MID), "elev_body")))  # 段の塗り分けも高架の道路と同じ（#1328）
for _name, _kind in catalog.MARKINGS.items():
    _paving, _shoulder = (MARKING_EXPWY_PAVING, MARKING_EXPWY_SHOULDER) if _name in catalog.MARKINGS_EXPWY else (MARKING_PAVING, MARKING_SHOULDER)
    # line の既定（MARKING_LINE_WORN）は描くときに引く（ラウンドの版が後から差し替えられるように。#197 の round_wave3.py が使った。#1076 で外した）
    _deck = MARKING_DECK if _name in catalog.MARKINGS_ELEV else None
    _wall = ROAD_WALL_SKIN[R._M_WALL[0]] if _name in catalog.MARKINGS_ELEV else None  # 高架版はランプ側に側壁を描く（#706）
    SHEETS[_name] = (lambda n, k, pv, sd, dk, wl: lambda: R.marking_sheet(
        n, k, label=MARKING_LABEL, snow=ROAD_SNOW, slush=MARKING_SLUSH, deck=dk, wall=wl, arrow=MARKING_ARROW_STYLE, boundary_w=MARKING_BOUNDARY_W,
        shoulder=sd, color_wear=MARKING_COLOR_WEAR,  # 色の舗装・黄色の中央線はアスファルトの板を持たない（下の道路がそのまま見える）ので、道路の帯も重ねない
        snow_slope=SIDEWALK_ELEV_SNOW_SLOPE if k in R.MARKING_VERGE_KINDS else None,
        side_snow=SIDEWALK_SNOW_SIDE if k in R.MARKING_VERGE_KINDS else None,
        road=None if k in (*R.MARKING_COLOR_KINDS, *R.MARKING_VERGE_KINDS) else _marking_road("expwy" if n in catalog.MARKINGS_EXPWY else "trunk"),
        **dict(dict(paving=pv, line=MARKING_EXPWY_LINE if n in catalog.MARKINGS_EXPWY else MARKING_LINE_WORN, thick_line=MARKING_LINE_CHIP), **MARKING_COLOR_ARGS.get(k, {}))))(_name, _kind, _paving, _shoulder, _deck, _wall)
SHEETS[catalog.ROAD_WALL_CLEAR] = lambda: R.marking_floor_sheet(catalog.ROAD_WALL_CLEAR, MARKING_LABEL)  # 絵の無い道路の壁（#706。アイコンとカーソルだけ）
for _v in catalog.ROAD_WALL_VARIANTS:
    SHEETS[f"ami_wall_road_{_v}"] = _road_target(f"wall_road_{_v}")
for _name in catalog.ROAD_WALL_CURVED:
    SHEETS[_name] = _road_target("wall_road_" + _name[len("ami_wall_road_"):])
for _v, _name in catalog.ROAD_DIVIDERS.items():
    SHEETS[_name] = _road_target(f"wall_road_{_v}_divider")
# 画面で横向きの斜め（diagonal[nw] と [se] が交互）の生け垣と影の帯の継ぎ目（#1293）: 一方の升の絵が帯を描き、もう一方の升の絵が升の境の
# 空きを埋めるが、埋める方が短く、下の路面と白線が点で見えた。埋める方の切れ端を左右へ伸ばす（木と木の影には触れない）。
# pak の倍率（R.SCALE）→ 版 → [(升（行・列）, "hedge"（生け垣の切れ端）か "shadow"（影の帯）, 左へ, 右へ（画素）)]
_PLANTER_SEAMS = {
    1: {"front": [((2, 1), "hedge", 2, 1), ((2, 1), "shadow", 0, 2)],
        "center": [((2, 1), "hedge", 2, 1), ((2, 1), "shadow", 0, 2)],
        "back": [((6, 3), "hedge", 1, 2), ((6, 1), "shadow", 9, 8)]},
    2: {"front": [((2, 1), "hedge", 4, 6), ((2, 1), "shadow", 1, 4)],
        "center": [((2, 1), "hedge", 4, 6), ((2, 1), "shadow", 1, 4)],
        "back": [((6, 3), "hedge", 1, 3), ((6, 1), "shadow", 20, 20)]}}
# 奥の版は路面の手前に生け垣が立つので、上端の行の小さな穴から後ろの路肩の白線が点で見える（帯の全体。#1293）。下の画素で埋める
_PLANTER_TOP_HOLES = {1: [((6, 1), (122,))], 2: [((6, 1), (244, 245))]}   # (6,3) はこの行が空
_PLANTER_SEAM_STRIP = 100  # 影の帯の下限の長さ（pak128 の画素）。奥の版の影は、この長さ以上の行だけ伸ばす（木の影は伸ばさない）


def _planter_seam(path, version):
    img = R.load_rgba8(path).copy()
    for (r, c), kind, left, right in _PLANTER_SEAMS[R.SCALE][version]:
        cell = img[r * R.CELL:(r + 1) * R.CELL, c * R.CELL:(c + 1) * R.CELL]
        painted = (cell[..., :3] != R.TRANSPARENT).any(axis=2)
        shadow = painted & (cell[..., :3] == 0).all(axis=2)
        part = shadow if kind == "shadow" else painted & ~shadow
        for y in range(R.CELL):
            xs = part[y].nonzero()[0]
            if not len(xs) or (kind == "shadow" and version == "back" and len(xs) < _PLANTER_SEAM_STRIP * R.SCALE):
                continue
            a, b = xs[0], xs[-1]
            # 端で折り返して写す（端の 1 画素を引き延ばすと横の筋になる）
            for x, src in [(a - k, min(a + k - 1, b)) for k in range(1, left + 1)] + [(b + k, max(b - k + 1, a)) for k in range(1, right + 1)]:
                if R.CELL // 4 <= x < R.CELL * 3 // 4 and not painted[y, x]:   # タイルの幅の外へは伸ばさない（影が二重に重なる）
                    cell[y, x] = cell[y, src]
    for (r, c), ys in _PLANTER_TOP_HOLES[R.SCALE] if version == "back" else []:
        cell = img[r * R.CELL:(r + 1) * R.CELL, c * R.CELL:(c + 1) * R.CELL]
        near = 4 * R.SCALE  # 左右のこの幅の中に生け垣がある穴だけ（帯の外へは広げない）
        for y in reversed(ys):  # 下の行から埋める
            painted = (cell[..., :3] != R.TRANSPARENT).any(axis=2)
            for x in range(R.CELL // 4, R.CELL * 3 // 4):
                if not painted[y, x] and painted[y + 1, x] and painted[y, x - near:x].any() and painted[y, x + 1:x + 1 + near].any():
                    cell[y, x] = cell[y + 1, x]
    R.save_rgba(path, img)


for _v, _name in catalog.ROAD_PLANTERS.items():
    SHEETS[_name] = (lambda n, v, draw: lambda: (draw(), _planter_seam(R.sheet_path(n + ".png"), v)))(
        _name, _v, _road_target(f"wall_road_{_v}_planter"))
for _k, _name in catalog.ROAD_MEDIAN_PLANTS.items():  # 6 車線の分離帯の真ん中の植栽（#1091。median_plants.py）
    SHEETS[_name] = (lambda n, t: lambda: median_plants.sheet(n, t))(_name, _k == "tree")
for _name, (_base, _v) in catalog.ROAD_MEDIAN_LIGHTS.items():  # 中央分離帯の街灯（#1143。元のシートを読むので、元の物の後に描く）
    SHEETS[_name] = (lambda n, b, v: lambda: median_lights.sheet(n, b, v))(_name, _base, _v)
for _k in catalog.TUNNEL_WALL_KINDS:
    for _s in (None, "arc", "ell"):
        SHEETS[catalog.tunnel_wall_road(_k, _s)] = _road_target(catalog.tunnel_wall_road(_k, _s))
    for _old in (False, True):
        for _cat in (False, True):
            SHEETS[catalog.tunnel_wall_rail(_k, _old, _cat)] = _track_target(catalog.tunnel_wall_rail(_k, _old, _cat))
for _r in catalog.ROADS:
    for _v in _r.variants:
        SHEETS[_r.base(_v)] = _road_target(_p(_r.base(_v)))
        SHEETS[_r.elev(_v)] = _road_target(_p(_r.elev(_v)))
    SHEETS[_r.bridge] = _road_target(_p(_r.bridge))
    # トンネル: 坑口は blender-poc の高速道路のトンネル（iss の都市高速の坑口が手本）で、路面・白線は道路の種類ごと。
    SHEETS[_r.tunnel] = (lambda r: lambda: R.tunnel_sheet("expressway", sheet=r.tunnel, road_profile=R.ROAD_PROFILES[r.key],
                                                    broad=_broad(r.tunnel), dress=PORTAL_DRESS, **_tunnel_split("road")))(_r)
SHEETS[catalog.ROAD_CONSTRUCTION_ELEV] = _road_target(_p(catalog.ROAD_CONSTRUCTION_ELEV))  # 造成中の高架の道路（#2154）
# 地下の道路（#478）: way のシートと、坑口が道路のトンネルと同じで中の路面が地下の道路のトンネル
for _w in catalog.UNDERGROUND_ROADS:
    SHEETS[_w] = _road_target(_p(_w))
    SHEETS[catalog.UNDERGROUND_WAYS[_w]] = (lambda w: lambda: R.tunnel_sheet(
        "expressway", sheet=catalog.UNDERGROUND_WAYS[w], road_profile=R.ROAD_PROFILES[_p(w)],
        dress=PORTAL_DRESS, **_tunnel_split("road")))(_w)
# 道路用の橋脚の way（ami_pier_road）: 高架の道路の真下の地面に敷く。柱は道の全幅を横切り（ROAD_PIER_ACROSS。斜めは 1/√2）、
# 上端は道路の高架の躯体の下面に合わせる。絵の位置・持ち分は道路と同じ（ROAD_CY）
SHEETS[catalog.PIER_ROAD] = lambda: R.pier_sheet(catalog.PIER_ROAD, R.FLAT, label=PIER_LABEL, across=ROAD_PIER_ACROSS,
                                                 anchor=R.ROAD_CY, cy=R.ROAD_CY, top_drop=R.ROAD_BASE_DROP, diag_k=R.DIAG_EDGE,
                                                 style="road", mat_skin=ROAD_MAT_SKIN | TRACK_PIER_SKIN, body=PIER_BODY, end_legs=True,
                                                 single_side=PIER_SINGLE_SIDE, shadow=PIER_SHADOW["road"])
# 高架属性の道路用の橋脚（#661）: 上と同じ柱で、足を下の段の橋脚へ伸ばす。地際の汚れは掛けない
SHEETS[catalog.PIER_ROAD_ELEV] = lambda: R.pier_sheet(catalog.PIER_ROAD_ELEV, R.FLAT, label=PIER_LABEL, across=ROAD_PIER_ACROSS,
                                                      anchor=R.ROAD_CY, cy=R.ROAD_CY, top_drop=R.ROAD_BASE_DROP, diag_k=R.DIAG_EDGE,
                                                      style="road", mat_skin=ROAD_MAT_SKIN | _BRIDGE_PIER_SKIN, body=PIER_BODY_ELEV, end_legs=True,
                                                      single_side=PIER_SINGLE_SIDE, to_lower_pier=True)
# 歩道の way（ami_sidewalk）: 道路の隣のタイルに敷く。絵は自分のつながりだけで決まる（sheetlib の sidewalk_sheet）。
# 絵の位置・持ち分は道路と同じ（ROAD_CY）
SIDEWALK_LABEL = "S"  # 歩道のアイコンの文字（仮の字。アイコンのセルは blender/icons.py が書き直す。docs/objects/icons.md）
# 運河の way（#114）: 水面・護岸・笠石（sheetlib の canal_sheet）。AMI は ami_canal を配らない（catalog.NOT_DISTRIBUTED。#680）が、
# 水路の踏切（#1056）の奥の絵の下地に直線のセルを写し、船の車庫の床の水にも使うので、配らない中間物として src/ に描く（dat は ami_dat.put が書かない）。
# CANAL_LABEL は pak256 の tools/ami_way_blender.py も R.canal_sheet に渡す
CANAL_LABEL = "60"
# 水面の色（線形の RGB。暗い色, 明るい色, ノイズの段）。踏切は pak128 の運河（canal_020・canal_030）の上に敷くので、その水面の青灰に寄せる
# （ゲームの画面で測った pak128 の水面の平均は sRGB で約 (76〜83, 88〜92, 115)、ばらつき約 12。2026-12-21、#1056）
CANAL_WATER_PAK128 = ((0.045, 0.086, 0.165), (0.125, 0.185, 0.320), (0.42, 0.58))
SHEETS[catalog.CANAL] = lambda: R.canal_sheet(catalog.CANAL, label=CANAL_LABEL, water=CANAL_WATER_PAK128)
# 景観の運河（#161・#1138）: 閘門つきの坂。水面の色は下地の ami_canal と同じ
SHEETS[catalog.CANAL_SCENIC] = lambda: R.canal_sheet(catalog.CANAL_SCENIC, label=CANAL_LABEL, variant="scenic", water=CANAL_WATER_PAK128)
# 谷川の滝（#1512）: 名前ごとに 1 枚（sheetlib の ravine.py。セルの並びは景観の運河と同じで、手前の絵は無い）。水面の色は運河と同じ
for _name, _kind in catalog.RAVINES.items():
    SHEETS[_name] = (lambda n, k: lambda: R.ravine_sheet(n, k, label=CANAL_LABEL, water=CANAL_WATER_PAK128))(_name, _kind)
# 空港の way（ADR 0025・#689）: 誘導路・滑走路・エプロンとその路肩（sheetlib の airport_sheet）。絵の位置・持ち分は歩道と同じ（ROAD_CY）
AIRPORT_LABEL = "空"  # 空港のアイコンの文字（仮の字。アイコンのセルは blender/icons.py が書き直す）
for _n, (_kind, _sd) in catalog.AIRPORT_WAYS.items():  # 大型の誘導路・滑走路・エプロンと路肩（名前と種類・側の表は catalog.py）
    SHEETS[_n] = (lambda n, k, sd: lambda: R.airport_sheet(n, k, sd, label=AIRPORT_LABEL))(_n, _kind, _sd)
for _n, (_kind, _sd) in catalog.AIRPORT_EDGE_SHOULDERS.items():  # 斜めの誘導路の路肩の道（#1865）
    SHEETS[_n] = (lambda n, k, sd: lambda: R.airport_edge_shoulder_sheet(n, k, sd))(_n, _kind, _sd)
for _n, _k in catalog.AIRPORT_BUILDINGS.items():  # 滑走路の端の建物（#831。type=extension。sheetlib の airport.py の airport_building_sheet）
    SHEETS[_n] = (lambda n, k: lambda: R.airport_building_sheet(R.sheet_path(n + ".png"), k))(_n, _k)
# 大型の駐機場（停留所）と 3×3 の格納庫（建物と口の升の車庫。#1046。sheetlib の airport_large.py）
SHEETS[catalog.AIRPORT_STAND] = lambda: R.airport_stand_sheet(R.sheet_path(catalog.AIRPORT_STAND + ".png"))
SHEETS[catalog.AIRPORT_STAND_BRIDGE] = lambda: R.airport_stand_sheet(R.sheet_path(catalog.AIRPORT_STAND_BRIDGE + ".png"), bridge=True)   # 固定橋つき（#1692）
for _name, _hand in catalog.AIRPORT_STAND_SIDE_BRIDGES.items():   # 横から固定橋を出す 2 物（#1783）
    SHEETS[_name] = lambda n=_name, h=_hand: R.airport_stand_sheet(R.sheet_path(n + ".png"), hand=h)
for _n, _k in catalog.AIRPORT_TERMINALS.items():  # 地方空港の建物: ターミナル・管制塔・搭乗待合（#1692。sheetlib の airport_terminal.py）
    SHEETS[_n] = (lambda n, k: lambda: R.airport_terminal_sheet(R.sheet_path(n + ".png"), k))(_n, _k)
SHEETS[catalog.AIRPORT_HALL] = lambda: R.airport_hall_sheet(R.sheet_path(catalog.AIRPORT_HALL + ".png"))   # 大型空港の中央棟（#1768）
SHEETS[catalog.AIRPORT_STAND_DIAGONAL] = lambda: R.airport_diagonal_stand_sheet(R.sheet_path(catalog.AIRPORT_STAND_DIAGONAL + ".png"))   # 斜めの棟の脇の曲がりの升（#1935）
SHEETS[catalog.AIRPORT_HANGAR] = lambda: R.airport_hangar_sheet(R.sheet_path(catalog.AIRPORT_HANGAR + ".png"))
SHEETS[catalog.AIRPORT_HANGAR_BAY] = lambda: R.airport_hangar_bay_sheet(R.sheet_path(catalog.AIRPORT_HANGAR_BAY + ".png"))
for _name, _frame in catalog.ROTARY_STOPS.items():  # 駅前ロータリーの停留所（#1181）
    SHEETS[_name] = (lambda n, f: lambda: R.rotary_stop_sheet(
        n, {"bus": R.ROTARY_STOP_BUS, "taxi": R.ROTARY_STOP_TAXI}[f], R.sheet_path(n + ".png"), label=MARKING_LABEL))(_name, _frame)
for _name, (_design, _kind) in catalog.SHELTER_STOPS.items():  # 屋根つきのバス停・タクシー乗り場（#1454）。床は歩道と同じ敷石と雪
    SHEETS[_name] = (lambda n, d, k: lambda: R.shelter_stop_sheet(n, d, k, R.sheet_path(n + ".png"), SIDEWALK_PAVING, ROAD_SNOW))(_name, _design, _kind)
# 空港の車寄せの停留所（#2009。sheetlib の airport_curbside.py）。床は歩道と同じ敷石と雪
SHEETS[catalog.AIRPORT_CURBSIDE_STOP] = lambda: R.airport_curbside_sheet(R.sheet_path(catalog.AIRPORT_CURBSIDE_STOP + ".png"), SIDEWALK_PAVING, ROAD_SNOW)
# 雪の坂の上面の色（#1414）: ゲームの夜は 8 の倍数に切り捨てた色に 0.316（青は 0.475）を掛けてまた切り捨てるので、平らな雪と同じ夜の色
# (64,68,104) になるのは赤 208〜231・緑 216〜231・青 224〜239 だけ。描いたままだと、暗い坂（9・3）は緑と青が、明るい坂（12・6）は赤・緑・青が
# この外へ出て、夜に坂のマスだけ赤みが付いた。足して寄せ、はみ出す粒だけ切り詰める（昼の明暗は残る）。
# 赤の下限は 216 にする。208 まで許すと夜は同じだが、昼に緑だけが高い水色の板に見えた（ゲームで確かめた。2026-12-26）
_SNOW_SLOPE_LIT, _SNOW_SLOPE_SHADE = ((-4, -4, -4),), ((6, 7, 7),)
SIDEWALK_SNOW_SLOPE = ((216, 216, 224), (231, 231, 239),
                       {"up12": _SNOW_SLOPE_LIT, "up6": _SNOW_SLOPE_LIT, "up9": _SNOW_SLOPE_SHADE, "up3": _SNOW_SLOPE_SHADE})
SHEETS[catalog.SIDEWALK] = lambda: R.sidewalk_sheet(catalog.SIDEWALK, label=SIDEWALK_LABEL, paving=SIDEWALK_PAVING, snow=ROAD_SNOW,
                                                    snow_slope=SIDEWALK_SNOW_SLOPE, side_snow=SIDEWALK_SNOW_SIDE)
# 歩道の種類（ami_sidewalk_<舗装>。#119）: 形は ami_sidewalk と同じで、敷石の材質だけが違う。目地の模様の違い（やはず張りなど）は
# 敷石が約 6 x 3px の画面では見分けられないので、色と材質で分ける（2026-11-21、#119 で作業者が決めた。ユーザーが PR で確かめる）
#   asphalt: アスファルト舗装（道路の路面より明るい灰色のまだら） / brick: 赤れんが色のインターロッキングブロック / tile: ベージュの平板（敷石が大きい）
# brick・tile は、敷石の 1 割（SIDEWALK_PAVING_MIX の割合）を別の濃さの色にする（#874 の精細化のラウンド 1。手本は iss の歩道）。
# 混ぜる色は、元の敷石の色から SIDEWALK_PAVING_MIX_COLORS の色へ、色差の倍率（0.7）だけ寄せた色。1.0 倍だと、タイルごとに同じ並びで
# 繰り返す濃い敷石が広場で斜めの列に見えた。0.5 倍では混ぜがほぼ見えなくなった（docs/records/2026-12-19_ami-sidewalk-refine-round1.md）
SIDEWALK_PAVING_MIX = (0.1, 0.7)  # (混ぜる割合, 色差の倍率)
SIDEWALK_PAVING_MIX_COLORS = {
    "brick": ((0.30, 0.10, 0.06), (0.11, 0.08, 0.07), 0.6, (0.15, 0.065, 0.045)),   # 赤れんがに濃い焦げ茶の敷石
    "tile": ((0.44, 0.38, 0.28), (0.17, 0.15, 0.12), 0.35, (0.27, 0.26, 0.24)),     # ベージュの平板に灰色の平板
}  # 舗装 → (敷石の色, 目地, Brick の Scale, 混ぜる色〔色差の倍率を掛ける前〕)


def _mixed_paving(pv):
    rgb, mortar, scale, third = SIDEWALK_PAVING_MIX_COLORS[pv]
    frac, c = SIDEWALK_PAVING_MIX
    third = tuple(a + c * (b - a) for a, b in zip(rgb, third))
    return lambda: R.sidewalk_mix_brick_material(f"ami_sidewalk_{pv}_mix", rgb, mortar, scale, third, frac)


# アスファルトの歩道: 画面の面の明るさは約 89（道路は約 36、敷石の歩道は約 111）。暗いと白線の無い車道に見えたので明るくし、粒の明暗も広げた（#1421）。
# 盛土の上の平らな面（EMBANKMENT_TOP）も同じ材質
SIDEWALK_PAVINGS = {
    "asphalt": lambda: R.noisy_material("ami_sidewalk_asphalt", (0.072, 0.073, 0.075), (0.195, 0.196, 0.198), scale=60, rough=0.9,
                                        ramp=(0.47, 0.53)),
    "brick": _mixed_paving("brick"),
    "tile": _mixed_paving("tile"),
    "concrete": quay.paving_material,
}
for _pv in catalog.SIDEWALK_PAVINGS:
    SHEETS[catalog.sidewalk(_pv)] = (lambda pv: lambda: R.sidewalk_sheet(catalog.sidewalk(pv), label=SIDEWALK_LABEL,
                                                                        paving=SIDEWALK_PAVINGS[pv], snow=ROAD_SNOW,
                                                                        snow_slope=SIDEWALK_SNOW_SLOPE, side_snow=SIDEWALK_SNOW_SIDE))(_pv)
# 明るいコンクリートの舗装（#1638）は、護岸の天端との境を消すために縁石と雪の縁の材質も替える。護岸の建物の版は、舗装と停留所の版のシートを読む（render_after.py）
SHEETS[catalog.QUAY_PAVING] = lambda: quay.paving_sheet(catalog.QUAY_PAVING, SIDEWALK_LABEL, ROAD_SNOW, SIDEWALK_SNOW_SLOPE)
SHEETS[catalog.QUAY_STOP] = lambda: quay.sheet(catalog.QUAY_STOP, "stop", ROAD_SNOW)
for _name, (_base, _version) in catalog.QUAY_END_STOPS.items():
    _draw = quay.end_sheet if _base == catalog.QUAY_STOP else breakwater.wall_end_sheet
    SHEETS[_name] = (lambda f, n, v: lambda: f(n, v, ROAD_SNOW))(_draw, _name, _version)
for _name, _version in catalog.WAVE_STOPS.items():
    SHEETS[_name] = (lambda n, v: lambda: wave_blocks.sheet(n, v, ROAD_SNOW))(_name, _version)
for _name, _kind in catalog.QUAY_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: quay.sheet(n, k, ROAD_SNOW, catalog.QUAY_PAVING, catalog.QUAY_STOP))(_name, _kind)
for _name, _v in catalog.FISHING_BUILDINGS.items():
    SHEETS[_name] = (lambda n, v: lambda: fishing.sheet(n, *v, ROAD_SNOW))(_name, _v)
# 高架の歩道（ami_sidewalk_elev）: 敷石は ami_sidewalk と同じ。板の下に、道路の高架と同じ深さの基盤と躯体（材質も道路の高架と同じ）。
# 柱は描かない（道路用の橋脚 ami_pier_road を真下に敷く。上端は道路の高架の躯体の下面で、深さが同じなので合う）
# 雪の坂の色は地上の歩道と同じ合わせ方。2 段の坂も斜面で、1 段より明暗が強いので、1 段と同じ明るさになる値を足す。範囲は坂の面だけの緑の値で、
# 坂の先に覗く平らな帯（216〜226）と縁石の線（170 未満）を外す。3 は下端の 1 列が 188 まで暗く、外すと隣のマスとの境に点線が出る（#1414）
# この表を使うのは地上の路面表示の縁の種類（MARKING_VERGE_KINDS）だけ。高架の歩道は下の SIDEWALK_DECK_SNOW_SLOPE（#1489）
SIDEWALK_ELEV_SNOW_SLOPE = (*SIDEWALK_SNOW_SLOPE[:2], SIDEWALK_SNOW_SLOPE[2] | {
    "up2_12": ((-9, -9, -9), (227, 255)), "up2_6": ((-9, -9, -9), (227, 255)),
    "up2_9": ((17, 18, 18), (190, 212)), "up2_3": ((17, 18, 18), (186, 212))})
# 雪の床（#1489）: 地面の雪と同じ白だと段差が柵と柱でしか分からないので、縁石の帯と立ち上がりを青灰の影の色に、床を地面の雪より少し暗くする。
# 床の粒は、ゲームの 8 段きざみで (208,208,224) と (216,216,232) の間に収める。3 色がほぼ同じ境でそろって変わるので昼は明暗の粒に見え、
# 夜は緑が 1 段（4）動くだけになる（赤・青が別々に段をまたぐと、夜に赤い粒が出た）
SIDEWALK_ELEV_EDGE_SNOW = ("ami_elev_edge_snow", (0.42, 0.46, 0.59), 0.9, 0.0, 0.15)
SIDEWALK_ELEV_FLOOR_SNOW_RGB = (0.797, 0.792, 0.935)
SIDEWALK_ELEV_FLOOR_SNOW = lambda: R.noisy_material(
    "ami_elev_floor_snow", tuple(x * (1 - ROAD_SNOW_AMP) for x in SIDEWALK_ELEV_FLOOR_SNOW_RGB),
    tuple(min(1.0, x * (1 + ROAD_SNOW_AMP)) for x in SIDEWALK_ELEV_FLOOR_SNOW_RGB), scale=60.0, rough=0.9, emit=0.15)
SIDEWALK_ELEV_FLOOR_NAMES = ("ns", "ew", "s", "w", "n", "e", "single", "curve_sw", "curve_nw", "curve_ne", "curve_se", "nse", "new", "nsw", "sew", "nsew")
# 高架の歩道の坂と床の範囲。2 段の坂の緑の下限と上限は、床を暗くした分（#1489）地上より 9 下げた。平らなセルは色をずらさず範囲に収めるだけ
SIDEWALK_DECK_SNOW_SLOPE = ((208, 208, 224), (223, 223, 239), SIDEWALK_SNOW_SLOPE[2] | {
    "up2_12": ((-9, -9, -9), (218, 255)), "up2_6": ((-9, -9, -9), (218, 255)),
    "up2_9": ((17, 18, 18), (181, 203)), "up2_3": ((17, 18, 18), (177, 203))} | {n: ((0, 0, 0),) for n in SIDEWALK_ELEV_FLOOR_NAMES})
# 床の材質と雪の色。歩道橋（sidewalk_stairs_bridge.py）の床も同じ物で描く（#1596）
SIDEWALK_DECK_LOOK = dict(paving=SIDEWALK_PAVING, snow=ROAD_SNOW, mat_skin=ROAD_MAT_SKIN, edge_snow=SIDEWALK_ELEV_EDGE_SNOW,
                          floor_snow=SIDEWALK_ELEV_FLOOR_SNOW, snow_top_min=188, snow_slope=SIDEWALK_DECK_SNOW_SLOPE)
SHEETS[catalog.SIDEWALK_ELEV] = lambda: R.sidewalk_sheet(catalog.SIDEWALK_ELEV, label=SIDEWALK_LABEL, elevated=True, **SIDEWALK_DECK_LOOK)
# 道路の属性の歩道（ami_sidewalk*_road。#1180）: 絵は元の歩道のシートを dat が指す。自分のシートはアイコンとカーソルの置き場だけ
for _n in catalog.SIDEWALK_ROADS:
    SHEETS[_n] = (lambda n: lambda: R.icon_only_sheet(n))(_n)
# 幅の狭い石段の路地（ami_road_stone_steps。#2099。sheetlib の stone_alley.py）。雪の色の範囲は歩道の雪の坂と同じ（夜の雪の色もそろう）
SHEETS[catalog.STONE_ALLEY] = lambda: R.stone_alley_sheet(catalog.STONE_ALLEY, SIDEWALK_SNOW_SLOPE[:2], label=SIDEWALK_LABEL)
SHEETS[catalog.SNOW_FENCE] = lambda: snow_fence.sheet(catalog.SNOW_FENCE)  # 防雪柵（#2174。snow_fence.py）
SHEETS[catalog.BALL_NET] = lambda: ball_net.sheet(catalog.BALL_NET)  # 防球ネット（#2256。ball_net.py）
# 歩道の柵（ami_wall_sidewalk_<版>。#119）: 歩道の板の縁（つながらない辺）に立てる白い鋼の柵の way-object（sheetlib の sidewalk_fence_sheet）
for _v in catalog.SIDEWALK_WALL_VARIANTS:
    SHEETS[catalog.sidewalk_wall(_v)] = (lambda v: lambda: R.sidewalk_fence_sheet(catalog.sidewalk_wall(v), v))(_v)
# 電柱（ami_sidewalk_pole_<版> と、柵つきの ami_wall_sidewalk_<版>_pole。#120）: 毎タイルの柱と、つながる向きの電線（sheetlib の sidewalk_pole_sheet）
# 電線は画面で 1px（#874 の精細化のラウンド 1。sheetlib の sidewalk_thin_wires）。後処理は画素の数で 1 画素に削るので、
# 256（SCALE 2）では 128 の半分の太さになる。128 だけに掛け、256 は形を細くする（sheetlib の sidewalk.POLE_WIRE。道路の電柱も同じ）（docs/records/2026-12-19_ami-sidewalk-round1-production.md）
SIDEWALK_POLE_THIN_WIRE = R.SCALE == 1
for _n, (_v, _f) in catalog.SIDEWALK_POLES.items():
    SHEETS[_n] = (lambda n, v, f: lambda: R.sidewalk_pole_sheet(n, v, fence=f, thin_wire=SIDEWALK_POLE_THIN_WIRE))(_n, _v, _f)
# 歩道の生け垣（ami_sidewalk_hedge_<版>。#693）: 車道側の縁に沿う生け垣の帯（sheetlib の sidewalk_hedge_sheet）
for _n, _v in catalog.SIDEWALK_HEDGES.items():
    SHEETS[_n] = (lambda n, v: lambda: R.sidewalk_hedge_sheet(n, v))(_n, _v)
# 歩道の草花の帯（ami_sidewalk_flowers_<花の色>_<版>。#1463）: 低い縁石の細い花壇（sheetlib の flowerstrip.py）
for _n, (_v, _c) in catalog.SIDEWALK_FLOWERS.items():
    SHEETS[_n] = (lambda n, v, c: lambda: R.sidewalk_flower_sheet(n, v, c))(_n, _v, _c)
# 歩道の街路樹（ami_sidewalk_tree_<種類>_<版>。#825）: 車道側の縁に立つ木（sheetlib の sidewalk_tree_sheet）
# 樹冠は 3 つの塊に分け（vegetation の _species_masses）、影は樹冠を細くした分だけ種ごとに縮める（#874 の精細化のラウンド 1。
# 縮める倍率は、前の影と樹冠の幅の比を保つ値。docs/records/2026-12-19_ami-sidewalk-refine-round1.md）
SIDEWALK_TREE_CROWN = dict(k=3, kz=0.85, koff=0.15, kr=0.85, taper=True, hang=True)
SIDEWALK_TREE_SHADOW_K = {"ginkgo": 0.55, "sweetgum": 0.65, "dogwood": 0.66}
# 影の不透明度 (中, 地面との境の 1px)。pak の透明度の 10 段・5 段。ほかの植栽の影（SHADOW_ALPHA = 120）は、雪の白い歩道の上で縁の切れた灰色の板に見えた（#1421）
SIDEWALK_TREE_SHADOW_TONE = (84, 44)
SIDEWALK_HEDGE_OF = {_v: _n for _n, _v in catalog.SIDEWALK_HEDGES.items()}  # 版 → 生け垣だけの物
for _n, (_v, _k) in catalog.SIDEWALK_TREES.items():
    SHEETS[_n] = (lambda n, v, k: lambda: R.sidewalk_tree_sheet(
        n, v, *catalog.SIDEWALK_TREE_KINDS[k], crown=SIDEWALK_TREE_CROWN,
        shadow_k=SIDEWALK_TREE_SHADOW_K[catalog.SIDEWALK_TREE_KINDS[k][0]], shadow_tone=SIDEWALK_TREE_SHADOW_TONE,
        band=SIDEWALK_HEDGE_OF[v] if catalog.SIDEWALK_TREE_KINDS[k][2] else None))(_n, _v, _k)
# 歩道の街灯（ami_sidewalk_light_<版>。#1182）: 低い灯と広場の灯、夜の光だまり（sidewalk_lights.py）
for _n, _v in catalog.SIDEWALK_LIGHTS.items():
    SHEETS[_n] = (lambda n, v: lambda: sidewalk_lights.sheet(n, v))(_n, _v)
# 岸壁の照明（#1659）: 舗装の版の way-object と、柱を載せた岸壁の停留所の版（quay_lights.py）
SHEETS[catalog.QUAY_LIGHT] = lambda: quay_lights.sheet(catalog.QUAY_LIGHT)
SHEETS[catalog.QUAY_CARGO_STOP] = lambda: harbor_work.cargo_sheet(catalog.QUAY_CARGO_STOP, ROAD_SNOW)
SHEETS[catalog.QUAY_BOAT_STOP] = lambda: harbor_work.boat_sheet(catalog.QUAY_BOAT_STOP, ROAD_SNOW)
SHEETS[catalog.QUAY_LIGHT_STOP] = lambda: quay_lights.stop_sheet(catalog.QUAY_LIGHT_STOP, ROAD_SNOW)
# 駐機場の照明塔（#1694。apron_light.py）
SHEETS[catalog.APRON_LIGHT] = lambda: apron_light.sheet(catalog.APRON_LIGHT)
# 駐機場の地面の表示（#2007。apron_marking.py）
SHEETS[catalog.APRON_LANE] = lambda: apron_marking.lane_sheet(catalog.APRON_LANE)
SHEETS[catalog.APRON_LANE_CROSS] = lambda: apron_marking.cross_sheet(catalog.APRON_LANE_CROSS)
for _n, _t in catalog.APRON_SPOTS.items():
    SHEETS[_n] = lambda _n=_n, _t=_t: apron_marking.spot_sheet(_n, _t)
# 空港の地上の作業車と消防車庫（#1693。apron_vehicles.py）
SHEETS[catalog.AIRPORT_LOUNGE_STOP] = lambda: R.airport_terminal_sheet(R.sheet_path(catalog.AIRPORT_LOUNGE_STOP + ".png"), "lounge_stop")  # #1795
for _n, _k in catalog.AIRPORT_SIDE_LOUNGES.items():
    SHEETS[_n] = lambda _n=_n, _k=_k: R.airport_terminal_sheet(R.sheet_path(_n + ".png"), _k)  # #1934
for _name in (*catalog.GROUND_VEHICLES, *catalog.GROUND_VEHICLE_STOPS, catalog.FIRE_STATION):
    SHEETS[_name] = (lambda n: lambda: apron_vehicles.sheet(n, ROAD_SNOW))(_name)
# 空港の燃料タンク（#2022。fuel_farm.py）
SHEETS[catalog.AIRPORT_FUEL_FARM] = lambda: fuel_farm.sheet(catalog.AIRPORT_FUEL_FARM, ROAD_SNOW)
# ヘリポート（#1858。heliport.py）
for _name in catalog.HELIPORTS:
    SHEETS[_name] = (lambda n: lambda: heliport.sheet(n))(_name)
# 和風の歩道の灯（#1506）: 春日形の石灯籠と行灯の街灯（wa_lamps.py）
for _n, (_k, _v) in catalog.SIDEWALK_WA_LAMPS.items():
    SHEETS[_n] = (lambda n, k, v: lambda: wa_lamps.sheet(n, k, v))(_n, _k, _v)
# 和風の歩道の柵（#1507）: 石の欄干・丸太の柵・石の欄干と行灯（wa_railings.py）
for _n, (_k, _v) in catalog.SIDEWALK_WA_RAILS.items():
    SHEETS[_n] = (lambda n, k, v: lambda: wa_railings.sheet(n, k, v))(_n, _k, _v)
# 祭りの提灯の列（#2282。festival_lantern.py）
for _n, _v in catalog.FESTIVAL_LANTERNS.items():
    SHEETS[_n] = (lambda n, v: lambda: festival_lantern.sheet(n, v))(_n, _v)
# 寺社の塀（#1715）: 築地塀と板塀（temple_wall.py）
for _n, (_k, _v) in catalog.TEMPLE_WALLS.items():
    SHEETS[_n] = (lambda n, k, v: lambda: temple_wall.sheet(n, k, v))(_n, _k, _v)
# 寺社の玉砂利の地面（#1715。temple_ground.py）
for _g in temple_ground.KINDS:
    SHEETS[catalog.sidewalk(_g)] = (lambda g: lambda: temple_ground.sheet(catalog.sidewalk(g), g, SIDEWALK_LABEL, ROAD_SNOW,
                                                                         SIDEWALK_SNOW_SLOPE, SIDEWALK_SNOW_SIDE))(_g)
# 公園の土の園路（#2064。park_path.py）
SHEETS[catalog.sidewalk("path")] = lambda: park_path.sheet(catalog.sidewalk("path"))
# 工事現場の土の地面（#2166。works_ground.py）
SHEETS[catalog.sidewalk("soil")] = lambda: works_ground.sheet(catalog.sidewalk("soil"))
# 海水浴場の砂・波打ち際と、海岸の角の置物（#2218。beach_ground.py）
SHEETS[catalog.sidewalk("beach")] = lambda: beach_ground.sheet(catalog.sidewalk("beach"), False)
SHEETS[catalog.sidewalk("beach_wave")] = lambda: beach_ground.sheet(catalog.sidewalk("beach_wave"), True)
SHEETS[catalog.BEACH_CORNER] = lambda: beach_ground.corner_sheet(catalog.BEACH_CORNER)
# 山道のガードレールと落石防護柵（#1511）: 道路の壁と同じ並びのシート（road_guards.py）
for _n, (_b, _f, _s) in catalog.ROAD_GUARDS.items():
    SHEETS[_n] = (lambda n, sides, curve: lambda: road_guards.sheet(n, sides, curve))(_n, (_b, _f), _s)
# 道路のスノーポール（#2175。snow_pole.py）: 道路の壁と同じ並びのシート
SHEETS[catalog.SNOW_POLE] = lambda: snow_pole.sheet(catalog.SNOW_POLE)
# 商店街のすずらん灯（#2199。suzuran_lamp.py）: 道路の壁と同じ並びのシート
SHEETS[catalog.SUZURAN_LAMP] = lambda: suzuran_lamp.sheet(catalog.SUZURAN_LAMP)
# 商店街の入口の門（#2200。shotengai_gate.py）: 道路の壁と同じ並びのシート
SHEETS[catalog.SHOTENGAI_GATE] = lambda: shotengai_gate.sheet(catalog.SHOTENGAI_GATE)
# 工事現場の仮囲い（#2143。hoarding.py）。線路の版は道路の版のシートを借りるので、描くのは道路の版だけ
for _n, _sides in catalog.HOARDINGS.items():
    if "_road_" in _n:
        SHEETS[_n] = (lambda n, sides: lambda: hoarding.sheet(n, sides))(_n, _sides)
# 歩行者デッキの灯（#1453）: 柵の内側に立つ細い角柱の灯と、夜の光だまり（deck_lamps.py）
SHEETS[catalog.DECK_LAMP] = lambda: deck_lamps.sheet(catalog.DECK_LAMP)
# 道路の電柱（ami_road_pole_<版>。#662）: 道路の片側の柱と電線の way-object（sheetlib の road_pole_sheet）
# 電線は歩道の電柱と同じく画面で 1px（#875 の精細化のラウンド 1 の 6thin。後処理は同じ sidewalk_thin_wires）。256 に掛けない理由も歩道の電柱と同じ
ROAD_POLE_THIN_WIRE = R.SCALE == 1
for _n, _v in catalog.ROAD_POLES.items():
    SHEETS[_n] = (lambda n, v: lambda: R.road_pole_sheet(n, v, thin_wire=ROAD_POLE_THIN_WIRE))(_n, _v)

# 盛土の way（#123）: 高架の脇の地面に敷く法面の楔（sheetlib の embankment_sheet）。法面はコンクリートの法枠（2026-12-15 に芝から替えた。#675）。
# 法枠の色・間隔は EMBANKMENT_LATTICE（夏は灰色のブロックと薄い灰色のリブ、雪は雪色のブロックと灰色のリブ）
EMBANKMENT_GRASS = ((0.086, 0.315, 0.03), (0.185, 0.59, 0.07), 30.0)  # ゲームの草地（画面で約 80,147,53）に合わせた
EMBANKMENT_SNOW = ((0.80, 0.84, 0.90), (0.92, 0.95, 0.99), 30.0)
# 法面はコンクリートの法枠（2026-12-15、ユーザーの決定 判断 433・436・437・439・440。#675）。iss のコンクリート法面（iss_wte_embankment1・2）に倣い、
# 傾斜面に 1 タイル 4 x 4 の枠（リブ。タイルの辺に線が来る）、縦の面は無地（#939 で縦目地を足した）。リブの出っ張りは Bump の陰影で見せる（#675 は強さ 1.0 = 「弱」。#939 で 1.8）。
# 雪の絵はブロックが雪色で、リブは雪から出た灰色のコンクリ。材質は sheetlib の lattice_concrete_material
# 精細化のラウンド 1（#939。2026-12-20、ユーザー「2 grain / それ以外はお勧めでOK」。docs/records/2026-12-20_ami-embankment-refine-round1.md）:
# リブを細く・面取りを強く（幅 0.5 → 0.30、縁 0.18 → 0.14、陰影 1.0 → 1.8。EMBANKMENT_RIB と bump）、雪はリブの頭だけが細く濃く出る
# （幅 0.26・縁 0.10・色 0.40 → 0.30/0.30/0.31。#1423 で地形の雪の斜面に続いて見える 0.60/0.625/0.68 へ明るくした）、升の面に細かい粒（EMBANKMENT_GRAIN）、縦の面に縦目地（EMBANKMENT_JOINT）。
# 天端の明るい帯（観点 5 の 5_band。材質の引数 cap）は入れたが、段に重ねた盛土の段の境と内の角に明るい線が出たので外した
# （2026-12-20、ユーザー「帯を外してマージ」。記録の「帯を外した」の節）
EMBANKMENT_LATTICE = {"summer": ((0.30, 0.30, 0.295), (0.48, 0.48, 0.47)), "snow": ((0.78, 0.82, 0.90), (0.60, 0.625, 0.68)),
                      "period": 2.5, "bump": 1.8}
EMBANKMENT_RIB = {"summer": dict(width=0.30, soft=0.14), "snow": dict(width=0.26, soft=0.10)}
# 粒: 明暗 ±6%・Scale 4（約 2px）。Bump に足す量は、ラウンドの案（0.10、陰影 1.0）と同じ凹凸に見えるよう 0.10 / 1.8 ≒ 0.055 にした
# （0.10 のまま陰影 1.8 と組むと、front の直線の雪で細かさ 0.060 → 0.084・孤立点 7.8 → 21.8 に上がった。tools/blender/half_measure.py）
EMBANKMENT_GRAIN = dict(amp=0.06, scale=4.0, bump=0.055)
# 縦目地: 法枠のリブと同じ 2.5 おき（タイルの辺にも来る）、幅 0.22（約 1.5px）、35% 暗く凹ませる
EMBANKMENT_JOINT = dict(period=2.5, width=0.22, dark=0.35)
# 汚し（ウェザリング。#804。2026-12-18、ユーザーが案 4 を選んだ）: 雨だれ（傾斜面は下る向きに、縦の面は縦に筋）・枠の升ごとの明暗・大きなしみ。
# 地際の暗さと苔は付けない（盛土は段に重ねられ、同じ絵がどの段にも使われるので、各段の下端ごとに繰り返す）。しみは同じ絵がタイルごとに並ぶだけで、タイルの辺で値が合う保証は無い（雨だれの座標だけ辺で巻いてある）。
# 値は線形の割合（夏・雪とも同じ作りで、雪は弱める）。作りは sheetlib の lattice_concrete_material
EMBANKMENT_WEATHER = {"summer": {"streak": 0.16, "streak_scale": 2.0, "block": 0.12, "stain": 0.14},
                      "snow": {"streak": 0.11, "streak_scale": 2.0, "block": 0.05, "stain": 0.08}}
# 斜めのセル（diag_sw・diag_ne。#852）の枠: 帯（北西-南東）の斜辺に平行・垂直。帯の幅（斜辺から頂点までの距離 TILE/sqrt2）を 4 升に割り、
# 直線の 1 タイル幅 4 升と同じ 4 サイクルにする（2026-12-19、ユーザー「直線が4サイクルなのでそれと合わせる」「4サイクルでなく2になっているように見える」。
# 斜辺の長さ TILE*sqrt2 には 8 升。斜辺と帯の両端の線がタイルの境に合う）
EMBANKMENT_DIAG_PERIOD = R.TILE / math.sqrt(2) / 4
def _emb_mat(name, season, period, rot45):
    return lambda: R.lattice_concrete_material(
        name, *EMBANKMENT_LATTICE[season], period=period, bump=EMBANKMENT_LATTICE["bump"], weather=EMBANKMENT_WEATHER[season], rot45=rot45,
        face_grain=EMBANKMENT_GRAIN, side_joint=EMBANKMENT_JOINT, **EMBANKMENT_RIB[season])


_emb_skin = lambda season: {
    R.EMBANKMENT_MAT[0]: _emb_mat(f"ami_embankment_lattice_{season}", season, EMBANKMENT_LATTICE["period"], False),
    R.EMBANKMENT_DIAG_MAT[0]: _emb_mat(f"ami_embankment_lattice_diag_{season}", season, EMBANKMENT_DIAG_PERIOD, True),
    R.EMBANKMENT_DIAG_MIRROR_MAT[0]: _emb_mat(f"ami_embankment_lattice_diag_mirror_{season}", season, EMBANKMENT_DIAG_PERIOD, "mirror")}
# 上端の平らな面（way の箱・内の角と、建物）は、歩道（ami_sidewalk_asphalt）と同じ敷石と雪の材質にする（#1172・#1352）
EMBANKMENT_TOP = dict(paving=SIDEWALK_PAVINGS["asphalt"], snow=ROAD_SNOW)
for _name, _side in catalog.EMBANKMENTS.items():
    SHEETS[_name] = (lambda n, s: lambda: R.embankment_sheet(n, s, mat_skin=_emb_skin("summer"),
                                                             snow_skin=_emb_skin("snow"), **EMBANKMENT_TOP))(_name, _side)
# 閉じた斜め用の版（#800）: 曲がりと横向きの斜め（#1396）のセルだけを、高い辺の高さの平らな面を作らずに描く小さなシート。ほかのセルは通常のシートを dat が指す
for _name, _base in catalog.EMBANKMENTS_CLOSED.items():
    SHEETS[_name] = (lambda n, s: lambda: R.embankment_sheet(n, s, mat_skin=_emb_skin("summer"),
                                                             snow_skin=_emb_skin("snow"), closed=True, **EMBANKMENT_TOP))(_name, catalog.EMBANKMENTS[_base])
# 角を四角錐にした版（#853）: 曲がりのセルだけを四角錐の形で描く小さなシート
for _name, _base in catalog.EMBANKMENTS_PYRAMID.items():
    SHEETS[_name] = (lambda n, s: lambda: R.embankment_sheet(n, s, mat_skin=_emb_skin("summer"),
                                                             snow_skin=_emb_skin("snow"), pyramid=True, **EMBANKMENT_TOP))(_name, catalog.EMBANKMENTS[_base])

# 盛土の建物の版（#372）: 盛土の way と同じ楔と法枠の材質（sheetlib の embankment_building_sheet）
# 高さ 0 の面は描かず（地面が見える）、隣との境で面を少し外へ延ばす（境の線を消す。持ち分の外は切られる。#373）
EMBANKMENT_BUILDING_LIP = 0.12
for _name, _kind in catalog.EMBANKMENT_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.embankment_building_sheet(
        n, k, mat_skin=_emb_skin("summer"),
        snow_skin=_emb_skin("snow"), lip=EMBANKMENT_BUILDING_LIP, **EMBANKMENT_TOP))(_name, _kind)

# 高架の下の建物（#1183。ADR 0036）: 種類ごとに 1 枚（sheetlib の viaduct.py の viaduct_sheet）
for _name, _kind in catalog.VIADUCT_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.viaduct_sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)

# 歩行者デッキのエレベーター棟（#1453）: 種類ごとに 1 枚（sheetlib の elevator.py。列 = 向き 4 つ、行 = 夏・雪と、扉からこぼれる光の夏・雪）
for _name, _kind in catalog.DECK_ELEVATORS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.deck_elevator_sheet(R.sheet_path(n + ".png"), k))(_name, _kind)

# 河原の建物（#1332）: 種類ごとに 1 枚（sheetlib の riverbed.py。列 = 絵の版の違い 4 つ、行 = 夏・雪・秋・冬・春。丸石は夏・雪だけ）
for _name, _kind in catalog.RIVERBED_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.riverbed_sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)
# 草花の植え込み・低木の寄せ植え（#1461）: 名前ごとに 1 枚（sheetlib の greenery.py。列 = 絵の版 4 つ、行 = 夏・秋・冬・春・雪）
for _name, _kind in catalog.GREENERY_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.greenery_sheet(R.sheet_path(n + ".png"), R.WORK, *k))(_name, _kind)
# 木立（#1462）: 種類ごとに 1 枚（sheetlib の grove.py。並びは植え込みと同じ）
for _name, _kind in catalog.GROVE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.grove_sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)
# 河川敷のグラウンド（列 = x + y*3、行 = 向き*2 + 季節）とバックネット（列 = 向き、行 = 季節）（#2251。riverside_ground.py）
for _name, _full in catalog.RIVERSIDE_GROUNDS.items():
    SHEETS[_name] = (lambda n, f: lambda: riverside_ground.sheet_ground(n, f))(_name, _full)
SHEETS[catalog.BACKSTOP] = lambda: riverside_ground.sheet_net(catalog.BACKSTOP)
SHEETS[catalog.SOCCER_GOAL] = lambda: riverside_props.sheet_goal(catalog.SOCCER_GOAL)  # #2262（riverside_props.py）
SHEETS[catalog.SPORTS_TENT] = lambda: riverside_props.sheet_tent(catalog.SPORTS_TENT)

# 空港の外周の柵（#2083）: 形ごとに 1 枚（airport_fence.py。列 = 向き、行 = 夏・雪）
for _name, (_kind, _layouts) in catalog.AIRPORT_FENCE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: airport_fence.sheet(R.sheet_path(n + ".png"), k))(_name, _kind)
# 空港の吹き流し（#2092）: 1 枚（airport_windsock.py。列 = 向き、行 = 夏・雪）
SHEETS[catalog.AIRPORT_WINDSOCK] = lambda: airport_windsock.sheet(R.sheet_path(catalog.AIRPORT_WINDSOCK + ".png"))
# 鉄道の資材置き場（#2123）: 版ごとに 1 枚（rail_material_yard.py。列 = 向き、行 = 夏・雪）
for _name, _kind in catalog.RAIL_MATERIAL_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: rail_material_yard.sheet(k, R.sheet_path(n + ".png")))(_name, _kind)
# 工事現場の重機の区画（#2152）: 版ごとに 1 枚（construction_yard.py。列 = 向き、行 = 夏・雪の奥の絵と、夏・雪の投光器の光）
for _name, _kind in catalog.WORKSITE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: construction_yard.sheet(k, R.sheet_path(n + ".png")))(_name, _kind)
# 工事現場の土砂の山と現場事務所（#2153）: 版ごとに 1 枚（worksite_office.py）
for _name, _kind in catalog.WORKSITE_OFFICE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: worksite_office.sheet(k, R.sheet_path(n + ".png")))(_name, _kind)
# 鉄道の信号扱所（#2124）: 1 枚（signal_box.py。列 = 向き、行 = 夏・雪）
SHEETS[catalog.RAIL_SIGNAL_BOX] = lambda: signal_box.sheet(R.sheet_path(catalog.RAIL_SIGNAL_BOX + ".png"))
# 児童遊園（#2067）: 1 枚（sheetlib の playground.py。並びは植え込みと同じ）
for _name, _kind in catalog.PLAYGROUND_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.playground_sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)
# 杉林（#1800）: 種類ごとに 1 枚（cedar.py。並びは木立と同じ）
for _name, _kind in catalog.CEDAR_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: cedar.sheet(R.sheet_path(n + ".png"), k))(_name, _kind)
# 裏庭の雪囲い（#2188）: 種類ごとに 1 枚（yukigakoi.py。列 = 向き、行は木立と同じ）
for _name, _kind in catalog.YUKIGAKOI_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: yukigakoi.sheet(R.sheet_path(n + ".png"), k))(_name, _kind)
# 除雪の雪の山（#2188）: 種類ごとに 1 枚（snow_pile.py。列 = 山が寄る辺、行は木立と同じ）
for _name, _kind in catalog.SNOW_PILE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: snow_pile.sheet(R.sheet_path(n + ".png"), k))(_name, _kind)
# ベンチを囲む大きな木（#2065）: kind ごとに 1 枚（bench_tree.py。並びは木立と同じ）。plaza は歩道の敷石を読むので ami_sidewalk_tile の後（render_after.py）
for _name, _kind in catalog.BENCH_TREE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: bench_tree.sheet(R.sheet_path(n + ".png"), k))(_name, _kind)
# 田んぼ（#1761）: 名前ごとに 1 枚（paddy.py。列 = 向き 4 つ、行 = 夏・秋・冬・春・雪）
for _name, _kind in catalog.PADDY_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: paddy.sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)
# 畑と茶畑（#1786）: 名前ごとに 1 枚（field.py。並びは田んぼと同じ）
for _name, _kind in catalog.FIELD_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: field.sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)
# 岩の建物（#1512）: 種類ごとに 1 枚（sheetlib の ravine.py。列 = 向き 4 つ、行 = 夏・雪）
for _name, _kind in catalog.ROCK_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.rock_sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)

# 和風の旅館（#1508）: 名前ごとに 1 枚（ryokan.py。列 = 向き 4 つ × マス、行 = 夏・雪と、足元の光の夏・雪）
for _name, (_kind, _size, _cost) in catalog.RYOKAN_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: ryokan.sheet(n, k))(_name, _kind)
# 高速道路の休憩所の建物（#2110）: 名前ごとに 1 枚（rest_area.py。シートの並びは旅館と同じ）
for _name, (_kind, _size, _cost) in catalog.REST_AREA_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: rest_area.sheet(n, k))(_name, _kind)
# 海水浴場の区画（#2219）: 名前ごとに 1 枚（beach_plots.py。列 = 向き、行 = 夏・夏の外・雪）
for _name, (_kind, _cost, _intro) in catalog.BEACH_PLOTS.items():
    SHEETS[_name] = (lambda n, k: lambda: beach_plots.sheet(n, k))(_name, _kind)
# 海の家（#2234）: 2x2（beach_house.py。列 = 向き × マス、行 = 夏・夏の外・雪）
for _name in catalog.BEACH_HOUSES:
    SHEETS[_name] = (lambda n: lambda: beach_house.sheet(n))(_name)
# 昭和の交番（#2202）: 名前ごとに 1 枚（koban.py。シートの並びは旅館と同じ）
for _name, (_kind, _size, _cost) in catalog.KOBAN_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: koban.sheet(n, k))(_name, _kind)
# 火の見やぐら（#2265）: 名前ごとに 1 枚（fire_tower.py。列 = 向き 4 つ、行 = 夏・雪）
for _name, (_kind, _cost, _intro) in catalog.FIRE_TOWER_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: fire_tower.sheet(n, k))(_name, _kind)
# ごみの集積所（#2269）: 列 = 向き 4 つ、行 = 夏・雪
for _name in catalog.GARBAGE_BUILDINGS:
    SHEETS[_name] = (lambda n: lambda: garbage_station.sheet(n))(_name)
# 盆踊りのやぐら（#2285。festival_yagura.py。列 = 向き 4 つ、行 = 夏・雪の奥と手前）
for _name in catalog.BON_YAGURA_BUILDINGS:
    SHEETS[_name] = (lambda n: lambda: festival_yagura.sheet(n))(_name)

# ダムの堤体（#2296。dam.py。列 = 向き 4 つ、行 = 夏・雪）
for _name, (_kind, _cost) in catalog.DAM_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: dam.sheet(n, k))(_name, _kind)

# 消防団の詰所（#2270）: シートの並びは旅館と同じ
for _name, (_kind, _size, _cost) in catalog.FIRE_POST_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: fire_post.sheet(n, k))(_name, _kind)
# 縁日の屋台（#2283）: シートの並びは旅館と同じ
for _name, (_kind, _size, _cost) in catalog.STALL_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: festival_stall.sheet(n, k))(_name, _kind)
# 水力発電所の建屋（#2298）: シートの並びは旅館と同じ
for _name, (_kind, _size, _cost) in catalog.HYDRO_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: hydro.sheet(n, k))(_name, _kind)
# 給油所（#2111）: 名前ごとに 1 枚（gas_station.py。シートの並びは旅館と同じ）
for _name, (_kind, _size, _cost) in catalog.GAS_STATION_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: gas_station.sheet(n, k))(_name, _kind)
# 山の小さな神社の社殿と手水舎（#1510）: 名前ごとに 1 枚（shrine.py。列 = 向き 4 つ、行 = 夏・雪と、足元の光の夏・雪）
for _name, (_kind, _cost) in catalog.SHRINE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: shrine.sheet(n, k))(_name, _kind)
# 町の寺の本堂（#1716）: 3×2 の 1 枚（temple.py。列 = 向き × マス、行 = 夏・雪と、足元の光の夏・雪）
for _name in catalog.TEMPLE_BUILDINGS:
    SHEETS[_name] = (lambda n: lambda: temple.sheet(n))(_name)
# 寺の鐘楼（#1719）: 1 枚（belfry.py。列 = 向き 4 つ、行 = 夏・雪。灯が無いので足元の光の行は無い）
for _name in catalog.BELFRY_BUILDINGS:
    SHEETS[_name] = (lambda n: lambda: belfry.sheet(n))(_name)
# 町家と茶屋・土産物屋（#1718）: 名前ごとに 1 枚（machiya.py。列 = 向き 4 つ、行 = 夏・雪と、足元の光の夏・雪）
for _name, _kind in catalog.MACHIYA_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: machiya.sheet(n, k))(_name, _kind)
# 土蔵（#1788）: 名前ごとに 1 枚（dozo.py。並びは町家と同じ）
for _name, _kind in catalog.DOZO_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: dozo.sheet(n, k))(_name, _kind)
# 石積みに掘り込んだ車庫と玄関階段（#2106）: 名前ごとに 1 枚（slope_garage.py。列 = 向き 4 つ、行 = 夏・雪）
for _name, (_kind, _cost, _year) in catalog.SLOPE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: slope_garage.sheet(n, k))(_name, _kind)
# 農家の母屋（#1789）: 名前ごとに 1 枚（farmhouse.py。列 = 向き 4 つ × マス、行 = 季節 5 つ）
for _name, (_kind, _size) in catalog.FARMHOUSE_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k, z: lambda: farmhouse.sheet(n, k, z))(_name, _kind, _size)
# 胸壁つきの岸壁と灯台（#1646。breakwater.py）。出角と入り隅は舗装と胸壁つきの停留所の版を読むので、render_after.py で後に描く
SHEETS[catalog.QUAY_WALL_STOP] = lambda: breakwater.wall_sheet(catalog.QUAY_WALL_STOP, "stop", ROAD_SNOW)
for _name, _kind in catalog.QUAY_WALL_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: breakwater.wall_sheet(n, k, ROAD_SNOW, catalog.QUAY_PAVING, catalog.QUAY_WALL_STOP))(_name, _kind)
for _name, _paint in catalog.LIGHTHOUSES.items():
    SHEETS[_name] = (lambda n, p: lambda: breakwater.tower_sheet(n, p, ROAD_SNOW))(_name, _paint)
# 漁港の荷さばき場（#1645）: 名前ごとに 1 枚（market.py。列 = 向き 4 つ、行 = 夏・雪と、夜の光の夏・雪）
for _name, _goods in market.TARGETS.items():
    SHEETS[_name] = (lambda n, g: lambda: market.sheet(n, g, ROAD_SNOW))(_name, _goods)

# 高圧の送電線（#1523）: 名前ごとに 1 枚（power.py。8 列 × 夏 4 行・雪 4 行）
for _name, _key in catalog.POWER_LINES.items():
    SHEETS[_name] = (lambda n, k: lambda: power.sheet(n, k))(_name, _key)
for _name, _key in catalog.POWER_SCENIC.items():  # 景観用の送電線（#1767。power_scenic.py。way と、同じ名前に _tower を付けた鉄塔の標識）
    SHEETS[_name] = (lambda n, k: lambda: power_scenic.sheet(n, k, catalog.POWER_LINE_LOWER))(_name, _key)
for _name, _key in catalog.POWER_SCENIC_TOWERS.items():
    SHEETS[_name] = (lambda n, k: lambda: power_scenic.tower_sheet(n, k))(_name, _key)
for _name, _key in catalog.POWER_SCENIC_LEADS.items():  # 末端から変電設備への引き込みの標識（#1933）
    SHEETS[_name] = (lambda n, k: lambda: power_scenic.lead_sheet(n, k))(_name, _key)
SHEETS[catalog.POWER_BRIDGE] = lambda: power.bridge_sheet(catalog.POWER_BRIDGE)  # 川や谷を越える径間
SHEETS[catalog.POWER_TUNNEL] = lambda: power_portal.tunnel_sheet(catalog.POWER_TUNNEL)  # 地下への坑口
SHEETS[catalog.POWER_UNDER] = lambda: power_portal.under_sheet(catalog.POWER_UNDER)  # 洞道
for _name, (_kind, _n, _cost) in catalog.POWER_YARDS.items():  # 変電設備（power_yard.py。列 = 向き 4 つ × マス、行 = 夏・雪と、足元の光の夏・雪）
    SHEETS[_name] = (lambda n, k: lambda: power_yard.sheet(n, k))(_name, _kind)

# 足湯・源泉のやぐら・湯けむり（#1509）: 名前ごとに 1 枚（onsen.py。列 = 向き 4 つ、行 = 夏・雪の奥の絵と、夏・雪の湯気 8 コマ）
for _name, (_kind, _cost) in catalog.ONSEN_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: onsen.sheet(n, k))(_name, _kind)

# 送迎の駐車場とタクシー待機場（#1457）: 版ごとに 1 枚（sheetlib の parking.py。列 = 枠の向き 4 つ、行 = 夏の奥・夏の手前〔夜の白線の光〕・雪の奥・雪の手前）
for _name, _kind in catalog.PARKING_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.parking_sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)
# 大型車の駐車場（#2109）: 版ごとに 1 枚。列・行は普通車の駐車場と同じ
for _name, _kind in catalog.PARKING_TRUCK_BUILDINGS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.parking_truck_sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)
# 立体駐車場（#2097）: 種類ごとに 1 枚（sheetlib の parking_tower.py。列 = 向き 4 つ × マス、行 = 夏・雪の奥の絵と、夏・雪の夜の光）
for _name, (_kind, _size, _cost) in catalog.PARKING_TOWERS.items():
    SHEETS[_name] = (lambda n, k: lambda: R.parking_tower_sheet(R.sheet_path(n + ".png"), R.WORK, k))(_name, _kind)

# 斜張橋に見せる way（#382。ADR 0019）: 本線と側ごとに 1 枚（sheetlib の stayed_sheet）
for _name, (_host, _side) in catalog.STAYEDS.items():
    SHEETS[_name] = (lambda n, h, s: lambda: R.stayed_sheet(n, h, s))(_name, _host, _side)

# 踏切（#111）: 道路の種類ごとに 1 枚（線路の 4 種で共有）。奥の絵の下地に、その道路の直線のセルを写すので、道路のシートの後に描く
# （SHEETS の登録順に描く。render_parallel.py で並べて描くときは、render_after.py の順で道路のシートを待つ）。
# レールと踏板は線路の way と同じ基準面（_DATUMS の rail。4 種で同じ）。レールの横の範囲と上面の高さ（踏板の上面）も線路と同じ値を渡す（#129）
# 精細化のラウンド 1（#915。2026-12-19、ユーザーが選んだ 3groove・6big・10clear。docs/records/2026-12-19_ami-crossing-refine-round1.md）:
# レールの内側の溝を太く（0.10 → 0.22）、赤い灯と背板を大きく（灯 0.2 → 0.3、間隔 0.32 → 0.40、背板 0.95×0.34 → 1.20×0.46 の真っ黒）、
# 雪の絵の踏板は車道（線路に沿う位置 |s| <= 3.4）を除雪したゴムにし、路肩だけ雪にする。狭軌の踏切も同じ値
CROSSING_FLANGE_W = 0.22
CROSSING_LAMP = (0.30, 0.40, (1.20, 0.46, 0.05), ("crossing_plate_big", (0.0, 0.0, 0.0), 1.0))
CROSSING_SNOW_CLEAR = 3.4
# 除雪の端（#915 の直し）: 雪の絵の踏板を 1 枚にし、|s| 2.5〜3.9 でゴムから雪の色へぼかす（写した道路の雪の絵の、車道の黒から路肩の白への
# ぼかしの帯 2.4〜4.0 に合わせる）。溝は |s| 2.8 まで太く、3.4 から外はラウンド 1 より前の細さ（路肩の雪の上に太い黒い線を通さない）
CROSSING_SNOW_EDGE = (2.5, 3.9, 2.8, 3.4)
# 閉じた遮断かん（#1424。案 A）: 太さ 0.20、先端から黄 0.625（画面の横 4px）・黒 0.3125（2px）。黒は真っ黒で、黄は暗い所でも沈まないように弱く光らせる。
# 黒を短くすると、路面の上で黒の縞が沈んでも棒が切れずに見える。開いた遮断かんには効かない
CROSSING_ARM = dict(w=0.20, yellow=0.625, black=0.3125,
                    mats=(("crossing_arm_yellow", (0.95, 0.75, 0.05), 0.6, 0.0, 0.12), ("crossing_arm_black", (0.0, 0.0, 0.0), 1.0)))
_CROSSING_LOOK = dict(arm=CROSSING_ARM, flange_w=CROSSING_FLANGE_W, lamp=CROSSING_LAMP, lamp_glow=True, snow_clear=CROSSING_SNOW_CLEAR, snow_edge=CROSSING_SNOW_EDGE)
# 踏板（#1217）: 路面より明るい灰の板に、線路を横切る暗い目地（(間隔, 幅)）と、両縁の細い暗い帯。色は材質の RGB。側面は、日陰の側が
# 青く沈むので、青を少し下げた色を別に持つ
CROSSING_PANEL_RGB = (0.1755, 0.1732, 0.1692)
_CROSSING_LOOK["panel"] = dict(
    mat=("crossing_panel", CROSSING_PANEL_RGB, 0.9),
    side=("crossing_side", tuple(x * k for x, k in zip(CROSSING_PANEL_RGB, (1.02, 1.0, 0.955))), 0.9),
    joint=(2.5, 0.28, ("crossing_joint", (0.0167, 0.0165, 0.0161), 0.9)),
    edge=(0.16, ("crossing_edge", (0.0362, 0.0357, 0.0349), 0.9)))
# 踏板の両脇（#1348）: 側面の垂直な板をやめ、レールの高さの踏板の縁から路面へ下る傾斜でつなぐ（sheetlib の _paint_ramp）。目地は踏板の上面だけ。
# 下端は線路の中心から 2.2（遮断機の柱 2.4 の手前）。gain は面の向きごとの明るさ（光は画面の左から。s = 左下・w = 左上が明るい）。
# 路面の色に寄せた舗装の擦り付け: 下地の路面の色を、下端で 50 %・上端で 85 %、明るい灰に寄せる。路側線は傾斜の上も通す
_CROSSING_LOOK["panel"].update(flat=True, snow=("crossing_panel_snow", (0.86, 0.855, 0.90), 0.9))  # 雪の踏板は、隣の線路の道床の雪の色に合わせる
CROSSING_RAMP = dict(foot=2.2, rgb=(96, 95, 93), mix=(0.50, 0.85), gain={"s": 1.14, "w": 1.06, "n": 0.88, "e": 0.82},
                     snow_gain={"s": 1.0, "w": 1.0, "n": 0.93, "e": 0.90}, keep_lines=True, grain=0.03)
_CROSSING_LOOK["ramp"] = CROSSING_RAMP
# 踏切の種別（#1348・#1373）: 舗装の里道（30 km/h）は第 3 種（警標と赤い灯だけで、遮断機が無い）、土の道（20 km/h）は第 4 種（警標の柱だけ）。
# 生活道路（40 km/h）とそれより速い道、歩行者専用の歩道の踏切は第 1 種。第 3 種・第 4 種の警標は黄黒の X（板の長さ・幅・黒い縞の始まりと終わり・傾き）
CROSSING_SIGN = (1.7, 0.20, 0.32, 0.55, 40)
_GRADE3 = dict(grade=3, sign=CROSSING_SIGN)
_GRADE4 = dict(grade=4, sign=CROSSING_SIGN)

# 雪の絵の歩道・細い道の踏切のレール脇の線は、線路の雪の絵のレール脇の線（手前に見える側面）の色と位置に合わせる（#1963。sheetlib の _rail_line）
CROSSING_SNOW_SIDE = ("crossing_rail_side", tuple(x * 0.4 for x in RAIL_SIDE_RGB), 0.9)

# 細い田舎道の踏切（#1331・#1348）。木の踏板で、白線・停止線は無し。踏板の外側は道に合わせた傾斜（舗装の里道は舗装、土の道は土と砂利）
_STREET_BOARDS = [(0.50, 0.335, 0.185), (0.62, 0.435, 0.255), (0.37, 0.240, 0.132), (0.56, 0.400, 0.250)]
_STREET_LOOK = dict(
    lamp=CROSSING_LAMP, lamp_glow=True, flange_w=0.15, post_side=3.05, arm_len=2.4, lines=False, approach=(2.5, 3.1),
    boards=dict(half=2.7, wide=1.25, gap=0.10, inner=2, outer=2,
                tones=[(f"crossing_board_{i}", rgb, 0.9) for i, rgb in enumerate(_STREET_BOARDS)],
                dark=("crossing_board_gap", (0.100, 0.064, 0.038), 0.9),
                snow=((0.62, 0.64, 0.70), 1.45, 0.75, 0.12, 0.75), snow_side=CROSSING_SNOW_SIDE))
_STREET_RAMP = dict(foot=2.2, gain={"s": 1.10, "w": 1.05, "n": 0.89, "e": 0.84}, snow_grain=0.02, snow_gain={"s": 1.0, "w": 1.0, "n": 0.93, "e": 0.90})
_STREET_LOOKS = {
    catalog.STREET_ROAD: dict(_STREET_LOOK, **_GRADE3, ramp=dict(_STREET_RAMP, rgb=(150, 147, 140), mix=(0.0, 0.35), snow_mix=0.15, grain=0.02)),
    catalog.STREET_ROAD_DIRT: dict(_STREET_LOOK, **_GRADE4, ramp=dict(_STREET_RAMP, rgb=(150, 128, 98), mix=(0.45, 0.85), snow_mix=0.15, grain=0.12)),
}

# 歩道の踏切（#1373）: 道路の属性の歩道 4 物（1 km/h）で共通。歩行者専用の第 1 種で、歩道の幅いっぱいの灰色の踏板・点字ブロック・車止めの柵。
# 歩道のセルは写さず、線路の前後は下の歩道の絵がそのまま見える（4 物のどの舗装とも色がずれない）。踏板は縁石の内側（±4.75）まで、その外（4.987。4.982 では縁石の画素が残り、4.991 以上では歩道の絵より 1px 外へ出る）までは
# 縁石の色の線で、歩道の縁石とつなぐ（縁石の色は 4 物で同じ）。遮断かんは左右から 2 本で全幅をふさぐ（警報機の側 4.3、反対の側 4.45。中央で合う）
WALK_CROSSING = dict(
    arm=CROSSING_ARM, lamp=CROSSING_LAMP, lamp_glow=True, flange_w=0.15, sign=CROSSING_SIGN, post_side=4.8, arm_len=4.3, gate2=(4.6, 4.45),
    walk=dict(snow_side=CROSSING_SNOW_SIDE, half=4.75, kerb=(4.987, (0.60, 0.60, 0.595)), wide=1.25, foot=(1.95, 2.6), apron=(3.0, 3.45), gap=0.09, dark=(0.10, 0.10, 0.096),
              # 雪は、中央の人の通る帯を踏まれて下の板が半分出るくらいにする（#1806。薄いと板が雪の地面に沈み、柵が浮いて見えた）。外は歩道の雪とほぼ同じ。レールの間・点字ブロック・目地は下の色が残る
              snow=(3.6, 0.50, 0.97), snow_mat=(ROAD_SNOW_RGB, 0.15), snow_bands=dict(inner=0.75, tactile=0.62, dark=0.75),
              bands=dict(inner=(1.1, [(0.34, 0.336, 0.325), (0.38, 0.375, 0.363)]), outer=(1.1, [(0.34, 0.336, 0.325), (0.38, 0.375, 0.363)]),
                         ramp=(2.2, [(0.40, 0.395, 0.383)]), apron=(1.1, [(0.42, 0.415, 0.402), (0.46, 0.454, 0.44)])),
              tactile=dict(far=(2.10, 2.50), near=(2.85, 3.25), half=4.6875, pitch=0.3125, rgb=((0.60, 0.44, 0.09), (0.40, 0.29, 0.06)))),
    # 柵 3 つは、歩道の幅（±4.75）に、柵の間と両端が同じすき間（1.7）で並べる。線路からの距離と幅は、南北の道の奥の警報機に柵が隠れない値
    stops=dict(dist=3.55, at=(-2.6, 0.0, 2.6), size=(0.9, 1.0, 0.18), body=(0.74, 0.75, 0.76), band=(0.90, 0.20, 0.03)))


# 雪の絵のタイルの両端（線路に沿う位置 |s| が 3.5〜4.5。その外は way の絵のまま）を、線路の雪の絵へなじませて、隣の線路のタイルとの段を消す（#1348）。
# 在来線はバラスト軌道の絵で代表する（コンクリート・はしごの雪の絵とほぼ同じ。スラブは少し暗い）。狭軌はバラストの狭軌。線路のシートの後に描く
CROSSING_SNOW_TRACK = (3.5, 4.5)


def _crossing_look(road, track):
    """道ごとの踏切の見た目（crossing_sheet の引数）。狭軌の踏切も同じ。track は、雪の絵の端をなじませる線路の way の名前"""
    if road in _STREET_LOOKS:  # 踏板の外は、下の線路の絵がそのまま見える
        return _STREET_LOOKS[road]
    if road == catalog.SIDEWALK_CROSSING_ROAD:
        return WALK_CROSSING
    return dict(_CROSSING_LOOK, snow_track=(track + ".png", *CROSSING_SNOW_TRACK))


# 線路の踏切と、狭軌の踏切（#663）。歩道の踏切（#1373）は道のセルを写さない。狭軌の版は同じ作りで、レールの幅だけ狭軌（踏板・警報機の位置は変えない）。道の種類ごとに 1 枚ずつ
for _r in catalog.ROADS + catalog.STREET_ROADS + (catalog.SIDEWALK_CROSSING_ROAD,):
    for _sheet, _rail, _track in ((catalog.crossing_sheet(_r), (RAIL_IN, RAIL_OUT, RAIL_Z1), catalog.RAIL_BALLAST.way),
                                  (catalog.narrow_crossing_sheet(_r), (NARROW_RAIL_IN, NARROW_RAIL_OUT, RAIL_Z1), catalog.NARROW_BALLAST)):
        SHEETS[_sheet] = (lambda s, r, rail, track: lambda: R.crossing_sheet(s, r.way + ".png", _DATUMS, rail=rail, **_crossing_look(r, track)))(
            _sheet, _r, _rail, _track)
# 線路との交差は、上に描かれる狭軌の道床に隠れる線路のレールだけを描き直す（共通の 1 枚）。描き直す長さは、道床の肩の半幅 BALLAST_SHOULDER × NARROW_BED_K と
# 手前を広げる量（NEAR_WIDEN。#1141）より 0.2 長く
# 雪の絵（#1414）は線路の種類ごとに、レールと道床を前後の線路の雪の絵から写す。道床の形は、直結・ラダーも外形がバラストと同じ。
# スラブは道床が薄いが、交差では上面の高さがそろっているとみなす（薄いままだと、狭軌ののり面がスラブの道床の縁を切る）
_SLAB_CROSS_BED = R.bed_to_edge([(s * SP.SLAB_BED_U, z) for s, z in ((-1, 0.0), (1, 0.0), (1, EMBED_TOP - 0.001), (-1, EMBED_TOP - 0.001))])


def _narrow_crossing_snow():
    ballast = _near_bed_shape(BALLAST_SHOULDER, _BALLAST_BOTTOM, 0.5, 1.0)
    return dict(over_bed=_near_bed_shape(BALLAST_SHOULDER * NARROW_BED_K, _BALLAST_BOTTOM * NARROW_BED_K, 0.5, _NEAR_DIAG_HALF),
                tracks=[(t.way + ".png", *((_SLAB_CROSS_BED, "rail") if t is catalog.RAIL_SLAB else (ballast, "bed")))
                        for t in ami_dat.NARROW_RAIL_CROSSING_TRACKS])


SHEETS[catalog.NARROW_CROSSING_RAIL_SHEET] = lambda: R.rail_crossing_sheet(
    catalog.NARROW_CROSSING_RAIL_SHEET, _DATUMS, rail=(RAIL_IN, RAIL_OUT, RAIL_Z1),
    reach=BALLAST_SHOULDER * NARROW_BED_K + NEAR_WIDEN + 0.2, side_rgb=RAIL_SIDE_RGB, snow=_narrow_crossing_snow())

# 水路の踏切（#117・#1056）: 跳ね橋。道路の種類ごとに 1 枚と、線路の 4 種で共通の 1 枚（sheetlib の canal_crossing.py）。奥の絵の下地に運河の直線のセル
# （道路は道路の直線のセルも）を写すので、運河・道路のシートの後に描く。線路のレールは線路の way と同じ基準面・横の範囲・高さ（線路×道路の踏切と同じ）
# 足し物は #1067 の精細化のラウンド 1 の組（記録は docs/records/2026-12-21_ami-canal-crossing-monorail-refine-round1.md）:
# 道路は、起こした奥の桁の裏の格子（A1 a）・起こした桁の表の白線（A2 a。写した道路の白線の位置を読むので、道路の白線を変えたら描き直す）・
# 欄干を鋼の灰に（A3 a。#933 の斜張橋の鋼の欄干の色）・床の縁の桁の青灰を暗く（A4 c）。線路は裏の格子と桁の青灰だけで、欄干（白）と
# まくらぎ（DECK_LOOK）は今のまま（ユーザー「線路の欄干とまくらぎは今のまま」。下りた線路の橋で、灰の欄干は水面になじんで見えにくく、
# #922 の赤みのまくらぎは隣の線路より目立った。雪のまくらぎだけは後で #1617 が道床の雪の値にそろえた）
CANAL_CROSSING_RAILING_RGB = (0.46, 0.48, 0.50)
CANAL_CROSSING_GIRDER_RGB = (0.10, 0.165, 0.225)
for _r in catalog.CANAL_ROADS:
    SHEETS[catalog.canal_crossing_sheet(_r)] = (lambda r: lambda: R.canal_crossing_sheet(
        catalog.canal_crossing_sheet(r), catalog.CANAL + ".png", "road", road_sheet=r.way + ".png", cut_edges=True,
        under_grid=True, face_lines=True, railing_rgb=CANAL_CROSSING_RAILING_RGB, girder_rgb=CANAL_CROSSING_GIRDER_RGB))(_r)
SHEETS[catalog.CANAL_CROSSING_RAIL_SHEET] = lambda: R.canal_crossing_sheet(
    catalog.CANAL_CROSSING_RAIL_SHEET, catalog.CANAL + ".png", "rail", datums=_DATUMS, rail=(RAIL_IN, RAIL_OUT, RAIL_Z1), cut_edges=True,
    under_grid=True, girder_rgb=CANAL_CROSSING_GIRDER_RGB)

# 運河を渡る低い桁橋の踏切（#2126。sheetlib の stone_bridge_crossing.py）: 石段の路地の石橋と、歩道（道路の属性）の橋。跳ねずに、船は下をくぐる。
# 床は道の直線のセルを写すので、路地・歩道のシートの後に描く
SHEETS["ami_crossing_road_stone_steps_canal"] = lambda: R.stone_bridge_crossing_sheet(
    "ami_crossing_road_stone_steps_canal", catalog.STONE_ALLEY + ".png", "stone", sheet_rows.SIDEWALK_SNOW_ROWS)
SHEETS["ami_crossing_road_sidewalk_canal"] = lambda: R.stone_bridge_crossing_sheet(
    "ami_crossing_road_sidewalk_canal", catalog.SIDEWALK + ".png", "paved", sheet_rows.SIDEWALK_SNOW_ROWS)

# 里道・土の道の低いコンクリートの桁橋（#2136）: 石の橋と同じ描き方で、幅は道の舗装に合わせる。道の直線のセルを写すので、道のシートの後に描く
for _name, _road in catalog.LANE_CANAL_CROSSINGS.items():
    SHEETS[_name] = (lambda n, w, t: lambda: R.stone_bridge_crossing_sheet(n, w + ".png", t, sheet_rows.WAY_SNOW_ROWS))(
        _name, _road.way, "lane_" + catalog.STREETS[_road.way])

# 狭軌の跳ね橋（#1952）: 線路の版と同じ作りで、レール・床の半幅・まくらぎの長さを狭軌に合わせる（床は道床の幅の倍率、まくらぎは軌間の倍率）
SHEETS[catalog.CANAL_CROSSING_NARROW_RAIL_SHEET] = lambda: R.canal_crossing_sheet(
    catalog.CANAL_CROSSING_NARROW_RAIL_SHEET, catalog.CANAL + ".png", "rail", datums=_DATUMS,
    rail=(NARROW_RAIL_IN, NARROW_RAIL_OUT, RAIL_Z1), cut_edges=True, under_grid=True, girder_rgb=CANAL_CROSSING_GIRDER_RGB,
    deck_half=R.CANAL_CROSSING_RAIL_DECK_HALF * NARROW_BED_K, sleeper_len=R.CANAL_CROSSING_SLEEPER_LEN * NARROW_GAUGE_K)
for _name, _narrow in catalog.NARROW_DITCH_CROSSINGS.items():  # 狭軌の暗渠（#1952）: 狭軌の直線のセルを写す
    SHEETS[_name] = (lambda n, w: lambda: R.ditch_crossing_sheet(n, w + ".png"))(_name, _narrow)

# 細い用水路と、道・線路の下をくぐる暗渠の踏切（#1802。sheetlib の ditch.py）。踏切は道・線路の直線のセルを写すので、そのシートの後に描く
SHEETS[catalog.DITCH] = lambda: R.ditch_sheet(catalog.DITCH)
for _name, _way in catalog.DITCH_CROSSINGS.items():
    SHEETS[_name] = (lambda n, w: lambda: R.ditch_crossing_sheet(n, w + ".png"))(
        _name, catalog.SIDEWALK if _way == catalog.SIDEWALK_CROSSING_ROAD else _way.way)  # 歩道は、道路の属性の歩道も同じ歩道のシート

# 別の対象のシートを読む物（上の踏切・水路の踏切と、下の車庫）は、blender/render_after.py に先に描く対象を書く（#539）
# 車庫（#112）: 種類ごとに 1 枚。入口の寸法は sheetlib の depot.py（DEPOT_SHAPES）
# 戸口の奥の床は、下の way の行き止まりの絵の形を抜く（#500）。抜くのに使う way は種類ごとに 1 つで、pak128 の src/ のコミット済みの dat と PNG を読む
# （跨座式だけは、下の _monorail_depot_sheet が描く大きさで桁だけの絵を作る。#1356）


def _depot_floor_way(kind):
    def way(layout, snow):
        src = os.path.join(AMI_DIR, "src")
        keys = ami_dat.depot_floor_keys(kind, src)
        d = ("s", "e")[layout]  # layout は道の出る向き（0 = 南・1 = 東）
        value = keys.get(f"image[{d}][{int(snow)}]") or keys[f"image[{d}][0]"]
        sheet, row, col = check_lib.cell_of(value)
        return (os.path.join(src, sheet + ".png"), row, col) + tuple(check_lib.offset_of(value) or (0, 0))
    return way


def _monorail_depot_sheet(name, kind):
    """跨座式の車庫: 床は桁の形だけで抜く。way の絵で抜くと、足元の砕石と草の輪郭で床の縁がギザギザに欠けた（#1356）。
    桁だけの行き止まり（s・e）を作業用のシートに描いて読み、使い終わったら消す。試し描き（SHEET_ONLY）は、行き止まりを描けないので way の絵で抜く"""
    way = _depot_floor_way(kind)
    if R.sheet_settings.ONLY:
        return R.depot_model_sheet(R.sheet_path(name + ".png"), kind, R.WORK, way)
    key = MONORAIL_KEY + "_floor"
    R.TRACK_PROFILES[key] = dict(R.TRACK_PROFILES[MONORAIL_KEY], sheet=f"{catalog.MONORAIL}_floor", track_parts=R.monorail_parts(),
                                 snow_skin=R.MONO_SNOW_SKIN, only=("ns", "s", "e"))
    path, size = R.sheet_path(f"{catalog.MONORAIL}_floor.png"), 256 * R.SCALE
    R.track_sheet(key)
    try:
        R.depot_model_sheet(R.sheet_path(name + ".png"), kind, R.WORK,
                            lambda layout, snow: (path, *way(layout, snow)[1:3], *(v * R.SCALE for v in way(layout, snow)[3:]), size))
    finally:
        os.remove(path)


# 絵は種類ごとの立体（#1231。sheetlib の depot_model.py・depot_kinds.py）
for _d in (d for d in catalog.DEPOTS if d.name not in catalog.NOT_DISTRIBUTED):
    SHEETS[_d.name] = (lambda d: lambda: R.depot_model_sheet(R.sheet_path(d.name + ".png"), d.kind, R.WORK, _depot_floor_way(d.kind)))(_d)
    if _d.kind == "monorail":
        SHEETS[_d.name] = (lambda d: lambda: _monorail_depot_sheet(d.name, d.kind))(_d)
# 料金所（#690。ADR 0026）: 道路の停留所の作り。形と寸法は sheetlib の tollgate.py（道路の絵は way の絵なので、ここでは描かない）
for _n in catalog.TOLLGATES:
    SHEETS[_n] = (lambda n: lambda: R.tollgate_sheet(R.sheet_path(n + ".png"), n[len(catalog.PREFIX + "tollgate_"):], R.WORK))(_n)
# 操車場（#115）: 線路の脇の構内通路。形と寸法は sheetlib の yard.py
# 精細化（#998）: 柵の棒を太く（1px の点線にならないように）、歩み板の縁に暗い桁（雪でも歩み板の形が読める）
# 雪の版（#998 の欠点直し）: 桁はほぼ黒で柵と合わせて太い線に見えたので明るめ（0.50。0.36・0.64 と比べた）、中ほどの棒は太いまま明るい黄色
# （細くすると 1px の点線に戻った）
YARD_LOOK = {"bar_t": 0.22,
             "deck_edge": (0.15, 0.12, ("yard_edge", (0.17, 0.18, 0.19), 0.7), ("yard_edge_snow", (0.50, 0.51, 0.53), 0.7)),
             "snow_low_bar": (0.22, ("yard_rail_snow_low", (0.96, 0.88, 0.48), 0.5))}
SHEETS[catalog.RAIL_YARD] = lambda: R.yard_sheet(R.sheet_path(catalog.RAIL_YARD + ".png"), R.WORK, look=YARD_LOOK)
# プラットホーム（#691）: OTRP の斜め・坂に建つ 112 配置の低いホーム。形と寸法は sheetlib の rail_platform.py
SHEETS[catalog.RAIL_PLATFORM] = lambda: R.platform_sheet(R.sheet_path(catalog.RAIL_PLATFORM + ".png"), R.WORK)
# 駅の上屋・駅舎・跨線橋（#1330。ADR 0038）: 形と寸法は sheetlib の station_canopy.py・station_house.py・station_bridge.py
SHEETS[catalog.RAIL_CANOPY] = lambda: R.station_canopy_sheet(R.sheet_path(catalog.RAIL_CANOPY + ".png"), R.WORK)
# 都市型の上屋 2 物（#1451）: 屋根・柱・灯りは sheetlib の station_canopy_city.py
SHEETS[catalog.RAIL_CANOPY_FOLDED] = lambda: R.station_canopy_city_sheet(R.sheet_path(catalog.RAIL_CANOPY_FOLDED + ".png"), R.WORK, "folded")
SHEETS[catalog.RAIL_CANOPY_SKYLIGHT] = lambda: R.station_canopy_city_sheet(R.sheet_path(catalog.RAIL_CANOPY_SKYLIGHT + ".png"), R.WORK, "skylight")
# 下へ降りる階段・エスカレーターのある都市型の上屋（#1452）: 床の開口と段は sheetlib の station_canopy_stairs.py
for _name, (_kind, _roof) in catalog.RAIL_STAIR_PLATFORMS.items():
    SHEETS[_name] = lambda n=_name, k=_kind, r=_roof: R.station_canopy_stairs_sheet(R.sheet_path(n + ".png"), R.WORK, k, r)
SHEETS[catalog.RAIL_STATION] = lambda: R.station_house_sheet(R.sheet_path(catalog.RAIL_STATION + ".png"), R.WORK)
# 都市の駅の建物（#1455・#1467。ADR 0045・0052）: 種類ごとに 1 枚（sheetlib の station_building.py。大きい物は station_building_large.py）。灰色の段は、描く所で建物だけにそろえる
# （舗装は隣の歩道と、雪の地面は隣の地面と同じ色のままにするので、木造の駅舎のようにシート全体へ _level_greys を掛けない）
for _name, _kind in catalog.RAIL_STATION_BUILDINGS.items():
    SHEETS[_name] = lambda n=_name, k=_kind: (R.station_building_large_sheet if k in sheet_rows.STATION_BUILDING_LARGE else R.station_building_sheet)(R.sheet_path(n + ".png"), k)
for _name, _way in catalog.RAIL_FOOTBRIDGES.items():  # 逆向き（#1379）は、同じ作りを線路の向きに反転して描く
    SHEETS[_name] = lambda n=_name, w=_way: R.station_bridge_sheet(R.sheet_path(n + ".png"), R.WORK, w)
# 路面電車の低床ホーム（#1092）: 寸法と曲線の形は sheetlib の tram_platform.py
for _n, _curve in catalog.TRAM_PLATFORMS.items():
    SHEETS[_n] = (lambda n, curve: lambda: R.tram_platform_sheet(R.sheet_path(n + ".png"), R.WORK, curve))(_n, _curve)
# 転車台・遷車台（#314）: 形と寸法は sheetlib の turntable.py。桁・台車の上の線路は在来線と同じ基準面とレール（水路の踏切の線路の床と同じ渡し方）
# 汚し（#331。精細化のラウンド 1〜3。記録は docs/records/2026-11-26_ami-wave5-refine-round1.md）: まわりのコンクリートの輪は、線路の基盤と同じ
# 打ち放しの肌（TRACK_SURFACE。段 2）で、色を 0.60 から 0.50 へ下げた（明るい輪が草の中で浮く。2ringd）。ピットの床は砂利と泥の細かいまだら
# （±25%、粒は約 1px。1fl から大きなしみを外した 3fl2。しみは遷車台の長いピットでタイルごとに同じ形で並んで見えた）
TURNTABLE_SKIN = {
    "turntable_apron": lambda: R.tiled_concrete_material("ami_turntable_apron", (0.50, 0.50, 0.48), **TRACK_SURFACE),
    "turntable_floor": lambda: R.tiled_concrete_material("ami_turntable_floor", (0.42, 0.41, 0.39), 0.25, 10.0),
}
SHEETS[catalog.RAIL_TURNTABLE] = lambda: R.turntable_sheet(catalog.RAIL_TURNTABLE, datums=_DATUMS, rail=(RAIL_IN, RAIL_OUT, RAIL_Z1),
                                                           skin=TURNTABLE_SKIN)

# 道路標識（#122）: 標識ごとに 1 枚。柱と板を立体で描く（sheetlib の roadsign.py・roadsign3d.py。#692）
for _n, _k in catalog.ROADSIGNS.items():
    SHEETS[_n] = (lambda n, k: lambda: R.roadsign_sheet(R.sheet_path(n + ".png"), k, R.WORK))(_n, _k)

# 道路の信号機（#824。ADR 0028）: 柱・腕・灯器・歩行者用を立体で描く（sheetlib の roadsign.py・trafficlight3d.py）
for _n in catalog.ROADSIGN_TRAFFIC_LIGHTS:  # 左側通行用と右側通行用（#890）
    SHEETS[_n] = (lambda n: lambda: R.trafficlight_sheet(R.sheet_path(n + ".png"), R.WORK, rhd=n == catalog.ROADSIGN_TRAFFIC_LIGHT_RHD))(_n)
for _n, _s in catalog.ROADSIGN_MAST_LIGHTS.items():  # 4・6 車線向けの腕の長い信号機（#1144）と、柱の無い物（全部のセルが空）
    SHEETS[_n] = (lambda n, s: lambda: R.trafficlight_mast_sheet(R.sheet_path(n + ".png"), R.WORK, s))(_n, _s)

# 路面の横断歩道の標識（#162）: 柱も板も無く、縞と停止線だけ（sheetlib の roadsign.py）。縞と停止線は、路面表示の太い線と同じ塗料の欠け（#900）
for _n, _o in catalog.ROADSIGN_CROSSWALKS.items():
    SHEETS[_n] = (lambda n, o: lambda: R.crosswalk_sign_sheet(R.sheet_path(n + ".png"), o, R.WORK, line=MARKING_LINE_WORN,
                                                              thick_line=MARKING_LINE_CHIP))(_n, _o)

# 歩道・広場の小物（ami_sign_plaza_<種類>。#1456）: 時計つきの案内板・ベンチ・幅の広い案内板（plaza_items.py）
for _n, _k in catalog.PLAZA_ITEMS.items():
    SHEETS[_n] = (lambda n, k: lambda: plaza_items.sheet(n, k))(_n, _k)
# 丹頂形の電話ボックス（ami_sign_phone_booth*。#2203。phone_booth.py）
for _n, _k in catalog.PHONE_BOOTHS.items():
    SHEETS[_n] = (lambda n, k: lambda: phone_booth.sheet(n, k))(_n, _k)
# 楼門の標識（ami_sign_gate_romon。#1822・#1859。temple_gate.py）
for _n in catalog.SIGN_GATES:
    SHEETS[_n] = (lambda n: lambda: temple_gate.sheet(n))(_n)
# 祭りののぼり旗（#2284。festival_nobori.py）
SHEETS[catalog.FESTIVAL_NOBORI] = lambda: festival_nobori.sheet(catalog.FESTIVAL_NOBORI)
# 鳥居の標識（ami_sign_torii_<材>[_road]。#1595。torii.py）
for _n, (_k, _r) in catalog.SIGN_TORII.items():
    SHEETS[_n] = (lambda n, k, r: lambda: torii.sign_sheet(n, k, r))(_n, _k, _r)

# 空港の門（上がった遮断機の標識）と守衛所（#2090。airport_gate.py・airport_guard.py）
SHEETS[catalog.AIRPORT_GATE_SIGN] = lambda: airport_gate.sheet(R.sheet_path(catalog.AIRPORT_GATE_SIGN + ".png"))
SHEETS[catalog.WORKSITE_BARRIER_SIGN] = lambda: worksite_barrier.sheet(R.sheet_path(catalog.WORKSITE_BARRIER_SIGN + ".png"))
SHEETS[catalog.AIRPORT_GUARDHOUSE] = lambda: airport_guard.sheet(R.sheet_path(catalog.AIRPORT_GUARDHOUSE + ".png"))

# 温泉街の橋（ami_sidewalk_bridge_<形>。#1505。onsen_bridge.py）。道路用は床の広い別の絵（#1564）
for _n, _k in catalog.ONSEN_BRIDGES.items():
    SHEETS[_n] = (lambda n, k: lambda: onsen_bridge.sheet(n, k))(_n, _k)
for _n, _b in catalog.ONSEN_BRIDGE_ROADS.items():
    SHEETS[_n] = (lambda n, k: lambda: onsen_bridge.sheet(n, k, road=True))(_n, catalog.ONSEN_BRIDGES[_b])

# 歩行者の吊り橋（ami_sidewalk_bridge_suspension。#1514。suspension_bridge.py）
SHEETS[catalog.SUSPENSION_BRIDGE] = lambda: suspension_bridge.sheet(catalog.SUSPENSION_BRIDGE)
# 歩道橋（階段。ami_sidewalk_bridge_stairs。#1596。sidewalk_stairs_bridge.py）。床・柵は高架の歩道と同じ
SHEETS[catalog.SIDEWALK_STAIRS_BRIDGE] = lambda: sidewalk_stairs_bridge.sheet(catalog.SIDEWALK_STAIRS_BRIDGE, SIDEWALK_DECK_LOOK)
# 斜面を登るロープウェイ（#1513）: 索・支柱・駅・ゴンドラ（ropeway.py。並びはそのファイルの先頭）
SHEETS[catalog.ROPEWAY_CABLE] = lambda: ropeway.cable_sheet(catalog.ROPEWAY_CABLE)
SHEETS[catalog.ROPEWAY_ROPE] = lambda: ropeway.rope_sheet(catalog.ROPEWAY_ROPE)
for _n, _m, _k in zip(catalog.ROPEWAY_TOWERS, catalog.ROPEWAY_MASTS, ("tube", "truss")):
    SHEETS[_n] = (lambda n, k: lambda: ropeway.tower_sheet(n, k))(_n, _k)
    SHEETS[_m] = (lambda n, k: lambda: ropeway.mast_sheet(n, k))(_m, _k)
for _n, _k in zip((*catalog.ROPEWAY_STATIONS, catalog.ROPEWAY_HALL), ("base_station", "summit_station", "base_hall")):
    SHEETS[_n] = (lambda n, k: lambda: ropeway.station_sheet(n, k))(_n, _k)
for _n, _k in zip(catalog.ROPEWAY_GONDOLAS, ("tram", "cabin")):
    SHEETS[_n] = (lambda n, k: lambda: ropeway.gondola_sheet(n, k))(_n, _k)
# 新交通（#1702。guideway.py。並びはロープウェイの索の way・ゴンドラと同じ）
SHEETS[catalog.GUIDEWAY_WAY] = lambda: guideway.way_sheet(catalog.GUIDEWAY_WAY)
SHEETS[catalog.GUIDEWAY_NOPILLAR] = lambda: guideway.way_sheet(catalog.GUIDEWAY_NOPILLAR, pillar=False)
SHEETS[catalog.GUIDEWAY_CAR] = lambda: guideway.car_sheet(catalog.GUIDEWAY_CAR)
SHEETS[catalog.GUIDEWAY_STATION] = lambda: guideway_station.station_sheet(catalog.GUIDEWAY_STATION)
SHEETS[catalog.GUIDEWAY_SIGNAL] = lambda: guideway_signal.sheet(catalog.GUIDEWAY_SIGNAL)
SHEETS[catalog.GUIDEWAY_FOOTBRIDGE] = lambda: guideway_footbridge.deck_sheet(catalog.GUIDEWAY_FOOTBRIDGE)
for _n, _hand in zip(catalog.GUIDEWAY_FOOTBRIDGE_STAIRS, (1, -1)):
    SHEETS[_n] = lambda n=_n, hand=_hand: guideway_footbridge.stairs_sheet(n, hand)
SHEETS[catalog.GUIDEWAY_GROUND] = lambda: guideway_ground.ground_sheet(catalog.GUIDEWAY_GROUND)
SHEETS[catalog.GUIDEWAY_BRIDGE] = lambda: guideway_ground.bridge_sheet(catalog.GUIDEWAY_BRIDGE)
SHEETS[catalog.GUIDEWAY_TUNNEL] = lambda: guideway_ground.tunnel_sheet(catalog.GUIDEWAY_TUNNEL)

# 描いた後に灰色の段をそろえるシート（tools/blender/level_greys.py。掛けて良くなる絵の見分けは docs/reference/pak-image-color.md）。
# 自分の絵に掛けるときは、シートの名前をここに足す
# 坑口（#1215）は躯体のコンクリートだけをそろえる。青みのある画素（雪・舗装・道床）は、外の地面と way がそろえていない絵なので、
# 掛けると坑口の升だけ色が変わって見える（上面の雪が青い斑になった）
# 送電線の坑口（#1523）は入れない: 作りも色も別で、掛けるとコンクリートの色が決めた色から外れる
PORTAL_SHEETS = (*(_t.tunnel for _t in catalog.ALL_TRACKS), *(_r.tunnel for _r in catalog.ROADS), *catalog.UNDERGROUND_WAYS.values(),
                 *catalog.MAGLEV_TUNNELS, catalog.MONORAIL_TUNNEL, catalog.NARROW_TUNNEL, catalog.GUIDEWAY_TUNNEL)
DEPOT_SHEETS = tuple(_d.name for _d in catalog.DEPOTS if _d.name in SHEETS)  # 車庫（#1231）
LEVEL_GREYS = (
    *(catalog.tunnel_wall_rail("box", old, cat) for old in (False, True) for cat in (False, True)),  # 箱形トンネルの内壁（#1218）
    *(catalog.tunnel_wall_road("box", shape) for shape in (None, "arc", "ell")),
    *PORTAL_SHEETS,
    *DEPOT_SHEETS,
)


def _level_greys(name, draw, keep_bluish=False, turf=False):
    """描いた後に灰色の段をそろえる。turf は坑口: 続けて、屋根の草と雪の上面を地面と同じ細かさの粒にする（tools/blender/portal_turf.py。#1459）"""
    def run():
        draw()
        path = R.sheet_path(name + ".png")
        rgba = R.load_rgba8(path).copy()
        rgb = level_greys.level_steps(rgba[..., :3])
        if keep_bluish:
            bluish = rgba[..., 2].astype(int) - rgba[..., 1] >= 4
            rgb[bluish] = rgba[bluish, :3]
        rgba[..., :3] = portal_turf.apply(rgb, R.SCALE) if turf else rgb
        if (rgba[..., 3] == 255).all():
            R.save_rgb(path, rgba[..., :3])
        else:
            R.save_rgba(path, rgba)
        print(f"[sheet] {path} level_greys")
    return run


for _n in LEVEL_GREYS:
    SHEETS[_n] = _level_greys(_n, SHEETS[_n], keep_bluish=_n in PORTAL_SHEETS, turf=_n in PORTAL_SHEETS)
SHEETS[catalog.RAIL_STATION] = _level_greys(catalog.RAIL_STATION, SHEETS[catalog.RAIL_STATION], keep_bluish=True)  # 駅舎の敷石と瓦（#1330）。雪は青みを残す

def _road_grain(name, draw, color=False, turf=False):
    """描いた後に、路面の骨材の粒を入れる（tools/blender/road_grain.py。#1350）。color は色の舗装のシート（色の画素にも入れる）、
    turf はラウンドアバウト（四隅と島の芝を、地面の草・雪と同じ色と粒にする。tools/blender/turf_grain.py。#1443）"""
    def run():
        draw()
        path = R.sheet_path(name + ".png")
        rgba = R.load_rgba8(path).copy()
        rgb = road_grain.apply(rgba[..., :3], R.SCALE)
        rgba[..., :3] = road_grain.apply_color(rgb, R.SCALE) if color else rgb
        if turf:
            rgba[..., :3] = turf_grain.apply(rgba[..., :3], R.MARKING_RA_PAVE + R.MARKING_RA_CORNER_CURB, R.MARKING_RA_ISLE[1][0], R.SCALE)
        if (rgba[..., 3] == 255).all():
            R.save_rgb(path, rgba[..., :3])
        else:
            R.save_rgba(path, rgba)
        print(f"[sheet] {path} road_grain")
    run.__wrapped__ = draw
    return run


# 路面を持つシート: 道路（車庫・電柱・狭い道は名前が ROADS で始まらない）と路面表示
# 車道の外の舗装（#1477）は車道の板を持たないので、道路の粒を入れない
ROAD_GRAIN_SHEETS = tuple(_n for _n in SHEETS if (_n in catalog.MARKINGS and catalog.MARKINGS[_n] not in R.MARKING_VERGE_KINDS) or any(_n.startswith(_r.way) for _r in catalog.ROADS))
for _n in ROAD_GRAIN_SHEETS:
    _kind = catalog.MARKINGS.get(_n, "")
    SHEETS[_n] = _road_grain(_n, SHEETS[_n], color=_kind.startswith("paving_"), turf=_kind in ("roundabout", "roundabout_b"))

# 升いっぱいに舗装する建物は、奥の 2 辺を 1px 上へ延ばす（close_upper.py。#1780）。pak128 だけ
def _close_upper(name, draw):
    def run():
        draw()
        if R.LAYOUT or R.ONLY:
            return
        path = R.sheet_path(name + ".png")
        rgba = R.load_rgba8(path).copy()
        print(f"[sheet] {path} close_upper {close_upper.apply(rgba, close_upper.refs_of(name), name in close_upper.WRAP)}")
        if (rgba[..., 3] == 255).all():
            R.save_rgb(path, rgba[..., :3])
        else:
            R.save_rgba(path, rgba)
    run.__wrapped__ = draw
    return run


if R.SCALE == 1:
    for _n in close_upper.SHEETS:
        SHEETS[_n] = _close_upper(_n, SHEETS[_n])

if __name__ == "__main__":
    # アイコン・カーソル（#25）: 描いたシートの絵から作り、シートのセルに書く（blender/icons.py）。LAYOUT・ONLY の出力（work/）には書かない
    _icons = not (R.LAYOUT or R.ONLY)
    if _icons:
        import glob
        import icon_info
        from donor_dat import DONOR_DAT
        icon_info.stop_on_missing_glyphs(icon_info.read_dat(p) for p in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "*.dat")))
                                         if os.path.basename(p) != DONOR_DAT)  # 描いた後の icons.py で止まる前に、字が無い物を挙げて止める（#896）
        R.skip_placeholder_icons()  # 描く所は icons.py の 1 つ（#753）
    R.run_targets(SHEETS, list(SHEETS))
    if _icons:
        import icons
        _args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        icons.run_in_new_blender([a for a in _args if a in SHEETS] or list(SHEETS))
