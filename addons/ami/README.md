# AMI（AI Marunage Infrastructure）

pak128 用のインフラアドオン集。絵は Blender のスクリプトで描く（作り方は [blender-poc](../blender-poc/README.md) で確かめたもの）。

> **v1。** 一旦の完成の版として、正式版 `ami-v1.0` で配り、その後の版は `ami-v1.4` のように番号を上げる（[#480](https://github.com/128na/simutrans-addon-dev/issues/480)）。直さない見た目と制限は [v1 の既知の見た目と制限](docs/v1-known-limitations.md)、遊ぶ人向けの説明は配る zip の `ami_readme.txt`（元は [release/readme.txt](release/readme.txt)。簡潔な説明・導入方法・注意点だけで、物の一覧は「主な中身」として網羅を保証しない。すべての物の一覧は、zip に入れる `ami_lineup.txt`（dat から `lineup.py` が作る。[#138](https://github.com/128na/simutrans-addon-dev/issues/138)）。ベータの間に名前が変わった物の保存データは引き継がない（[ADR 0021](../../docs/adr/0021-ami-no-compat-tab.md)）。名所の建物の改名は `compat.tab` で読み替える（下の「名所の建物の名前」。[ADR 0066](../../docs/adr/0066-ami-landmark-group-names-compat-tab.md)））。敷き方の説明は下の「[遊ぶ人向けの敷き方](#遊ぶ人向けの敷き方)」。

今ある物の一覧は、dat から作る [`lineup.py`](pack/lineup.py)（`python -X utf8 pack/lineup.py`。配る zip の `ami_lineup.txt`）で、物ごとの作りは下の[「物ごとの作り」](#物ごとの作り)の文書で見る。経緯は [docs/records](../../docs/records/)、開発ステップの一覧は [#27](https://github.com/128na/simutrans-addon-dev/issues/27)。範囲と作りを決めた理由は次の ADR にある。

- [ADR 0003](../../docs/adr/0003-ami-walls-base-piers-as-separate-objects.md): 壁・基盤・橋脚・歩道の分け方
- [ADR 0004](../../docs/adr/0004-shared-blender-tools.md): 描画の道具を `tools/` で共通にする
- [ADR 0005](../../docs/adr/0005-ami-render-tool-conventions.md): 部品のまとめ方・レイアウト検証用モード・設定値・並列
- [ADR 0006](../../docs/adr/0006-ami-track-variants-by-track-form.md): 線路のバリエーションを軌道の形式で足す
- [ADR 0007](../../docs/adr/0007-ami-beta-distribution.md): 第 1 弾のベータの配り方（場所・版の名前・zip の中身）
- [ADR 0021](../../docs/adr/0021-ami-no-compat-tab.md): ベータからの引き継ぎの `compat.tab` は作らず、ベータの間の保存データは追わない
- [ADR 0066](../../docs/adr/0066-ami-landmark-group-names-compat-tab.md): 名所の建物の名前に群の語を付け、古い名前は `compat.tab` で読み替える
- [ADR 0008](../../docs/adr/0008-ami-scope-second-phase.md): 第 2 弾の決定。範囲の項は置き換え済みで、名前・pak・ライセンスなどの決まりは引き継がれている
- [ADR 0015](../../docs/adr/0015-ami-scope-back-to-iss.md): 範囲を iss にある物に戻す。閉塞信号 `ami_rail_signal` を外し、ADR 0014 を置き換える
- [ADR 0016](../../docs/adr/0016-ami-remove-road-stops.md): 道路の停留所を外す（pak256 が自前を用意した）。ADR 0015 の「停留所は残す」を置き換える
- [ADR 0017](../../docs/adr/0017-ami-scope-narrow-gauge-and-linear.md): 狭軌とリニアを範囲に入れる（車両は別のアドオンに任せる）。ADR 0015 の「狭軌とリニアを入れない」を置き換える
- [ADR 0018](../../docs/adr/0018-ami-scenic-aids.md): 盛土の建物の版・説明用の色の way・ラウンドアバウトを範囲に入れる（説明用の色の way は #674 で外した）。ADR 0008 の「入れない物」の一部を置き換える
- [ADR 0019](../../docs/adr/0019-ami-cable-stayed-dressing.md): 斜張橋に見せる飾りを、SIS と同じ作り（本線の両脇に敷く `maglev_track` の高架の way）で入れる。ADR 0008 の「橋に見せる補助の way」の除外を置き換える
- [ADR 0034](../../docs/adr/0034-ami-embankment-building-8-layouts.md): 盛土の建物を 2 物ずつ 8 向きにまとめる（ADR 0018 の「8 向きにしない」を置き換える）
- [ADR 0039](../../docs/adr/0039-ami-include-riverbed-buildings.md): 河原の草・葦・丸石を範囲に入れる（名所の建物）。水際の護岸は入れない
- [ADR 0049](../../docs/adr/0049-ami-include-park-greenery.md): 公園や広場の緑化（草花の植え込み・低木の寄せ植え・木立）を範囲に入れる（名所の建物）
- [ADR 0040](../../docs/adr/0040-ami-low-grade-level-crossings.md): 土の道を 20 km/h にし、40 km/h 以下の踏切を第 3 種・第 4 種にする（生活道路は ADR 0043 で第 1 種へ戻した）
- [ADR 0043](../../docs/adr/0043-ami-pedestrian-level-crossing.md): 道路の属性の歩道に歩行者専用の第 1 種の踏切を足し、生活道路の踏切を第 1 種へ戻す
- [ADR 0046](../../docs/adr/0046-ami-include-deck-elevator.md): 歩行者デッキのエレベーター棟（名所の建物）を足す
- [ADR 0048](../../docs/adr/0048-ami-include-deck-lamp.md): 歩行者デッキの灯を、歩道に置く信号で足す
- [ADR 0047](../../docs/adr/0047-ami-include-plaza-items.md): 歩道・広場の小物（時計つきの案内板・ベンチ・幅の広い案内板）を、歩道に置く標識で足す
- [ADR 0022](../../docs/adr/0022-ami-stop-distributing-canal.md): 運河の物は配らず、定義と描く道具は残す（景観の運河と運河の船庫は ADR 0033、水路の踏切は ADR 0031 で配布に戻した）
- [ADR 0025](../../docs/adr/0025-ami-include-airport.md): 空港（air の道）を入れる
- [ADR 0026](../../docs/adr/0026-ami-include-tollgate.md): 料金所を入れる
- [ADR 0028](../../docs/adr/0028-ami-include-traffic-light.md): 道路の信号機を入れる
- [ADR 0030](../../docs/adr/0030-ami-right-hand-traffic-light-separate-object.md): 右側通行用の信号機は別の物にする
- [ADR 0031](../../docs/adr/0031-ami-restore-canal-crossings.md): 水路の踏切 7 個だけ配布に戻す
- [ADR 0032](../../docs/adr/0032-ami-include-airport-stand-and-hangar.md): 空港の駅（大型の駐機場と 3×3 の格納庫）を入れる
- [ADR 0033](../../docs/adr/0033-ami-restore-canal.md): 景観の運河 `ami_canal_scenic` と運河の船庫 `ami_canal_depot` を配布に戻す（`ami_canal` は配らない）
- [ADR 0035](../../docs/adr/0035-ami-include-road-stops.md): 道路の停留所を範囲に入れる（まず駅前ロータリーの停車枠）。ADR 0016 を置き換える
- [ADR 0036](../../docs/adr/0036-ami-include-viaduct-underside-buildings.md): 高架の下の店・改札口・駐輪場を範囲に入れる（名所の建物）
- [ADR 0042](../../docs/adr/0042-ami-viaduct-buildings-full-box-8-layouts.md): 高架下の建物を箱積みの 1 段の大きさにし、8 向きにする
- [ADR 0038](../../docs/adr/0038-ami-include-station-buildings.md): 駅の上屋・木造の駅舎・跨線橋を 1 組だけ範囲に入れる
- [ADR 0044](../../docs/adr/0044-ami-urban-canopy-platforms.md): 都市型の上屋つきホームを 2 物足す（折板・明かり取り）
- [ADR 0050](../../docs/adr/0050-ami-add-station-stair-platforms.md): 階段・エスカレーターのある都市型の上屋つきホームを 4 物足す
- [ADR 0045](../../docs/adr/0045-ami-include-city-station-buildings.md): 都市の駅の建物（駅の隣に建てる付属の建物）を足す。ADR 0038 の「大きい駅舎は入れない」をこの 3 物だけ変える
- [ADR 0051](../../docs/adr/0051-ami-include-pickup-parking.md): 送迎の駐車場とタクシー待機場（名所の建物）を足す
- [ADR 0075](../../docs/adr/0075-ami-include-parking-tower.md): 自走式の立体駐車場（名所の建物 2 物）を足す
- [ADR 0077](../../docs/adr/0077-ami-include-antislip-paving.md): 急な坂の滑り止め舗装を足す
- [ADR 0078](../../docs/adr/0078-ami-include-rest-area.md): 高速道路の休憩所の物（大型車の駐車場・休憩所の建物・給油所・防音壁）を足す
- [ADR 0052](../../docs/adr/0052-ami-include-large-station-buildings.md): 4〜6 階建ての大きい駅の建物 3 物を足す
- [ADR 0054](../../docs/adr/0054-ami-add-ground-catenary-poles.md): 壁の無い地上の線路の架線（柱つき・柱なし）を足す
- [ADR 0056](../../docs/adr/0056-ami-ropeway-separate-pak-with-gondolas.md): ロープウェイは別の pak にし、車両はゴンドラだけを入れる
- [ADR 0057](../../docs/adr/0057-ami-include-worn-roads.md): 一般道路に重ねる傷んだ路面と路肩の草を足す
- [ADR 0058](../../docs/adr/0058-ami-include-harbor-items.md): 港・漁港の景観の物（護岸・舗装・網干し場など）を範囲に入れる

## 目的と中身

オブジェクト名はどれも `ami_` で始める。名前は次のとおり確定した（2026-11-15）。

**名所の建物の名前**（#1823・ADR 0066）: 物の名前は `ami_<群>_…`（`farm`・`nature`・`port`・`temple`・`town`・`onsen`・`flora`・`plaza`・`embank`・`civic`・`beach`）。dat のファイル名とシート `src/ami_*.png` は群の語の無い名前のままで、対応は `blender/landmark_names.py` の表が持つ（`compat.tab` もここから作る）。新しい名所の建物は、描く側の名前から `ami_<群>_…` にする（`tests/test_landmark_names.py` が群の無い物と、配った名前の抜けを落とす）。

| もの | 名前 |
|---|---|
| way（通常の版）: 路面軌道 | `ami_tram`・`ami_tram_stone` |
| way（通常の版）: 線路 | `ami_rail_ballast`・`ami_rail_concrete`・`ami_rail_ladder`・`ami_rail_slab`・`ami_rail_wood` |
| 1 マス複線の線路 | `ami_rail_ballast_double`（地上だけ。OTRP 専用。#1103。[「1 マス複線の作り」](docs/objects/rail.md#1-マス複線の作り1103)） |
| 床が砕石の線路（電車区用） | `ami_rail_ballast_yard`（地上の中央の版だけ。#2128。[「床が砕石の線路の作り」](docs/objects/rail.md#床が砕石の線路の作り2128)） |
| 造成中の線路 | `ami_rail_construction`（地上だけ。#2142。[「造成中の線路の作り」](docs/objects/rail.md#造成中の線路の作り2142)） |
| 造成中の高架 | `ami_road_construction_elev`・`ami_rail_construction_elev`（`system_type=1`。#2154。[「造成中の高架」](docs/objects/road.md#造成中の高架2154)） |
| 旧描画位置の線路 | `ami_rail_ballast_old`・`ami_rail_concrete_old`・`ami_rail_ladder_old`・`ami_rail_slab_old`・`ami_rail_wood_old`（基盤・高架・橋・トンネルは下の行の名前の型）。壁は `ami_wall_rail_old_<版>`・`ami_wall_rail_old_<版>_catenary`、橋脚は `ami_pier_rail_old`・`ami_pier_rail_old_elev`・`ami_pier_rail_old_gate`。`ami_rail_old.pak` に入る（ADR 0011。[「旧描画位置の線路」](docs/objects/rail.md#旧描画位置の線路sis-に合う26)） |
| way（通常の版）: 道路 | `ami_road_local`・`ami_road_general`・`ami_road_trunk`・`ami_road_expressway`。細い田舎道は `ami_road_narrow_paved`・`ami_road_narrow_dirt`（地上だけ。[「細い田舎道の作り」](docs/objects/road.md#細い田舎道の作り里道と土の道1331)）。造成中の道路は `ami_road_construction`（地上だけ。[「造成中の道路」](docs/objects/road.md#造成中の道路2141)）。幅の狭い石段の路地は `ami_road_stone_steps`（[「石段の路地の作り」](docs/objects/road.md#石段の路地の作り2099)） |
| 見た目だけ 1 車線の高速道路 | `ami_road_expressway_lane_front`・`ami_road_expressway_lane_back`、その壁 `ami_wall_road_lane_front`・`ami_wall_road_lane_back`（#802。壁は #1089） |
| 基盤・高架の版 | `<way の名前>_base_<版>`・`<way の名前>_elev_<版>`（版は `single`・`back`・`center`・`front`。一般道路・生活道路は `single` だけ。#260） |
| 橋・トンネル | `<way の名前>_bridge`・`<way の名前>_tunnel`。砕石の下路トラスの鉄橋だけは `ami_rail_ballast_truss_bridge`（形が名前に入る） |
| トンネル専用の way | FFU の線路 `ami_rail_ffu`、そのトンネル `ami_rail_ffu_tunnel`（#477。[「FFU の作り」](docs/objects/rail.md)）。地下の道路 `ami_road_general_under`・`ami_road_expressway_under`、そのトンネル `<way の名前>_tunnel`（#478。[「地下の道路の作り」](docs/objects/road.md)） |
| トンネルの内壁 | `ami_tunnel_box_*`（開削）・`ami_tunnel_shield_*`（シールド）の `_rail`・`_rail_old`（それぞれ `_catenary` も）・`_road`（`_road_arc`・`_road_ell` はカーブの形の違い）（way-object。#688。[「トンネルの内壁の作り」](docs/objects/rail.md)） |
| 路面表示 | `ami_mark_<種類>`（`lane4`・`junction2`・`junction2_t`・`junction2_ts`・`junction2_tb`（T字路の腕の役割。#681）・`junction4_in`・`junction4_out`・`junction4_c`、4 車線の T 字路の `junction4_in_t`・`junction4_out_ts`・`junction4_e`、6 車線の T 字路の `junction6_in_t`・`junction6_in_tb`・`junction6_m_tb`・`junction6_e`（#687）、2 車線の通りの T 字の閉じた側の 1 タイル `junction6_cl_n`・`junction6_cl_e`・`junction6_cl_s`・`junction6_cl_w`（#832）、6 車線の `lane6_a`・`lane6_b`・`lane6_m`・`junction6_in`・`junction6_out`・`junction6_m`・`junction6_c`。一般道路に重ねる。#187・#189。[「路面表示の作り」](docs/objects/marking.md)）。4 車線どうしの十字の角の左折バイパスは、腕の口 `junction4_in_bp`・`junction4_out_bp` と斜めのマスの `bypass_a`・`bypass_b`（一般道路の斜めの階段に重ねる。#851。1 マス手前の形は、外の草地へ引かずに 1 タイルで完結する角ごとの `bypass_sw`・`bypass_nw`・`bypass_ne`・`bypass_se`。#1166。6 車線 × 4 車線・6 車線どうしの十字は、6 車線の腕の口 `junction6_in_bp`・`junction6_out_bp` を足す。手でも `ami_place_auto` でも置ける。6 車線どうしは k=2 を勧める。#1090。[「左折バイパスの作り」](docs/objects/marking.md#左折バイパスの作り851)）。高速道路の分岐・合流は、本線の列だけの 5 部品 `expwy_a`（甲）・`expwy_b`（乙）・`expwy_c`（丁）・`expwy_ramp_diverge`（出）・`expwy_ramp_merge`（入）（高速道路に重ねる。地上も高架も同じ部品。枝が 1 車線の道路のときは `expwy_lane_diverge`（出1）・`expwy_lane_merge`（入1）。地上だけ。#1093。#188・#795。[「本線の列だけの高速道路の分岐・合流の作り」](docs/objects/marking.md#本線の列だけの高速道路の分岐合流の作り795)）。路面の色は `paving_red`・`paving_blue`・`paving_green`・`paving_red_striped`、黄色の中央線は `center_yellow`（一般道路に重ねる。#313。[「路面の色と黄色の中央線の作り」](docs/objects/marking.md)）。車道の外の歩道の舗装は `verge`・`verge_asphalt`・`verge_brick`・`verge_tile`（一般道路に重ねる。#1477。[「車道の外の歩道の舗装」](docs/objects/marking.md#車道の外の歩道の舗装1477)）。ラウンドアバウトは `roundabout`（3×3 の輪の一般道路に重ねる。#372）と、東・南の辺を受け持つ 2 物目の `roundabout_b`（#672・#794。[「ラウンドアバウトの路面表示の作り」](docs/objects/marking.md)） |
| 路面のひび（どの道路にも） | `ami_mark_cracks_light`・`_cracks_heavy`（道路に重ねる半透明の路面軌道の道具の way。雪の絵あり。#1674・ADR 0057。[「作り」](docs/objects/marking.md#半透明のひびの作り1674)） |
| 急坂の滑り止め舗装 | `ami_mark_antislip`（2 段の坂の道路に重ねる路面軌道の道具の way。雪の絵あり。#2105・ADR 0077。[「作り」](docs/objects/marking.md#急な坂の滑り止め舗装の作り2105)） |
| 傷んだ路面と路肩の草 | `ami_mark_worn_light`・`_worn_heavy`・`_worn_weeds_light`・`_worn_weeds_heavy`・`ami_mark_weeds`（一般道路に重ねる路面軌道の道具の way。雪の絵あり。#1517・ADR 0057。[「作り」](docs/objects/marking.md#傷んだ路面と路肩の草の作り1517)） |
| 線路の壁 | `ami_wall_rail_<版>`（`single`・`back`・`center`・`front`。`center` は行き止まりの端の壁だけ）、架線つきは `ami_wall_rail_<版>_catenary`（`center` は架線と、行き止まりの端の壁だけ）。近い斜めの分け合うタイル用に `ami_wall_rail_twin`（壁だけ。[「壁の敷き方」](docs/objects/rail.md)）と `ami_wall_rail_twin_catenary`（架線つき。[「架線の作り」](docs/objects/rail.md)）。鉄橋の中間に張る壁も柱も無い架線は `ami_wall_rail_truss_catenary` |
| 地上の線路の架線柱・路面軌道の架線 | way-object（電化）。片持ちの `ami_wall_rail_pole_<版>_catenary`、木柱の `ami_wall_rail_woodpole_<版>_catenary`、門型の `ami_wall_rail_gate_<版>_catenary`（版は `back`・`center`・`front`・`twin`。無い組み合わせもある）、柱の無い `ami_wall_rail_wire_catenary`（ADR 0054。#1499・#1535）。路面軌道は `ami_tram_catenary`（#376） |
| 道路の壁 | `ami_wall_road_<版>`（`single`・`back`・`center`・`front`。`center` は行き止まりの端の壁だけ）。絵の無い `ami_wall_road_clear`（透明。壁の隣の、壁を置きたくないマスに置いて端の壁を隠す。#706。[「側壁と、前後の道路の壁」](docs/objects/marking.md#側壁と前後の道路の壁)）。カーブの形ごとの `single` の壁 `ami_wall_road_single_arc`（一般道路の円弧用）・`ami_wall_road_single_ell`（生活道路の L 字用。#260）。近い斜めの分け合うタイル用に `ami_wall_road_twin`（名前は確定。2026-11-19、ユーザーの決定。[「道路の壁・高架・橋脚・橋・トンネルの作り」](docs/objects/road.md)）。中央分離帯つきは `ami_wall_road_front_divider`・`ami_wall_road_center_divider`・`ami_wall_road_back_divider`・`ami_wall_road_twin_divider`（[「中央分離帯の作り」](docs/objects/roadside.md)）。山道の縁のガードレールは `ami_wall_road_guardrail_<版>`（`single`・`single_arc`・`single_ell`・`back`・`front`）、落石防護柵は `ami_wall_road_rockfall_<版>`（`back`・`front`・`single_arc`・`single_ell`）、組み合わせは `ami_wall_road_rockfall_guardrail_<back|front>`（#1511。[「山道のガードレールと落石防護柵」](docs/objects/road.md#山道のガードレールと落石防護柵1511)） |
| 工事の仮囲い | `ami_wall_road_hoarding_<版>`・`ami_wall_rail_hoarding_<版>`（版は `single`・`back`・`front`。#2143） |
| 橋脚・歩道 | `ami_pier_rail`（門型は `ami_pier_rail_gate`、高架属性は `ami_pier_rail_elev`）・`ami_pier_road`（高架属性は `ami_pier_road_elev`）・`ami_sidewalk`。歩道の種類は `ami_sidewalk_<舗装>`（`asphalt`・`brick`・`tile`）、高架の歩道は `ami_sidewalk_elev`（#119）。橋脚の足元の舗装に使う道路の属性の版は `ami_sidewalk_road`・`ami_sidewalk_<舗装>_road`（道路のメニュー。#1180） |
| 歩道の柵 | `ami_wall_sidewalk_<版>`（`single`・`back`・`front`。#119。名前は作業者が決めた。ユーザーが PR で確かめる） |
| 電柱 | `ami_sidewalk_pole_<版>`（電柱だけ）・`ami_wall_sidewalk_<版>_pole`（柵つき。#120） |
| 歩道の草花の帯 | `ami_sidewalk_flowers_<色>_<版>`（色は `pink`（赤紫）・`yellow`（黄白）、版は `back`・`front`。歩道の車道側の縁の細い花壇。#1463。[「作り」](docs/objects/roadside.md#歩道の草花の帯の作り1463)） |
| 歩道の街路樹 | `ami_sidewalk_tree_<種>[_hedge]_<版>`（種は `ginkgo`・`sweetgum`・`dogwood`。`back`・`front`。歩道の車道側の縁に 1 タイル 1 本の木。`_hedge` は生け垣の上に立てる版。#825。[「作り」](docs/objects/roadside.md#歩道の街路樹の作り825)） |
| 歩道の街灯 | `ami_sidewalk_light_<版>[_road]`（`back`・`front` は縁の低い灯、`center` は広場の灯。`_road` は道路の属性の歩道用。#1182。[「作り」](docs/objects/roadside.md#歩道の街灯の作り1182)）。漁港の舗装に重ねる `ami_sidewalk_light_quay` は下の「岸壁の照明」の行 |
| 石灯籠・行灯の街灯 | `ami_sidewalk_lantern_kasuga_<版>`・`ami_sidewalk_light_andon_<版>`（`back`・`front`。#1506。[「作り」](docs/objects/roadside.md#石灯籠と行灯の街灯の作り1506)） |
| 寺社の塀と玉砂利 | `ami_wall_sidewalk_<tsuiji\|itabei>_<back\|front>`（築地塀・板塀）、歩道の舗装 `ami_sidewalk_gravel`・`ami_sidewalk_gravel_white`（玉砂利・白砂）。#1715。[「作り」](docs/objects/roadside.md#寺社の塀と玉砂利の作り1715) |
| 工事現場の土の地面 | 歩道の舗装 `ami_sidewalk_soil`・`ami_sidewalk_soil_road`。#2166。[「作り」](docs/objects/roadside.md#工事現場の土の地面の作り2166) |
| 砂浜と波打ち際 | 歩道の舗装 `ami_sidewalk_beach`・`ami_sidewalk_beach_wave` と、海岸の角の地面の置物 `zz_ami_beach_corner`。#2218。[「作り」](docs/objects/roadside.md#砂浜と波打ち際の作り2218) |
| 公園の土の園路 | 歩道の舗装 `ami_sidewalk_path`。#2064・ADR 0073。[「作り」](docs/objects/roadside.md#公園の土の園路の作り2064) |
| 築地塀に合わせた門 | `ami_sign_gate_romon`（二層の楼門の標識。歩道に置き、下の舗装は選べる。もう一度押すと反対の辺へ移る）。#1822・#1859。[「作り」](docs/objects/roadside.md#楼門の標識の作り1822) |
| 石の欄干・丸太の柵 | `ami_wall_sidewalk_<種類>_<版>`（`stone`・`log`・`stone_andon` × `back`・`front`。#1507。[「作り」](docs/objects/roadside.md#石の欄干と丸太の柵の作り1507)） |
| 祭りの提灯の列 | `ami_wall_sidewalk_chochin_<版>`（`single`・`back`・`front`。#2282。[「作り」](docs/objects/roadside.md#祭りの提灯の列の作り2282)） |
| 祭りののぼり旗 | `ami_sign_nobori`（歩道の標識。#2284。[「作り」](docs/objects/roadside.md#祭りののぼり旗の作り2284)） |
| 歩道の生け垣・中央分離帯の植栽 | `ami_sidewalk_hedge_<版>`（`back`・`front`。歩道の車道側の縁の生け垣）、`ami_wall_road_<版>_planter`（`front`・`center`・`back`・`twin`。分離帯の縁石・ガードレールの代わりに生け垣と街路樹。#693。[「作り」](docs/objects/roadside.md#歩道の生け垣と中央分離帯の植栽の作り693)）。6 車線の分離帯の真ん中に植える `ami_wall_road_median_hedge`（生け垣だけ）・`ami_wall_road_median_planter`（生け垣と木）（#1091。[「作り」](docs/objects/roadside.md#6-車線の中央分離帯の植栽の作り1091)）。街灯つきは末尾が _light（`ami_wall_road_<版>_divider_light`・`ami_wall_road_<版>_planter_light`・`ami_wall_road_median_hedge_light`。#1143。[「作り」](docs/objects/roadside.md#中央分離帯の街灯の作り1143)） |
| 道路の電柱 | `ami_road_pole_<版>`（`back`・`front`。道路の way-object で、電化はしない。#662） |
| 空港の道 | `ami_taxiway_large`（大型の誘導路）・`ami_taxiway_large_apron`（エプロンの中で使う版。#1792）・`ami_taxiway_large_apron_side`（片側だけがエプロンの斜めの升の版。道具が敷く。#1982）・`ami_taxiway_shoulder_<back\|front>`（誘導路の路肩）・`ami_taxiway_shoulder_sides`・`ami_taxiway_shoulder_sides_mouth`（間が 1 升の列の両脇の路肩と、口の側の端。#1953）・`ami_taxiway_shoulder_outer_<back\|front>`（曲がりの外側の路肩の端）・`ami_taxiway_shoulder_outer_solo_<back\|front>_<n\|e\|s\|w>`（曲がりの片方の脇がエプロンや建物の升の 1 升だけの端。道具が敷く。#2060）・`ami_taxiway_shoulder_diag_<nw\|ne\|se\|sw>`（斜めの誘導路の路肩）・`ami_taxiway_shoulder_acute_<back\|front>`・`ami_runway_shoulder_<acute\|obtuse>_<back\|front>`（斜めが分かれる所の路肩の端。#1865）・`ami_taxiway_shoulder_short_<back\|front>`・`ami_runway_shoulder_short_<back\|front>`（直線が 1 升の所の鋭い角。#1928）・`ami_taxiway_shoulder_end_<nw\|ne\|se\|sw>`（滑走路から直に斜めの、斜めの端。#1928）・`ami_taxiway_shoulder_acute_bare_<back\|front>`・`ami_taxiway_shoulder_jog_back_<sw\|nw\|ne>`・`ami_taxiway_shoulder_jog_front_<sw\|ne\|se>`（横へ 1 升だけずれる斜めの欠け埋め。#2023）・`ami_apron`・`ami_apron_line`（エプロン、誘導線付きのエプロン。#829）・`ami_runway_large`（大型の滑走路）・`ami_runway_shoulder_<ew_n\|ew_s\|ns_w\|ns_e>`（滑走路の路肩 4 種。#830）・`ami_runway_shoulder_gap_<ew_n\|ew_s>_<w\|e>`・`ami_runway_shoulder_gap_<ns_w\|ns_e>_<n\|s>`（滑走路の端の脇の 1 マス。道具が敷く。#1982）・`ami_runway_shoulder_turn_<ew_n\|ew_s>_<w\|e>`・`ami_runway_shoulder_turn_<ns_w\|ns_e>_<n\|s>`（1 マスだけの斜めの先の滑走路の路肩の端の丸み。道具が敷く。#2030）・`ami_runway_shoulder_tip_ew_n_<sw\|se>`・`ami_runway_shoulder_tip_ew_s_<nw\|ne>`・`ami_runway_shoulder_tip_ns_w_<ne\|se>`・`ami_runway_shoulder_tip_ns_e_<nw\|sw>`・`ami_taxiway_shoulder_corner_<back\|front>_<sw\|nw\|ne\|se>`（斜めと十字の角の先。道具が敷く。#2013）。waytype は `air`。滑走路の端の建物 `ami_runway_overrun`・`ami_runway_approach_lights`（過走帯・進入灯。駅の隣に建てる付属の建物。#831）。大型の駐機場 `ami_air_stop_large`（停留所）と 3×3 の格納庫 `ami_hangar_3x3`（建物）・`ami_hangar_3x3_bay`（口の升の車庫。#1046。ADR 0032）。ADR 0025・#689（[「空港の道の作り」](docs/objects/airport.md)） |
| 地方空港の建物 | `ami_airport_terminal_{main,annex,annex_solar,deck,corner,corridor}`（旅客ターミナル）・`ami_control_tower`（管制塔）・`ami_control_tower_tall`（大型空港の高い管制塔。#2008）・`ami_airport_cargo_shed`（貨物上屋。貨物だけを受け付ける。#2020）・`ami_airport_lounge`（搭乗待合と固定橋。メニューに出さない旧の物）・`ami_airport_lounge_stop`（舗装を抜いた停留所版。#1795）・`ami_airport_lounge_stop_{right,left}`（隣の搭乗棟へ通路を出す版。#1934）・`ami_air_stop_large_bridge`・`ami_air_stop_large_bridge_{right,left}`（固定橋つきの大型の駐機場。停留所。右・左は機体の横へ橋を出す。#1783）・`ami_air_stop_large_diagonal`（斜めの搭乗棟の脇の、誘導路の曲がりに建つ停留所。OTRP だけ。#1935）・`ami_airport_concourse_diagonal_fill_bridge`（斜めの棟の隅の半分に固定橋を足した版。#1935）。どれも pak128 だけ。[「作り」](docs/objects/airport.md)。#1692 |
| 料金所 | `ami_tollgate_<ブース>_<車線>`（ブースは `staffed`（有人）・`etc`（ETC 専用）、車線は `opposite`（出入口 1 車線ずつ）・`same`（同じ向きの 2 車線）・`same_reverse`（同じ向きの 2 車線・逆向き）の 6 物。道路の停留所の作りで、駅になる。ADR 0026・#690。[「料金所の作り」](docs/objects/tollgate.md)） |
| 高架下の建物 | `ami_plaza_viaduct_shop_a`・`ami_plaza_viaduct_shop_b`（店）・`ami_plaza_viaduct_gate`（改札口）・`ami_plaza_viaduct_bicycle`（駐輪場）・`ami_plaza_viaduct_bicycle_open`（屋根なしの駐輪場）。AMI の高架の下の地面に建てる名所の建物（公共事業者）。8 向き。#1183・#1355・#1399・ADR 0036・0042。[「高架下の建物の作り」](docs/objects/viaduct.md) |
| デッキのエレベーター | `ami_plaza_deck_elevator_glass`（ガラスの籠）・`ami_plaza_deck_elevator_wall`（灰色の壁）。高架の歩道の隣の地面に建てる名所の建物（公共事業者）。4 向き。ADR 0046。[「エレベーター棟の作り」](docs/objects/roadside.md#歩行者デッキのエレベーター棟の作り1453) |
| デッキの灯 | `ami_sign_deck_lamp`。歩道（高架の歩道）の柵の内側に立つ低い灯。信号の道具（`is_signal`）で、柵と同じマスに置ける。#1453。[「灯の作り」](docs/objects/roadside.md#歩行者デッキの灯の作り1453) |
| 草の生えた歩道 | `ami_sidewalk_weeds_<量>`（`sparse` 少なめ・`dense` 多め。敷石の歩道の way の版。#1517。[「作り」](docs/objects/roadside.md#草の生えた歩道の作り1517)） |
| 鳥居の標識 | `ami_sign_torii_<材>`（歩道用。水の道に置く）・`ami_sign_torii_<材>_road`（道路用。道路に置く）。材は `red` 朱塗り・`stone` 石・`wood` 素木。敷いた道の上に立つので下の路面を選べる。#1595。[「作り」](docs/objects/roadside.md#鳥居の標識の作り1595) |
| 丹頂形の電話ボックス | `ami_sign_phone_booth`（歩道。もう一度押すと反対側に移る）・`ami_sign_phone_booth_road_back`（道路の奥の側）・`ami_sign_phone_booth_road_front`（道路の手前の側）。道路標識で、灯や柵と同じマスに置ける。1954 年から。#2203。[「丹頂形の電話ボックスの作り」](docs/objects/roadside.md#丹頂形の電話ボックスの作り2203) |
| 歩道・広場の小物 | `ami_sign_plaza_clock`（時計つきの案内板）・`ami_sign_plaza_bench`（ベンチ）・`ami_sign_plaza_board`（幅の広い案内板）。歩道（water の way）に置く標識で、もう一度置くと向きが変わる。#1456・ADR 0047。[「歩道・広場の小物の作り」](docs/objects/roadside.md#歩道広場の小物の作り1456) |
| 河原の建物 | `ami_nature_riverbed_reed`（葦原）・`ami_nature_riverbed_gravel`（丸石の河原）・`ami_nature_riverbed_grass`（背の低い草むら）。川の脇の平らな地面に建てる名所の建物（公共事業者）。向き 0〜3 は絵の違い。葦原と草むらは春・夏・秋・冬・雪の絵（丸石は夏と雪）。#1332・#1471・ADR 0039 |
| 駐車場の建物 | `ami_plaza_parking_car_a`・`ami_plaza_parking_car_b`・`ami_plaza_parking_car_c`・`ami_plaza_parking_car_empty`（送迎の駐車場。3 台・2 台・1 台・空き）・`ami_plaza_parking_taxi_a`・`ami_plaza_parking_taxi_b`・`ami_plaza_parking_taxi_empty`（タクシー待機場。4 台・3 台・空き）。名所の建物（公共事業者）。4 向きは枠の向き。#1457・ADR 0051。[「駐車場の作り」](docs/objects/parking.md) |
| 大型車の駐車場 | `ami_plaza_parking_truck_a`・`ami_plaza_parking_truck_b`・`ami_plaza_parking_truck_c`・`ami_plaza_parking_truck_empty`・`ami_plaza_parking_truck_light`（トラックの駐車場。3 台・2 台・1 台・空き・照明の柱）。名所の建物（公共事業者）。4 向きは枠の向き。#2109・ADR 0078。[「大型車の駐車場の作り」](docs/objects/parking.md#大型車の駐車場の作り2109) |
| 立体駐車場 | `ami_plaza_parking_tower_steel`（鉄骨、2×1 マス）・`ami_plaza_parking_tower_rc`（RC、2×2 マス。大型）。名所の建物（公共事業者）。4 向きは出入口の向き（南・東・北・西）。#2097・ADR 0075。[「立体駐車場の作り」](docs/objects/parking.md#立体駐車場の作り2097) |
| 公園の植え込み | `ami_flora_flowerbed_{mix,block,tall}_{pink,yellow}`（草花）・`ami_flora_shrubbery_azalea`（つつじ）・`ami_flora_shrubbery_grass`（丸刈りと下草）。敷石の升を空けて建てる名所の建物（公共事業者）。向き 0〜3 は絵の違い、絵は 5 季節。#1461・ADR 0049 |
| 温泉街の橋 | `ami_sidewalk_bridge_arch`（朱塗りの反り橋。行灯つき）・`ami_sidewalk_bridge_wood`（木の小橋）と、道路用の `ami_sidewalk_bridge_arch_road`・`ami_sidewalk_bridge_wood_road`。2 段掘った溝に架ける橋（反り橋は 1 マス、木の小橋は 3 マスまで）。前の版の高架の way は同じ名前でアイコン無しのまま残す。#1505・#1594・ADR 0053。[「作り」](docs/objects/onsen-bridge.md) |
| 岸壁の護岸と明るいコンクリートの舗装 | `ami_quay_stop`（直線の岸の船の停留所）・`ami_quay_stop_left`・`ami_quay_stop_right`（出角の隣に置く端の版。#1681）・`ami_quay_cargo_stop`（旅客・郵便・貨物を扱う直線の版）・`ami_quay_boat_stop`（漁船が横付けした直線の版。#1691）・`ami_port_quay_straight`・`ami_port_quay_corner`・`ami_port_quay_inner`（名所の建物。公共事業者）と、歩道の舗装 `ami_sidewalk_concrete`・`…_road`。海岸の坂を天端の平らな岸壁にする。#1638・ADR 0058・0059。[「作り」](docs/objects/quay.md) |
| 胸壁つきの岸壁と小さな灯台 | `ami_quay_wall_stop`（直線の岸の船の停留所）・`ami_quay_wall_stop_left`・`ami_quay_wall_stop_right`（出角の隣に置く端の版。#1681）・`ami_port_quay_wall_corner`・`ami_port_quay_wall_inner`（名所の建物）と `ami_port_lighthouse_red`・`ami_port_lighthouse_white`（1×1 の名所の建物。公共事業者。4 向き）。防波堤の外海の側と堤の先端に置く。#1646。[「作り」](docs/objects/quay.md) |
| ヘリポート | `ami_heliport`（地上）・`ami_heliport_roof`（屋上風）・`ami_heliport_island`（島や山）。誘導路の上に建てる航空機の停留所（1×1・16 向き・夏と雪）。OTRP v65 からは滑走路の無い 1 マスで離着陸できる。pak128 だけ。#1858。[「作り」](docs/objects/airport.md#ヘリポートの停留所1858) |
| 空港の作業車と消防車庫 | `ami_ground_stairs`（タラップ車）・`ami_ground_carts`（手荷物の台車）・`ami_ground_fuel`（給油車と電源車）は駅の付属の建物（メニューに出さない旧の物）。`ami_ground_{stairs,carts,fuel}_stop` は舗装を抜いた停留所版（#1795）。貨物地区の `ami_ground_loader_stop`（貨物の積み込み車）・`ami_ground_uld_stop`（航空コンテナの置き場）は停留所版だけ（#2021・ADR 0072。貨物は受け入れない）。`ami_civic_fire_station`（消防車庫）は名所の建物。どれも 1×1、夏・雪。付属の建物は 4 向きで足元がエプロン、停留所版はエプロンの way の上に建つ。#1693・ADR 0060。[「作り」](docs/objects/airport.md#空港の地上の作業車と消防車庫1693) |
| 空港の燃料タンク | `ami_civic_airport_fuel_farm`（防油堤つきの 2×2 の名所の建物。4 向き・夏と雪）。pak128 だけ。#2022。[「作り」](docs/objects/airport.md#空港の燃料タンク2022) |
| 河川敷の運動場 | `ami_civic_riverside_ground`（全面が土）・`ami_civic_riverside_ground_grass`（内野だけ土）の野球のグラウンドと、`ami_civic_backstop`（バックネット）、`ami_civic_soccer_goal`（移動式のサッカーゴール）・`ami_civic_sports_tent`（テントとベンチ）。名所の建物（公共事業者）。4 向き、夏・雪。#2251・#2262。[「作り」](docs/objects/riverside-ground.md) |
| 空港の外周の柵 | `ami_civic_airport_fence_{straight,corner,end}`（場周柵の直線・角・端。1×1 の名所の建物。直線は 2 向き、角と端は 4 向き、夏・雪。平地に置く）。#2083・ADR 0074。[「作り」](docs/objects/airport.md#空港の外周の柵2083) |
| 工事の通行止めの柵 | `ami_sign_worksite_barrier`（道路の標識。黄と黒の縞の柵・コーン・赤い灯で、車の動きは変えない。雪の絵は無い。#2155。[「作り」](docs/objects/construction.md#通行止めの柵の作り2155)） |
| 空港の門と守衛所 | `ami_sign_airport_gate`（上がった遮断機。道路の標識で車の動きは変えない。雪の絵は無い）・`ami_civic_airport_guardhouse`（1×1 の名所の建物。4 向き・夏と雪・夜の窓）。#2090・ADR 0074。[「作り」](docs/objects/airport.md#空港の門と守衛所2090) |
| 空港の吹き流し | `ami_civic_airport_windsock`（橙と白の吹き流し。1×1 の名所の建物。流れる向き 4 つ、夏・雪、夜は柱の頭の赤い灯）。#2092・ADR 0074。[「作り」](docs/objects/airport.md#空港の吹き流し2092) |
| 大型空港のターミナル | `ami_airport_concourse{,_end,_t,_corner}`（両側が駐機場の搭乗棟）・`ami_airport_terminal_hall`（4×3 升の中央棟）・`ami_airport_concourse_diagonal{,_fill,_joint,_joint_left,_end}`（斜めの搭乗棟）。駅の付属の建物。pak128 だけ。[「作り」](docs/objects/airport.md#大型空港の搭乗棟と中央棟1768)。#1768 |
| 駐機場の照明塔 | `ami_apron_light`（空港の道に重ねる way-object。升の奥の角の投光器の柱と、升の中の光。#1694・ADR 0060。[「作り」](docs/objects/airport.md#駐機場の照明塔1694)） |
| 駐機場の地面の表示 | `ami_apron_lane`（作業車の通路）・`ami_apron_lane_cross`（通路の横断部）・`ami_apron_spot_11`・`ami_apron_spot_12`・`ami_apron_spot_13`（駐機位置の番号）。空港の道に重ねる way-object。#2007・ADR 0069。[「作り」](docs/objects/airport.md#駐機場の地面の表示2007) |
| 岸壁の照明 | `ami_sidewalk_light_quay`（舗装に重ねる歩道の way-object）・`ami_quay_light_stop`（直線の岸壁に柱を載せた船の停留所）。#1659・ADR 0058。[「作り」](docs/objects/quay.md#岸壁の照明1659) |
| 消波ブロック | `ami_wave_stop`・`ami_wave_stop_left`・`ami_wave_stop_right`（直線の岸の船の停留所。左右は出角の隣に置く端の版）。#1650・ADR 0058。[「作り」](docs/objects/quay.md#消波ブロック1650) |
| 漁港の飾り | `ami_port_fishing_net`・`…_net_grass`（網干し場）・`…_pots`（蛸壺と浮標）・`…_boxes`（魚箱と浮子）・`…_wooden_boat`・`…_wooden_boat_grass`（引き揚げた和船）・`…_boat`（引き揚げた漁船）・`…_banya`・`…_banya_grass`（番屋）・`…_gear_shed`・`…_gear_shed_grass`（漁具倉庫。夜の灯。#1658）・`…_kei_truck`・`…_forklift`（軽トラックとフォークリフト。#1691）。1×1 の名所の建物（公共事業者）。4 向き、夏・雪。#1643・ADR 0058。[「作り」](docs/objects/fishing.md) |
| 歩行者の吊り橋 | `ami_sidewalk_bridge_suspension`（木の主塔の吊り橋。歩道用。長さ 7 マスまで）。#1514。[「作り」](docs/objects/suspension-bridge.md) |
| 歩道橋（階段） | `ami_sidewalk_bridge_stairs`（地上から高架の歩道へ上がる階段の橋。歩道用。長さ 7 マスまで）。#1596。[「作り」](docs/objects/sidewalk-stairs-bridge.md) |
| 和風の旅館 | `ami_onsen_ryokan_2f`・`ami_onsen_ryokan_3f`・`ami_onsen_ryokan_copper`（1×1）・`ami_onsen_ryokan_garden`（庭のある 1×2）。名所の建物（公共事業者）。4 向き、雪と夜の灯の絵。#1508・ADR 0053。[「作り」](docs/objects/ryokan.md) |
| 湯けむり・足湯・源泉のやぐら | `ami_onsen_footbath_gable`・`ami_onsen_footbath_pavilion`（足湯）・`ami_onsen_derrick`・`ami_onsen_wellhouse`（源泉のやぐら）・`ami_onsen_spring`（湯口）。名所の建物（公共事業者）。4 向き、湯気は 8 コマで動く。#1509・ADR 0053。[「作り」](docs/objects/onsen.md) |
| 高圧の送電線 | `ami_power_66p`（鋼管の柱）・`ami_power_66`・`ami_power_275`・`ami_power_500`・`ami_power_500r`（赤白）。橋（川や谷を越える径間）`ami_power_275_bridge`、地下 `ami_power_275_tunnel`（坑口。中の洞道は `ami_power_275_under`）。waytype は `power`。2 マスおきに鉄塔が立つ。見た目だけの変電設備 `ami_civic_power_substation_1x1`・`ami_civic_power_substation_2x2`（名所の建物。4 向き、雪と夜の灯の絵）。景観用の版（電気は送らない。地上の道路・線路を越えて敷ける）は、モノレールの高架の way `ami_power_scenic_66`・`ami_power_scenic_275`・`ami_power_scenic_275_high`（高架越え用）と鉄塔の標識 `ami_power_scenic_66_tower`・`ami_power_scenic_275_tower`・`ami_power_scenic_275_high_tower`、末端に立てて隣の変電設備（1×1・2×2）へ電線を引く標識 `ami_power_scenic_66_lead`・`ami_power_scenic_275_lead`・`ami_power_scenic_275_high_lead`（#1933）。#1523・#1767・ADR 0055。[「作り」](docs/objects/power.md) |
| 公園の木立 | `ami_nature_grove_{bright,deep,open}`（雑木林・常緑の混じる木立・疎らな木立）。名所の建物（公共事業者）。向き 0〜3 は絵の違い、絵は 5 季節。#1462・ADR 0049 |
| 雪囲い | `ami_nature_yukigakoi_{rope,frame,screen,mix}`（雪つり・三角の囲い・屏風・組み合わせ）。裏庭に置く名所の建物（公共事業者）。向き 4 つ、絵は 5 季節（冬は組んだ囲い、雪は雪が載る）。#2188。[「作り」](docs/objects/snow-country-items.md) |
| 雪の山 | `ami_nature_snow_pile_single`（単独。版 4 つは寄る辺と形の違い）・`ami_nature_snow_pile_strip`（道沿いの帯。向き 4 つ）。名所の建物（公共事業者）。絵は 5 季節（雪は雪の山、夏は草と砂利。単独の版 0・3 は束やスノーダンプもある）。#2188。[「作り」](docs/objects/snow-country-items.md) |
| ベンチを囲む大きな木 | `ami_nature_bench_tree_{zelkova,camphor}`（広場用のケヤキ・公園用のクスノキ）。名所の建物（公共事業者）。向き 0〜3 は絵の違い、絵は 5 季節。#2065・ADR 0073。[「作り」](docs/objects/greenery.md#ベンチを囲む大きな木2065) |
| 桜の並木 | `ami_nature_grove_sakura`（太い幹が低く分かれる横長の傘形の大木）。名所の建物（公共事業者）。向き 0〜3 は絵の違い、絵は 5 季節。#2066・ADR 0073 |
| 児童遊園 | `ami_civic_playground`（すべり台・ブランコ・砂場の 1×1）。名所の建物（公共事業者）。向き 0〜3 は置き方 2 つ × 左右の鏡映し、絵は 5 季節。#2067・ADR 0073。[「作り」](docs/objects/greenery.md#児童遊園2067) |
| 給油所 | `ami_civic_gas_station_2x1`（給油所）・`ami_civic_gas_station_2x2`（大きな給油所）。屋根の下の給油機と事務所の名所の建物。公共事業者。4 向き、夏・雪、夜の灯。#2111。[「作り」](docs/objects/gas-station.md) |
| 鉄道の資材置き場 | `ami_civic_rail_material_wheel`・`_rail`・`_sleeper`（車輪・レール・まくらぎ。1×1 の名所の建物。向き 2 つ、夏・雪、灯なし）。#2123。[「作り」](docs/objects/depot.md#鉄道の資材置き場の作り2123) |
| 工事現場の重機 | `ami_civic_worksite_earth`・`_crane`・`_roller`（土工・クレーン・ローラーとダンプ。1×1 の名所の建物。向き 4 つ、夏・雪、投光器の夜の光）。#2152。[「作り」](docs/objects/construction.md) |
| 工事現場の土砂の山と現場事務所 | `ami_civic_worksite_spoil`・`_office`（土砂の山と、2 階建ての仮設の現場事務所。1×1 の名所の建物。向き 4 つ、夏・雪。事務所は窓と投光器の夜の光）。#2153。[「作り」](docs/objects/construction.md) |
| 鉄道の信号扱所 | `ami_civic_rail_signal_box`（線路を見下ろす 2 階建ての信号扱所。1×1 の名所の建物。4 向き、夏・雪、夜の窓の灯）。#2124。[「作り」](docs/objects/depot.md#鉄道の信号扱所の作り2124) |
| 海水浴場の区画 | `ami_beach_parasol`・`ami_beach_tower`・`ami_beach_hut`（パラソルと人・監視台・よしず張りの休憩所の 1×1 の名所の建物。4 向き、夏だけ人が出る。夏・夏の外・雪の絵。夜の灯なし。旅客はパラソル 0・監視台 1・休憩所 2）。#2219。[「作り」](docs/objects/roadside.md#海水浴場の区画の作り2219) |
| 海の家 | `ami_beach_house`（木造の仮設の平屋の海の家。座敷・売店・板のテラス・シャワー・更衣室の 2×2 の名所の建物。4 向き、夏だけ人が出て、ほかの月は閉めた店。雪の絵と夏の夜の灯。旅客 1）。#2234。[「作り」](docs/objects/roadside.md#海の家の作り2234) |
| 昭和の交番 | `ami_civic_koban`（1×1 の名所の建物。公共事業者。4 向き、夏・雪、夜の赤い灯と窓）。#2202。[「作り」](docs/objects/koban.md) |
| 盆踊りのやぐら | `ami_civic_bon_yagura`。紅白の幕の舞台と太鼓、板屋根、軒の提灯の 1×1 の名所の建物。公共事業者。4 向き、夏・雪、夜は提灯・足元と舞台の明かり。旅客 2・維持費 0。#2285。[「作り」](docs/objects/festival-yagura.md) |
| ダムの堤体 | `ami_civic_dam_wall`・`ami_civic_dam_end_left`・`ami_civic_dam_end_right`・`ami_civic_dam_spillway`・`ami_civic_dam_penstock`（4 段の崖の手前に並べるコンクリートの面と左右の端、放流ゲート、水圧鉄管の 1×1 の名所の建物。公共事業者。4 向き、夏・雪。夜の灯なし。旅客 0・維持費 0）。#2296・#2297。[「作り」](docs/objects/dam.md) |
| 火の見やぐら | `ami_civic_fire_tower_steel`（鉄骨の四角い脚と傘の屋根）・`ami_civic_fire_tower_wood`（黒い板張りの低い胴と瓦屋根）。半鐘を吊った 1×1 の名所の建物。公共事業者。4 向き、夏・雪。夜の灯なし。旅客 0・維持費 0。#2265。[「作り」](docs/objects/fire-tower.md) |
| ごみの集積所 | `ami_civic_garbage_net`（コンクリの土間と低い塀に、青い網をかぶせた袋の山と口を結んだ袋。道ばたの 1×1 の名所の建物。公共事業者。4 向き、夏・雪。夜の灯なし。旅客 0・維持費 0）。#2269。[「作り」](docs/objects/garbage-station.md) |
| 縁日の屋台 | `ami_civic_stall_grill`（焼き物・赤白の屋根）・`ami_civic_stall_goldfish`（金魚すくい・青白）・`ami_civic_stall_candy`（りんご飴とわたあめ・黄白）。土の床の 1×1 の名所の建物。公共事業者。4 向き、夏・雪、夜は裸電球と品物の灯り。旅客 0・維持費 0。#2283。[「作り」](docs/objects/festival-stall.md) |
| 消防団の詰所 | `ami_civic_fire_post_gable`（妻入り）・`ami_civic_fire_post_side`（平入り）。車庫 1 台分の赤い扉と赤い丸灯の小さな 2 階建て。1×1 の名所の建物。公共事業者。4 向き、夏・雪、夜は赤い灯だけ。旅客 1・維持費 0。#2270。[「作り」](docs/objects/fire-brigade-post.md) |
| 水力発電所の建屋 | `ami_civic_hydro_hall`（ホール）・`ami_civic_hydro_control`（制御室と変圧器）。ダムの下や川の横に横へ並べる 1×1 の名所の建物。公共事業者。4 向き、夏・雪、窓の灯。旅客 0・維持費 0。#2298。[「作り」](docs/objects/hydro-powerhouse.md) |
| 高速道路の休憩所の建物 | `ami_civic_rest_area`（売店とトイレを 1 棟にまとめた 3×2 の名所の建物。公共事業者。4 向き、夏・雪、夜の窓・庇の下の灯・光るトイレの印）。#2110。[「作り」](docs/objects/rest-area.md) |
| 杉林 | `ami_nature_cedar_{plantation,shrine}`（植林・社寺林）。名所の建物（公共事業者）。向き 0〜3 は絵の違い、絵は 5 季節。旅客 0・維持費 0。説明の画像 `release/guide/cedar{,_snow}.png` は `ingame/cedar_sample.nut` の秋と雪の画面から切り出す。#1800・ADR 0063。[「作り」](docs/objects/greenery.md#杉林1800) |
| 田んぼ | `ami_farm_paddy`（向き 0・2 は畦が南北の辺で東西に長い田、1・3 は東西の辺）・`ami_farm_paddy_end`（外周の端の版。3 辺に畦）・`ami_farm_paddy_hasa`（秋は刈った田に稲架）。名所の建物（公共事業者）。絵は 5 季節で月と雪で替わる。#1761・ADR 0063・[docs/objects/paddy.md](docs/objects/paddy.md) |
| 畑・茶畑 | `ami_farm_field_leaf`（葉物）・`ami_farm_field_negi`（ネギ）・`ami_farm_field_soil`（土の畝）・`ami_farm_tea_field`（茶畑）。名所の建物（公共事業者）。向き 0・2 は畝が東西に長い、1・3 は南北。絵は 5 季節。#1786・ADR 0063・[docs/objects/field.md](docs/objects/field.md) |
| 漁港の荷さばき場 | `ami_port_market_fish`・`ami_port_market_cart`・`ami_port_market_empty`（1×1。魚箱・台車と台はかり・荷なし）。名所の建物（公共事業者）。4 向き、雪と夜の灯の絵。同じ向きで並べると 1 棟につながる。#1645。[「作り」](docs/objects/market.md) |
| 社殿と手水舎 | `ami_temple_shrine_wood`・`ami_temple_shrine_red`・`ami_temple_chozuya_wood`・`ami_temple_chozuya_red`（1×1。素木と朱塗り）。名所の建物（公共事業者）。4 向き、雪と夜の灯の絵。#1510・ADR 0053。[「作り」](docs/objects/shrine.md) |
| 寺の本堂 | `ami_temple_main_hall`（正面 3 × 奥行き 2）。名所の建物（公共事業者）。4 向き、雪と夜の灯の絵。足元は白砂で、白砂の玉砂利の境内に置く。#1716・#1856・ADR 0062。[「作り」](docs/objects/temple.md) |
| 寺の鐘楼 | `ami_temple_belfry`（1×1）。名所の建物（公共事業者）。4 向き、雪の絵（夜の灯は無い）。足元は白砂で、白砂の玉砂利の境内に置く。#1719・ADR 0062。[「作り」](docs/objects/temple.md#鐘楼の作り1719) |
| 土蔵 | `ami_town_dozo_{namako,yakisugi}`（1×1）。名所の建物（公共事業者）。4 向き、雪の絵。旅客 0・維持費 0。説明の画像 `release/guide/dozo.png` は `ingame/dozo_sample.nut` の秋の画面から切り出す。#1788・ADR 0063。[「作り」](docs/objects/dozo.md) |
| 坂の宅地の車庫と階段 | `ami_town_slope_garage`（2 段の坂用）・`ami_town_slope_steps`（1 段の坂用）。名所の建物（公共事業者）。下の段の平らな升に建てる。4 向き、雪の絵と夜の灯。旅客 0・維持費 0。#2106・ADR 0079。[「作り」](docs/objects/slope-house.md) |
| 農家の母屋 | `ami_farm_farmhouse_{irimoya,tsushi}`（irimoya は 2×1、tsushi は 1×1）。名所の建物（公共事業者）。4 向き、季節の絵は夏・秋・冬・春・雪。旅客 0・維持費 0。説明の画像 `release/guide/farmhouse.png` は `ingame/farmhouse_sample.nut` の秋の画面から切り出す。#1789・ADR 0065。[「作り」](docs/objects/farmhouse.md) |
| 町家と茶屋・土産物屋 | `ami_town_machiya_{plaster,board,low,gangi,gangi_plaster}`・`ami_town_shop_{teahouse,souvenir}`（1×1。`gangi*` は軒下の通路のある雪国の町家。#2173）。名所の建物（公共事業者）。4 向き、雪と夜の灯の絵。横に並べると軒がつながる。#1718・ADR 0062。[「作り」](docs/objects/machiya.md) |
| 駅前ロータリーの停留所 | `ami_stop_rotary_bus`・`ami_stop_rotary_taxi`（停車枠の絵だけの道路の停留所。48 配置で曲がりにも建つ。OTRP 専用。#1181・ADR 0035。[「停車枠の停留所の作り」](docs/objects/rotary-stop.md)） |
| 屋根つきのバス停・タクシー乗り場 | `ami_stop_shelter_flat_bus`・`ami_stop_shelter_flat_taxi`・`ami_stop_shelter_vault_bus`・`ami_stop_shelter_vault_taxi`・`ami_stop_shelter_wood_bus`・`ami_stop_shelter_wood_taxi`（道路の片側だけの屋根と標柱。16 配置の直線の停留所で、回転の道具で側を選ぶ。#1454・ADR 0035。[「屋根つきの停留所の作り」](docs/objects/shelter-stop.md)） |
| 空港の車寄せ | `ami_airport_curbside_stop`（大型ターミナルの中央棟の前の道に並べる道路の停留所。道の建物の側に浅い庇）。[「作り」](docs/objects/airport.md#中央棟の前の車寄せの停留所2009)。#2009 |
| 景観 | 盛土 `ami_embankment_front`・`ami_embankment_back`（ADR 0008 の `ami_embankment_<版>`）、閉じた斜め用の盛土 `ami_embankment_front_closed`・`ami_embankment_back_closed`（曲がりの水平部分を塗らない版。#800。ADR 0024）、角を四角錐にした盛土 `ami_embankment_front_pyramid`・`ami_embankment_back_pyramid`（曲がりの外の角・内の角を四角錐の形にした版。#853）、道路標識 `ami_sign_<名前>`（`min_50`・`one_way`・`speed_40`・`speed_60`・`speed_80`・`stop` の 6 種。#122）、信号機 `ami_sign_traffic_light`（#824。ADR 0028）・右側通行用の `ami_sign_traffic_light_rhd`（#890）・4・6 車線向けの `ami_sign_traffic_light_mast_nw`・`ami_sign_traffic_light_mast_se`・`ami_sign_traffic_light_stop`（左側通行だけ。#1144）と T 字の突き当たりの `ami_sign_traffic_light_mast_t_se`・`ami_sign_traffic_light_mast_t_nw`（#1167）、路面の横断歩道の標識 `ami_sign_crosswalk`・`ami_sign_crosswalk_one_way`（#162）。盛土の建物 `ami_embankment_building`（直線）・`_corner`・`_inner`（外・内の角）・`_low`（1 段の直線）・坂の脇 `_ramp_<fill\|edge\|cut>_<left\|right>`（1x2）・`_ramp1_<fill\|cut>_<left\|right>`（1 段の坂。1x1）の 4 向きの 14 物（保存データを読むために残し、一覧に出さない）と、一覧に出す 8 向きの 7 物 `ami_embank_building_slope`・`_angle`・`_ramp1_fill`・`_ramp1_cut`・`_ramp_fill`・`_ramp_edge`・`_ramp_cut`（#372・#1139・#1174。[「盛土の建物の版の作り」](docs/objects/roadside.md)）。斜張橋に見せる飾り `ami_stayed_<rail\|road>_<front\|back>`（7 マス。#382。[「斜張橋の作り」](docs/objects/roadside.md)） |
| モノレール | 跨座式 `ami_monorail_straddle`、高架 `ami_monorail_straddle_elev_<版>`（`front`・`center`・`back`）、トンネル `ami_monorail_straddle_tunnel`（ADR 0008。#113）。懸垂式 `ami_monorail_suspended_<版>`、高架 `ami_monorail_suspended_elev_<版>`（どちらも `front`・`center`・`back`。#116）。電化 `ami_monorail_power`（跨座式用）・`ami_monorail_suspended_power`（懸垂式用。#116）。懸垂式の坂の柱 `ami_monorail_suspended_pillar`・`ami_monorail_suspended_power_pillar`（#1831） |
| リニア | 超電導 `ami_maglev_guideway_<版>`（`single`・`back`・`center`・`front`。防音壁は way の絵）、高架 `ami_maglev_guideway_elev_<版>`、ガイド `ami_maglev_guide`（電化を兼ねる way-object）、トンネル `ami_maglev_guideway_tunnel`。常電導 `ami_maglev_beam`、高架 `ami_maglev_beam_elev_<版>`（`front`・`center`・`back`）、トンネル `ami_maglev_beam_tunnel`。チューブ式 `ami_maglev_tube_<版>`（超電導と同じ 4 版）、高架 `ami_maglev_tube_elev_<版>`、チューブ `ami_maglev_tube_cover`（way-object）、トンネル `ami_maglev_tube_tunnel`（[ADR 0017](../../docs/adr/0017-ami-scope-narrow-gauge-and-linear.md)。#371） |
| 狭軌 | 30 km/h の `ami_narrow_wood`・60 km/h の `ami_narrow_ballast`、トンネル `ami_narrow_ballast_tunnel`（#370） |
| 運河 | `ami_canal_scenic`（景観の運河。水面が地面より低く、護岸の壁が見える。閘門つきの坂。地上だけで、waytype は `water`。#161・#1138・ADR 0033。[「運河の作り」](docs/objects/canal.md)）。運河の船庫は「車庫」の行 |
| 細い用水路 | `ami_canal_ditch`（waytype は `water`。#1802。[「細い用水路の作り」](docs/objects/ditch.md)） |
| 防雪柵 | `ami_snow_fence`（道路・線路の隣の升に引く way。waytype は `water`。#2174。[「防雪柵の作り」](docs/objects/snow-fence.md)） |
| 防球ネット | `ami_ball_net`（運動場や校庭の縁の升に引く高い網の way。waytype は `water`。#2256。[「防球ネットの作り」](docs/objects/ball-net.md)） |
| 商店街のすずらん灯 | `ami_wall_road_suzuran_lamp`（道の両側の縁に立つ灯。#2199。[「すずらん灯」](docs/objects/roadside.md#商店街のすずらん灯)） |
| 商店街の門 | `ami_wall_road_shotengai_gate`（通りの入口の門。#2200。[「商店街の門」](docs/objects/roadside.md#商店街の入口の門)） |
| 道路のスノーポール | `ami_wall_road_snow_pole`（道路の路肩の両側に立つ紅白の柱。#2175。[「スノーポールの作り」](docs/objects/snow-pole.md)） |
| 暗渠の踏切 | `ami_crossing_<線路\|道路>_ditch`（例 `ami_crossing_road_local_ditch`。歩道は `ami_crossing_road_sidewalk_ditch`）。運河の踏切の写しは `ami_crossing_road_<道路>_canal`と `ami_crossing_<線路\|道路>_canal_fast`。歩道と石段の路地の石の橋は `ami_crossing_road_sidewalk_canal`・`ami_crossing_road_stone_steps_canal`（[作り](docs/objects/crossing.md#歩道と石段の路地の水路の踏切2126)） |
| 谷川 | `ami_ravine_fall`（滝）・`ami_ravine_cascade`（段の滝）。岩の岸の細い流れで、坂の 1 段・2 段が滝になる。waytype は `water`。#1512。[「谷川の作り」](docs/objects/ravine.md) |
| 岩の建物 | `ami_nature_rock_cliff`（岩壁）・`ami_nature_rock_field`（岩場）。谷川の脇に置く名所の建物（公共事業者）。向きは 4 つ。#1512 |
| 踏切 | `ami_crossing_<線路>_<道路>`（例 `ami_crossing_rail_ballast_road_general`。道路には歩道の `road_sidewalk` も入る。[「踏切の作り」](docs/objects/crossing.md)） |
| 水路の踏切 | `ami_crossing_<線路\|道路>_canal`（例 `ami_crossing_rail_ballast_canal`・`ami_crossing_road_general_canal`。#117・#1056）。渡る水の道は pak128 の運河か `ami_canal_scenic` |
| 狭軌の踏切 | `ami_crossing_narrow_<wood\|ballast>_<線路\|道路>`（例 `ami_crossing_narrow_ballast_rail_slab`・`ami_crossing_narrow_wood_road_local`。道路には歩道の `road_sidewalk` も入る。#663） |
| 狭軌の水路の踏切 | `ami_crossing_narrow_<wood\|ballast>_<canal\|canal_fast\|ditch\|water_sidewalk>`（例 `ami_crossing_narrow_ballast_canal`。`water_sidewalk` は歩道の上の歩行者の踏切。#1952） |
| ロープウェイ（`ami_ropeway.pak`。全部入りの `ami.pak` には入れない） | 索（monorail の way）・支柱・山麓と山頂の駅・駅舎・ゴンドラ（#1513・ADR 0056。[作り](docs/objects/ropeway.md)。名前は `ami_ropeway_*`） |
| 新交通（`ami_guideway.pak`。全部入りの `ami.pak` には入れない。v1.20 から配る） | 高架の軌道（monorail の way。柱つきと柱なし）と車両（#1702）、高架駅（`ami_guideway_station`。#1703）、信号機（`ami_guideway_signal`。#1734）、駅から道路をまたいで歩道へ降りる橋と階段（`ami_guideway_footbridge`・`_stairs_right`・`_stairs_left`。#1766）。地上の軌道・橋・トンネル `ami_guideway_ground`・`_bridge`・`_tunnel`（#1954。v1.22 から）。[ADR 0061](../../docs/adr/0061-ami-add-guideway-transit.md)・[0068](../../docs/adr/0068-ami-guideway-ground-bridge-tunnel.md)、[作り](docs/objects/guideway.md)、名前は `ami_guideway_*` |
| 車庫 | `ami_rail_depot`・`ami_tram_depot`・`ami_road_depot`・`ami_monorail_depot`・`ami_maglev_depot`（#371）・`ami_narrow_depot`（#370）・`ami_canal_depot`（運河の船庫。#1138） |
| 操車場 | `ami_rail_yard`（#115） |
| プラットホーム | `ami_rail_platform`（#691。乗客・郵便を扱う線路の低いホーム。OTRP 専用。斜め・坂にも建つ 112 配置で、本家のメニューには出ない。[「プラットホームの作り」](docs/objects/platform.md)） |
| 駅の上屋・駅舎・跨線橋 | `ami_rail_platform_canopy`（上屋つきのホーム）・`ami_rail_platform_canopy_folded`・`ami_rail_platform_canopy_skylight`（都市型の上屋つきホーム。折板の屋根と明かり取りの屋根。#1451）・`ami_rail_platform_stairs_folded`・`_stairs_skylight`・`ami_rail_platform_escalator_folded`・`_escalator_skylight`（下へ下りる階段・エスカレーターのある都市型の上屋つきホーム。#1452・ADR 0050）・`ami_rail_station`（木造の駅舎。付属の建物）・`ami_rail_footbridge`（跨線橋つきのホーム）・`ami_rail_footbridge_reverse`（橋と階段を線路の方向に反転した物。#1379）。#1330・ADR 0038。上屋つきのホームは OTRP 専用で斜め・坂にも建ち（#1354・ADR 0041）、ほかの 3 つは平地の直線だけ。[「駅の上屋・駅舎・跨線橋の作り」](docs/objects/station.md) |
| 都市の駅の建物 | `ami_rail_station_glass`・`ami_rail_station_vault`・`ami_rail_station_colonnade`・`ami_rail_station_block`・`ami_rail_station_slab`・`ami_rail_station_tower`（駅の隣に建てる付属の建物。#1455（ADR 0045）・#1467（ADR 0052）。[作り](docs/objects/station.md#都市の駅の建物1455)） |
| 路面電車の低床ホーム | `ami_tram_platform`（直線・斜め・坂）・`ami_tram_platform_curve`（直角カーブに沿う曲線）（#1092。OTRP 専用。[「プラットホームの作り」](docs/objects/platform.md#路面電車の低床ホーム1092)） |
| 転車台・遷車台 | `ami_rail_turntable`（#314。道路の way。1 タイルで転車台、直線に敷くと遷車台） |

運河（`ami_canal`。水面がマスいっぱいの方）は配らない（#680。[ADR 0022](../../docs/adr/0022-ami-stop-distributing-canal.md)）。名前と定義・描く道具は、pak256 が使うので残す（`catalog.NOT_DISTRIBUTED`）。景観の運河 `ami_canal_scenic` と運河の船庫 `ami_canal_depot` は #1138 で（[ADR 0033](../../docs/adr/0033-ami-restore-canal.md)）、水路の踏切（`ami_crossing_<線路|道路>_canal`）は #1056 で（[ADR 0031](../../docs/adr/0031-ami-restore-canal-crossings.md)）配布に戻した。下地の運河の絵 `src/ami_canal.png` は dat を持たない中間物で、pak に入らない。

トンネルの中だけで使う way（通常の版が無いもの。FFU・地下の道路）は、「橋・トンネル」の行の下に「トンネル専用の way」の行を作って書く。

dat のファイル名と pak に入る名前は同じ（`src/<名前>.dat`）。今ある物の一覧は、`python -X utf8 pack/lineup.py` で dat から出す。

### 線路（新描画位置）

| 種類 | 速度 | way | 版 |
|---|---|---|---|
| 路面軌道（tram、コンクリートで固めた線路） | 80 km/h | `ami_tram` | 通常だけ（壁・高架・橋・トンネルなし） |
| 路面軌道・石畳（tram、床を敷石にした低速の版。#475） | 40 km/h | `ami_tram_stone` | 通常だけ（壁・高架・橋・トンネルなし） |
| 木まくらぎ軌道（#476） | 120 km/h | `ami_rail_wood` | 通常・基盤 4 版・高架 4 版・橋・トンネル（専用の踏切は無い。[「木まくらぎ軌道の作り」](docs/objects/rail.md)） |
| 在来線（バラスト軌道） | 160 km/h | `ami_rail_ballast` | 通常・基盤 4 版・高架 4 版・橋・トンネル |
| 弾性まくらぎ直結軌道（コンクリート道床、#62） | 240 km/h | `ami_rail_concrete` | 同上 |
| フローティング・ラダー軌道（#67） | 360 km/h | `ami_rail_ladder` | 同上 |
| 高速線（スラブ軌道） | 480 km/h | `ami_rail_slab` | 同上 |
| FFU（合成まくらぎ。トンネルの中だけ、#477） | 360 km/h | `ami_rail_ffu` | 通常だけ（`system_type=64`）と、そのトンネル |
| 1 マス複線（バラスト軌道。OTRP 専用、#1103） | 160 km/h | `ami_rail_ballast_double` | 通常だけ（[「1 マス複線の作り」](docs/objects/rail.md#1-マス複線の作り1103)） |
| 床が砕石の線路（電車区用、#2128） | 160 km/h | `ami_rail_ballast_yard` | 通常だけ（[「床が砕石の線路の作り」](docs/objects/rail.md#床が砕石の線路の作り2128)） |
| 造成中の線路（砕石の路盤、#2142） | 20 km/h | `ami_rail_construction` | 通常だけ（[「造成中の線路の作り」](docs/objects/rail.md#造成中の線路の作り2142)） |
| 造成中の高架の線路（#2154） | 20 km/h | `ami_rail_construction_elev` | 高架だけ（[「造成中の高架」](docs/objects/road.md#造成中の高架2154)） |
| 狭軌（waytype `narrowgauge_track`、#370） | 30・60 km/h | `ami_narrow_wood`・`ami_narrow_ballast` | 通常だけ。60 だけトンネル（[「狭軌の作り」](docs/objects/narrow.md)） |

### 道路

| 種類 | 速度 | 中央線 | way | 版 |
|---|---|---|---|---|
| 里道・土の道 | 30・20 km/h | なし | `ami_road_narrow_paved`・`ami_road_narrow_dirt` | 地上だけ（踏切あり。里道は第 3 種、土の道は第 4 種） |
| 造成中の高架の道路 | 20 km/h | なし | `ami_road_construction_elev` | 高架だけ（完成した高架を上に引いて敷き替える。#2154） |
| 造成中の道路 | 20 km/h | なし | `ami_road_construction` | 地上だけ（完成した道を上に引いて敷き替える。専用の踏切は無い） |
| 石段の路地 | 2 km/h | なし | `ami_road_stone_steps` | 地上だけ。坂は 1 段も 2 段も石段 |
| 生活道路 | 40 km/h | なし | `ami_road_local` | 通常・基盤 single・高架 single・橋・トンネル（#260） |
| 一般道路 | 120 km/h | 白線 | `ami_road_general` | 同上 |
| 幹線道路 | 240 km/h | 破線 | `ami_road_trunk` | 同上 |
| 高速道路 | 360 km/h | 広い破線 | `ami_road_expressway` | 同上 |
| 見た目だけ 1 車線の高速道路（#802） | 360 km/h | 路側線 2 本 | `ami_road_expressway_lane_front`・`ami_road_expressway_lane_back` | 通常だけ（直線・坂・行き止まり・カーブ・T 字・十字・斜め。分岐の絵は無し。絵が片側 1 車線の帯。帯の両側の壁は way-object の `ami_wall_road_lane_front`・`_back`（#1089）。[「見た目だけ 1 車線の高速道路」](docs/objects/road.md)） |
| 地下の一般道路（トンネルの中だけ、#478） | 120 km/h | 白線 | `ami_road_general_under` | 通常だけ（`system_type=64`）と、そのトンネル |
| 地下の高速道路（トンネルの中だけ、#478） | 360 km/h | 広い破線 | `ami_road_expressway_under` | 同上 |

- 一般道路・生活道路の基盤と高架は `single`（両側に壁）だけ（#260。#209 の 3 本目。2026-11-24、ユーザーの判断「バリエーションを減らして整理したい。center などの 4 種類→single のみ、橋、トンネルは残しカーブはそろえる」）。消したのは `ami_road_<general|local>_<base|elev>_<back|center|front>` の 12 個（`catalog.py` の `Road.variants`）。幹線道路・高速道路は 4 版のまま。奥だけ・手前だけ・壁なしの複線や 4 車線の分離帯（`ami_wall_road_*_divider`）は、幹線道路・高速道路で組む。消した物を使った保存データは読み込めなくなる。代わりの物への置き換えはしない（ベータ版のため。リリースの readme に書いた）
- 断面はどれも blender-poc の高速道路と同じ（片側 1 車線、タイル全面が路面、歩道なし）
- 通常の版は #21、基盤の版・高架・橋・トンネルと道路の壁・橋脚は #22
- 地上の道路の基盤の 4 版は、ゲームの画面で要ると判断して作り、置くことが確定した（2026-11-19、ユーザーの決定。理由は[「道路の壁・高架・橋脚・橋・トンネルの作り」](docs/objects/road.md)）

### 版の並び

- 4 版は `single`（両側に壁）・`back`（奥だけ）・`center`（なし）・`front`（手前だけ）。iss・SIS と同じ並べ方
- 基盤の版: 基盤が壁の位置で止まる。同じ版の壁の way-object と組で使う（`center` の way-object は行き止まりの端の壁だけ）
- 高架の版: 床と床の下の躯体だけ。橋脚は描かない
- 橋: 欄干を描かない。壁の way-object を重ねる
- 分岐の絵（OTRP の switch 画像、1・2 の 10 枚）は線路の全部の way に入れる。道路は 2026-11-23 に戻した（#46。外していた間の経緯は 2026-11-20。[「道路の作り」](docs/objects/road.md)の[「分岐の絵（switch 画像 1・2）」](docs/objects/road.md)）。近い斜めは壁の無い way に入れる
- 雪の絵と汚れ（blender-poc の 6 章）は全部の way に入れる

### 付属（別の pak にして同梱）

| もの | 作り | 名前 |
|---|---|---|
| 線路の壁と架線 | way-object。架線つき（電化）の `single`・`back`・`center`（架線だけ）・`front` と、壁だけの `single`・`back`・`center`（行き止まりの端の壁だけ）・`front` | `ami_wall_rail_*`・`ami_wall_rail_*_catenary` |
| 路面軌道の架線 | way-object（電化）。歩道の片側の柱と腕に、線路の架線の線（#376。橋・トンネル・高架は無い） | `ami_tram_catenary` |
| 道路の壁 | way-object。`single`・`back`・`center`・`front`。中央分離帯つきの `front_divider`・`center_divider`・`back_divider`（#498）・`twin_divider`（#118） | `ami_wall_road_*` |
| 山道のガードレールと落石防護柵 | way-object。道路の縁の白いガードレール（反射材つき）と、山側のロープの落石防護柵、その組み合わせ（#1511） | `ami_wall_road_guardrail_*`・`ami_wall_road_rockfall_*` |
| 商店街のすずらん灯 | way-object。道の両側の縁に立つ、玉の房の灯（#2199。[「すずらん灯」](docs/objects/roadside.md#商店街のすずらん灯)） | `ami_wall_road_suzuran_lamp` |
| 商店街の門 | way-object。商店街の入口の、道をまたぐ門（#2200。[「商店街の門」](docs/objects/roadside.md#商店街の入口の門)） | `ami_wall_road_shotengai_gate` |
| 道路のスノーポール | way-object。路肩の両側に立つ紅白の柱（#2175。[「スノーポールの作り」](docs/objects/snow-pole.md)） | `ami_wall_road_snow_pole` |
| 工事の仮囲い | way-object。工事現場の鋼板の囲い。道路と線路で同じ絵を使う（#2143）。`single`・`back`・`front` | `ami_wall_road_hoarding_*`・`ami_wall_rail_hoarding_*` |
| 橋脚 | 高架の真下の地面に敷く、別の waytype の way。線路用（単柱と門型）と道路用。2 層の高架の下の段に立てる高架属性の版（単柱。`_elev`。下の段の高架が通るタイルには置けない。[rail.md](docs/objects/rail.md)） | `ami_pier_rail`・`ami_pier_rail_gate`・`ami_pier_road`・`ami_pier_rail_elev`・`ami_pier_road_elev` |
| 歩道 | 道路の隣のタイルに敷く、別の waytype の way。舗装の種類と高架の版がある | `ami_sidewalk`・`ami_sidewalk_<舗装>`・`ami_sidewalk_elev`。橋脚の足元の舗装用の道路の版 `ami_sidewalk_road`・`ami_sidewalk_<舗装>_road`（#1180） |
| 歩道の柵 | 歩道に重ねる way-object。`single`・`back`・`front` | `ami_wall_sidewalk_*` |
| 草の生えた歩道 | 敷石の歩道の way の版。縁石の内側と目地に草がある。少なめ・多め（#1517） | `ami_sidewalk_weeds_<量>` |
| 鳥居の標識 | 歩道・道路に重ねる標識。下の路面を選べる。朱塗り（`red`）・石（`stone`）・素木（`wood`）の歩道用と道路用（#1595） | `ami_sign_torii_<材>`・`ami_sign_torii_<材>_road` |
| 歩道の生け垣 | 歩道に重ねる way-object。車道側の縁に沿う低い生け垣。`back`・`front`（#693） | `ami_sidewalk_hedge_<版>` |
| 歩道の草花の帯 | 歩道に重ねる way-object。車道側の縁に沿う低い縁石の細い花壇。赤紫・黄白、`back`・`front`（#1463） | `ami_sidewalk_flowers_<色>_<版>` |
| 歩道の街路樹 | 歩道に重ねる way-object。車道側の縁に立つ木（イチョウ・モミジバフウ・ハナミズキ。夏の姿）。`back`・`front`、木だけと生け垣つき（#825） | `ami_sidewalk_tree_<種>[_hedge]_<版>` |
| 歩道の街灯 | 歩道に重ねる way-object。車道側の縁に立つ低い灯（`back`・`front`）と、マスの真ん中に立つ広場の 3 灯（`center`）。夜は足元に光だまり。`_road` は道路の属性の歩道に重ねる版（#1182） | `ami_sidewalk_light_<版>[_road]` |
| 石灯籠・行灯の街灯 | 歩道に重ねる way-object。参道・温泉街向けの低い灯。夜は火口や紙が灯る（#1506） | `ami_sidewalk_lantern_kasuga_<版>`・`ami_sidewalk_light_andon_<版>` |
| 築地塀・板塀 | 歩道に重ねる way-object。寺社の境内の塀（`back`・`front`。#1715） | `ami_wall_sidewalk_tsuiji_<版>`・`ami_wall_sidewalk_itabei_<版>` |
| 築地塀に合わせた門 | 歩道に置く標識。升の 1 つの辺に、二層の楼門と脇の塀が立つ。置いた所をもう一度押すと反対の辺へ移る。道が東西か南北かで立つ辺の組が決まる（#1822・#1859） | `ami_sign_gate_romon` |
| 石の欄干・丸太の柵 | 歩道に重ねる way-object。川沿い・参道・山側の道向けの柵。石の欄干には行灯つきの版がある（#1507） | `ami_wall_sidewalk_stone_<版>`・`ami_wall_sidewalk_log_<版>`・`ami_wall_sidewalk_stone_andon_<版>` |
| 祭りの提灯の列 | 歩道に重ねる way-object。参道や広場の縁に立つ、低い柱と赤白の提灯の綱（#2282） | `ami_wall_sidewalk_chochin_<版>` |
| 祭りののぼり旗 | 歩道に置く標識。直線の道の両側に 1 本ずつ立つ赤と白の旗（#2284） | `ami_sign_nobori` |
| 中央分離帯の植栽 | 道路に重ねる way-object。分離帯の位置に低い生け垣と街路樹（#693） | `ami_wall_road_<版>_planter` |
| 6 車線の分離帯の植栽 | 道路に重ねる way-object。6 車線の真ん中の列の分離帯に、低い生け垣だけか、生け垣と丸い広葉樹（#1091） | `ami_wall_road_median_hedge`・`ami_wall_road_median_planter` |
| 中央分離帯の街灯 | 道路に重ねる way-object。4 車線の分離帯・分離帯の植栽と、6 車線の生け垣に、2 灯の街灯と夜の光だまりを重ねた版。2 マスに 1 本になるよう、街灯の無い物と交互に置く（#1143） | `ami_wall_road_<版>_divider_light`・`ami_wall_road_<版>_planter_light`・`ami_wall_road_median_hedge_light` |
| 電柱 | 歩道に重ねる way-object。タイルのわきに立てる電柱だけと、柵の版ごとの柵つき（#120） | `ami_sidewalk_pole_<版>`・`ami_wall_sidewalk_<版>_pole` |
| 道路の電柱 | 道路に重ねる way-object。道路の片側の電柱と電線（飾り。電化はしない。#662） | `ami_road_pole_<版>` |
| 踏切 | 線路 4 種 × 道路 4 種の 16 個の crossing（#111。幹線道路は #257）、里道・土の道の 8 個（#1331）、歩道の歩行者専用の 4 個（#1373） | `ami_crossing_<線路>_<道路>`・`ami_crossing_<線路>_road_sidewalk` |
| 運河 | 地面より低い水面とコンクリートの護岸の水路（waytype `water`）。運河の船庫は別の building（#161・#1138） | `ami_canal_scenic`・`ami_canal_depot` |
| 水路の踏切 | 線路 4 種・道路 3 種 × 運河の 7 個の crossing（#117・#1056） | `ami_crossing_<線路\|道路>_canal` |
| 暗渠の踏切 | 線路 4 種・道路 7 種 × 細い用水路の 11 個の crossing（#1802） | `ami_crossing_<線路\|道路>_ditch` |
| 水路の踏切の写し | 暗渠が既存の水の道の踏切を置き換えないための写し。速さ 60 の 3 個と、速さ 62 の 7 個（#1802） | `ami_crossing_road_<道路>_canal`・`ami_crossing_<線路\|道路>_canal_fast` |
| 狭軌の水路の踏切 | 狭軌 2 種 × 運河・速さ 62 の写し・用水路の暗渠・歩道の 8 個（#1952） | `ami_crossing_narrow_<wood\|ballast>_<canal\|canal_fast\|ditch\|water_sidewalk>` |
| 狭軌の踏切 | 狭軌 2 種 × 道路 4 種・里道 2 種・歩道・線路 4 種の 22 個の crossing（#663・#1348・#1373） | `ami_crossing_narrow_<wood\|ballast>_<道路\|線路>` |

景観（盛土・道路標識・信号機・斜張橋に見せる飾り・空港の道と駐機場・格納庫・地方空港の建物・料金所）は付属と分けて `ami_scenery.pak` に入れる（ADR 0008）。

橋脚の waytype は #18 で `tram_track` に決めた（[「高架と橋脚の作り」](docs/objects/rail.md)。iss と同じ）。歩道の waytype は #24 で iss と同じ `water` に決めた（2026-11-20、ユーザーの決定。[「歩道の作り」](docs/objects/roadside.md)）。

### 物ごとの作り

物ごとの作り（形・寸法・材質・セル・dat の値の決め方・汚しと精細化・見本と確かめたこと）は、物の種類ごとの文書に分けた（#304）。ほかの文書やコードの注記は、節を `docs/objects/<文書>.md` の「節の名前」の形で直接指す（README を経由しない。#350）。

| 文書 | 中身 |
|---|---|
| [rail.md](docs/objects/rail.md) | 線路 5 種と旧描画位置の線路、手本、壁・架線・高架と橋脚・橋とトンネル、分岐の追加画像 |
| [road.md](docs/objects/road.md) | 道路、分岐・十字・T字の絵、道路の壁・高架・橋脚・橋・トンネル、道路の ex 画像 |
| [airport.md](docs/objects/airport.md) | 空港の道（大型の誘導路・誘導路の路肩・曲がりの外側の路肩の端・斜めの誘導路の路肩と路肩の端・エプロン 2 種・滑走路と路肩 4 種・滑走路の端の建物 2 種）と大型の駐機場・3×3 の格納庫、地方空港の建物（ターミナル・管制塔・搭乗待合と固定橋）。pak256 の大型空港が元 |
| [tollgate.md](docs/objects/tollgate.md) | 料金所（有人・ETC 専用 × 出入口 1 車線ずつ・同じ向きの 2 車線・その逆向き。道路の停留所の作り。ADR 0026） |
| [rotary-stop.md](docs/objects/rotary-stop.md) | 駅前ロータリーの停留所（停車枠の絵だけ。曲がりにも建つ 48 配置） |
| [shelter-stop.md](docs/objects/shelter-stop.md) | 屋根つきのバス停・タクシー乗り場（片側だけの屋根と標柱） |
| [viaduct.md](docs/objects/viaduct.md) | 高架下の店・改札口・駐輪場 |
| [riverbed.md](docs/objects/riverbed.md) | 河原の葦原・丸石の河原・草むら |
| [parking.md](docs/objects/parking.md) | 送迎の駐車場・タクシー待機場・立体駐車場・大型車の駐車場 |
| [greenery.md](docs/objects/greenery.md) | 草花の植え込み・低木の寄せ植え・木立・杉林・ベンチを囲む大きな木・児童遊園 |
| [rest-area.md](docs/objects/rest-area.md) | 高速道路の休憩所の建物 |
| [gas-station.md](docs/objects/gas-station.md) | 給油所 |
| [koban.md](docs/objects/koban.md) | 昭和の交番 |
| [festival-yagura.md](docs/objects/festival-yagura.md) | 盆踊りのやぐら |
| [dam.md](docs/objects/dam.md) | ダムの堤体 |
| [fire-tower.md](docs/objects/fire-tower.md) | 火の見やぐら |
| [garbage-station.md](docs/objects/garbage-station.md) | ごみの集積所 |
| [festival-stall.md](docs/objects/festival-stall.md) | 縁日の屋台 |
| [fire-brigade-post.md](docs/objects/fire-brigade-post.md) | 消防団の詰所 |
| [hydro-powerhouse.md](docs/objects/hydro-powerhouse.md) | 水力発電所の建屋 |
| [ryokan.md](docs/objects/ryokan.md) | 和風の旅館 |
| [shrine.md](docs/objects/shrine.md) | 山の小さな神社の社殿と手水舎 |
| [paddy.md](docs/objects/paddy.md) | 季節で替わる田んぼとはさ掛け |
| [field.md](docs/objects/field.md) | 季節で替わる畑と茶畑 |
| [temple.md](docs/objects/temple.md) | 町の寺の本堂と鐘楼 |
| [machiya.md](docs/objects/machiya.md) | 町家と茶屋・土産物屋 |
| [dozo.md](docs/objects/dozo.md) | 土蔵 |
| [slope-house.md](docs/objects/slope-house.md) | 坂の宅地の掘り込み車庫と玄関階段 |
| [farmhouse.md](docs/objects/farmhouse.md) | 農家の母屋 |
| [onsen.md](docs/objects/onsen.md) | 足湯・源泉のやぐら・湯けむり |
| [onsen-bridge.md](docs/objects/onsen-bridge.md) | 温泉街の橋（朱塗りの反り橋・木の小橋） |
| [market.md](docs/objects/market.md) | 漁港の荷さばき場 |
| [quay.md](docs/objects/quay.md) | 岸壁の護岸と明るいコンクリートの舗装、胸壁つきの岸壁と灯台 |
| [fishing.md](docs/objects/fishing.md) | 漁港の飾り |
| [suspension-bridge.md](docs/objects/suspension-bridge.md) | 歩行者の吊り橋（木の主塔） |
| [sidewalk-stairs-bridge.md](docs/objects/sidewalk-stairs-bridge.md) | 歩道橋（階段） |
| [power.md](docs/objects/power.md) | 高圧の送電線、見た目だけの変電設備 |
| [ropeway.md](docs/objects/ropeway.md) | 斜面を登るロープウェイ |
| [guideway.md](docs/objects/guideway.md) | 1 マス複線の新交通 |
| [roadside.md](docs/objects/roadside.md) | 歩道とその種類・柵、盛土、道路標識、横断歩道の標識、信号機、電柱、中央分離帯、斜張橋に見せる飾り、歩行者デッキのエレベーター、歩道・広場の小物、丹頂形の電話ボックス、参道の鳥居 |
| [marking.md](docs/objects/marking.md) | 路面表示、高速道路の分岐・合流の路面表示、路面の色と黄色の中央線、路面表示の汚し |
| [crossing.md](docs/objects/crossing.md) | 踏切、水路の踏切、狭軌の踏切 |
| [monorail.md](docs/objects/monorail.md) | 跨座式・懸垂式のモノレールと、その電化 |
| [maglev.md](docs/objects/maglev.md) | リニア（超電導・常電導・チューブ式）とガイド・チューブ |
| [narrow.md](docs/objects/narrow.md) | 狭軌（30・60）とそのトンネル |
| [canal.md](docs/objects/canal.md) | 運河、景観の運河、運河の汚しと景観の運河の斜め・行き止まり（`ami_canal` は配らない。#680） |
| [snow-fence.md](docs/objects/snow-fence.md) | 道路・線路の隣の升に引く防雪柵 |
| [ball-net.md](docs/objects/ball-net.md) | 運動場の縁に引く防球ネット |
| [snow-pole.md](docs/objects/snow-pole.md) | 道路に重ねるスノーポール |
| [snow-country-items.md](docs/objects/snow-country-items.md) | 裏庭に置く雪囲いと、道端の雪の山 |
| [ditch.md](docs/objects/ditch.md) | 細い用水路の way と、道・線路の下をくぐる暗渠の踏切 |
| [ravine.md](docs/objects/ravine.md) | 谷川（滝・段の滝）の way と岩壁・岩場 |
| [depot.md](docs/objects/depot.md) | 車庫、操車場、転車台・遷車台 |
| [platform.md](docs/objects/platform.md) | プラットホーム（OTRP の斜め・坂に建つ 112 配置） |
| [station.md](docs/objects/station.md) | 駅の上屋・駅舎・跨線橋（上屋つきのホームは斜め・坂にも建つ）・都市の駅の建物 |
| [icons.md](docs/objects/icons.md) | アイコン・カーソル、リリース用のサムネイル |

### 範囲に入れないもの

- 車庫（#112）・操車場（#115）・プラットホーム（#691）・料金所・滑走路の端の建物・大型の駐機場と 3×3 の格納庫（[ADR 0032](../../docs/adr/0032-ami-include-airport-stand-and-hangar.md)）・地方空港の建物（#1692・[ADR 0060](../../docs/adr/0060-ami-include-airport-buildings.md)）・道路の停車枠と屋根つきの停留所（#1181・#1454・ADR 0035）・盛土の建物と高架下の建物（#1183・ADR 0036）・歩行者デッキのエレベーター（#1453・ADR 0046）・上屋つきのホームと木造の駅舎と跨線橋の 1 組（#1330・[ADR 0038](../../docs/adr/0038-ami-include-station-buildings.md)）・都市の駅の建物 6 物（#1455・#1467・[ADR 0045](../../docs/adr/0045-ami-include-city-station-buildings.md)・[ADR 0052](../../docs/adr/0052-ami-include-large-station-buildings.md)）・河原の建物（#1332・ADR 0039）・公園の植え込みと木立（#1461・#1462・ADR 0049）・町の公園の物（#2063・ADR 0073）以外の建物（blender-poc の料金所 `bpoc_tollbooth` は移さない）
- 変電所の機能を持つ物（送電線と飾りの変電設備は範囲に入れる。#1523・[ADR 0055](../../docs/adr/0055-ami-include-power-lines.md)）

## 対象

- Simutrans 本家 125.0.1 と OTRP（pak128）。OTRP だけの絵（分岐の絵・近い斜め・分岐の追加画像）は本家では使われないだけで、本家用の pak は分けない（ベータで決めた。2026-11-21、ユーザーの決定）。例外として、プラットホーム `ami_rail_platform`・`ami_tram_platform`・`ami_tram_platform_curve` は OTRP 専用で、本家では駅のメニューに出ない（2026-12-20、ユーザーの決定。#908）。1 マス複線の線路 `ami_rail_ballast_double` も、車両の寄せを使うので OTRP 専用（2026-12-22、ユーザーの決定。#1103）。駅前ロータリーの停留所 `ami_stop_rotary_*` も、48 配置なので OTRP 専用（#1181）
- 画像は 256px セル（`pak256` で切り出し、ゲームは pak128）

## 遊ぶ人向けの文書の置き場

遊ぶ人向けの文書には、遊ぶ人に要ることだけを今の版の仕様で書く。issue・ADR の番号、内部の名前、作りの理由、確かめ方は書かない（#1100）。

| 書くこと | 置き場所 |
|---|---|
| 導入、前の版からの入れ替え、pak の中身、道具の場所、zip だけで要る建て方 | [release/readme.txt](release/readme.txt)（旧描画位置の zip は [release/readme_old.txt](release/readme_old.txt)） |
| 敷き方と置ける形の詳しい説明、版ごとの変更の一覧 | [docs/player-guide.md](docs/player-guide.md) |
| 直さない見た目と制限 | [docs/v1-known-limitations.md](docs/v1-known-limitations.md) |
| リリースの説明（版ごとに書く） | [docs/release-notes-template.md](docs/release-notes-template.md) から |

この README は開発する人向け。

### 版の変更の行（`changes/`）

遊ぶ人に見える変更を入れる PR は、player-guide.md の「変更履歴」を直に書き換えず、`changes/<入れる版>-<issue の番号>.md` を足す（例 `changes/v1.15-1414.md`。#1406。同じ所に行を足す PR どうしがぶつからないように）。中身は版の下に並ぶ行だけ:

```md
- 盛土の法面の網目をそろえた（[盛土](../docs/player-guide.md#盛土)）
  - 続きや内訳は字下げする
```

敷き方の頁の本文に新しい物の節や行を足すときは、まだ公開していない版の物だと分かるように、節の先頭に「**v<番号> から**（v<番号> までの版にはありません）。」、行の途中に足すなら「（v<番号> から）」と書く（頁は main が読まれ、公開済みの版の利用者も開くため。見出しは変えない。#1579）。敷き方の頁の見出しへのリンクは上の形で書く（まとめるときに `#盛土` へ直る）。断りの抜けは `pack/new_marks.py` で一覧にできる（下の「版の配り方」）。入れる版が変わったら、ファイルの名前を変える。版のタグを付ける前に `python -X utf8 pack/changelog.py --version v<番号>`で player-guide.md にまとめ（版の節の日付は今日。公開する日が違えば `--date`）、消えたファイルと一緒にコミットする。その版か前の版のファイルが残ったタグは、CI が止める。

公開の説明の下書きは、同じ行から素を出す（#2157。アドオンのディレクトリで流す。まとめると行のファイルが消えるので、まとめる前に使う）。

```sh
python -X utf8 pack/changelog.py --version v<番号> --draft > work/release-notes-seed.md
python -X utf8 pack/changelog.py --version v<番号> --missing <下書き>
```

- `--draft` は、行を「増えた物（置き場所が空の表）・見た目が変わる所・直し・手引きだけ」に分け、敷き方の頁へのリンクを版のタグの URL にして出す。分け方は言葉からの当て推量なので直し、題材の見出し（例: 工事中の景観）と置き場所は人が書く。
- 各行の後ろの `<!-- v1.23-2092.1 -->` は行の名前（ファイル名と、その中の何件目か）。GitHub の説明に貼っても見えないので、書き直しても残す。いくつかの行を 1 つの文にまとめたら、コメントを並べる。
- `--missing` は、渡したファイルのどこにも行の名前が無い行を挙げて、失敗で終わる。中身が載っているかは見ないので、名前を足すのは中身を書いてから。締めでは、下書きに流して 0 件を確かめる。後の PR が同じファイルの末尾に足した行も、新しい名前として挙がる。行の名前は何件目かなので、行は末尾に足す（途中に足したり消したりすると、挙がる行がずれる）。行を書き換えただけでは挙がらない。
- v1.23 の下書きには行の名前が無いので、載っている行は [release-notes-covered.md](docs/2062_v123/release-notes-covered.md) に並べた。下書きと 2 つ渡して流す。

## 配った名前と形の一覧

物の名前が変わる・消えると、前の版の保存データからその物が失われる。[checks/released_names.tsv](checks/released_names.tsv) は配った版（ベータを含む）にあった物の名前の一覧で、`check.sh` と CI の `checks/check_released_names.py` が、一覧の名前が黙って消えたら止める（[#1829](https://github.com/128na/simutrans-addon-dev/issues/1829)）。名前が同じでも、建物の寸法の変更、建物の向きの数の減少、道の種類（waytype・system_type など）の変更は止める（[#1844](https://github.com/128na/simutrans-addon-dev/issues/1844)。道の最高速度の変更は知らせるだけ。向きの並べ替わりや見た目の変更は分からない）。

- 落ちたら、`blender/landmark_names.py`（`compat.tab` の元）の `OTHER_RENAMES` に読み替えを足す（名所の建物の改名は、下の「名所の建物の名前」の表）。読み替えずに消してよい物は、一覧の「替わる物」に `無し`、「理由」に issue か ADR の番号を書く（欄はタブ区切り）。
- 寸法・向きの数・道の種類をわざと変えるときは、[checks/shape_changes.tsv](checks/shape_changes.tsv) に 1 行足す（落ちたときに、足す行が出る。理由に issue か ADR の番号）。
- 版を出すときは、タグを付ける前にアドオンのディレクトリで `git fetch --tags` の後に `python -X utf8 checks/check_released_names.py --update --next v<番号>` を流し、一覧をコミットする（`gh` のサインインが要る。版のタグから前の 5 欄と「形」の欄を作り直し、手元の dat を次の版として足す。行は消えない。前の版の形と違って shape_changes.tsv に無い変更があれば、書かずに止まる）。区分（正式版かプレリリースか）は流した時点の GitHub のリリースの印なので、後で正式版にした版は次に流したときに直る。流し忘れたタグは、下書きを作る workflow が組む前に止める（`--require-listed`）。

## 遊ぶ人向けの敷き方

遊ぶ人向けの敷き方と版ごとの変更は [docs/player-guide.md](docs/player-guide.md)。配った zip の readme がこの見出しを指しているので、見出しは残す。敷き方を直すときは、この節ではなく移した先を直す。

次は、遊ぶ人向けの頁に書かない作りの決まり。

- 斜めに並べたときの隙間（#566。2026-12-09、ユーザーの決定「直さず閉じる」）: 鉄道の基盤の版の斜めは、板を近い斜めの真ん中（中心線から約 1/2 タイル）で止める。center を全面にする試作は、1 本置きの端がギザギザになり、1 タイル間隔の近い斜めでレールが隠れるので採らなかった
- 盛土は `monorail_track` の高架（`system_type=1`。#565）。作りは[「盛土の作り」](docs/objects/roadside.md)
- 路面表示のアイコンの左上の字の元は `tools/blender/marking_kinds.py` の `KINDS` の `label`（[アイコンの規格](docs/objects/icons.md)）
- 置き方の画像は `release/guide/`。図を足すときは、撮る台本（敷く物と撮る場所）も一緒に入れる（同じ図を撮り直せるようにする。#1965）。撮り直しは、図の名前（ファイル名から `.png` を除いた物）を並べて `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/guide.sh <名前>...`（名前が無ければ、下の「ほか」を除く全部）。
  - 手順の図（交差点・路面表示・高架下の `viaduct` など）: 敷き方と撮る場所は `ingame/guide.py`。
  - 場面の図: 見本の台本・撮る場所・月・拡大率・切り出す枠・名札は `ingame/guide_scene.py`（#1965）。同じ場面の図は 1 回の起動で続けて撮る。

    | 図 | 見本の台本（`ingame/`） |
    |---|---|
    | `onsen`（温泉街と参道の完成の例） | `mountain_resort_sample.nut` |
    | `field` | `field_sample.nut` |
    | `dozo` | `dozo_sample.nut` |
    | `slope_house` | `slope_house_sample.nut` |
    | `farmhouse` | `farmhouse_sample.nut` |
    | `paddy`（春・夏・秋・冬・雪） | `countryside_sample.nut` |
    | `paddy_hasa` | `paddy_hasa_sample.nut` |
    | `cedar`・`cedar_snow` | `cedar_sample.nut` |
    | `side_bridge_ew` | `side_bridge_sample.nut` |

  - ほか: `first.png` は `ingame/first_guide.sh`。`side_bridge.png` は `ingame/side_bridge_sample.nut` を敷いて撮り、切り出して名札を付けた物。`octagon.png`（大型空港の八角形の搭乗棟）は `ingame/airport_octagon_sample.nut` を敷いて撮り、切り出した物（手順はそのファイルの先頭）。
  - 場面の図の切り出す枠は画面の画素で持つので、見本の台本の置き場所を変えたら、撮った図を開いて名札の指す先と画面の端を見る。ほかの場面の図は同じコマンドで撮り直すと画素まで同じになるが、`onsen` は撮るたびに、列車とバスの位置・湯けむり・pak128 の木の形が変わる（起動ごとに決まり直す。2026-12-31 に 2 回撮って確かめた）。
- 置く部品が多い景観は、1 クリックで置くスクリプトツール（OTRP v64 以降。#803）を同梱している（zip の `pak128/tool/ami_place_*/`。ゲームの「特殊ツール → スクリプトツールを読み込む」で選ぶ）。何も置かず、架線など・停留所・標識の絞り込める窓を開くだけの `ami_open_windows`（#1851。元は `script_tools/windows.nut`）も同じ場所に入る。ラウンドアバウト・十字・T 字路（2・4・6 車線）・高速道路の分岐と合流・左折バイパスは、`ami_place_auto`（#819・#918）だけが置く（引いてある道路の形を読んで、合う路面表示（`ami_mark_*`）だけを置く。道路は敷かない。景観ごとの単体のツール（`ami_place_x4` など）は #918 で配布から外した。基準として `build_tools.py --all` で作れる）。斜張橋は、何も無い地面から、高架の本線・地形の上げ下げまで含めて置く（橋の下の橋脚は敷かない。#1907）。置く前に、範囲の地面が平らな空き地かを調べ、合わなければ何も置かずに理由を返す。路面表示は手本の見本（`ingame/*_sample.nut`）と同じで、`script_tools/verify.py`・`verify_auto*.py` がゲームで突き合わせる。元は `script_tools/`（`python -X utf8 script_tools/build_tools.py` で `work/script_tools/` に作る。`release.py` が zip に入れる。`pack/build.py` は同じ物を `dist/tool/` にも作り、main と PR の CI の成果物 `ami-pak` に入る。`release.py --check-tools` が zip の分と照らす。#1923）。`ami_place_auto` は、引いてある地面の道路（十字・T 字路・ラウンドアバウト・高速道路の分岐・合流・左折バイパス付きの 4 車線・6 車線の十字。バイパスは、十字の角の斜めの階段の道路を先に引いておく。k=1 は階段が角の 1 タイル、k=2 は 3 タイル。`verify_auto_bp.py` が `ingame/left_turn_diag_sample.nut`・`left_turn_diag6_sample.nut` と突き合わせる）の形を検知して、合う路面表示だけを置く（道路は敷かない。置ける組と制限は下の「[ami_place_auto の置ける形と制限](#ami_place_auto-の置ける形と制限)」。2x3/3x2 の十字は、ユーザーが手で組んだ表示を手本に、既存の部品だけで置く。1x3/3x1 の十字と T 字路（2 車線と 6 車線。#823）は手本が無く、2x3 と同じ向きの決め方で、既存の部品（junction2・junction6_*・lane6_* の T 字路の役割）だけを組み合わせて置く（中心の真ん中のタイルにも表示を置く。#832: 十字は路面と ◇、6 車線の通りの T 字は路面だけ、2 車線の通りの T 字は閉じた側ごとの部品 `junction6_cl_*`。置いた並びが向きを回しても同じになることは `script_tools/verify_auto_1x3.py` が見る。見た目はユーザーが確かめる）。高速道路の分岐・合流は地上と高架の両方で、本線の両側に枝があってもよい（#1165。Shift は枝が 1 車線の道路の表示。地上だけ。#1093）。検知できないときは、置かずに理由と座標を返す）。元は `script_tools/auto.nut`・`auto_rules.py` と、交差点・分岐を探す共通部分の `junction.nut`。交差点の信号機は別のツール `ami_place_signal`（#1171。元は `signal.nut`、ゲームの確かめは `verify_signal.py`）。`verify_auto.py`・`verify_auto_dm.py`・`verify_auto_user.py`（ユーザーが引いた短い腕の道路）が手本の見本と突き合わせる。`verify_auto_ring.py` は、輪と十字が近くに並ぶ配置と、高架の下の地面の道路を数えないことを見る。大型の誘導路と滑走路の路肩を敷くツール `ami_place_taxiway_shoulder`（#1899・#1925。元は `shoulder.nut`、ゲームの確かめは `verify_taxiway.py`。[作り](docs/objects/airport.md#路肩を敷くツール1899)）。使い方は配る zip の readme の「1 クリックで置くスクリプトツール」

### ami_place_auto の置ける形と制限

遊ぶ人向けの条件は [docs/player-guide.md の同じ見出し](docs/player-guide.md#ami_place_auto-の置ける形と制限)（配った zip の readme がこの見出しを指しているので、見出しは残す）。

- 道路の形を調べる作りは表の添字で引き、スクリプトの命令の数を抑えている（#1084）。形ごとの命令の数は `script_tools/verify_auto_ops.py` が検査する
- 調べる範囲（クリックの近く・分岐と合流の距離・道路をたどる距離）を変えたら、移した先の数字も直す（元は `script_tools/junction.nut`・`auto.nut`・`auto_rules.py`。#1043・#1044）

## ライセンス

CC BY 4.0。

`docs/curve_study_*.png`（#88 の比べ）には、iss（作者 128na、`128na/iss`、CC BY 4.0）のシートのセルとゲームの画面を、AMI と並べるために切り出して含む。

## 必要なもの

- Blender 4.5 LTS（同梱の Python は 3.11。Blender が読むスクリプトは 3.11 で読める書き方にする。3.12 からの構文は `ruff.toml` の `target-version` で CI が落とす。2026-12-27、#1653）。描画の道具は、環境変数 `SHEET_BLENDER`（`blender.exe` の場所）、無ければ `PATH` の `blender` を使う（`render_parallel.py` は `--blender` でも渡せる）。どちらも無ければ止まる。ユーザーの環境変数への設定は、PowerShell で 1 回次を流し、ターミナルやアプリを開き直す（下の PowerShell の例の `$env:SHEET_BLENDER` もこれ）:

  ```powershell
  [Environment]::SetEnvironmentVariable("SHEET_BLENDER", "<blender.exe の場所>", "User")
  ```
- makeobj（`PATH` にある）

## フォルダの構成

| 場所 | 中身 |
|---|---|
| `check.sh` | 検査の入口（CI と手元） |
| `setup-cloud.sh` | クラウドの Claude Code で、`check.sh` が使う道具を前もって入れる（「クラウドの Claude Code での検査」） |
| `setup-cloud-game.sh` | Linux（クラウドの Claude Code・CI）で、ゲームの画面を撮る物と、配る前の検査の物（`--check`）を用意する（「クラウドの Claude Code でゲームの画面を撮る」） |
| `setup-cloud-render.sh` | クラウドの Claude Code で、案の見本を描く物を入れる（「クラウドの Claude Code での描画」） |
| `checks/` | `check.sh` が回す検査の `check_*.py` と控え `check_cells.allow.txt`・のっぺりした面の一覧 `check_flat.txt`（[物差し](../../docs/reference/pak-image-color.md#広い面の濃淡の物差し)）、手で流す重ねの総当たり `sweep_overlay.py`（「重ねの総当たり」）と、多マスの建物を 1 棟に合成する `compose_building.py`（「多マスの建物の合成」） |
| `pack/` | pak を組んで配る道具（`build.py`・`release.py`・`lineup.py`・一覧のページを作る `lineup_page.py`・`ex_graft.py`・`dat_diff.py`） |
| `blender/` | 本番の描画と dat（`render.py`・`ami_dat.py`・`catalog.py`・`icons.py` と、dat の読み `check_lib.py`） |
| `blender/refine/` | 試しの描画（精細化のラウンド `round.py`・`round_*.py`・観点 × 案の `leaves.py`・`combine.py` と、見比べの `calib.py`・`surface_calib.py`） |
| `ingame/` | ゲームで敷いて撮る道具（`shoot.py` も） |
| `script_tools/` | 景観を 1 クリックで置くスクリプトツール（#803）の元（`lib.nut`・`scenes/`）と、`tool.nut`・`description.tab` を作る `build_tools.py`、手本の見本と同じ結果になるかをゲームで確かめる `verify.py`、交差点・分岐を探す `junction.nut`、交差点の信号機を置く `signal.nut` と `verify_signal.py`、道路用の歩道を車道・高架の本線と数えないことを見る `verify_sidewalk.py`（#1201）、道路の形から合う景観を選ぶ `auto.nut`・`auto_rules.py` とその検証 `verify_auto.py`・`verify_auto_1x3.py`・`verify_auto_dm.py`・`verify_auto_dm_route.py`（高速道路の分岐・合流を路線の中で。#1044）・`verify_auto_dm_both.py`（本線の両側に枝がある形と、高架の片側だけ。#1165）・`verify_auto_user.py`・`verify_auto_combos.py`・`verify_auto_bp.py`・`verify_auto_ring.py`（何も敷かないゲームを起動する空の `empty.nut` も使う）・`verify_auto_steps.py`（置かない所の段差で止まらず、置く所の段差・傾きでは断る。#1084）・`verify_auto_ops.py`（形ごとのスクリプトの命令の数を検査する。#1084）・`shoulder.nut`（大型の誘導路の路肩を敷く。#1899）と `verify_taxiway.py` |
| `src/` | dat とシート（シートを自分で切り出すときは、[セル・季節の番号・雪の行の読み方](../../tools/README.md#シートのセルと雪の行絵を自分で切り出すとき)を先に読む） |
| `release/` | 配る zip に入れる文書と名前の訳 |
| `rounds/` | 記録として残すラウンドの pak（今あるのは `ami_surface_calib.pak` だけ。ほかの記録の pak は #653 で消し、`34189c81` の `addons/ami/rounds/` にある） |
| `tests/`・`docs/` | テストと文書 |

スクリプトは、どのフォルダの物もアドオンのディレクトリから `python -X utf8 pack/build.py` のように呼ぶ。

## ビルド

アドオンのディレクトリ（`addons/ami/`）で、描画の道具は `tools/` にある（[tools/README.md](../../tools/README.md)）。

```powershell
python -X utf8 blender/ami_dat.py                                              # dat を src/ へ
& $env:SHEET_BLENDER -b --factory-startup --python-exit-code 1 --python blender/render.py   # シートを src/ へ（対象を絞るなら末尾に -- ami_rail_ballast）
python -X utf8 pack/build.py                                                        # makeobj で dist/ へ
```

- `render.py` の `--` の後に置けるのは対象の名前だけで、ほかの指定は環境変数で渡す。`--` を付けなければ全部を描き、後が空・名前でない引数・知らない名前は何も描かずに 0 以外で止まる（#573）。比べの道具（`sheet_diff.py`・`ingame_diff.py`・`shift_diff.py`）も、比べる画像が無い・比べた数が 0 のときは 0 以外で止まる。まとめて比べるスクリプトを書くときは、終了コードを見て、比べた組の数を出す
- `build.py` は、全部入りのまとめ `dist/ami.pak` と、種類別の `ami_rail.pak`（線路）・`ami_tram.pak`（路面軌道）・`ami_road.pak`（道路と路面表示 `ami_mark_*`・停車枠の停留所 `ami_stop_*`）・`ami_monorail.pak`（モノレール）・`ami_canal.pak`（運河）・`ami_maglev.pak`（リニア）・`ami_narrow.pak`（狭軌）・`ami_power.pak`（送電線と変電設備）・`ami_extra.pak`（付属）・`ami_scenery.pak`（景観）と、旧描画位置の物（#26）だけを集めた `ami_rail_old.pak` を作る。旧の物は `ami.pak` と種類別の pak（旧の `ami_rail_old.pak` 以外）に入らない（`build.py` の `belongs`）。dat が無い種類は作らない。makeobj の出力に警告かエラーがあれば止まる。`ami.pak` は makeobj で作らず、種類別の pak の物を dat の順に並べ直してまとめる（makeobj で作るのと同じバイト列。2026-12-24 に 128 と 256 の全 pak の sha256 が前の作り方と同じことを確かめた。どの種類にも入らない dat があるときだけ makeobj で作る。#1278）
- `build.py` は続けて、`src/ex_donors.dat` から提供用の pak（`work/ex/donors.pak`）を作り、各 pak の線路・路面軌道・道路の way と架線つきの壁へ ex 画像を継ぎ足す（[「分岐の追加画像」](docs/objects/rail.md)）。継ぎ足した数を出し、pak ごとに名前で当たる提供用の物が全部写ったことと、継ぎ足した絵（26〜29・31〜34 番が空でなく、通常の T字・十字と違うこと、30・35 番が通常の十字と同じこと）を確かめ、違えば止まる。pak の中の ex 画像の数は `python -X utf8 pack/ex_graft.py --list dist/ami.pak` で見られる
- 物を足した・dat の値を変えたときは、`blender/ami_dat.py` を流してから描く。描画のアイコン・カーソル作り（`icons.py`）は `src/*.dat` を読むので、dat がまだ無い物のアイコンは書かれず、値を変えた物は古い dat の値（最高速度の字など）で書かれる（`blender/icons.py` の `read_dats`、コードの読み、2026-12-30）。
- シートを複数描くときは `python -X utf8 ..\..\tools\blender\render_parallel.py <対象>...`。レイアウト検証用モードは `SHEET_LAYOUT=1`（`work/layout/` に書く）
  - `addons/ami` の直下で呼ぶ（今の場所をアドオンのディレクトリとして使う）。入口（`--entry`。既定 `blender/render.py`）が今の場所に無ければ、何も書かずに 0 以外で止まる（#512）
  - `render.py` に対象を並べて 1 本で順に描かず、`render_parallel.py` で並列に描く。ほかの作業者と同時に描いても、マシン全体で共有する描画の枠（`SHEET_SLOTS`）を取って順番待ちにするので、`--jobs` と `SHEET_SLOTS` は既定のままにする（`SHEET_SLOTS` を変えるときは全員でそろえる）
  - 全対象の名前は `python -X utf8 ..\..\tools\blender\render_parallel.py --list` で取る（描かない。`--shard i/n` を付けるとその組だけ）。`src/*.png` から作らない（壁の `ami_wall_rail_*` の 8 枚は基盤の対象 `ami_rail_*_base_*` が一緒に書くので、対象に渡すと「unknown target」で止まる）。全対象の描画（128）は 20 分台かかる（[2026-12-19 の記録](../../docs/records/2026-12-19_ami-marking-refine-round1.md)で約 25 分、[12-20 の記録](../../docs/records/2026-12-20_ami-embankment-refine-round1.md)で約 22 分。ほかの作業者の描画と重なると、枠の順番待ちでさらに延びる）
  - 全対象は 1 本 15 分以内になるように分けて流し、止まったら同じコマンドに `--skip-existing`（別名 `--resume`）を付けて続ける（描き終えた対象を飛ばす。決まりは [tools/README.md](../../tools/README.md)。#571）
  - 描画以外の道具の所要（2026-12-09、Windows の手元で 1 回ずつ。#571）: `check.sh` 全体 8 分 49 秒（256 の全シートがそろわない手元で、画面を出さない本体の検査と、`CHECK_256_FULL` の全部の検査は飛ばした。そろえると延びる見込みで未測定）、`build.py` 57 秒、`release.py`（zip 作り）2 秒、`round.py 0` 4 秒。測れた範囲では 15 分を超えないので、`check.sh` のステップ指定・途中からの指定は足さない（全部そろえた場合を測って超えたら足す）。`calib.py` は先に `render_parallel.py` の描画が要るので、描画の分を `--shard` で分ける。`check.sh` が 15 分を超えるようになったら、そのとき足す
  - 対象を `--shard i/n` で n 組に分けて流せる（描き比べの組ごとの控えと比べは `tools/blender/render_snapshot.py`。どちらも [tools/README.md](../../tools/README.md)。#571）。描き比べの「前」は、コミット済みの絵（`snapshot-git`）で描かずに済ませられる（#558）
  - `render_parallel.py` は `render.py` を `--own` で描くので、描いたシートの外にあるアイコン・カーソル（トンネルのアイコンなど）は書かない（[アイコン・カーソル](docs/objects/icons.md)）。シートを描き直して前後で比べるときは、描いた後に `icons.py`（全部）を流してから比べる（流さないと、アイコンだけの違いが描画のずれに見える）
  - 描いた後に、基点から画素が変わったシートについて、ゲームの色（8 段きざみ）で横の隣と色が違う画素の割合を「前（元/ゲーム） → 今（元/ゲーム）」で出し、比べる図を `work/game_colors/` に置く。`★平ら` はゲームの色で濃淡がほぼ消えた絵。広い面の粒や濃淡を直すときは、元の PNG でなくこの図と数字で決める（[道具の説明](../../tools/README.md#ゲームの色で確かめるblendergame_colorspy)）
  - `icons.py` は Blender で流す（`& $env:SHEET_BLENDER -b --factory-startup --python-exit-code 1 --python blender/icons.py`）。`python` で流すと `bpy` が無く終了コード 1 で終わり、出力をログに向けていると見落とす。`--python-exit-code 1` を `--python` より前に置かないと、中で例外が出ても Blender の終了コードは 0（後ろに置いても 0。#412）
  - シートの PNG をコミットするときは、`icons.py` が書いたセルの控え `src/<シート>.icon_cells.txt` も一緒にコミットする（#330）。描画（`render.py`）は仮のアイコンと札つきのカーソルを描かず（#753。直線の絵の写しは置く）、`icons.py` がアイコン・カーソルを書いて、書いたセルの sha256 をこの控えに書く（`render.py` は描いたシートの分だけ `icons.py --own` を自分で呼ぶ。ほかのシートにある分は、上のとおり描き終えてから `icons.py` を流す）。`check.sh` の `check_icons.py` が控えと今のシートを比べるので、`icons.py` を流していないセルや、控えをコミットし忘れたシートは落ちる
  - 比べるためだけに描いたときは、比べた後に `git checkout -- addons/ami/src` で戻す
  - 道具が LF で書く文字のファイル（`src*/` の dat と控え、`check_cells.allow.txt`）は、`.gitattributes` が持ち出しも LF にするので、改行だけの「変更あり」は出ない（#385）。この属性が入る前に持ち出した作業ツリーは CRLF のままなので、描き直す前に一度持ち出し直す。リポジトリの根元の Git Bash で次を流す（`addons/ami` に未コミットの変更があると、何も消さずに知らせる）:

    ```bash
    if git diff --quiet HEAD -- addons/ami; then
      P=(':(glob)addons/ami/src*/*.dat' ':(glob)addons/ami/src*/*.txt' addons/ami/checks/check_cells.allow.txt)
      git ls-files -z -- "${P[@]}" | xargs -0 rm && git checkout -- "${P[@]}"
    else
      echo "addons/ami に未コミットの変更がある。コミットしてから流す"
    fi
    ```
- `build.py`・`blender/ami_dat.py`・`check.sh` は、1 つの作業ツリーの中で同時に 1 つしか動かない（`blender/src_lock.py` のロック。`work/src.lock`。#326）。先に動いている物があれば、その持ち主を 1 行出して終わるまで待つ（上限は環境変数 `SRC_LOCK_WAIT` の秒数。既定 1800。超えたら止まる）。ロックは OS のファイルロックなので、強制終了しても残らない。`check.sh` が中で呼ぶ `ami_dat.py`・`build.py` は取り直さない。シートの描画（`render.py`・`render_parallel.py`・`icons.py`）はロックを取らない
  - `check.sh` は dat の書き忘れを、`src/` の dat を消さずに、`ami_dat.py --out <一時のフォルダ>` の出力と比べて見る（`blender/dat_check.py`）
  - push の前は、リポジトリの直下で `python -X utf8 tools/ci/pick_tests.py` を流す（#1656）。`origin/main` との差分（未コミットも）から、関わる `tests/`・`tools/ci` のテストと検査を選んで並べて流し、1 つでも落ちたら終了コードが 0 でない。選んだ物と理由だけを見るのは `--list`、差分の代わりにファイルを名指すのは `--files`。「テストにも検査にも当たらないファイル」に出た物は手で確かめる。長い 10 本（`test_worn_road.py`・`check_wall_foot` など）は、直接の対象かテスト・検査自身を変えたときだけ手元で流し、ほかは「CI で流す: …」と名前を出して PR の CI に任せる（その変更で CI が流れないときは手元で流す。任せずに全部を流すのは `--all`。[#2068](https://github.com/128na/simutrans-addon-dev/issues/2068)）。CI の代わりではない（`dat_linter`・pak 作り・本体での読み込み・`check.sh` に直に書いた sh の検査は流さない）。選び方と、検査を足したときに直す表（`CHECKS`・`TABLE`、長い物の対象の `DIRECT`）は [`pick_tests.py`](../../tools/ci/pick_tests.py) の冒頭。`check.sh` が流す `tools/ci` の unittest は `test_doc_lists.py` だけで、全部は CI の `md-links` の workflow が流す（2026-12-27）
  - `check.sh` の実行中は、`check.sh` を書き換えない（bash は流しながら読むので、書き換えると途中の行がずれる）
  - `check.sh` と `tools/ci` の unittest（`python -m unittest discover -s tools/ci …`）は、並べて流さず順に流す。`tools/ci/test_render_busy.py` と `tests/test_game_remove.py`（`check.sh` が流す）は待ちに秒の上限があり、負荷がかかると落ちることがある（上限は各テストのコードで確かめた。2026-12-27）
  - `check.sh` の出力をファイルに向けるときは、同じ行の後ろに別のコマンドを並べない（`bash check.sh > x.log 2>&1; echo 済` は、検査が失敗しても終了コードが 0 になる）。並べるなら `…; echo "exit=$?" >> x.log` のように終了コードを残す
  - `build.py` も始めに同じ比べをして、dat が今の `ami_dat.py` の出力と違えば、流すコマンドを出して組まずに止まる（`SHEET_LAYOUT=1` は見ない。#952）
- レイアウト検証用モードの pak は `SHEET_LAYOUT=1` で描いた後、`SHEET_LAYOUT=1 python -X utf8 pack/build.py`（`work/layout/dist/` に作る）
- 同じシートの通常の描画とレイアウト検証用の描画を同時に動かさない。セルごとの生の絵（`<シート>_<セル>.png`。置き場は `work/`、`render_parallel.py` の回は `work/c/<対象>/`）の名前が同じで、互いのセルを取り込んだシートができた（2026-11-17）
- `src/`（dat とシート）はコミットする。`dist/` と `work/` はコミットしない
- 配る zip は `python -X utf8 pack/release.py --version <版> --paks <pak>...`（`work/release/ami-<版>.zip`。`--paks` は `dist/` の pak の名前を拡張子なしで並べる）。中身は `pak128/` の pak と、`release/readme.txt`（遊ぶ人向けの説明。`{version}` を版の名前に置き換える）・`release/license.txt`（CC BY 4.0 と帰属）・`ami_lineup.txt`（選んだ pak に入る物の一覧。`lineup.py` が `src/` の dat と `build.py` の `KINDS` から作る。列は名前・日本語の名前（`ja_ami.tab` から。#1047）・種類・最高速度・購入費・維持費・登場年。`python -X utf8 pack/lineup.py --format html` で同じ一覧を HTML でも出せる）・`release/text/` の訳のファイル（`pak128/text/` に入れる。#122）・`release/guide/` の置き方の画像（zip の `guide/`。`first.png`（はじめての敷き方。#1497）の撮り直しは `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/first_guide.sh`。ほかの撮り直しは `ingame/guide.sh`。名前を並べて渡すとその画像だけを撮り直す（例 `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/guide.sh lane4 roundabout`）。#544）。全部入りの `ami` と種類別を同時に選ぶと止まる（同じ物を二重に読む）。readme の元に固定の版名（`v1.0`・`ami-v1.0.zip`・`beta.3` など。本体の版の `v63.3` は版名にしない）が書いてあっても止まる（版ごとの変更は Release の説明に書き、readme には `{version}` だけを書く。`check.sh` も `release.py --check` で `release/readme*.txt` を確かめる。#345）。同じ `--check` は、readme の「動作確認」の「- 確かめた:」の行に、検証に使う本体の版（`ingame/game_lib.sh` の `EXE` の既定の版）が無くても止まる（[#1992](https://github.com/128na/simutrans-addon-dev/issues/1992)。版が替わっても「OTRP v64」のまま配っていた）。`--extract` で `work/release/ami-<版>/` にも展開する
  - **版の配り方**（[#1368](https://github.com/128na/simutrans-addon-dev/issues/1368)）:
    - タグを付ける前（プレリリースの前）に、人が見る 2 つを済ませる（[#1845](https://github.com/128na/simutrans-addon-dev/issues/1845)。どちらも合否の検査ではない）
      - **断りの抜け**: `python -X utf8 pack/new_marks.py --since <公開済みの最後の版>` で、公開済みの版に無い物を「v<番号> から」の断りなしで書いている行を出す。[敷き方の頁](docs/player-guide.md)と[直さない見た目と制限](docs/v1-known-limitations.md)が対象（zip の readme はその版の物なので見ない）。古い物を指している行（`畑` など）も出るので、1 行ずつ読んで直す。置き方が変わっただけで名前が変わらない物、訳の名前を略した書き方、同じ行か、節・上の節の最初の文に別の断りがある所は出ないので、大きく書き足した節は自分で読む
      - **早い時期の物との見比べ**: 足した物を、同じ種類のうちなるべく早い版の物（最初の版は [checks/released_names.tsv](checks/released_names.tsv) の 3 欄目。改名した物は古い名前の行）と並べて、ゲームの画面（等倍）で見る。直前の版の物とだけ比べると、少しずつ進む見た目の変化に気付けない。[ingame/old_new_sample.nut](ingame/old_new_sample.nut) の `ROWS` を書き換え、`pack/build.py` の後に、冒頭の使い方の `ingame/game.sh` で敷いて撮る。建物でない物（線路・道路・車両など）は、その物の見本の台本か、公開ページの景観（`ingame/gallery_shots.sh <テーマ>`）で撮る。相手は大きさと用途の近い物を選ぶ（用途が違うと、細部の少なさが手抜きか用途の違いか分けにくい）。等倍の全景だけで済ませず、物を切り抜いて 3 倍（最近傍）で横に並べる（1 升の建物は画面で 50 px ほど。2026-12-29、v1.21 の 3 組で試した）。見る点は、面の質感・陰影・細部の量、色と明るさ、大きさの感じが古い物から浮いていないか。古い物も同じだけのっぺりしていると差に出ないので、新しい物だけでどう見えるかも見る。気付いた物は、この版で直すか issue にする
    1. `changes/` の行を[まとめて](#版の変更の行changes)、[配った名前と形の一覧](#配った名前と形の一覧)を更新し、配るコミットに版のタグ（`ami-v<番号>`）を付けて push する。`.github/workflows/addon-ami-release.yml` が、主と旧描画位置の zip を組んで照合し、2 つを添えた**下書き**の Release を作る（説明は「【要編集】」と SHA-256 だけ）。組み立てか照合が落ちたときと、同じタグの Release がもうあるときは作らない。ゲームの検査（下の項）が全部合格すると、その検査が作った検証マップの `ami-v<番号>-checkmap.zip`（保存データ・`index.md`・`index.tsv`）も下書きに添える（[#1346](https://github.com/128na/simutrans-addon-dev/issues/1346)）。添わなかったときは、CI の artifact の `ami-game-check` の `v<番号>/checkmap/`、または手元の検査（`--only checkmap`）の `work/release/check/v<番号>/checkmap/` の保存データ（`_map2.sve` などがあれば全部）・`index.md`・`index.tsv` を zip にして `gh release upload ami-v<番号> ami-v<番号>-checkmap.zip` で添える。組み直すときと、下書きを作る途中で落ちて半端な下書きが残ったときは、下書きを手で消してから workflow を流し直す
    2. タグを持ち出した作業ツリーで、下書きの zip を取り、その zip のまま確かめる。取った zip の SHA-256（道具の出力の `[check] SHA-256` の 2 行）が、下書きの説明の値と同じかも見る

       ```bash
       gh release download ami-v<番号> --clobber --dir work/release/ci
       python -X utf8 pack/release_check.py --version v<番号> --prev <前の版> --zips work/release/ci --game-dir <pak_dev> --base-port <ポート> --std-dir <本家 125.0.1 のフォルダ>
       ```

       `--zips` を渡すと自分では組まず、組む段と照合の段は「流していない」になる（照合は CI が済ませている）。ほかが全部合格でも終了コードは 2 なので、段ごとの合否を見る（`--only` も同じ。後ろのコマンドを `&&` でつながない）。同じコミットから手元で組んだ zip は、中のファイルが同じでも SHA-256 が CI の zip と違う（日時などの zip の情報）。比べるときは中のファイルを比べ、説明には CI の zip の値を書く
       - 同じタグの push で、CI もゲームを動かす 5 段を流す（下の「ゲームを動かす検査を CI で流す」）。下書きは CI の検査を待たずにできるので、公開の前に結果を見る。手元と CI の結果が同じだと分かるまで、手元の検査をやめない
    3. 下書きの説明を [ひな形](docs/release-notes-template.md) から書く（SHA-256 は残す）。**公開の前に、主の zip・旧描画位置の `-old.zip`・検証マップの `-checkmap.zip` の 3 つが下書きにそろったのを見る**（検証マップはゲームの検査が全部合格した後にだけ添わるので、抜けやすい）。そろってから公開する。このリポジトリはリリースの改ざん防止（immutable releases）が有効で（2026-12-28 に有効にした。`gh api repos/128na/simutrans-addon-dev/immutable-releases` が `enabled: true`）、**公開した版の zip とタグは変えられない**。zip の中身の直しは、版の番号を上げて出す。説明文の直しと、プレリリース（確認中の版）から正式版への切り替えは公開の後もできる
  - **ゲームを動かす検査を CI で流す**（[#1369](https://github.com/128na/simutrans-addon-dev/issues/1369)。`.github/workflows/addon-ami-game-check.yml`）: `beta`・`beta-old`・`save`・`save-old`・`checkmap` の 5 段を、Linux の OTRP（Xvfb の仮想の画面）で流す
    - 流れるのは、手で押したとき（GitHub の Actions の画面の「Run workflow」に、公開済みの版（例 `v1.10`）を入れる。前の版は、空なら 1 つ前の公開済みの版）と、版のタグを push したとき（組んだ zip で流す）だけ。PR ごと・main への push ごとには流さない
    - 時間は、本体と pak128 のキャッシュが無いときで約 8〜9 分（v1.22、2026-12-31）。キャッシュがあれば用意の 2〜3 分が減る
    - 敷く物と台本はその版のタグの物を使う。Linux で流す道具の無いタグ（v1.11 まで）には、流す道具だけを workflow の版から足す（`release_check.py` と検証マップの敷き方の `checkmap.py`・`checkmap_figures.py`・`checkmap_lay.nut`・`crossing_select.py` も workflow の版になる）。流せるのは `checkmap.sh` がある v1.10 以降
    - 本体と pak128 は `ci.env` の `CHECK_SIM`・`CHECK_PAK128_URL`（pak128 2.10.3）。撮影用の物（2.8.1）とは別。`ci.env` は流すタグの物を読むので、v1.12〜v1.22 のタグは前の本体（`c0e87f6`）で流れる。古い組では、検証マップの日本語の札が化け、駅の見本の列車が出庫できずに `checkmap` が落ちた
    - 本体（`CHECK_SIM`）を上げる前の試し方: 仮の枝の workflow の「道具の版と置き場」の前に、`$AMI/ci.env` の `CHECK_SIM` を書き換える手順を足し、`gh workflow run addon-ami-game-check.yml --ref <仮の枝> -f version=<版>` で公開済みの版を流す（タグの木の `ci.env` が使われ、`setup-cloud-game.sh` は環境変数でなくこのファイルを読む）。今の main の台本も見たいときは、同じ手順で `runner/addons/ami/ingame/` から写す。仮の枝は済んだら消す（2026-12-31、#2057）
    - 結果は artifact の `ami-game-check`（`result.txt`・段のログ・ゲームのログ `<段>.simu/`・検証マップの保存データと一覧）。踏切の `way/ground missing` は合否で数えず、件数だけを結果に出す
    - 手元との比べ: 手元の `work/release/check/<版>/compare/` と artifact の同じフォルダを `diff -r` で比べる（段ごとの合否と敷けた物の数・物の名前ごとの数・`index.tsv`・`missing.tsv`。どちらも同じ順で出る）
    - 手元に残る物: 本家での起動（`std`）、絵の合否、公開
    - Linux の実機で流すとき（`gh release download` が通る所。クラウドの Claude Code では `prepare` の段が通らないので、上の CI で流す。v1.11 までは、タグに道具を足す workflow の手順も要る。リポジトリの直下で用意し、版のタグを持ち出した作業ツリーのアドオンのディレクトリで流す）:

      ```bash
      bash addons/ami/setup-cloud-game.sh --check
      cd addons/ami
      python -X utf8 pack/release_check.py --version v<番号> --prev <前の版> --zips <zip のフォルダ> --base-port 47400 --game-dir ~/.cache/simutrans-addon-dev/cloud-game-check
      ```
  - `addon-ami-release.yml`・`pack/`・`ci.env`・`tools/ci/setup-makeobj.sh` を変える PR では、CI が仮の版の名前（`pr<PR の番号>`）で組んで照合し、zip を artifact（`ami-zip`）に置く。下書きは作らない。手元で同じ段だけを流すのは `python -X utf8 pack/release_check.py --version <版> --pack`
  - **手元で組むときも、組み立てと確かめは 1 本で流す**（#1322。pak を組み、主と旧描画位置の zip を組み、前の版の zip との照合・全部の物の敷き込み・前の版の保存データ・検証マップ（`checkmap`。下の「カタログ」）・本家の起動を順に確かめて、段ごとの合否と SHA-256 を出す）: `python -X utf8 pack/release_check.py --version <版> --prev <前の版> --game-dir <pak_dev> --base-port <ポート> --std-dir <本家 125.0.1 のフォルダ>`。`--std-dir` が無いと本家の起動の段は「流していない」になる。終了コードは 0 が全部合格、1 が不合格あり、2 が流していない段あり。出力と結果は `work/release/check/<版>/`。落ちた段だけを流し直すときは `--only <段>`（段の名前は道具の冒頭）。下の項は、中で流している道具の説明。タグとリリースは作らない。`release_check.py` は環境変数 `EXE` を外して流す（`DROP_ENV`）ので、OTRP v65 の確かめは流れない。v65 は、`ingame/beta_check.sh`（敷けるか）と `ingame/save_compare.sh`（前の版の保存データ）を直に `EXE=sim-WinGDI64-OTRPv65.exe` で流す（呼び方は下の「配る pak の読み込みは」とその後の項）。`save_compare.sh` は `EXE` を渡すと敷く側も開く側も v65 になる。敷く側を v64_3 にするには、敷く行に `EXE=` を書き足した使い捨ての写しを使う（[v1.21 の記録](../../docs/records/2026-12-31_ami-v121-release.md)）
  - 版ごとの変更（増えた物・無くなった物・保存データへの影響）は、`release/readme.txt`・`release/readme_old.txt` に書かず、GitHub のリリースの説明に書く（readme は版をまたいで同じ文にし、版の名前は `{version}` だけで入れる。古い版の変更の節が残ったため。#341）
  - リリースの説明は、[ひな形](docs/release-notes-template.md) から書く
  - 配る形: このリポジトリの GitHub リリースに zip を置く。v1 はプレリリースでない正式版で、版は `v<番号>`（今の正式版はリリースの一覧の Latest。旧描画位置は `v<番号>-old`。`v1.8` は公開していない）、タグは `ami-v<番号>`（[#480](https://github.com/128na/simutrans-addon-dev/issues/480)）。ベータは版が `beta.<n>`、タグが `ami-beta.<n>` のプレリリースだった（[ADR 0007](../../docs/adr/0007-ami-beta-distribution.md)）。入れるのは `build.py` の `KINDS` の種類別の pak（`ami_rail_old` 以外）で、全部入りの `ami.pak` は入れない（同じフォルダに両方を置くと二重に読む）。旧描画位置の `ami_rail_old` は別の zip にする: `python -X utf8 pack/release.py --version <版>-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail`。`--paks` に `KINDS` の pak を並べ忘れると `release.py` が止まる（わざと減らすときは `--omit <pak>...`。旧描画位置だけの zip は見ない。#422）。`release/readme.txt` の「主な中身」の pak の行も `KINDS` と合わないと止まる（`release.py --check`・`check.sh`）。版ごとに流したコマンドと確かめは記録にある（直近は [v1.7](../../docs/records/2026-12-23_ami-v1-7-release.md)）
  - 配る前の照合（[#1193](https://github.com/128na/simutrans-addon-dev/issues/1193)）: zip を組んだときと同じ引数に `--verify` を付けると、zip を作らず、できた zip（`--verify` の後にパスを書けばその zip）の全部のファイルを、`dist/` の pak・元のファイル・作り直した readme や一覧と 1 バイトずつ照らす。足りない・余分・中身違い・壊れた zip は失敗する。`--prev <前の版の zip>` を足すと、足した・無くなった・変わったファイルの名前も出る（前の版の zip は `gh release download ami-v<前の番号> --dir work/release/prev` で取る）。出した版の zip を後から照らすときは、そのタグの版のソースで `build.py` してから流す（v1.7 以前のタグの `release.py` には `--verify` が無いので、`release.py` だけを今の版に差し替える）。リリースの説明などに書く SHA-256 は、CI の下書きにある値か、手元で組んだときは最後に組み直した後の zip の物を使う（`--verify` の最後の行。組み直すと中身が同じでも値が変わる）
- 描く → 組む → 撮るを 1 本で流す（#455）: `python -X utf8 ingame/shoot.py <対象> --game-dir <pak_dev> --base-port <ポート> --nut <見本> --spots <区画>`。ラウンドの試しの鍵は `--family <系統> --round <鍵>`。使い方と手順は `shoot.py` の冒頭。踏切（`--nut ingame/crossing_sample.nut`）は、`--spots`・`--seasons` を渡さなくても `sample_spots.sh` の既定（全 40 区画 × 温暖・降雪。#492）で撮る。並びの値（N・START・SP・VX・VY・ORIGINS）が nut・列車の nut・`crossing_sample.sh`・撮影場所でそろっているかは `check_crossing_sample.py` が見る（`check.sh` で流れる）。絵の更新時刻が描くコード（`tools/blender/`・`blender/` の `*.py`）より古いとき、対象や下の way（`--under`。`ami_mark_*` は既定で `ami_road_general`、`ami_embankment_front`・`ami_embankment_back` は盛土の見本が敷く高架・壁・橋脚の 5 つ。#621。避けるときは `--under` だけを渡す）の絵が無いときは、組む前に止まる。持ち出しはファイルをパスの順に書く（絵は `tools/blender/` より先）ので、コミットしたままの絵が時刻で古いときは、未コミット・未追跡のコードの時刻と、`origin/main` との分かれ目より後のコードのコミットが絵の最後のコミットに入っているかで比べ直す（作りたての作業ツリーでも `--no-draw` で撮れる。`origin/main` の絵はコードと合っている前提で信じる。手元で描いた絵は全部のコードの時刻と比べる。#588）。描かないコードだけを直した（`blender/refine/round.py` の `FAMILIES` の登録だけ、など）のに古いと止まるときは、直したファイルを `--ignore-code <パス>`（`addons/ami` からの相対か絶対。何度でも渡せる）で名指しして確かめから外す。外した物は出力に出る。外していないコードが絵より新しければ今までどおり止まる。描く物に効く直しは外さない（#882）。確かめる前に `blender/ami_dat.py` を流して dat を出し直すので、古い dat のまま撮ることはない。踏切のようにシート名と dat の名前が違う対象は、そのシートを指す dat の全部を見る。踏切のシート（`ami_crossing_road_<道路>` など）の下の way は、dat が組にする道路・線路・運河の全部で、下の way を描き終えてから踏切を描く（#468）。`ingame/crossing_sample.nut` は道路 4 種 × 線路 5 種を敷くので、踏切のシート 4 枚を対象にし、`--seasons "temperate:20:24 snow:532:24"` と `--spots`（例 `H5:40:2 V5:4:52`。H・V の k 番目は x = 10 + 6k, y = 2 と x = 4, y = 22 + 6k。k = 道路 × 5 + 線路）を渡す（撮れるのは開いた絵だけ。閉じた絵は `ingame/crossing_sample.sh`）。撮るのは `ingame/sample_parallel.sh`（検証用のフォルダの写し。`save/` は書かない）。pak を組んだ・撮った後で絵だけ直したときも、必ずこれで描くところから流す。見本が敷けていない物（`check`）を返したら、撮り終えた後にその行を出して終了コード 1 で終わる（#487）。撮る前に、使うポート（`--base-port` から `--jobs` 個）が空くまで最大 90 秒待つ。前の回のゲームが閉じきる前に続けて流しても「ポート使用中」で止まらない。待っても空かなければ、握っているプロセスの PID と名前を出して止まる（#606）。ラウンドの試しの見本の nut は、名前の末尾の `_round<鍵>` が付いた物を期待どおりとして読む（#605）。`--round` は、行頭に `local SUFFIX = "";` を持つ見本の nut だけで使える（`sample_parallel.sh` がこの行を `_round<鍵>` に置き換える）。無い nut（`surface_sample`・`divider_sample`・`embankment_sample`・`crosswalk_sign_sample`・`roadsign_sample` など）を渡すと、前の回と同じ名前のまま黙って撮れてしまうので、描く前に nut の名前を出して止まる（#612。`ingame/sample_parallel.sh` に `SUFFIX` を直に渡す経路も、nut にこの行が無ければゲームの写しを作る前に終了コード 1 で止まる）。ラウンドの試しでこれらの見本を撮るには、nut に `local SUFFIX` の行を足して名前の引き方に使う（`marking_sample.nut` が手本）。車両を止めて撮る（#614）: `--stop-vehicles <秒>`（`sample_parallel.sh` の環境変数 `STOP_VEHICLES`）。見本が出した車両を、敷いて `SETTLE`（5 秒）の後、さらにその秒数走らせてから `debug.set_game_speed(0)` で止め、そのまま全部を撮り、撮り終えたら `set_game_speed(1)` で戻す（本体は倍率が 0 以下になると 1 にする（`simworld.cc` の `change_time_multiplier`）ので、完全には止まらず等速の約 1/16 になる。ゲームの時刻（ticks）の進みを、止めた間と戻した後で測ってログに出す（128 の実測は、測った約 1 秒あたり、止めた間が 80 ほど、戻した後が 1600 ほど）。`debug.pause()` は戻せないので使わない。[`docs/reference/script-api.md`](../../docs/reference/script-api.md) の 5 章）。止める時刻は敷き終えた時刻からの経過なので、前後で同じ秒数・`SETTLE` なら車両はほぼ同じ位置に止まる（原点が 1 つでない見本を 128 で同じ条件で 2 回撮ると、4 区画のうち 2 区画は画素まで一致し、残り 2 区画も差は車両の周りの最大 45×41 画素だけだった（画面は 704×560）。ゲームの時間は実時間と同じ進み方なので、止めるまでの数百ミリ秒のずれは残る）。原点が 1 つの見本（下の `PER_SEASON`）は原点ごとに続けて敷くので、2 つ目の原点の車両は走った時間が短く、原点どうしでは位置がそろわない。車庫から出るまでに時間がかかる見本があるので、出た車両が見えるまでの秒数は見本ごとに決める（`turntable_vehicle_sample.nut` の路面軌道は 3 秒、鉄道は 12 秒で出ていた）。止めるのは全部の車両なので、区画ごとに別の位置で止めたいときは使えない。原点が 1 つの見本（行頭に `local OX = <数>;`・`local OY = <数>;`・`function gz(x)` を持つ nut。`turntable_tram_sample.nut` など）は、`sample_spots.sh` の一覧（`PER_SEASON`）に無くても、`sample_parallel.sh` が `SEASONS` の原点ごとに敷く（`local OX = 20, OY = 20;` のように 1 行にまとめた nut（`turntable_vehicle_sample.nut`）は対象外なので、`--seasons temperate:20:20` だけで撮る）（#615。一覧に無かった `turntable_tram_sample.nut` は温暖側（x=20）にしか敷かれず、降雪側の撮影場所が何も無い空の画面になった。256 で再現した。nut の作りは 128 でも同じなので 128 でも起きるはずだが、128 では確かめていない。#567 で 128 の降雪が撮れていたのは `game.sh` で降雪側を指定して撮ったため）
  - `shoot.py` で撮る見本の nut の返り値の決まり（#577）: 先頭の行で成否を返す。`ok` は全部期待どおり、`check` は敷けていないか期待と違う物がある（撮り終えてから `shoot.py` が失敗にする）。それ以外（`ng` など）は `sample_parallel.sh` が撮る前に止める。車庫から車を出す nut は、出庫できたかを `cnv.is_in_depot()` で見る（[`tests/test_depot_start.py`](tests/test_depot_start.py)。#1126）。車両が無い環境や、車両の命令が失敗したときの扱いは見本ごとに違うので、各 nut を見る
  - 期待と比べて合否が出る所は、不合格を `名前=[理由]` の行で返り値の `report` に足し、どこかが分かる物の名前・座標・区画を入れる。固定の道具が無くて比べられないときも不合格にする。`[check]`・`[info]`・`[v]` の行は確かめた値で、`shoot.py` は失敗として読まないので、`[check]` の行の `NG` などだけで済ませない。
- 精細化のラウンドの版（#56）: `blender/refine/round.py` が、系統（`AMI_FAMILY`。既定は在来線一式の `rail_ballast`。ほかは `round.py` の `FAMILIES`）ごとに、物を `_round<n>` の名前で描いて pak（在来線は `work/rounds/ami_round<n>.pak`、ほかは `work/rounds/ami_<系統>_round<n>.pak`）を作る（`src/`・`dist/` は変えない）。描き分けは `blender/refine/round_<系統>.py` の `ROUND_SETTINGS` と `apply`（今の `render.py` に重ねる）。本番に入れたラウンドの鍵は、重ねると二重にかかるので外してある（#351。在来線・路面軌道・道路・第 3 弾の一部・第 5 弾、#373 の第 6 弾。決めた値は記録）。描かずに `python -X utf8 blender/refine/round.py 0` だけを流すと、今の `src/` の絵を `_round0` の名前にした pak を作る（本番の絵をラウンドの版と並べて撮るとき）。描いた絵（`work/rounds/…/round<n>/src/`）があれば、`round.py <n>` でその pak を作り直せる。`rounds/` の pak は記録としてコミットする。記録の pak を作り直すときは `--write-record` を付ける（`python -X utf8 blender/refine/round.py <n> --write-record`。系統は `AMI_FAMILY`）。付けなければ git 管理外の `work/rounds/` に作るので、確かめで流しても `rounds/` は変わらない（#645）。作り直しは今の `src/` の dat と絵を使うので、前の記録と同じ pak にはならないことがある。見本は `SUFFIX=_round<n> EXTRA_PAKS=work/rounds/ami_round<n>.pak BASE_PORT=<ポート> bash ingame/sample_parallel.sh`、くどさは `ingame/calib_capture.sh`（`PORT`・`WAYS_NUT`・`PAKS`・`NUT`。検証用のフォルダの写しで起動する。基盤・高架の版は `NUT=ingame/calib_struct.nut`）と `tools/blender/busy_measure.py`（基盤・高架の版は `BUSY_REF` に通常の版の名前を渡し、その範囲に限った値で判定する）。橋・トンネルは `NUT=ingame/calib_bt.nut`（トンネルは地形を作るので `PRE=1`）、壁・橋脚を重ねた版は `NUT=ingame/calib_wall.nut`（重ねる前と比べるのは `BUSY_PAIR`）、拡大率ごとの値は `ZOOMS` と `BUSY_BYZOOM=1`で測る（物差しは [way-detail-measures.md](../../docs/reference/way-detail-measures.md) の 11 章）。回し方はスキル [refine-rounds](../../.claude/skills/refine-rounds/SKILL.md)
  - 観点 × 案と選んだ組（#886）: `round_<系統>.py` に `ROUND`・`LEAVES`・`apply` を書く（形は `blender/refine/leaves.py` の冒頭。新しい系統は、ほかに `round.py` の `FAMILIES` に 1 行足す。鍵を持たない系統の `module` は共有の `round_null.py` で、回すときは `round_<系統>.py` を足して書き換える。#1076）。`python -X utf8 blender/refine/combine.py <系統>` で観点 × 案を全部描き（観点ごとに `targets` の対象だけ。Blender の数は共有の描画の枠）、`work/rounds/<系統>/pick<ROUND>/pick.html`（`tools/pick_sheet.py`）を作って、かかった秒数を出す。途中で落ちたら同じコマンドを流し直す（描き終えた対象は飛ばす。ただし `blender/` の .py を直してから流すと全部の案を描き直す）。版ごとの進み具合は同じフォルダの `logs/`、Blender のエラーは `work/render_logs/<出力先>/`。`--no-draw` は描かずに、今の設定で描き終えた絵から画面（選んだ組なら pak）を作り直す（`recommend`・`why`・`cells` を直したときなど）。選んだ組は `python -X utf8 blender/refine/combine.py <系統> "joint=2,snow=1"`（画面の答えのまま。`0` と書かれていない観点は土台）で、差分を重ねた鍵 `<ROUND>` を描いて pak を作る。同じキーを 2 つの観点が書く組、知らない観点・案、`apply` が読まないキー、`targets` に当たる対象が無い観点は止まる（`drop` だけは足し合わせる）。組は `round<ROUND>/picks.txt` に残る。違う組を渡すと前の組のシートは消して描き直す（同じ系統の `combine.py` は同時に 1 つ）。組を撮るときは、環境変数 `AMI_PICKS` に同じ文字列を入れて `ingame/shoot.py --family <系統> --round <ROUND>`（描いた組と違う `AMI_PICKS` は止まる）
  - 描くと記録の下書き `docs/records/<日付>_ami-<系統>-refine-round<ROUND>.md` を作る（#950）。系統・土台のコミット・鍵と差分・描いた対象・外形の差（土台と不透明な画素の形が違うセル・画素）・雪/夏の変化画素（向きごと。#1077）・コマンド・所要が入り、案ごとの評価・選んだ人の言葉・落とした案は手で書く。流し直しても、道具が書き直すのは `<!-- combine:begin … -->` から `<!-- combine:end -->` の間だけで、コミット済みの記録は書き直さない。案を足したら、評価の表の行は手で足す
  - 組を描くと、選んだ観点ごとの比べ画像 `pick<ROUND>/compare_<観点>.png`（雪は `_snow`）を作る。左から `BASE`（土台）・`<観点>=<案> ONLY`（単独の版）・`COMBINED`（組んだ版）。拡大は最近傍の整数倍（`--scale`、既定 4）。単独の版が今の設定とコード（`render.py`・`sheetlib`・`apply` など）で描かれていないと、欄を空けて知らせる（組を渡さずに流して描き直す）。組を流し直すと前の比べ画像は消す
  - 選ぶ人が選び終えるまで案は `LEAVES` に残し、本番に入れた観点は `LEAVES` から消す（重ねると二重にかかる。#351）
- 設定は `blender/catalog.py`（軌道の種類と、そこから導く way・基盤・高架・橋・トンネルの名前）、`blender/render.py`（描き分け・シート名）、`blender/ami_dat.py`（dat と値）、`blender/addon_config.py`（判定の道具が読む対応表）

### pak256 が使う口（残す物）

AMI は pak128 専用（[ADR 0067](../../docs/adr/0067-ami-drop-256.md)）で、256 の dat・絵・組み・配る zip は持たない。描く道具の 256 の大きさは、pak256（`128-bit-net/pak256`）が版を固定した AMI を読んで使うので残す。

- pak256 が読む物: `tools/blender/`（`sheetlib`・`sheet_settings.py`・`render_slots.py` など）と、AMI の `blender/` の `render.py`・`ami_dat.py`（dat の文）・`catalog.py`・`icons.py`（`ICONS_CONFIG`）。口の一覧は [`tools/sheetlib-api.md`](../../tools/sheetlib-api.md)
- 確かめ: `tests/test_pak256_hooks.py`（256 で `render.py` が読めて dat の文が作れること）と `tools/blender/check_ground_mask.py`（下の持ち分マスク）。256 の絵まで描く確かめは無い
- 口を変える・消すときは、pak256 への影響を確かめる（[`tools/sheetlib-api.md`](../../tools/sheetlib-api.md)）

pak の大きさは、環境変数 `SHEET_PAK_SIZE`（タイルの幅の画素数。既定は 128 = pak128。いまは 128 の整数倍だけで、整数でない倍率は未対応）の 1 つで選ぶ（`tools/blender/sheet_settings.py` が読む。`PAK_SIZE`・`SCALE`・`PAKSET`・`SUFFIX`）。

- 世界の単位（タイル 1 辺 = 10）で決めた形は変わらず、画素数だけが `SCALE` 倍になる。画素で書いた値（pak128 で測ったもの）には `SCALE` を掛ける。`SCALE` が 1 のとき、掛けた式は掛けない式と同じ値なので、pak128 のシートは変わらない（全シートを変更前のコードで描いた絵と全画素で比べて確かめた。#266）。
- 大きさに比例させた値:

  | 場所 | pak128 → 256 |
  |---|---|
  | `sheetlib/core.py` | セル `CELL` 256 → 512、高さ 1 段 16px → 32px（`H` は世界の単位なので同じ）。まだらの粒の細かさ（`noisy_material` の模様は #298、`tiled_concrete_material` の粒は #355。画素で 128 と同じ大きさの粒にする）。コンクリートのしみ・雨だれは物の大きさの模様なので掛けない（タイルに対する大きさを 128 と同じにする）。例外は線路のコンクリート（`render.py` の `TRACK_SURFACE`）で、256 は粒を画素で 128 の半分の大きさにし、しみの濃さを 15% → 7% にする（道路のコンクリートとそろえる。ユーザーの決定、判断 82、#379） |
  | `sheetlib/cells.py` | 地面の菱形の中心 `GROUND_CY` 127 → 254、道路 `ROAD_CY` 128 → 256。持ち分マスクは、その大きさで直接作る（下） |
  | `sheetlib/sheetlib.py` | 絵の基準位置 128 → 256、`BALLAST_DY` −1 → −2、`DIAG_PX`、持ち分を上へ広げる行数（`WALL_RISE`・`TUNNEL_RISE`） |
  | `render.py` | 基準面の下げ幅 `_DATUMS`、`spill` |
  | `sheetlib/depot.py` | 建物の絵のタイルの中心を置く位置 `BUILDING_DROP` 64 → 128、dat のオフセット `BUILDING_OFFSET` −64,−96 → −128,−192（車庫・操車場。#261 の D。`BUILDING_OFFSET` の定義は `sheet_rows.py` で、`depot.py` は読むだけ）。入口の高さ `DOOR_PX` は世界の単位なので同じ |
  | `sheetlib/canal.py` | 景観の運河の水面の深さ `SCENIC_DEPTH_PX` 13 → 26、笠石の厚みの持ち分を上へ広げる行数 1 → 2（#261 の D） |
  | `sheetlib/roadsign3d.py` | 標識の板は立体なので、拡大せず大きい絵で描く（画面の 1px に当たる世界の長さが `SCALE` の分だけ小さくなり、板の直径 15px も倍になる）。縁をなだらかにする描く倍率 `K` は `max(1, 4 // SCALE)`（pak128 は `CELL * 4`、pak256 は `CELL * 2`）。柱の高さ・太さは世界の単位なので同じ。以前は板の画素の絵を最近傍で拡大して押していた（#261 の B。#692 で立体に替えた）。pak256 で描き直した確認は #692 では未実施 |
  | dat（`ami_dat.py`） | 位置合わせ `-64,-32` → `-128,-64`。標識の左側通行のずらし `offset_left` は 14 のまま（単位がタイルの幅の 1/64 で、pak の大きさによらない。倍にすると標識が道路の外へずれる） |
  | `icons.py` | アイコンは 32px のまま。絵（直線のセル）を切る大きさ・カーソルの札の位置と大きさを `SCALE` 倍 |

  持ち分マスク（`_ground_mask`）は、256 では pak256 の地面と同じ決まり（列ごとに上の辺と下の辺の間。縁の段は 2×1）で、その大きさで直接作る（`_ground_mask_direct`。#321）。平らと坂の 65 形すべてで、pak256 の地面の形と画素で一致する。縦の位置（`GROUND_PHASE`）は、pak256 の地面のゲームで坂の継ぎ目と平らなタイルの継ぎ目に草が出ない値に決めた。以前（#266）は、地面が pak128 を画素ごとに 2 倍にした pak256poc（段が 4×2）だったので、pak128 の大きさで作ったマスクを最近傍で拡大していた。pak256 の地面ではそれが道路の縁の 4×2 の階段になった（pak256#111）。経緯は [記録](../../docs/records/2026-11-26_ami-ground-mask-256.md)。広げるときは、ずらした形の和を 1 行刻みで足す（道路の坂の地面の位置から道路の位置まで、橋の端の坂の面から地面まで）。128 の刻みのまま 2 倍にすると間の 1 行が抜け、薄い列に穴ができて、台の上の十字の奥の角に草の線が出た。また、道路の位置（`ROAD_CY`）で描く物（道路・路面軌道・運河・踏板）は、256 では平らでも地面の位置まで塗る（奥の縁が地面の菱形の縁とそろう。pak128 は平らの奥の 2 辺を 1 行空けて、奥のタイルのはみ出しに任せる。そのままだと坂と平らの境で奥の縁が 2 行跳んだ。pak256 の判断で入れた）（#333、[記録](../../docs/records/2026-11-26_ami-ground-mask-256-holes.md)）。ただし平らなタイルの、つながる奥の辺（北・西）の上は空け、奥のタイルの絵に任せる（塗ると、白線が向きを変える所で奥の線の端を覆った。#354、[記録](../../docs/records/2026-11-26_ami-white-line-seam-256.md)）。路面軌道は空けずに塗る（道路がつながらない辺に塗った道路の端を、レールで覆う。#365、[記録](../../docs/records/2026-11-26_ami-tram-band-365.md)。路面軌道の版の印は `check_tram_band.py` が `check.sh` で見る）。地面との一致と列の穴は `tools/blender/check_ground_mask.py` が `check.sh` で見る。pak128 のマスクは変えていない。確かめたのは倍率 2（256）だけで、3 以上の持ち分マスク（縦の位置と半行の画素数）は未確認。

  半画素の位置を画素の行の境にそろえる値（`DIAG_CENTER_SHIFT`・斜めの路側線の丸め）は、倍率を掛けず、倍率の偶奇で決める（`DIAG_HALF_PX`）: 画面で横向きの斜めの白線は太さが約 1px × `SCALE` で、奇数の画素（128）は行の中心に置くので 0.5px ずらし、偶数の画素（256）は行の境に置くのでずらさない（ずらすと白線が 1 行の白と半端な 2 行に割れて細く灰色に見えた）。確かめたのは倍率 1・2 だけで、3 以上は決めていない（太さが 0.68px × `SCALE` なので、偶奇だけで足りるかは未確認）。

  256 では、壁の上の面が半画素の位置に来ると点線になる。線路の壁の単体のシートは `rail_ballast_base` の側の対象が書く（#1275）。

描く順と、アイコンの描き直し:

- 後の物が前のシートの絵を写すので、道路 → 踏切、運河（と道路） → 水路の踏切の順に描く（無いと落ちる）。`render_parallel.py` は `blender/render_after.py` に書いた順を守るので、1 回で全部を渡してよい（#539）。`render.py` を 1 本で流すときの順は `SHEETS` の登録順が決める。シートを読む対象（架線・電力のアイコンの下の way、トンネルのアイコンの中の way、壁の `_front_divider` と `_back`、twin 架線の壁の `_back`、3×3 の格納庫の車庫のアイコンが読む建物のシート）も同じで、`render_after.py` が `catalog` の名前から作る順と書き足した順で、読むシートの対象を描き終えてから始める（#611。これが無いと、読まれるシートを描き直したのに読む側の「済み」が残る）。順に足りない物は、`render_parallel.py` が描いた後に「描く順（render_after.py）に足りない」と警告する（印の控えの読み書きから拾う）。
- 順番は、描く → `icons.py` → `check.sh`。`render_parallel.py` は描いた対象のシートの控えしか書かないので、基盤の対象が一緒に書く壁のシートなどは、`icons.py` を流す前に `check.sh` を流すと「控え（`<シート>.icon_cells.txt`）が無い」で落ちる。全部を描いたときは `icons.py`（Blender で、引数なし）を流す。一部だけを描いたときも `icons.py` を流せる（引数なしか `-- <シート>`）。読むシートが無い物は飛ばし、無いシートと飛ばした物を `[icon]` の行で知らせる（#409。控えは変えない）。

### 検査の流し方

- CI は `check.sh` を 4 つのジョブに分けて並べる（#1278・#1878）。各ジョブは 1 分半〜3 分で、実行全体は 3 分ほど（分けた直後の PR の 3 回で 166〜182 秒。道具のキャッシュあり。うち取り出しが 1 分弱。2026-12-30）。`ami (checks)` は `CHECK_PART=checks`（画素・表の検査）、`ami (tests)` は `CHECK_PART=tests`（単体テスト `tests/`）、`ami (pak)` は `CHECK_PART=pak`（ruff・dat の書き忘れ・pak 作り・画面を出さない本体での読み込み）、`ami (lint)` は `CHECK_PART=lint`（`dat_linter`）。指定なしの手元の実行は全部を流す。検査を足すときは、`check.sh` のどれか 1 つの区切りの中に入れる（区切りの外に置くと、CI の全部のジョブで流れる。見出しを持つ検査の側の重なりと漏れは `tests/test_check_sh.py` が見る）。`dat_linter` を使う検査は lint の側、makeobj・本体を使う検査は pak の側に入れる（道具のキャッシュを使うのは pak の側のジョブだけ）
- 手元（`GITHUB_ACTIONS` が無い）の `check.sh` は、検査が落ちても残りを流し、終わりに「失敗した検査」と「飛ばした検査」の一覧を出して、0 でない終了コードで抜ける（#1405）。pak が作れなかった（dat の書き忘れがある、`build.py` が落ちた）ときは、その pak を読む後の段を飛ばす（前の回の `dist/` の pak で通らないように）。道具の用意とロックの取得の失敗は、すぐ止める。CI は最初の失敗で止まる。検査を足すときは、`try`・`run` に通す（直に書いた行は、手元でも落ちた所で止まる）。2 行以上の検査は関数にまとめる。`try` を `||` や `if` の中で呼ばない（中の `set -e` が効かず、途中の失敗が通る）。確かめは `tests/test_check_sh.py`
- `check.sh` の並べ方（#1078）: 読むだけの独立な検査（`tests/`・`check_cells.py`・`check_depot.py`・`check_embankment.py`・`check_tunnel.py`・`check_snow_edge.py`・`check_curve_join.py`・`check_slope_seam.py`・`check_wall_foot.py`・`check_wall_corner.py`・`check_deck_edge.py`・画面の道具の自己テスト・手で写した一覧と md のリンク）は数本ずつ裏で並べて流し（並べた検査の後ろの ruff・道具の用意・`dat_linter`・pak 作りは待たずに始まる。#1126）、出力は溜めて見出しごとに順に、1 本ごとの秒数を付けて出す。CI は `addons/ami/docs` の比べ画像を取らないので、md のリンクは CI では `md-links` の workflow が見る。`dat_linter`（128）は、dat を 1 本ずつ別のプロセスに渡して、同じ本数（`CHECK_JOBS`）だけ並べる（#1158。指摘があれば落ちるのは同じで、まとめの行は出ない）。`check_icons.py` は `--jobs auto` で、分けた流し（`--shard`）と全体の検査（`--cross`）を並べて、1 本で流したのと同じ出力にする（指摘の行は並べ替える）。本数は環境変数 `CHECK_JOBS`（CI は CPU の数、手元は CPU の半分で上限 6。1 なら今までどおり 1 本ずつ）。`check_icons.py --jobs 1` か引数なしは 1 本で流す
  - Windows では、`check.sh` を途中で止めても（Claude Code の背景の処理を止めたときなど）子の処理が残ることがある。残った処理の PID を確かめてから止める（2026-12-24）
- 坑口の奥と手前の絵（#546）: `check_tunnel.py` が、坑口のシートの手前の絵の画素が奥の絵にもあることと、口が手前の向きで車両より奥の画素が手前の絵から抜けていることを見る（見る位置はファイルの `BEHIND`）。128 では、坑口の手前の辺の画素（`EDGE`）が塗ってあることも見る（#649）。口が奥を向く坑口の丘の側の隅の画素（`CORNER`）も同じ（#1215）。隣どうしに並べた坑口の絵（`l`・`r`・`m`。#1102）は、同じことに加えて、隣のある側の柱（`PILLAR`）が無く、無い側の柱が残っていることと、対象のトンネルに 4 組そろっていること、奥の絵で先に描かれる隣の列の地面（`NEIGHBOUR`）が透明なことを見る。道路では、`m` の手前の絵に中の柱の奥の側（`MIDDLE`）があることと、雪の `l`・`r` の隣のある側の路肩（`INNER`）に雪が無いことも見る。
- 雪の基盤の版の下の端（#366）: `check_snow_edge.py` が、道路の地上の基盤の版（`ami_road_<種類>_base_<版>`）の雪の行で、タイルの下の端の暗い列（路面の板の切り口が雪の下に出た点線。#360）を数え、同じ種類の通常の版（`ami_road_<種類>`）の同じセルより多いセルがあれば落ちる。数え方はファイルの先頭。
- 名前の導き方と dat の値（#628）: `tests/` の unittest が、`blender/catalog.py` の名前の導き方（軌道・道路の版、旧描画位置、架線の下の軌道、踏切、絵のある描く対象）と、`blender/ami_dat.py` が書く dat の名前の重なり・キーの値の範囲・版どうしの値の関係（高架・橋は地上の 2 倍、トンネルは 4 倍など）を確かめる。`check.sh` が流す。手元では `addons/ami` で `python -X utf8 -m unittest discover -s tests`。決まりを変えるときや、軌道・道路・踏切の組などを足すときは、テストの期待値も直す。
- 名前の訳（#396）: `check_texts.py` が、`src/` の dat の `name=`（分岐の追加画像の提供用を除く）の全部が `release/text/ja_ami.tab`・`en_ami.tab` にあり、2 つの名前の並びが同じで、dat に無い名前が無いことを確かめる（訳のファイルの形も見る。書き直しで訳が消えるのを防ぐ）。同じ物の ja と en の名前の数字が同じかも見る（英語の one〜seven・twin は数字に直す。#1047）。物を足したら、ja と en の両方に名前と訳を足す。
- 名所の建物（`type=cur`）の訳は「名前`\n\n`（AMI）」（en は「name`\n\n`(AMI)」）にする（`\n` は訳のファイルに文字で書く。本体が改行にする）。本体は、停留所のまわりの名所の建物の訳を、2 つ目の改行の手前まで、62 バイト（日本語は 1 字 3 バイト）まで停留所の名前に写し、超えると字の途中でも切る（`simhalt.cc` の `create_name`、`utils/simstring.cc` の `make_single_line_string`）。建てる道具の一覧にも 1 行目だけが出るので、版を区別する言葉（台数・向き）は 1 行目に残し、「（AMI）」だけを 2 行目に置く。情報の窓には 2 行とも出る（#1496）。`check_texts.py` が形・長さと、建物どうしで 1 行目が重ならないことを見る。
- 配る pak の読み込みの確認の追いつき（#408）: `check_beta.py` が、`src/` の dat（分岐の追加画像の提供用を除く）の obj（建物は type）に `ingame/beta_check.nut` の敷き方があり、waytype が nut の表（`WT`・`CARRIER`・`DEPOT_OBJ`。付属の建物は先に置く停留所の表 `EXT_STOP` にも）にあり、運び手の名前が dat にあり、1 つの dat が 1 つの物であることを、ゲームなしで確かめる。way-object は 1 つずつ、nut が選ぶ運び手（`CARRIER`・`_old`・`OVERRIDE` の差し替え）がその waytype の way であることと、電化の名前（`_catenary`・`_power`・`_guide`）の物が `own_waytype=electrified_track` であることも見る。ゲームの電化の確かめは `own_waytype` で判定する（#412）。踏切は、名前を nut の `check_crossing` の分け目で分けられ、交わる両方の way の dat があること、nut が way を決まった waytype で読むときは way の waytype がそれに合うことを見る（#777）。nut の `check_way` が、高架の way（`system_type=1` で air でない）だけを上の段で、ほか（air の滑走路を含む）を地面で読むことも見る（#844・#870）。実際に敷けるかは `beta_check.sh` をゲームで流して見る。
- 道路のカーブのつなぎ（#378）: `check_curve_join.py` が、道路の dat（`ami_road_*.dat`）ごとに温帯と雪のカーブ 4 つを隣の直線と本体と同じ並びに重ね、タイルの辺に透ける画素（地面が見える点線）を数え、1 つのつなぎで 3 画素以上なら落ちる（タイルの菱形の頂点の近くは数えない。数え方はファイルの先頭）。`check.sh` が流す。128 では直す前の絵がちょうど 3 画素で、しきい値の余裕が無い。
- 路面表示の坂の縁（#1112）: `check_slope_seam.py` が、坂の絵のある路面表示（`ami_mark_*`）を一般道路の同じ坂の絵に重ね、奥の縁の欠けを数え、1 セルで 4 画素以上なら落ちる（数え方と限界はファイルの先頭）。見るのは 128 だけ。
### 共有の部品の値（#1617）

同じ見た目の部品（敷地の地面の雪、駅舎・上屋と停留所の屋根、桁の上の線路）の色は `tools/blender/shared_parts.py` だけに置く。使うシートの一覧と値の要約は `addons/ami/shared_parts.json`（コミットする）。

- 使うシートを見る（`addons/ami` で）: `python -X utf8 ../../tools/blender/part_users.py <site_snow|roof|deck_track>`
- 値を変えたら、一覧の全部を `render_parallel.py` で描き直してから `part_users.py --update` を流す。描き残しがあると書き換わらない。控えのままの値で push すると、`tests/test_shared_parts.py` が CI で落ちる。
- 一覧に無いシートが部品を使うと、描くときに `[shared_parts]` の行で知らせる。`--update` で足す。
- 数えるのは `render_parallel.py` で描いた物だけ（`render.py` を直に流した分と `SHEET_ONLY` は描き直しに数えない）。
- 地上の線路の値（`TRACK`）は数えない。変えたときは線路のシートを自分で描き直す。
- 部品に足せるのは、`core.py` の材質の関数に渡る材質の名前で引ける物。画素を直接塗る色は数えられない。

## 導入と検証

ゲームでの確認は、検証用のフォルダ（`pak_dev`。親フォルダの `AGENTS.md`）の写しを OTRP（v64_3_1）で起動し、MCP のスクリプトを流す。`ingame/` のスクリプトの起動・停止は `ingame/game_lib.sh` の共通の関数で、実行ファイル・地図・設定の既定は `sim-WinGDI64-OTRPv64_3_1.exe`・`flat_1024_left_3.sve`・`settings.xml.v64`（v64_3_1 の保存形式は v64 と同じで、フォークの試し版 `OTRPv64_3.exe` は別の物）。前後の比べは、前と後を同じ版の本体で撮る（別の版にするときは、両方に同じ `EXE` を渡す）。地図は 1024 四方で、x=0〜507 が温暖（高さ 0）、x=512〜1022 が降雪の高さの台地（高さ 8）。台地は塗らなくても雪で、地形を上げ下げしても雪のまま（[`render-tools-quirks.md`](../../docs/reference/render-tools-quirks.md) の 8.1）。`GAME_DIR` は必ず渡し（絶対パスを既定に持たない）、`PORT` は作業ごとに割り当てられた範囲の中を渡す。

検証用のフォルダ `pak_dev` の前の名前は `addon_check`（改称の日は 2026-12-31）。改称の日までの記録や確かめた結果の文にある `addon_check` は、今の `pak_dev` を指す。

右側通行の地図で見るときは、起動したゲームで `gui.open_dialog_tool(27)`（高度な設定）を開き、全般の `drive_left` のチェックを `gui.click` で外して、`gui.close_all_windows()` で閉じる（閉じた時に反映される。`settings.get_drive_on_left()` で確かめる）。向きのある物は、切り替えた後に敷く（2026-12-28、OTRP v64、#1666）。
ゲームは最小化して起動し、使っている窓から最前面を奪わない（`ingame/launch_min.py`。撮影と MCP は最小化のまま動く。#654、本体の癖は [`render-tools-quirks.md`](../../docs/reference/render-tools-quirks.md) の 8.2.2）。開いたままのゲームを画面で見るときは、タスクバーから戻す。`GAME_KEEP=1` を付けると、今までどおり画面に出して起動する（呼び方によっては最前面に出る）。`game_cleanup` で閉じるスクリプトは閉じなくなる（`before_after.sh` と `sample_parallel.sh` はこの指定でも閉じる）。
`ingame/` の `sample_check.sh` などは、今ある `dist/` の pak をそのまま入れる（組み直さない）。絵や dat を直した・ブランチを替えた後は、撮る前に `pack/build.py` を流し直す（古い pak の絵が写る。`shoot.py` は描いて組んでから撮る）。
起動が「ポート … で既にゲームが動いている」で止まったら、そのまま撮る道具を流さない。撮る道具（`sample_capture.sh` など）はポートにつなぐだけなので、残っていた古いゲームの画面を撮る（`ingame/game_lib.sh` の `game_start`・`sample_capture.sh` の読み。2026-12-27）。
makeobj は本家と同じもの（60.12）なので、ふだんの確認は OTRP だけで行う。配る前に、配る pak で本家 125.0.1 が起動することを `pack/std_start.py`（`release_check.py` の `std` の段。本家のフォルダの写しで起動し、落ちずに起動の画面まで進むかを見る）で確かめる。敷けるかと見た目は、ユーザーが確かめる（スクリプトが使えない。ACCEPTANCE の 6-4）。

```bash
GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/sample_check.sh   # 閉じるのは PORT=<ポート> STOP=1 を付けて同じスクリプト
# 高速線の見本は TRACK=ami_rail_slab を前に付ける
```

- `dist/ami.pak` をゲームの `addons/pak128/` に写し、OTRP を MCP つきで起動して `ingame/sample.nut` を流す。見本は温暖側 (20,20) と降雪側 (532,20) に敷く。敷く軌道の種類は `sample.nut` の先頭の `TRACK`（通常の版の way の名前）で選ぶ。基盤・高架・橋・トンネルの名前はそこから導く
- 見本は way の全部の絵を、周りとつながった形で出す（行き止まり・1 タイル・斜め・輪と十字・坂・急坂・近い斜め・十字の分岐の固定・分岐の自動選択 8 通り。区画の表は `sample.nut` の冒頭）
- 返り値の `[check]` の行に、近い斜めの分け合うタイルが way 1 本か（`two_ways=false` なら近い斜めの絵が使われている）と、分岐の絵を固定する道具があるかを出す
- 基盤の版は `WALLED` に way と壁の組で足す（同じ区画の並びで、壁を同じ経路に重ねる。近い斜めの区画 G は敷かない）。複線と壁の組（輪・近い斜め・行き止まりの並び）は区画 W。架線つきの壁は `CATENARY`（区画 W の後に同じ並びで 4 版）と区画 WE（区画 W と同じ並びで、壁を架線つきの版にしたもの）で、`[check]` の行の way の名前の後ろの `elec` は電化されていること。`[check]` の行には、区画 W・WE の角と分け合うタイルの way と壁の名前も出す（`(2)` は way が 2 本）
- 高架は地上の区画の東 80 に敷く（`sample.nut` の `ELEVATED`）。区画の並びは基盤の版と同じで、高架の 4 版に壁の 4 版を重ね、真下に橋脚の way を敷く。その南に区画 WV（区画 W の並びを高架で）・WVE（区画 WE の並びを高架で）・高架に架線つきの壁の single・区画 J（高架と地上のつなぎ目）。`[check]` の行の高架の名前の後ろの ` / ami_pier_rail` は、真下の地面の橋脚の way（`(2)` は 2 本）
- 撮るのは `PORT=<ポート> bash ingame/sample_capture.sh`（`work/sample/ に温暖側・降雪側の区画ごと）。レイアウト検証用モードの pak は `PAK=work/layout/dist/ami.pak` で入れ、`OUT=work/sample_layout` で撮る。終わったら `dist/ami.pak` を入れ直す
- 全区画をまとめて撮るときは `GAME_DIR=<検証用のフォルダ> TRACK=ami_rail_slab BASE_PORT=<ポート> bash ingame/sample_parallel.sh`。8 台のゲームを `work/parallel/` の写しで起動し、見本を敷いて撮り、閉じる。208 画面が準備込みで約 40 秒。`sample_check.sh` は要らず、`GAME_DIR` には書き込まない。台数は `JOBS`
- **見本の報告**: `sample_parallel.sh` の画面に出るのは要約だけ（`ok`・`check` と、敷けないか期待と違う物の先頭 10 行）。1 台目の返り値の全文（`[check]` の行を含む）は `OUT/report.txt`（原点ごとに敷く見本は `OUT/report_temperate.txt`・`report_snow.txt`）に書く（#737）。
- **見本の nut の前処理**: `ingame/` のシェルは、nut を `nut_lib.sh` の `nut_script` で読む（改行の CR・行頭の字下げ・`//` で始まる行・空行を除き、行頭の `local 名前 = …;` の置き換えを当てる。#750）。行単位で消すので、nut に複数行の文字列は書かない。降雪側へのずらしは `nut_ox_expr` が、置き換える行と台地に敷けるか（`function gz(x)`）を先に確かめる。
- **名前の間違い**: pak に無い way・壁・橋・標識の名前を使った呼び出しは例外になり、本体は「Call function failed」しか返さない。`ingame/` のシェルが流す nut は `nut_lib.sh` の `guard_nut` に通し、例外で止まったときは `missing` と、pak に無かった名前（`<名前> desc=[missing]`）を返り値で返す（#737・#750）。`run_squirrel` に nut を直に渡すとき（`before_after.sh` の `WAIT_NUT` を含む）と、`catalog.py` が敷くときは通らない。
- 狭軌・リニア・モノレール・斜張橋の見本も同じ道具で撮る（#388・#373・#438）: `NUT=ingame/narrow.nut`・`ingame/maglev.nut`、跨座式は `ingame/monorail.nut`、懸垂式は `ingame/suspended_sample.nut`、斜張橋は `ingame/stayed.nut`。どれも原点が 1 つなので、`SEASONS` の原点ごとに敷き直す（`sample_spots.sh` の `PER_SEASON`。懸垂式の原点の y は 24）。降雪側の原点（x=532）は台地の上なので雪になる。車両は `EXTRA_PAKS` で写しにだけ足す。斜張橋を除く 4 つと `scenic_sample.nut` は、ラウンドの版を `SUFFIX` で引く（無い物は元の名前。#373）。リニアの見本には 3 種の坂の区画がある（`sample_spots.sh` の `*_slope`）。4 台で跨座式の 20 画面が約 70 秒、懸垂式の 50 画面が約 50 秒（2026-11-27）
- 商店街の場面（足す前と後。#2220）: `ingame/shotengai_scene.nut`・`shotengai_cars.nut`・`shotengai_shops.nut` を順に流す。手順は `shotengai_scene.nut` の先頭（歩く人を出すために、市の建物を仮に置いてから店に差し替える）
- **1 升の名所の建物を町並みに置いた前後**（#2273）: `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/landmark_shots.sh <名前[:向き]> …`（例: `ami_civic_fire_post_gable ami_civic_fire_post_side`）で、町家の通りと田園の里の置く前・置いた後（昼・雪・夜）、向き 4 つの並び、1/2、手前をバスが通る画面を撮り、`work/landmark/<最初の名前>/` にラベル入りの画像（`town.png` など 5 枚）を作る。`PORT` と `PORT+1` を使い、起動したゲームは閉じる。pak に入れる前の見本は `EXTRA_PAKS="work/x/sample.pak=zz_sample.pak"` で足す。町と田園で置く物を変えるときなどは、スクリプトの冒頭を参照
- 雪国の町の場面（足す前と後。#2182）: `GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/snow_town_scene.nut bash ingame/game.sh`（降雪は `SNOW=1`、夜は `DAYNIGHT_LEVEL=4` を足す）で敷き、`PORT=<ポート> OUT=work/snow_town SPOTS="before:57:300 after:57:330" bash ingame/game.sh CAPTURE` で撮る（`SNOW=1` では x を 569 にする）。条件を替えるときは `PORT=<ポート> bash ingame/game.sh STOP` で閉じてから起動し直し、`OUT` も条件ごとに分ける
- 大型空港の物を 1 つの空港に並べて、組み合わせの崩れを確かめる見本は `ingame/airport_scene_sample.nut`（原点は 1 つ。`SNOW=1` で降雪側。使い方は冒頭。#2033）。
- 空港の外周（滑走路の端・場周道路と柵・入口の道・車庫）の場面は `ingame/airport_perimeter_sample.nut`（原点は 1 つ。`SNOW=1` で降雪側。使い方は冒頭。#2079）。外周の柵・門と守衛所・吹き流しを作るときに、仮の絵を置いて見る。
- **旧描画位置の物（`ami_*_old`）を敷いて撮るときは、`EXTRA_PAKS=dist/ami_rail_old.pak` を足す**。旧の物は `ami.pak` に入らないので、足さないと敷けない（`sample_parallel.sh`・`game.sh`。`sample_check.sh` は `EXTRA_PAKS` を読まない）。`sample.nut` を旧の軌道で撮るときは、`sample_parallel.sh` に `TRACK=ami_rail_<種類>_old` と `EXTRA_PAKS` の両方を渡す
- 手前を向くトンネルの口（南・東）は `GAME_DIR=<検証用のフォルダ> NUT=ingame/tunnel_portal.nut EXTRA_PAKS=dist/ami_rail_old.pak BASE_PORT=<ポート> bash ingame/sample_parallel.sh` で、温暖と雪を撮る（#651）。全部のトンネル（旧の線路 5 種を含む 22 種。`tunnel_portal.nut` の `TUNNELS`）を敷く。一部だけ撮るときは `SPOTS` を渡す（名前は `<TUNNELS の 1 列目>_e`（東の口）・`_s`（南の口）。座標は `sample_spots.sh` の `TUNNEL_PORTAL_SPOTS`）。例: 旧スラブの南・東は、`JOBS=1 SPOTS="slab_old_e:48:2 slab_old_s:53:7"` を足すと 1 台の起動で 4 画面（温暖・雪）になる。`EXTRA_PAKS` を付けないと旧の 5 種は敷かずに返り値にその名前の行を出すが、撮る所は変わらないので、旧の 5 種の画面は何も無い地面になる
- 車両と壁・架線・橋の重なりは、車両を走らせた見本で `python -X utf8 ingame/vehicle_shot.py --port <ポート> --tile x,y --out work/vehicle`（`--tile` は何個でも）。車両の先頭がそのタイルに来た瞬間に撮る（`--near` タイル手前から等速の約 1/16 に落とすので、遅い車両や、停車する駅の近くのタイルは時間がかかる）。車両が多いときは `--near` を大きくしない（遅い車両は 1）。近づく車両が 1 台でもある間はゲームが遅いままになるので、車両が多いと撮り切る前に `--wait` が切れる（`ingame/vehicle_shot.py` の `watch`。8 では撮れないタイルが残る回があり、2〜3 で撮れた。#1885、2026-12-30）。画面は撮り直すと上書きし、`--keep` で撮ってあるタイルを飛ばす。車両は作らないので、先に走らせる（踏切の見本なら、`ingame/crossing_sample.sh` で敷いた後に `PORT=<ポート> TRAIN=1 bash ingame/crossing_sample.sh`）。2026-12-10 に、踏切の見本の時速 30 km の列車と `--waytype rail` で確かめた。`--jump x,y`（画面の中心にするタイル）は、全部の `--tile` に共通で効く。屋根の下や門をくぐる重なりのように、車両が抜け切るまでを見るときは `--tile`（物の手前）を 1 つと `--until x,y`（物の先）を渡す。`--tile` に来た車両を遅くしたまま `--interval` 秒おきに撮り、`--until` に着いたら終わる（`<x>_<y>_<番号>.png`）。
- **向きの割り当て（どの道の向きにどの部品・どの側を置くか）を変えたら、地図を回した 4 向きで撮って前後を比べる**。0 度だけでは、東西と南北が入れ替わる 90・270 度の外れを見落とす（#1818 の試し版は、0 度では良く見えて、90・270 度で駅の階段が橋から外れた。2026-12-29）。地図の回し方は [`docs/reference/script-api.md`](../../docs/reference/script-api.md) の「地図を回す」。
- 信号の黄のように短い間だけ続く状態は、`python -X utf8 ingame/state_shot.py --port <ポート> --probe <状態を読む nut> --target <状態> --out <フォルダ> --spot 名前:x:y`（`ingame/traffic_light_sample.sh` が使う）。MCP の接続を 1 本つないだまま、状態を読む→目当てなら撮る→撮った後に読み直す、を繰り返す。黄（約 2 秒）の 1 枚は、前の撮り方（1 回ごとに `game.sh` を起動し直す）では 1 回が約 46 秒で撮り終える前に切り替わり、13 回（600 秒）でも撮れなかったのが、1 回目で撮れた（撮影から読み直しまで約 0.12 秒。状態を待つ時間は含まない。2026-12-19、#892・#878）
- **夜の撮影**は、`ingame/` のスクリプトで**ゲームを起動する呼び出し**の前に `DAYNIGHT_LEVEL=4` を付ける（起動中のゲームにつないで撮る `sample_capture.sh` などに付けても効かない。0〜9。昼夜の切り替えは止めたまま、画面の暗さを固定する。4 で夜に光る色が点き切り、5 以上は暗くなるだけ）。付けないときは、検証用のフォルダの `settings.xml.v64` の値のまま。値ごとの効き方は [`render-tools-quirks.md`](../../docs/reference/render-tools-quirks.md) の 8.2.2。例: `GAME_DIR=<検証用のフォルダ> DAYNIGHT_LEVEL=4 BASE_PORT=<ポート> bash ingame/sample_parallel.sh`
- 旧描画位置の線路の坂で、道床の中にのぞく地面の画素は `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/old_slope_check.sh` で数える（#1961。`dist/ami.pak` と `dist/ami_rail_old.pak` が要る。`NAMES`・`ZOOMS` で種類と倍率を替える。温暖側だけ。新描画位置の版も同じ並びで数えて比べる。数には、道床の縁の散らばった画素も入る）
- pak128 標準の線路（`Rail_160_Tracks`）とのつなぎ目と、坂・急坂でのレールの寄りは `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/seam_slope_check.sh` で測る（#62 で足した）。見本は `ingame/seam_slope.nut`（線路の種類ごとに、東西・南北・斜め・坂のつなぎ目と、急坂・1 段の坂の十字）。ゲームは `work/seam_game/<PORT>/` の写しで起動し、`GAME_DIR` には書き込まない。MCP のクライアントの場所は、ほかの `ingame/` のスクリプトと同じく `ingame/mcp_client.sh` で決める。読み方は `tools/blender/seam_judge.py`・`slope_measure.py` の冒頭。斜めのつなぎ目は 2 か所とも判定し、画面の外で飛ばした継ぎ目があれば終了コード 1 で終わる（#783）。斜めの継ぎ目の草（通常の版は在来線 1 か所・ほかは 2 か所とも、1〜6px）は、直線タイルと斜めのタイルの継ぎ目の外側の角で、AMI の道床が相手より狭いために出る（AMI の道だけで敷いても同じ画素が草。#790 の原因の切り分けは記録 [2026-12-17_ami-diagonal-seam-ng](../../docs/records/2026-12-17_ami-diagonal-seam-ng.md)）。旧描画位置の版を SIS につないだ 2 か所目の 10px は、判定の窓が SIS の土台の角の外まで広がっていた判定の誤りで、直した（#790）。`PURE=mine`・`PURE=ref` で同じ形を AMI だけ・相手だけで敷いて撮り、その OUT を `CONTROL_DIRS="<mine の OUT> <ref の OUT>"` で渡すと、どちらの単独でも草の画素（絵の縁の形）を数えずに判定する。この判定では、斜めの継ぎ目の NG は高速線の 2 か所目の 2px だけが残る（#790）。在来線・弾性まくらぎ直結軌道の十字の坂のタイルは、急坂 3・1 段の坂 3 が寄りの NG（2026-12-17。2026-11-21 の記録 [2026-11-21_ami-rail-concrete](../../docs/records/2026-11-21_ami-rail-concrete.md) は 1 段の坂 2。坂のセルの絵は 11-21 の #71・#133 で変わり、その後は変わっていない）
- 分岐の絵 1・2 の道床（#676）は `NUT=ingame/switch_bed_sample.nut GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/ex_check.sh` で敷き（`WAYS` で way を替える）、`PORT=<ポート> OUT=<出力先> BLOCKS="0 1" bash ingame/switch_bed_capture.sh` で撮る。T字 4 向きと十字を、固定の道具の値 1・2 で固定して 1 区画に並べる（温暖・降雪）。撮影の画面では、対象のタイルが 704x560 の約 (350, 392) に写る。
- 分岐の追加画像（#57）は `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/ex_check.sh` で確かめる。`dist/ami.pak` を入れて起動し、`ingame/ex_sample.nut` を流して開いたままにする。見本は線路の種類（`ex_sample.nut` の既定の `WAYS`）ごとに、Y字分岐と三方分岐を根元の 4 向きで敷き（温暖側 (150,20)、降雪側は x + 512、区画は南へ 40 ずつ）、固定の道具で 26〜35 番に固定した T字・十字と、何もしない T字・十字を並べる。`[check]` の行は、自動で選ばれた絵が固定と同じなら `ok`、通常の絵のままなら `plain`、違えば `got/want`。撮るのは `PORT=<ポート> OUT=work/ex/after bash ingame/ex_capture.sh`
- 壁つきの線の間の渡り線（#101）は `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/crossover_wall.sh`。ゲームの写し（`work/crossover_game/<PORT>/`）に `dist/ami.pak`（`PAK` で替えられる）と iss の線路・架線の pak を入れて起動し、`ingame/crossover_wall.nut` を温暖側 (20,20) に流す。AMI の壁・架線つきの壁・iss の架線の 3 組を、線の並び（back+front・back+center・center+front・3 本）と敷き方（本線を敷き直す・渡り線にも壁・上の線の版で渡り線・通常の版で渡り線・壁の後に渡り線を敷いてから本線を敷き直す）ごとに敷く。続けて `SNOW=1`（降雪側に同じ見本）・`CAPTURE=1`（撮る。`SNOW=1` と合わせると降雪側）・`STOP=1`（閉じて写しを消す）を渡す
- iss の版ごとのカーブ・分岐の絵と並べる検討（#88。決定は「入れない」で、本番の pak には関わらない）は `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/curve_switch_study.sh`。ゲームの写し（`work/study_game/<PORT>/`）に `dist/ami.pak` と iss の線路の pak を入れて起動し、`ingame/curve_switch_study.nut` を流す。続けて `CLASSIFY=1`（分岐のタイルの自動の絵を読む）・`TRAIN=1`（`ingame/curve_switch_train.nut` で列車を走らせ、渡り線の絵を読む）・`CAPTURE=1`（撮る）・`STOP=1`（閉じて写しを消す）を渡す。結果は記録 `docs/records/2026-11-21_ami-curve-switch-variants-study.md`
- 同じポートでゲームが動いていると、`sample_check.sh` は止まる（他のゲームに見本を流さない）。閉じるのは自分で起動したゲームだけ（`STOP=1`。写しの中の exe だけを止める）
- 斜めと行き止まりの角の壁の暗い縦線を消した前後は `docs/wallseam63_*.png`（`C_*` は区画 C の下の端の角、`B_*` は区画 B の T字・十字の角。上が前|後の画面の切り抜き、下が拡大。#63。経緯は記録 [2026-11-21_ami-wall-diag-end-seam](../../docs/records/2026-11-21_ami-wall-diag-end-seam.md)）
- 確認画像は `docs/`。在来線の通常の版は `rail_ballast_*.png`（温暖側・降雪側の見本、レイアウト検証用モードの見本、行き止まりの拡大、T字・十字・分岐のセル、道床の色の前後。2026-11-17）。基盤の版と壁は `rail_base_*.png`（区画 W1〜W3 と、back・front の輪と十字。`layout` はレイアウト検証用モード。`fix_*` は継ぎ目を直した前後の拡大（`_before` が前）。2026-11-17）
- 架線つきの壁は `rail_catenary_*.png`（区画 SE（single）・BE（back）の輪と十字、SE の坂と急坂（`SE_DE`）、区画 WE1（複線の輪）・WE2a（近い斜めの複線）・WE3（行き止まりの並び）、降雪側の WE1（`snow_WE1`）、一部だけ電化した線の境（`upgrade`）、pak128 の `classic_catenary`（上）と並べた直線（`vs_pak128`。画面を 2 倍に拡大）、斜めの線を隣のタイルに並べた 3 本並び（上）と複線（下）の梁のつながり（`diag_beams`。ユーザーの確認用の保存データの (40,346) の辺り。2 倍）、近い斜めの複線で、`twin_catenary` を置く前の分け合うタイルの梁のはみ出しと線の間の柱（`close_pair`。同じ保存データ。2 倍。置いた後は `WE2a`）。`layout` はレイアウト検証用モードで、線を上下 2 本・1px にしてハンガーを足す前の絵（柱・梁の配置とつながりは今と同じ）。2026-11-18）
- 高架と橋脚は `rail_elev_*.png`（区画 VS（single）・VB（back）の輪と十字、VS の行き止まり・1 タイル・坂（`VS_AFC`）、区画 WV1（複線の輪）・WVE1（架線つきの複線の輪）・WV2a・WV2b（近い斜めの複線。画面で縦向き・横向き）・WV3（行き止まりの並び）、区画 J（高架と地上のつなぎ目）、降雪側の VB（`snow_VB`）。`WV2b_before` は斜めの躯体の切り口を直す前で、奥の線の躯体の切り口が手前の線の床の上に三角に出ていた。`layout` はレイアウト検証用モードで、切り口を直す前の絵（配置とつながりは今と同じ）。`pier_cross_*` は高架の下を横切る道路（`road`）と地上の線路（`pier_first` は橋脚の後に線路、`rail_first` は線路の後に橋脚、`split` は線路のタイルを飛ばして橋脚を 2 本に分けたもの。`split` は高架を敷かず橋脚だけ。どれも躯体を浅くする（`ELEV_BODY_D` 1.0 → 0.25）前の形）。2026-11-18）
- 門型の橋脚は、高架の区画のさらに東 80（`sample.nut` の `lay_gate`。原点 (ox + 160, oy)）に、高架の single の区画・区画 WV の並び・道路の区画 R（`Road_050` を高架の直下に並行して通し、十字で横切る。斜めの道路の上の斜めの高架）を、真下の橋脚を門型にして敷く。`GATE_ONLY` を true にすると温暖側の門型の区画だけを敷く。撮るのは `sample_capture.sh` の `G*` の場所
- 門型の橋脚は `rail_elev_gate_*.png`（`AFC`・`B`・`DE`・`IH` は高架の single の区画、`WV1`〜`WV3` は区画 WV の並び、`R1`（南北の高架の下の道路と十字。`R1_zoom` は拡大）・`R2`（東西）・`R3`（斜め）。`layout_*` はレイアウト検証用モードで、梁を躯体に食い込ませる前の高さ（配置とつながりは今と同じ）。`bus_parallel`・`bus_cross` は 2 階建てバスが高架の下の並行の道路と横切る道路を通るところ。2026-11-18）
- 橋とトンネルは、門型の橋脚の区画の南（`sample.nut` の `lay_bt`。原点 (ox + 160, oy + 130)）に、平地から立ち上がる橋（B1。東西・南北）・坂から始まる橋（B2。1 段・2 段）・高架と橋のつなぎ目（B4）・壁だけのトンネル（T1。東西・南北）・架線つきのトンネル（T2）・複線のトンネル（T3）を敷く。`BT_ONLY` を true にすると橋とトンネルの区画だけを敷く（写しを作って `NUT=` で渡す）。`[check] BT` の行は、橋の床・坑口・トンネルの中のタイルの way（`d` の後ろは向き）と壁、電化（`elec`）、橋かトンネルか。撮るのは `sample_capture.sh` の `BT_*` の場所
- `sample_check.sh` は `sample.nut` をコマンドラインの引数で渡すので、Windows のコマンドラインの長さの上限（32,767 文字）に収まるよう、行頭のコメント・字下げ・空行を除いて渡す（橋とトンネルを足して 34,230 バイトになり、そのままでは `Argument list too long` で渡せなかった。2026-11-18）。行頭の空白と `//` で始まる行を消すので、`sample.nut` に複数行の文字列（`@"..."`）を足すと中身が変わる（足すときは 1 行の文字列にする）
- 橋とトンネルは `rail_bridge_*.png`・`rail_tunnel_*.png`（`B1`（平地から立ち上がる橋。拡大）・`B2`（坂から始まる橋の 1 段・2 段）・`B4`（高架と橋のつなぎ目。拡大）・`snow_B2`（降雪側）・`T1`（壁だけのトンネル）・`T2`（架線つき。拡大）・`T3`（複線）、`ramp_before`・`ramp_after`（坂の低い側の灰色の帯を直す前と後。ユーザーの確認用の保存データの (190,184) の辺り。拡大）、`ramp_layout_before`・`ramp_layout_after`（同じ所のレイアウト検証用モード）。`rail_tunnel_layout_*` はレイアウト検証用モード。2026-11-18）
- 保存・ロードやダイアログの見た目はスクリプトで確かめられないので、ユーザーが見る
- 配る pak の読み込みは `GAME_DIR=<検証用のフォルダ> PORT=<ポート> PAKS="<pak>..." bash ingame/beta_check.sh`。`work/beta_game/<PORT>/` の写しに `PAKS`（既定は `build.py` の `KINDS` の種類別の pak 全部から旧描画位置の `ami_rail_old.pak` を除いた全部（ラインナップが増えても追従する。#177）。旧は新と同じ橋・高架に載る way が混ざるので既定に入れず、`PAKS=dist/ami_rail_old.pak` で別に確かめる。zip を確かめるときは `release.py --extract` で展開した pak）だけを入れて起動し、`src/*.dat` の全部の物（way・way-object・橋・トンネル・踏切・車庫・操車場・盛土の建物・道路標識）を 1 つずつ道具で敷いて（行は 1 列に収まらなければ東へ列を増やす）、タイルの物の名前を読む（`ingame/beta_check.nut`）。先頭が `ok <数> items` なら全部敷けた。続けて、読んだ AMI の pak と、ログ（`-debug 3`）の AMI の物の警告を出す（ACCEPTANCE の 6-3）
  - 敷く前に、`ingame/list_addons_check.py` が MCP の道具 `list_addons`（OTRP v64_3 から）の一覧と dat を比べる（#2051）。見るのは名前の抜けと dat に無い `ami_` の物、dat に書いた値段・維持費（月の長さで換算して比べる）・速さ・導入年・引退年（標識・信号の値段は dat の 100 倍）。名所の建物と踏切は一覧に載らないので見ない（「見ていない」と件数を出す。敷く確かめは残る）。メニューに出さない物（`check_lib.is_hidden_way` と `catalog.MENU_HIDDEN_BUILDINGS`）は抜けに数えない。食い違いがあれば、敷き終えた後に終了コード 1。道具の無い実行ファイル（v64_2 以前）では「見ていない」と出すだけ（CI の配る前の検査の版 `ci.env` の `CHECK_SIM` には道具がある。v1.22 以前のタグで流すと、タグの台本に照合が無いので流れない）。年代設定が有効な地図は、買える物しか載らないので失敗にする。`save_compare.sh` が前の版を敷くとき（`SAVE_AS`）は比べない
  - 台本では使っていない道具も v64_3 からある。MCP の `check_electrification` は、始点から終点まで電化した経路が 1 本も無いときに、電化していないマスを返す。始点と終点を手で並べる必要があり、輪になった線路では回り道があると途切れが出ないので、採っていない。スクリプトの `gui.get_screen_coord`（`run_squirrel` から呼ぶ）は、マスの画面の位置を返す（`gui.click` に渡す）
- 版を配る前に、前の版の保存データを新しい版で開いて物の数が変わらないかを確かめる（#1107）: `GAME_DIR=<検証用のフォルダ> PORT=<ポート> OLD_PAKS="<前の版の pak>..." NEW_PAKS="<新しい版の pak>..." bash ingame/save_compare.sh`。pak は両方の版の配る zip を展開した物を渡す。前の版の pak で全部の物を `beta_check.sh` と同じ敷き方で敷いて保存し、新しい版の pak だけを入れた写しで開いて、確かめるのは、物の名前ごとの数が同じこと（送電線の電線は script から名前を読めないので升の位置ごと、車両は車庫の中の編成も含めて名前ごと。#1637）、前の版の pak の物（`makeobj list`）が新しい版の pak にもあること（踏切は名前が script から読めず、数では分からない）、敷いた物が全部数に入ったこと（送電線は電線の升の数が送電線の数以上であること）、開き直したログに AMI の物の警告・エラーが無いこと。`COMPAT=<新しい版の compat.tab>` を渡すと開き直すゲームに読ませて読み替えた名前で比べ、`REMOVED=checks/released_names.tsv` を渡すと「替わる物」が「無し」の物（作り替えで消える物）は無くなっても名前を出して通す（一部だけ減るのは失敗。`release_check.py` は両方を渡す。#1778）。全部通れば 0、どれかが外れたら理由を出して 1（`work/save_compare/<ポート>/` に数えた一覧と読み込みのログ）。旧描画位置の pak（`ami_rail_old.pak`）は別の回にして、新旧の両方に旧の pak だけを渡す。前の版の後に物が増減していたら、`rm -rf work/old_dat && mkdir -p work/old_dat` の後に `git archive <前のタグ> src ingame/beta_check.nut | tar -x -C work/old_dat` で前の版の dat と敷く台本を出し、`OLD_DAT_DIR=work/old_dat/src OLD_NUT=work/old_dat/ingame/beta_check.nut` を渡す（敷く物の一覧を dat から作るため。今の台本は、前の版に無い物を使うことがある）
- 版を配る前に、前の版と dat の値を比べる（#1159）: 物の増減に依らず、上の行の形で `work/old_dat` を出し直してから `python -X utf8 pack/dat_diff.py work/old_dat/src`。物を (obj, name) で突き合わせ、増えた物・無くなった物（名前の変更は両方に出る）・画像以外の値が変わった物を出す。差があるだけなら 0、dat が読めない（0 件）か同じ物が 2 つあれば 1 で終わる

道路の見本は線路と別のゲームで敷く（`sample.nut` はコマンドラインの長さの上限に近いので、道路の区画を足さない）:

```bash
GAME_DIR=<検証用のフォルダ> NUT=ingame/road_sample.nut OUT=work/road_sample BASE_PORT=<ポート> bash ingame/sample_parallel.sh
# 1 台で敷いて開いたままにするなら NUT=ingame/road_sample.nut PORT=<ポート> bash ingame/sample_check.sh（撮るのは PORT=<ポート> NUT=ingame/road_sample.nut OUT=work/road_sample bash ingame/sample_capture.sh）
```

- 絞って敷く（#208）: `ingame/game.sh` に `ROAD_NAMES`（敷く道路。空白区切り。例 `"ami_road_expressway"`）・`CLIMATES`（`temperate` と `snow`。空白区切り）を渡すと、その種類・気候だけ敷く（game.sh が `road_sample.nut` の `ROADS`・`ORIGINS` の行を置き換える。既定は全部）。`SETTINGS` で、写しに入れる GAME_DIR の設定ファイルを替えられる（v64 は `SETTINGS=settings.xml.v64`）。例: `ROAD_NAMES=ami_road_expressway CLIMATES=temperate GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/road_sample.nut bash ingame/game.sh`。`sample_check.sh`・`sample_parallel.sh` には効かない。区画の名前での絞り込みは無い。絞ると残った道路は先頭の枠（南へのずれ 0）に詰まって敷かれるので、`ROAD_SPOTS` の `GE_*`・`EX_*` の座標とはずれる（撮るなら `SPOTS` を自分で指定する）。`road_sample.nut` 以外の NUT に渡すと止まる。`SETTINGS` は #208 の測定のために足した（v64 の設定で起動する）。v64（`flat_512_left_v64`）で、高速道路・温暖だけは起動から敷設まで 14.8 秒、全部は 30.8 秒（1 回ずつ）
- `ingame/road_sample.nut` は道路（`ROADS`）を、温暖側 (20,20) と降雪側 (532,20) に 30 ずつ南へずらして敷く（生活道路・一般道路・幹線道路・高速道路の順）。区画は線路の見本と同じ A・F・C・B・D・E・G に、分岐の自動選択（H。2 本の道路を隣り合わせに並べて渡り口でつないだ形。南北と東西）、分岐の絵の固定（I。T字 4 種と十字を選択 2・1 の順に）、pak128 標準の `Road_050` とのつなぎ目（K）、隣り合う十字（L）。表は `road_sample.nut` の冒頭
- `[check]` の行: 近い斜めの分け合うタイルが way 1 本か（`two_ways=false`）と、区画 H（自動選択の `auto`）・I（固定の `pin1`・`pin2`）・L（隣り合う十字の `west`・`east`）の絵。値は `way_x.get_image_id()`。判定（v64 の仕様）は、H（隣が T字・十字）の自動選択（`auto`）が通常の T字と同じで、固定の `pin1`・`pin2` が通常とも互いとも違えば `ok`、L の十字が通常の十字なら `ok`、M（枝の隣がカーブの T字）の自動選択が `pin1` なら `is1`（`pin2` なら `is2`、通常なら `plain`）

道路を何本か並べた交差点の組み合わせ（2×4〜6×6）は別の見本で敷く（温暖側だけ）:

```bash
SEASONS=temperate:20:20 GAME_DIR=<検証用のフォルダ> NUT=ingame/road_junction_sample.nut OUT=work/junction BASE_PORT=<ポート> bash ingame/sample_parallel.sh
```

- `ingame/road_junction_sample.nut` は道路（`ROADS`）を (20,20) から 22 ずつ南へ、組み合わせ 8 つ（南北の本数 × 東西の本数が 2×1・1×2・3×1・1×3・2×2・2×3・3×2・3×3）を東へ 12 ずつ敷く。`[check]` の行に、十字のタイルごとに通常の十字（`nsew`）か T字の「2」（`nse2` など）かを出す（判定は、同じ見本の中で固定の道具で固定した T字の絵と比べる。2026-12-10 に、分岐の絵が入った dat の pak で流しても、組み合わせ 8 つの十字のタイルはどれも `nsew` だった（`[check]` の行で確認。記録は取っていない）。T字の組み（`T4x2`・`T4x4`）は、固定の T字と一致せず画像番号の行で出る）。撮る場所は `sample_spots.sh` の `JUNCTION_SPOTS`
- `NUT` に `road_sample.nut` を渡すと、撮る場所は `sample_spots.sh` の `ROAD_SPOTS`（`LO_*`・`GE_*`・`TR_*`・`EX_*`）になる。`sample_parallel.sh` は全部敷けたときも 1 台目の報告の要約をログ（`work/parallel/<ポート>.log`）と画面に出し、全文（`[check]` の行）は `OUT/report*.txt` に書く
- 道路の確認画像は `road_*.png`（2026-11-19）。`LO`・`GE`・`EX` は生活道路・一般道路・高速道路。`B`（輪と十字）・`AFC`（行き止まり・1 タイル・斜め）・`DE`（坂と急坂の十字）・`G1`（近い斜め）・`HV`・`HH`（分岐の自動選択。2 本並べた道路の渡り口）・`I0`（T字 nse の固定の 1・2）・`I4`（十字の固定の 1・2）・`K`（pak128 標準の `Road_050` とのつなぎ目）、`GE_L_zoom`（隣り合う十字に、前の T字の形の「2」の絵が出たところ。3 倍）、`*_priority_*`（優先道路の十字）・`GE_4x4_cross_zoom`・`GE_6x6_cross_zoom`（隣り合う十字。記録 [2026-11-20_ami-road-switch-design](../../docs/records/2026-11-20_ami-road-switch-design.md)）、`snow_*` は降雪側、`layout_*` はレイアウト検証用モード、`EX_dash_zoom`（直線と斜めの継ぎ目の破線。4 倍）・`EX_slope_zoom`（坂と平地の継ぎ目。4 倍。この 2 枚は、直線と坂の破線が 1 本抜けていたときのもの）、`EX_dash_*`（2026-11-20 に破線の抜けを直した後。`sheet_before`・`sheet_after` はシートの直線のセルを 3 枚つないだもの、`straight_ew`・`straight_ns`・`slope`・`close_diag` はゲームの画面の 4 倍）

道路の壁・基盤の版・高架・橋脚・橋・トンネルの見本も別のゲームで敷く:

```bash
GAME_DIR=<検証用のフォルダ> NUT=ingame/road_struct_sample.nut OUT=work/struct BASE_PORT=<ポート> bash ingame/sample_parallel.sh
```

- `ingame/road_struct_sample.nut` は道路（`ROADS`）を、温暖側 (20,20) と降雪側 (532,20) に 30 ずつ南へずらして敷く。1 種ずつ東へ、地上の壁（通常の版に `single` の壁。近い斜めの区画 G は `back`・`front`）・地上の複線（基盤の版と同じ版の壁。輪 W1・行き止まりの並び W3・近い斜め W2）・高架（`single` と壁と真下の橋脚。隣り合う十字 L）・高架の複線（WV1〜WV3）・分岐の絵の固定（IB は基盤の版、IV は高架）・橋とトンネル（B1・B2・B4・T1・T3）・橋脚のつながり（P1 は `Road_050`、P2 は AMI の道路、P3 は地上の線路）。表は `road_struct_sample.nut` の冒頭
- `[check]` の行: 区画 G の分け合うタイルの way と壁（way 1 本で向きが 15 なら、通常の版の近い斜め）、複線の角と近い斜めの分け合うタイル（`(2)` は way 2 本で、壁が `twin` になっているか）、橋の床・端と坑口・トンネルの中の way と壁（`bridge`・`tunnel`）、橋脚の区画の地面の way（` / ` の後ろが橋脚の way と道路）、区画 IB・IV で固定した絵の番号（`get_image_id`）
- 撮る場所は `sample_spots.sh` の `STRUCT_SPOTS`（種類ごとに `LO_*`・`GE_*`・`TR_*`・`EX_*`）。126 か所 × 温暖側・降雪側で 252 画面
- 確認画像は `road_struct_*.png`（2026-11-19。一般道路の `WA_B`（通常の版に壁を重ねた輪と十字）・`WP`（基盤の版の複線の輪）・`V_B`（高架の輪と十字）・`VP2`（高架の近い斜めの複線）・`B1`（平地から立ち上がる橋）・`B4`（高架と橋のつなぎ目）・`P1`（`Road_050` の上の橋脚）、高速道路の `T1`（トンネル）、降雪側の `snow_GE_V_B`）と、判断の材料の拡大（`road_wall_close_plain_zoom`・`road_wall_close_base_zoom`・`road_base_pair_corner_zoom`・`road_bridge_girder_zoom`・`road_elev_L_zoom`）、レイアウト検証用モードの拡大（`road_layout_pair_corner_plain`・`road_layout_elev_pair_corner_before`・`_after`・`road_layout_elev_twin_zoom`）。高速道路の中央線の破線の抜けを直した後（2026-11-20）の 4 倍は `road_EX_dash_bridge_zoom`（橋と坂の継ぎ目）・`road_EX_dash_tunnel_zoom`（トンネルの口の前）・`road_EX_dash_elev_zoom`（高架の複線）

路面軌道の見本も別のゲームで敷く（石畳の版は `SUFFIX=_stone`。80 と 40 を並べる見本は `SEASONS=temperate:20:20 NUT=ingame/tram_speeds.nut BASE_PORT=<ポート>` に `SPOTS` を指定して `sample_parallel.sh`。区画の表は nut の冒頭）:

```bash
GAME_DIR=<検証用のフォルダ> NUT=ingame/tram_sample.nut OUT=work/tram BASE_PORT=<ポート> bash ingame/sample_parallel.sh
```

- `ingame/tram_sample.nut` は、線路の見本と同じ区画（A・F・C・B・D・E・G・I・H）を、土の上と、AMI の道路 3 種・pak128 標準の `Road_050` の上（道路を先に敷いて同じ経路に重ねる）に、温暖側 (20,20) と降雪側 (532,20) で 30 ずつ南へずらして敷く。土の上の区画には、橋脚とのつながりの区画 P もある。表は `tram_sample.nut` の冒頭
- `[check]` の行: 区画 G の分け合うタイル（道路の上では道路と路面軌道で `two_ways=true` になる）、区画 I の固定の絵、区画 H の自動選択の絵（通常の T字と同じなら `(plain)`）、道路の上の区画で道路が残っているか（`road=`）、区画 P のタイルの way
- 撮る場所は `sample_spots.sh` の `TRAM_SPOTS`（`GR`・`LO`・`GE`・`EX`・`ST` は土・生活道路・一般道路・高速道路・`Road_050` の上）。47 か所 × 温暖側・降雪側で 94 画面
- 路面軌道の架線（#376）は `GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/tram_catenary.sh`。一般道路の上・土の上・生活道路の上に路面軌道と架線を敷き（道路の組には、路面軌道だけが曲がる丁字・十字の区画 I もある）、電化の路面電車の車庫を建てる。`CAPTURE=1`（区画と走る電車を撮る）・`TOOLBAR=1`（鉄道と路面軌道のメニューを撮る）・`STOP=1`（閉じて写しを消す）。区画の表は `ingame/tram_catenary.nut` の冒頭、`[check]` の行は電化（`elec`）と使った車両。Y字・三方分岐の線は `WAYS='[["ami_tram", "ami_tram_catenary"]]' ... bash ingame/ex_check.sh`
- 確認画像は `tram_*.png`（2026-11-20）。`GE_B`・`EX_B`・`ST_B`・`GR_B` は輪と十字（一般道路・高速道路・`Road_050`・土の上）、`GE_B_zoom` はその十字・カーブ・T字の 4 倍、`GE_AFC`・`GR_AFC`（行き止まり・1 タイル・斜め）、`GE_DE`（坂と急坂）、`GR_G1`・`GE_G1`（近い斜め）、`GR_I`（十字の固定の 1・2）、`GR_H0`（分岐の自動選択）、`switch_H0_zoom`（左が分岐の絵あり、右が無し。5 倍）、`GR_P`（橋脚の列を横切る）、`snow_*` は降雪側、`layout_*` はレイアウト検証用モード

歩道の見本も別のゲームで敷く:

```bash
GAME_DIR=<検証用のフォルダ> NUT=ingame/sidewalk_sample.nut OUT=work/sidewalk BASE_PORT=<ポート> bash ingame/sample_parallel.sh
```

- `ingame/sidewalk_sample.nut` は、道路 4 種（AMI の 3 種と pak128 標準の `Road_050`）ごとに 14 ずつ南へ、温暖側 (20,24) と降雪側 (532,24) に敷く。区画は交差点の四隅（R）・広場と 1 タイル（Q）・坂（S）・急坂（T）・斜めの道路（D）・道路と運河の横切り（X。運河は pak128 の `canal_020`）。表は `sidewalk_sample.nut` の冒頭
- `[check]` の行: 歩道を敷いた後も道路の向きと絵が変わらないか（`road=same`）、歩道の waytype（3 が `water`）、交差点の隣の歩道の向き（`corner(5,1)=9` は西と北）、区画 X の横切ったタイル（`objs` の 29 が踏切、`canal_tile` は運河に置き換わったか）
- 撮る場所は `sample_spots.sh` の `SIDEWALK_SPOTS`（`LO_*`・`GE_*`・`EX_*`・`ST_*`）。24 か所 × 温暖側・降雪側で 48 画面
- 確認画像は `sidewalk_*.png`（2026-11-20）。`GE_R`・`ST_R`・`LO_EX_R`（交差点の四隅。`ST` は `Road_050`）・`GE_R_zoom`（道路との境の 4 か所。5 倍）・`GE_Q`（広場と 1 タイル）・`GE_ST`（坂と急坂）・`GE_D`（斜めの道路）・`GE_X`（横切り）、`snow_GE_R` は降雪側、`layout_*` はレイアウト検証用モード

歩道の種類・高架の歩道・歩道の柵の見本（#119）は、1 台のゲームを開いたままにして敷いて撮る:

```bash
GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/sidewalk_struct.nut bash ingame/game.sh
PORT=47300 SNOW=1 NUT=ingame/sidewalk_struct.nut bash ingame/game.sh RUN   # 降雪側（SNOW=1 は OX に 512 を足す）
PORT=47300 OUT=work/sw119 SPOTS="F1:22:37 E1:25:48" bash ingame/game.sh CAPTURE
PORT=47300 bash ingame/game.sh STOP
```

- **季節の絵を撮るときは `MONTH=<1〜12>`（1 = 1 月）を付ける**（`game.sh` と `checkmap_shot.sh`。#1893）。`game.sh` は起動・`RUN` なら見本を敷いた後、`CAPTURE` なら撮る前に、その月まで早送りする（`ingame/month_wait.py`。過ぎた月なら翌年まで。`MONTH_TIMEOUT` 秒〔既定 900〕でならなければ失敗）。指定しなければ月は進めず、今までと同じ画面になる。1〜12 の外は起動の前に止まる。掛かる時間は 200 倍で 1 か月あたり 2〜3 秒（`flat_1024_left_3` の見本。2026-12-30、addon_check の OTRP v64_3。検証マップは 9 か月で 27 秒）。季節の区切りは 12〜3 月が冬、4〜5 月が春、6〜9 月が夏、10〜11 月が秋
  - 風景集の `gallery_shots.sh` と谷の `valley_shots.sh` は、指定が無ければ 6 月（夏）まで進め（町の公園の `park-town` は 4 月で、続けて 10 月の 1 枚も撮る。`MONTH` で替わるのは先の 4 枚だけ。#2081）、`MONTH` で月を替える（#1901）。`valley_shots.sh` は指定したとき画像の名前に `_m01` の形の札を付ける。`gallery_shots.sh` は名前が変わらず `gallery/<テーマ>/` を書き換える
  - 早送りの間も車両は走るので、車両の位置は変わる。止めて撮るときは、月を進めた後に止める（早送りは終わりに速さを 1 にするので、先に止めていても動き出す）
  - 市がある地図では建物が建て替わる（[`script-api.md`](../../docs/reference/script-api.md) の「市の建物を置いた後に月を進める」）。撮る物が変わっていないかを画像で見る
  - 過ぎた月を指定すると年が変わり、画面の下に年の知らせや新車の知らせが流れる
  - 等速の 1 か月は約 9 分（524288 ticks）。長く開いたままにすると次の月へ進むので、撮るときの呼び出しにも `MONTH` を付ける
- `ingame/game.sh` は、`work/game/<PORT>/` に検証用のフォルダの写しを作って起動する（`GAME_DIR` には書き込まない）。`RUN` で動いているゲームに見本を流し、`CAPTURE` で場所ごとに撮り、`STOP` で閉じて写しを消す。同じ `PORT` で別の地図のゲームが動いていて起動を断ったら、その後の `RUN`・`CAPTURE` も断る（`STOP` で閉じるか、動いている地図を `SAVE=` で指定する。#2226）。`OX` を渡すと、見本の行頭の `local OX = <数>;` を置き換える（`SNOW=1` は、`OX` を渡さなければ見本の `OX` に 512 を足す）
- ゲームで保存したデータは `work/game/<PORT>/save/` にあり、`STOP` で写しごと消える。開き直して確かめるときは、`STOP` の前に `.sve` を写しの外へ写し、次の起動で `SAVE=<名前> SAVE_FILE=<写した .sve の絶対パス>` を渡す（#2062）
- Git Bash の `rm -rf` は、ジャンクションの先の中身を消さない（coreutils 8.32 を仮のフォルダで確かめた。2026-12-24）
- `OX` を渡す（`SNOW=1` も）見本には、行頭の `local OX = <数>;` のほかに `function gz(x)`（置き場の高さを返す関数。手本は `ingame/sidewalk_struct.nut`）が要る。温暖側へずらすだけでも、試しの見本でも同じで、無ければ敷く前に止まる（#928）。`OX` を使わない見本には要らない
- `CAPTURE` の `SPOTS`（`名前:x:y`）は地図の絶対のタイル座標で、見本の原点（`OX`・`OY`）からの相対ではない。原点から (dx, dy) の所は `OX+dx:OY+dy` と書き、`OX` を渡して敷いた場所を撮るときは x もずらした後の値にする。名前が大文字と小文字だけ違う（`a3` と `A3`）と Windows で同じファイルになるため、撮る前に止まる（#2105）
- 環境変数 `SNOW`（`game.sh`・`depot.sh`・`crossover_wall.sh`・`waytype_sample.sh` 経由の `narrow.sh` など）は「降雪側（x+512 の台地）に敷く」の印で、値は `1`（降雪側）か未指定・`0`（温暖側）だけ。それ以外（`true`・`2` など）は、以前は黙って温暖側に敷かれたが、`snow_env_check`（`nut_lib.sh`。#840）が敷く前に止める。別の意味の `SNOW` をシェルに export していて当たったら `unset SNOW`（`STOP=1` は `SNOW` を読まないので通る。`game.sh` は `NUT` も渡すと止まる）。
- NUT の中の `local SNOW`（`crossing_sample.nut` の区画 M を敷かない原点の番号）や `before_after.sh` の敷き方の `SNOW` の列は、NUT・一覧の中の値で、この環境変数とは別（環境変数は Squirrel に渡らない）。なお `SNOW=1` を export したままだと、`OX=20` を渡した `game.sh` は「SNOW=1 の OX は降雪側の台地（512 以上）にする」で止まる
- `game.sh` は、起動・`RUN`・`CAPTURE`・`STOP` のどれも `PORT` が要る（無いと何もせずに止まる。閉じるときも、起動したときと同じ `PORT` を渡す）。ほかの起動スクリプトと同じ形の環境変数 `STOP=1`・`RUN=1`・`CAPTURE=1` も、引数と同じに扱う（#326）。`ingame/` のほかの起動スクリプトも、`PORT`（`sample_parallel.sh` は `BASE_PORT`）に既定値が無く、無いと起動も接続もせずに止まる（#954）
- ゲームを起動するスクリプト（`game.sh`・`sample_check.sh` など）の出力を、パイプ（`| tail`・`| cut` など）でつながない。子のゲームがパイプを握り続けて、コマンドが終わらない。出力はファイルに向けて（`> work/x.log 2>&1`）、終わってから読む
- 相対パスの `ingame/…`（`NUT` など）は、アドオンのディレクトリで使う
- 前後の撮り方、前の pak の作り方、作業の注意（片付け・ブランチへの道具の取り込み）は、スキル [way-addon-build](../../.claude/skills/way-addon-build/SKILL.md) の [4 章](../../.claude/skills/way-addon-build/SKILL.md#4-確かめ方) と [6 章](../../.claude/skills/way-addon-build/SKILL.md#6-作業の注意)
- `ingame/sidewalk_struct.nut` は、温暖側 (20,20) と降雪側 (532,20) に、舗装の種類（P）、地上の柵（F1 道路の両脇・F2 L字・F3 広場・F4 坂・F5 T字）、高架（E1 高架の道路の両脇・E2 地上の道路を横切る・E3 L字）を敷く。表は `sidewalk_struct.nut` の冒頭
- `ingame/sidewalk_slope_elev.nut`（#799）は、地上の歩道の 2 段の坂（階段）から高架の歩道へつなぐ所を、温暖側 (20,20) に敷く（A 柵なし・B 柵つき）。降雪側は `SNOW=1`。撮る場所は A が (OX+2, OY+9)、B が (OX+8, OY+9)（`GAME_ARGS="-screensize 1600x1000"` で起動して zoom 3）。`build_way` では坂と高架の向きがつながらない（[roadside.md](docs/objects/roadside.md) の高架の歩道の行き止まり）
- `[check]` の行: 高架の歩道のタイル（高さ 2）の way と柵、地上の歩道の way と柵
- 確認画像は `sidewalk119_*.png`（2026-11-21）。`P_*` は舗装の種類、`F_*` は地上の柵、`E_*` は高架、末尾が気候（`temperate`・`snow`）

塗りを実装する前に、レイアウト検証用モード（部品ごとに画像で見分けやすい単色で塗る）で、部品の配置とタイルどうしの接合を確かめる（[ADR 0005](../../docs/adr/0005-ami-render-tool-conventions.md)）。

## 重ねの総当たり（縁の点線・線を探す。#1298）

`checks/sweep_overlay.py` は、シートをゲームに近い順（全タイルの way → タイルごとの物と手前の絵。橋の下の切り抜きは再現しない）で重ね、下の層（地面・下の way・奥のタイル）が 1〜2px の筋で見える所を拾う。版を公開する前や、縁の形を変えた後に**手で流す**（CI と `check.sh` には入れない）。要る物は Python と numpy・Pillow だけで、Blender もゲームも使わない。`--all` の子のプロセスは優先度「低」で動くので、描画と重ねると描画と同じ扱いで CPU を分け合う（急ぐ描画があるときは重ねない）。

```bash
python -X utf8 checks/sweep_overlay.py --all            # 全区分を 2 本ずつ並べて流し、まとめる（1 本は 1 分ほど、全部で 20 分ほど。本数は --jobs）
python -X utf8 checks/sweep_overlay.py --list           # 区分:waytype ごとの場面の数
python -X utf8 checks/sweep_overlay.py --group slope:road --shard 1/2   # 1 本だけ。--only <物の正規表現> で絞る
python -X utf8 checks/sweep_overlay.py --report         # 手で分けて流した出力をまとめる
python -X utf8 checks/sweep_overlay.py --self-test
```

- 出力は `work/sweep128/`（`--out` で変える）。`contactNN.png` が形の近い物ごとの代表の一覧で、左上の番号が `groups.tsv` の行。無いシートの物は「絵が無い物」に数える
- 区分は `way`・`wayobj`（下の way に重ねる物。路面表示を含む）・`slope`（1 段・2 段・続きの坂）・`parallel`（並べて敷いた 2 本）・`boundary`（高架と地上の境）・`bridge`・`tunnel`・`building`・`crossing`。場面は `checks/overlay_scenes.py`
- 拾った物は崩れとは限らない（意図した白線・目地も掛かる）。一覧を見て、怪しい物は**等倍のゲーム画面で確かめる**
- 前に見て「変えない」と決めた形は `checks/sweep_overlay.allow.tsv` に理由を付けて足し、直したら行を消す。行に当たった物と場面は丸ごと拾わないので、範囲は絞る
- **拾えない物**: 同じ 1 枚の絵の中の色の崩れ・孤立した画素、長さ 14px 未満（か 8 画素未満）の欠け、細い線（架線・柱）の間、下の層との色の差が小さい所。車庫（口の向きと下の way の組を画面で見る）、車両、信号・標識、建物どうしの隣り合わせ、分岐の絵（`diagonal[close]`・分岐の追加画像）も見ない。地下表示の背景も再現しない。中央分離帯の 4 車線は 2 マスの組でなく同じマスに奥の壁を重ねる。斜め・坂のホームは見ない。踏切は夏だけ見る（dat の `[1]` は雪でなくアニメの 2 こま目）

## 多マスの建物の合成（#1921）

`checks/compose_building.py` は、建物の dat の `dims` と `backimage`・`frontimage` を読み、シートのセルをゲームと同じ位置と順で 1 棟に並べた PNG を作る（地面は単色。見本や、升の境の欠けの確かめ用）。要る物は Python と numpy・Pillow。

```bash
python -X utf8 checks/compose_building.py ami_hangar_3x3                    # 全部の向き → work/compose/ami_hangar_3x3.png
python -X utf8 checks/compose_building.py ami_hangar_3x3 --layout 1 --snow  # 向き 1 の雪。--out <パス> もある
```

- 高さが 2 段以上の絵と、アニメの 2 コマ目からは合成しない（AMI の建物に 2 段の絵は無い。あれば止まる）
- 下の way や隣の建物は重ねない（重ねた見え方は「重ねの総当たり」かゲームの画面で見る）

## pak の欠けと参照先の検査（#1843）

`check.sh` が pak を作った後、ゲームも本体も使わずに pak を読む（`tools/ci/check_pak_refs.py`。所要は 1 秒ほど。手元の Windows でも動く）。

- ノードの木がファイルの終わりでちょうど終わらなければ失敗にする（末尾の 1 バイトの欠けや、後ろの余り）
- 参照（トンネルの `way=`、車両の貨物など）の相手が、一緒に置く pak に無ければ失敗にする。pak の外（pakset）にある相手は [`checks/pak_external.tab`](checks/pak_external.tab) に `<種類><タブ><名前><タブ><理由>` を足す。行が要らなくなったら失敗にする
- `--self-test` で、末尾の欠け・半分・空・余り・参照先の名前の違いが失敗することを毎回確かめる

## 画面を出さない本体での読み込みの検査（#236）

`check.sh` の最後（pak を作った後）で、画面を出さない OTRP 本体（Makefile の `BACKEND=posix`）に配る pak を読ませ、出力の文字列で失敗を見つける（`tools/ci/check_pak_load.py`。調査と判定の表は記録 [2026-11-24_headless-pak-load](../../docs/records/2026-11-24_headless-pak-load.md)）。

- 種類別の pak（`dist/ami_*.pak`）を全部一緒に読み、全部入りの `ami.pak` は単独で読む（一緒に置くと名前が重複する）。pakset は本体の `tests/simutrans-test-base.zip`。所要は 1 回 3〜5 秒
- 失敗にするのは、`FATAL ERROR`（参照切れ・ROOT の大きさ）・`ERROR:` で始まる行（空・壊れたファイルなど。画面がないことを知らせる `modal_dialogue` の行は除く）・`skipping unknown`・`is overlaid`・`Reading addon object data failed`・`sent query:`（使用状況の送信）など。時間切れ・合図なしの終了（異常終了）・渡した pak ごとの「読んだ」行が無いとき・使用状況を送らない印（`statistics log is not send.`）が無いときも失敗にする。見つけられない物（絵の画素・必須の絵の書き忘れなど）は記録の表のとおり（半分で切れた pak は下の名前の比較と上の欠けの検査が、末尾が数バイト欠けた pak は欠けの検査が見つける）。見た目とつなぎ目は `pak_dev` のゲームで見る
- 検査の自己確認として、車両を持つ `ami_ropeway.pak` から壊した pak を作り、空・ROOT の大きさ・参照切れ・名前の重複・登録されない物・半分で切れた pak・余る物・名前の違い・車両の欠けのそれぞれで失敗することを、疑似の本体でのハング・すぐ終了・異常終了・合図なしの判定と合わせて毎回確かめる（`--self-test`）
- **名前の比較（#245・#1843）**: `--makeobj makeobj` を渡すと、scenario（`tools/ci/pak_names_scenario/`）で、`makeobj list` の way・way-object・tunnel・bridge・roadsign・building・vehicle の名前を 1 つずつ本体に引く（`way_desc_x(名前).is_valid()` など）。引けない名前は「登録されていない」で失敗にする。出力に何も出さずに物を捨てる壊れ方（半分で切れた pak など）を見つける。crossing は本体に API が無いので比べない。道具の一覧に出す building は駅系と名所だけなので、ほかの building を足して「一覧に出ない」と出たら、直すのは scenario の側。調査は記録 [2026-11-24_pak-names-compare](../../docs/records/2026-11-24_pak-names-compare.md)
  - 引けるのに道具の一覧（`get_available_*` など）に出ない物（アイコンの無い way など）も失敗にする。わざと出さない物は [`checks/pak_hidden.tab`](checks/pak_hidden.tab) に `<種類><タブ><名前><タブ><理由>` を足す。一覧の物が道具の一覧に出るようになった・pak から無くなったときも失敗にする
  - pak に無いのに道具の一覧に出る名前（pakset だけの起動を引いて求める）も失敗にする
- 起動の前に毎回 `settings.xml` を消し、作業フォルダは毎回新しく作る（本体は `settings.xml` の記録で使用状況を外へ送るため）
- **CI（Linux）**: 本体を `ci.env` の `HEADLESS_SIM`（`otrp:<128na/simutrans のコミット>`）から `tools/ci/setup-headless-sim.sh` でビルドし、`actions/cache` に載せる
- **手元（Windows）**: 本体を MinGW でビルドして渡したときだけ動かす（渡さないと飛ばす）。本体の一時の worktree で `config.default` に `BACKEND = posix`・`OSTYPE = mingw` などを書いて PowerShell から `make`（作り方は親フォルダの `otrp-dev/dev/build.md`）、`HEADLESS_SIM_BIN=<sim.exe> HEADLESS_PAKSET=<本体の tests/simutrans-test-base.zip> bash addons/ami/check.sh`。`sim.exe` の DLL は MSYS2 を入れた場所の `mingw64/bin` から探すので、`PATH` に足しておく。ゲームの検証環境とポートは使わない

## 一覧のページ

AMI の全部の物を絵つきで見る静的なページを、dat・シート・訳の表から作る（[`pack/lineup_page.py`](pack/lineup_page.py)。[#1601](https://github.com/128na/simutrans-addon-dev/issues/1601)）。アドオンのディレクトリで:

```bash
python -X utf8 pack/lineup_page.py
```

- `work/lineup_page/index.html` をブラウザで開く。種類・waytype・pak での絞り込みと、名前での検索ができる。要るのは Pillow と numpy だけ
- pak の絞り込みは、種類ごとの pak（`build.py` の `KINDS`）で分ける。配布の zip に無い全部入りの `ami.pak` は出さない。旧描画位置の pak の物には、別の zip の印を付ける。選択肢の日本語は `release/readme.txt` の「主な中身」の行から読む（`ami_rail_old.pak` だけは `PAK_LABELS`）
- 新しい dat は、手を入れずに載る。dat の読み・種類・費用・pak の分け方は `lineup.py` と同じ物を使う
- 「メニュー」の欄は dat の `obj`・`type`・`waytype`・`system_type`・`icon=` から決める（`menu`。pak128 の `menuconf.tab` の並びと本体の `fill_menu`）。「公共事業者だけ」は名所（`type=cur`）に付く
- `-o` のフォルダで消すのは、前に自分で作った絵だけ（`lineup_page_files.txt` に名前を書いておく）
- 一覧に出ない物・名前（日本語と英語）の無い物・絵の無い物があると失敗する（`--check` は確かめるだけ。`check.sh` が流す）
- アイコンの無い物（建物・踏切・車両の一部）は、置いたときの絵を出す
- 景観の見本の頁（`/ami/gallery/`。#1824）は [`pack/gallery_page.py`](pack/gallery_page.py) が `gallery/` のテーマから作る。テーマの画像と使った物は `ingame/gallery_shots.sh` で撮り直す（物を改名・削除すると頁を作る段で失敗する）
  - **撮る前の確かめ**（#1866。公開する画像は細部まで見られる）: 近景を 2 倍に拡大し、升のつなぎ目を順に見る。
    - `used.json` の `pak128` の物を 1 つずつ見る。AMI に同じ役目の物（バス停・川と滝・駐輪場・架線・柵・街灯・踏切・橋）があれば AMI の物にし、残すなら理由を言えること（車両は AMI に無い）。
    - 道の格の違う交差点は、格の高い道の絵になること（台本では格の低い道を先に敷く）。
    - 柵・塀・路肩・縁石が、角・坂・階段・建物の脇で切れていないこと。歩道の柵は両側に立つので、階段の上り口のマスは片側の版（`_back`・`_front`）にし、デッキの行き止まりを閉じる横の柵は出ないので、建物で受ける（`ami_wall_sidewalk_single` の端の絵を高架の歩道の上で撮って確かめた。2026-12-29、[`ingame/station_city_sample.nut`](ingame/station_city_sample.nut)）。階段の坂のマスにも柵を敷く。
    - 踏切の架線は線だけの版（`ami_wall_rail_wire_catenary`）を先に張る（柱つきは道の上に柱が立つ。[`docs/objects/rail.md`](docs/objects/rail.md)）。
    - 場面の大きさに合う物か（小さな町の駅に都市の屋根つき駐輪場を置かない）。
    - 走る車の排気の煙の粒が、主役の車に重なって写っていないこと（壊れた絵に見える）。台本で確かめるなら、時間を止めた後に、画面に写る範囲の升の物（地面の上下の高さも。[`script-api.md` の 20 章](../../docs/reference/script-api.md#20-敷く呼び出しと台本の決まり)）の `get_type()` が 3〜5（煙。本体 v64_3 の `obj/simobj.h` の `wolke`・`sync_wolke`・`async_wolke`。車の排気は `obj/wolke.h` の `sync_wolke`）の物を数え、0 になるまで時間を進めて止め直す。工場の煙も同じ `sync_wolke` なので（本体 v64_3 の `simfab.cc`、コードの読み）、煙を出す工場は数える範囲に入れない（[`ingame/suburb_road_gallery_sample.nut`](ingame/suburb_road_gallery_sample.nut) と `ingame/gallery_shots.sh` の `RETRY`。2026-12-29、OTRPv64、#1849）。
    - 道・線路・電線の端が、画面の中で理由なく切れていないこと。
- 公開は [`addon-pages.yml`](../../.github/workflows/addon-pages.yml)。PR では作れることだけを確かめ、main に入ると GitHub Pages の `/ami/` に出す。Pages が無効の間は出す段を飛ばす。有効にするのは、リポジトリの Settings → Pages の Source を「GitHub Actions」にし、この workflow を main で手で流す（AMI か `tools/` を変える変更が main へ入ったときにも流れる。`.md` と `docs/` だけの変更では流れない）

## クラウドの Claude Code での検査

クラウドの Claude Code（Claude Code on the web）でも、`check.sh` を最後まで（pak の組み・画面を出さない本体での読み込みまで）回せる。描画は下の「クラウドの Claude Code での描画」、ゲームの画面を撮るのは「クラウドの Claude Code でゲームの画面を撮る」。クラウドの画面は案の下見に使ってよい。合格の判断は手元の画面で行う。

- 道具は `setup-cloud.sh` で前もって入れる。環境のセットアップスクリプト（リポジトリが並ぶフォルダで始まり、root で流れる）に次を書く。apt の開発用ライブラリ、Pillow・numpy、ruff、dat_linter・makeobj・画面を出さない本体（`ci.env` の版）を入れ、makeobj は `/usr/local/bin` にもリンクする

  ```bash
  if [ -f simutrans-addon-dev/addons/ami/setup-cloud.sh ]; then
    bash simutrans-addon-dev/addons/ami/setup-cloud.sh
  fi
  ```

- クラウドでは `gh release download` が GraphQL の拒否で通らないので、dat_linter は配布物の URL から、makeobj は `ci.env` の `MAKEOBJ_FALLBACK_URL`（本家 125.0 と同じ 60.12 の Linux 版。SourceForge）から取る（`tools/README.md` の「CI の道具」）
- 入れた後は、手元と同じく `bash addons/ami/check.sh` を流す

## クラウドの Claude Code での描画

クラウドでは、案の見本を Blender で描いて下見できる（[#1243](https://github.com/128na/simutrans-addon-dev/issues/1243)）。**本番の絵（`src/`）は手元で描く。** クラウドは GPU が無く Mesa で描くので、手元の絵と輪郭は同じでも縁と影の画素が違う（差の大きさは [PR 1226](https://github.com/128na/simutrans-addon-dev/pull/1226) の記録 `2026-12-24_ami-depot-ideas.md`）。

用意は描くときにだけ流す（root。リポジトリの直下で）。Xvfb と Mesa、PyPI の bpy（版は `ci.env` の `BPY`）を入れ、`/usr/local/bin/blender` を作る。下の道具は、手元と同じく `blender` で呼べる。

```bash
bash addons/ami/setup-cloud-render.sh
```

```bash
cd addons/ami
blender -b --factory-startup --python-exit-code 1 --python blender/render.py -- ami_rail_depot
python3 -X utf8 ../../tools/blender/render_parallel.py ami_rail_depot ami_road_depot
blender -b --factory-startup --python ../../tools/blender/special_preview.py -- src/ami_rail_depot.png 4 /tmp/special.png
```

- かかる時間の目安（2026-12-24、GitHub Actions の Ubuntu 24.04・4 コアで確かめた。クラウドの実機は [#1219](https://github.com/128na/simutrans-addon-dev/issues/1219) の試しで案 1 つが 2〜3 分）: 用意が約 30 秒、車庫のシート 1 枚が約 3 分 15 秒。4 コアでは描画の枠が 1 つなので、`render_parallel.py` に何枚渡しても 1 枚ずつ描く（4 枚で約 13 分）。
- クラウドの実機でも、この手順で用意できた（apt と Python 3.11 の取り寄せも通った。描画の用意は多くが 10〜27 秒、長いもので約 1 分〜2 分以内。2026-12-27、PR [#1536](https://github.com/128na/simutrans-addon-dev/pull/1536)〜[#1544](https://github.com/128na/simutrans-addon-dev/pull/1544)・[#1546](https://github.com/128na/simutrans-addon-dev/pull/1546) の本文の実測）。
- `render.py` は `src/` のシートと控え（`*.icon_cells.txt` など）を上書きする。描いた絵は `/tmp` か `docs/records/` の置き場へ写し、`git checkout -- src` で戻す（コミットしない）。
- ゲームでの見え方の下見は `tools/zoom_preview.py`（色の段・夜・縮小。`tools/README.md`）。Blender は要らない。建物と下の道は `--under`・`--over` で重ねる。上のフォルダのまま、車庫と線路の例:

  ```bash
  python3 -X utf8 ../../tools/zoom_preview.py src/ami_rail_depot.png --back 0,0 --front 1,0 --offset=-64,-96 --under src/ami_rail_ballast.png@0,5@-64,-32 -o /tmp/zoom.png
  ```

- 下見はゲームの画面ではない。車両の出入り、隣の升や上の高架との重なりは分からない。
- 案の依頼文には、日本の風景に合うことを条件に書く（pak256 は特定の国に寄せないので、様式の手本にはしない）。

## クラウドの Claude Code でゲームの画面を撮る

画面の無い Linux でも、OTRP を SDL2 で組んで仮想の画面（Xvfb）で動かせば、内蔵の MCP の `capture_screen` で撮れる（[#1243](https://github.com/128na/simutrans-addon-dev/issues/1243)）。本体は改修しない。

用意は撮るときにだけ流す（root。リポジトリの直下で）。本体（`ci.env` の `HEADLESS_SIM` のコミット）、テーマ、言語、pak128（`PAK128_URL`）を `~/.cache/simutrans-addon-dev/cloud-game` に置く。

```bash
bash addons/ami/setup-cloud-game.sh
```

```bash
cd addons/ami
bash ingame/cloud_shot.sh ingame/cloud_sample.nut /tmp/shot.png
```

- かかる時間の目安（2026-12-24、GitHub Actions の Ubuntu 24.04・4 コア）: 用意が約 3 分（置き場は約 600 MB）、撮影が pak の組みを入れて 1 枚約 50 秒。用意済みなら 2 回目の用意は数秒。`ci.env` の版や `setup-cloud-game.sh` が変わったら、撮る前に用意を流し直す。
- `cloud_shot.sh` は今の `src/` から `dist/ami.pak` を組んで（`PAK=<pak>` で差し替え）、16 四方の平らな地図で起動し、nut を流して 1 枚撮って閉じる。敷く物と撮る場所は、`ingame/cloud_sample.nut` を写して変える。画面の大きさは `SCREEN=800x600` などで変える。
- 明るさは固定して撮る（昼と夜の切り替えは止める）。既定は昼。夜は `DAYNIGHT_LEVEL=4`（0〜9。車庫の窓のような夜に光る色が点く）。
- 雪は `ingame/cloud_sample_snow.nut` を渡す（地図の気候を寒帯にしてから、同じ物を敷く。地面・線路・道路・建物が雪の絵になる）。

  ```bash
  DAYNIGHT_LEVEL=4 bash ingame/cloud_shot.sh ingame/cloud_sample.nut /tmp/night.png
  bash ingame/cloud_shot.sh ingame/cloud_sample_snow.nut /tmp/snow.png
  ```
- クラウドで描き直した絵を撮るときは、`render.py` で描いた後、`git checkout -- src` で戻す前に撮る。
- **クラウドの画面は案の下見に使ってよい。合格の判断は手元の画面で行う。**
- 手元との比べ（2026-12-24）: 同じ nut・地図・`SCREEN` で、手元の v64 と GitHub Actions の Ubuntu 24.04 の画面を撮り、道具バーと状態バーを除く地図の部分（y=32〜778）を比べた。昼・夜・雪のどれも違う画素は 0 だった。道具バーと状態バー（テーマ・言語・フォント）は違う。比べたのは平らな地図の線路・道路・車庫だけで、水面・坂・樹木・車両は比べていない。
- 手元の検証（`ingame/` のほかのスクリプト）との違い: 地図が小さく高さも坂も無い、pak128 は 2.8.1 で手元の検証のフォルダの物と同じとは限らない、本体は Windows 版でなく Linux の SDL2 版。
- クラウドの実機でも、この手順で用意できた（約 1 分半〜2 分。2026-12-27、PR [#1536](https://github.com/128na/simutrans-addon-dev/pull/1536)〜[#1544](https://github.com/128na/simutrans-addon-dev/pull/1544)・[#1546](https://github.com/128na/simutrans-addon-dev/pull/1546) の本文の実測）。通信の設定で言語の取得だけが失敗することがあり、その場合は英語のまま続く（[#1540](https://github.com/128na/simutrans-addon-dev/pull/1540)）。
- 試しの dat で pak を組むときは `makeobj pak256`（AMI の `src/` のシートは 256px のセル）。`pak128` で組むと絵が切れる（[#1537](https://github.com/128na/simutrans-addon-dev/pull/1537)・[#1541](https://github.com/128na/simutrans-addon-dev/pull/1541)）。
- 気候を寒帯にした地図などで所持金が足りないと坂を作れない。坂を先に作るか、フリープレイ（起動の引数 `-freeplay`。`cloud_shot.sh` には口が無いので写しに足す）にしてから敷く（[#1541](https://github.com/128na/simutrans-addon-dev/pull/1541)・[#1543](https://github.com/128na/simutrans-addon-dev/pull/1543)）。

## カタログ（見て回る保存データ。#203・#1349）

すべての物を見て回る**検証マップ**を、版ごとに 1 本のコマンドで作る。リリース前の確かめに使う。**OTRP v64 系（`sim-WinGDI64-OTRPv64_3_1.exe`）用**（保存形式は v64。フォークの試し版 `OTRPv64_3.exe` は保存形式が違い読めない）。土台は `pak_dev/save/flat_1024_left_3.sve`（1024 四方・左側通行。x<512 が温暖で高さ 0、x≥512 が降雪の高さの台地で高さ 8）。

- 土台の地図の控えは [`ingame/maps/`](ingame/maps/) にある（`flat_512_left_v64.sve` と `flat_1024_left_3.sve`。検査を CI で流すため（[#1369](https://github.com/128na/simutrans-addon-dev/issues/1369)）。どちらも v64・pak128 の保存データで、手元の名前やパスは入っていない）。**検証用の保存データはリポジトリに入れない決まりの例外は、この 2 つだけ**（2026-12-25、ユーザーの決定）。ほかの保存データは足さない。（本体の自動テストから写した CI 用の空の地図 `tools/ci/pak_names_scenario/empty-16x16.sve` は、検証用の物ではないので対象外。）手元の道具は今までどおり `GAME_DIR/save/` の物を読むので、地図を作り直したら控えも差し替える。
- 地図を開くと `crossing_t::finish_rd: way/ground missing` が踏切 1 つに 1 件ログに出るが、害は無い（読み込みの途中で 1 回早く呼ばれるだけで、全部読んだ後にもう一度呼ばれ、踏切は列車が来ると閉まる。本体の `boden/grund.cc` の `rdwr` と `simworld.cc` の `load` の `plans_finish_rd` を読んだ。2026-12-25）。
- 作り方（アドオンのディレクトリで。`python -X utf8 pack/build.py` で `dist/` に pak を作っておく）:
  `GAME_DIR=<検証用のフォルダ> PORT=47300 VERSION=v1.12 PREV=ami-v1.11 bash ingame/checkmap.sh`
  `pack/release_check.py` の `checkmap` の段も同じ物を、配る zip の pak で作る。出力は `work/checkmap/<版>/`（release_check では `work/release/check/<版>/checkmap/`）。**`GAME_DIR` の `save/` には置かない**。
- 出力:
  - `ami_checkmap_<版の . を _ にした名前>.sve`（名前に点があると、本体は後ろを拡張子と取って読めない）。2 枚目以降があれば、後ろに `_map2`・`_map3` を付けた物
  - `index.md`: 開くのに要るもの（exe・pakset・アドオン。旧描画位置の `ami_rail_old.pak` は `ami-<版>-old.zip` に入っていることも書く）、区画の表、升の図、トンネルの中の見方、出ていない形、置けなかった物、遊ぶ人向けの一覧（公開のページと同じ順の日本語の名前・種類・座標・大きさ）
  - `index.tsv`: `section`・`no`・`main_no`（00 の行の、本体の区画の番号）・`name`・`name_ja`・`x`・`y`・`snow_x`・`shape`・`shape_reason`・`change`・`status`・`w`・`h`（升の大きさ）。組の升は物ごとに 1 行（同じ `x`・`y`）。地図が 2 枚以上のときだけ、最後に `map`（地図の番号）
  - `missing.tsv`: `name`・`name_ja`・`kind`・`reason`。**1 つでもあれば終了コード 1**（保存データと一覧は残る）
- 地図の並び（温暖側。降雪側は同じ配置を x+512）。看板は置かない（座標は `index.tsv`・`index.md` で引く。#1600）:
  - `00`: 今の版で足した物・変えた物（新規・dat 変更・絵の変更）。`PREV` のタグの `src/` と、dat の中身と参照する絵のセルの画素を比べる。下の区画にも重ねて置く
  - 続けて公開の一覧のページ（`pack/lineup_page.py`）と同じ順: pak → 種類（線路・道、橋、トンネル、壁や架線、踏切、建物、標識）→ 名前。区画は続けて詰め、段の高さは一番高い升
  - y=206 から下: 組み合わせと風景の見本（[`ingame/catalog.py`](ingame/catalog.py) の `REUSE`）
  - 上の範囲（y=204 まで）に入りきらない版は、見本の間と下の空いた範囲（`checkmap.py` の `free_spans`）へ北から送る。`REUSE`・`EXTENT` を足す・直すと空きも変わる（[#1417](https://github.com/128na/simutrans-addon-dev/issues/1417)）
- 升の図（dat のキーと種類から決める。形は [`ingame/checkmap_figures.py`](ingame/checkmap_figures.py)、敷いて読むのは `ingame/checkmap_lay.nut`）:
  - 線路・道: 外の輪（曲がり・坂 1 段と 2 段・末端）の中に 8 角形と十字（斜め 4 向き・T 字 4 向き・十字）。坂の絵が無い物は平らだけ。分岐の絵が 2 通りある物は固定 1・2 の格子、近い斜めの絵がある物はさらに 2 つを下に足す。地下の way はトンネル 1 本の中に敷く
  - 壁・架線: 対になる基盤の版などの運び手に、way と同じ形で重ねる。斜めの絵だけの版は、2 本の階段が分け合う形を 2 つ。電化・非電化も読む
  - 組（番号に G）: 名前の `back`・`center`・`front` だけが違う物を、2〜3 本の同心の輪に組む（way は東西の辺を先に、way-object は南北の辺を先に敷く。[`way-addon.md`](../../docs/reference/way-addon.md) の複線の直角のカーブの版）
  - 橋: 東西と南北に 2 本ずつ（片端が坂の上）。高さ 2 の絵（`backimage2`）がある橋は 1 本足す。トンネル: 台の四方の坑口（並列の絵がある物は 3 本並びも。1 本は東西に貫通させる）。踏切: 2 本の way を 2 通り
  - 車庫・停留所・付属の建物・名所の建物: 向きと置き方を全部。信号機は格子、標識は十字の 4 本の腕（向きを持つ物は 2 本の腕に 2 回置いて向きを変える）。送電線は離して置く
  - アイコンの無い物（前の版のために隠して残す物）は置かない
- 敷けたかは升ごとに、図の命令を流した後にマスを読んで見る。**1 つも読めない物は `missing.tsv`（失敗）**、一部だけ読めない物は `shape`・`index.md` の「出ていない形」に理由つきで残す。ただし高架の下の橋脚と電化は一部でも失敗。電化する way-object（架線・第三軌条・ガイドなど。`own_waytype=electrified_track`）は、敷いた全部のマスで電化を読み、抜けたマスの地図の座標を `missing.tsv` の理由に出す（#2051。景観の見本の電化は見ない）。
  - 踏切は、どれが選ばれたかを script から読めないので、本体の選び方の写し（`checks/crossing_select.py`）で、置こうとした踏切が出るかを見る。違えば失敗。ただし運河の踏切の写し（`_canal_fast` の 9 物）は速さ 62 以上の水の way 用で、AMI と pak128 には無いので「出ていない形」に載せる。
- 1 枚の地図に入らないとき（[#1573](https://github.com/128na/simutrans-addon-dev/issues/1573)）: 区画の順のまま、区画の境で 2 枚目以降の地図に分ける
  - 2 枚目以降も同じ土台に同じ座標の並びで敷く。組み合わせと風景の見本は 1 枚目だけ。`index.md`・`index.tsv`・`missing.tsv` は全部の地図をまとめた 1 つで、置けなかった物の数も合計
  - `checkmap.sh` と `checkmap_shot.sh` は、地図ごとにゲームを起動し直す。撮影は、撮る物がある地図だけを開く
  - `--plan`・`--self-test`・`checkmap.sh` は升の数と残りの縦（タイル）を出し、1 枚の残りが 40 タイルを切ると注意を出す。2026-12-27、628 物・702 升は y=161 まで（`--plan`）
  - 分ける形を試すときは、段の数を `CHECKMAP_MAX_ROWS` で狭める（配る版の検査では使わない）
- `check.sh`（CI）は、ゲーム無しで全部の物が地図に入るか（`checkmap.py --plan`）と、割り付け（`--self-test`。`src` の全部の物が変わった版でも置けて、升が重ならず見本にかからないこと、並びがページと同じことを含む）を見る。実際に敷けるかはゲームで作るときに分かる。
- pak256 などで同じ形にするときは、`ingame/checkmap.py` の上の方の表（`PAK_TITLES`・`OBJ_TITLES`・`GROUP_WORDS`）と `carrier_of`・`pier_of` に加えて、`beta_check.nut` の `CARRIER` などの表、`catalog.py` の `REUSE`、タグと保存データの名前の `ami` を合わせる。`checkmap_figures.py`・`checkmap_lay.nut` は pakset に固有の名前を持たない。
- 新しい obj を足すときは `checkmap.py` の `figure_of` に図が要る（無いと `missing.tsv` に出る）。`beta_check.nut` の敷き方も要る（`check_beta.py` が見る）。

- 撮影（[#1346](https://github.com/128na/simutrans-addon-dev/issues/1346)）: 版の公開の前に撮る場所は、`index.tsv`（物の名前 → 升の原点）と見本の区画（`catalog.py` の `REUSE`）から引くので、座標を手で書かない。
  `GAME_DIR=<検証用のフォルダ> PORT=47200 VERSION=v1.12 bash ingame/checkmap_shot.sh station viaduct 'ami_crossing_*sidewalk*'`
  指定は物か見本の区画の名前の glob、区画の見出し（`踏切`・`駅` など。見出しは「pak の名前 種類」で、種類の一致を先に見る）、`no`（`36-05`、組の升は `01-G01`。番号は `index.tsv` で引く）。組の升は、中の物の名前を指定しても撮る。一覧は `python -X utf8 ingame/checkmap_shot.py --index <出力先>/index.tsv --list`。見本の区画の名前（`turntable` など）を指定すると区画の枠（既定 100×90 マス）の全体を撮るので、枚数の上限（`MAX_SHOTS`。既定 150）を超えることがある（`turntable` は温暖と降雪の等倍で 180 枚、`SEASONS=summer` なら 90 枚。2026-12-26）。撮る前に `--list` で名前を見るか、`python -X utf8 ingame/checkmap_shot.py --index <出力先>/index.tsv --plan --out work/shots <指定>` で枚数を見る。環境変数 `PAKS`（既定 `dist/ami_*.pak`）で pak を差し替えると、同じ地図を前の版の pak で撮って前後を比べられる。物の名前の指定は、その物を敷いた升だけを撮る。転車台の床の色や高速道路の合流のように周りと組んで見る物は、見本の区画（`turntable`・`expwy_main`・`expwy_lane`）を指定して撮る。環境変数 `SEASONS`（既定 `summer snow`）・`TIMES`（`day night`。既定 `day`）・`ZOOMS`（`1 2`。既定 `1`）。出力は `work/checkmap_shot/<版>/`。
  `summer` は「雪の無い側（温暖側）を撮る」という意味で、地図の季節は冬（1 月）。季節で絵が変わる物（植え込み・木立など）の春から秋の絵は、`MONTH=4`（春）・`MONTH=7`（夏）・`MONTH=10`（秋）を付けて撮る（ファイル名の末尾に `_m04` の形の札が付く。撮っている間に月が変わったら失敗する。`--closed` では使えない）。
  閉じた踏切は、検証マップに列車が無いので、踏切の見本に列車を走らせて撮る: `GAME_DIR=… PORT=… VERSION=v1.12 bash ingame/checkmap_shot.sh --closed "local sidewalk" ["ballast concrete"]`（道路の種類と線路の種類で、撮りたい組だけを指定する。道路は local general trunk expressway sidewalk、線路は ballast concrete ladder slab wood。`TIMES`・`ZOOMS`・`SEASONS` は効かず、夜は `DAYNIGHT_LEVEL=4` を付ける）

- 地図の AMI の物を名前ごとに数える: ゲームを `PORT` で開いた状態で `PORT=47200 bash ingame/count_lib.sh [<出力先>]`（1024 四方で約 5 分。踏切と送電線の電線は数に入らない）。

### 風景の見本だけの地図（`ami_catalog.sve`）

[`ingame/before_after.sh`](ingame/before_after.sh) が開く保存データは、風景の見本だけを敷いた `ami_catalog.sve`。`GAME_DIR=<検証用のフォルダ> PORT=47500 bash ingame/catalog.sh ALL` で作って `GAME_DIR/save/ami_catalog.sve` に置く（読み取り専用。既にあれば止まる）。終わったら `PORT=47500 STOP=1 bash ingame/catalog.sh` で閉じる。見本の区画の座標は前の地図と同じ。`python -X utf8 ingame/catalog.py --list` で一覧が出る。検証マップを前後の比べに使うときは、`SAVE_FILE=<保存データのパス>` で渡し、撮る場所は `index.tsv` から `SPOTS_FILE` に書く（版ごとに物の升は動く）。

- `REUSE` の区画の重なりは `catalog.py --self-test`（`check.sh` で流れる）が見る（#837）。区画は既定で 100×90 マスの枠で、枠と違う区画は `EXTENT` に、nut が敷く範囲の外接矩形（幅×高さ、L 字は矩形の並び）を書く。見るのは申告した矩形で、実際のタイルではない。降雪側（x+512）も並べて見る。
- `REUSE` に足すのは、標準の敷き方では見せられない組み合わせと風景だけ。

| 区画 | y（原点） | x の並び（温暖側） |
|---|---|---|
| 景観の見本（既存の見本を原点を替えて流す） | 206 | 歩道（x=8）、盛土（110）、電柱（220）、道路標識（314）、横断歩道の標識（416） |
| 路面表示・信号機・操車場 | 300 | 6 車線の路面表示（8）、交差点の路面表示（110）、道路の信号機（212。`traffic_light_sample.nut`）、4・6 車線向けの信号機（264。`multilane_light_sample.nut`）、操車場（314） |
| 車庫・モノレール・左折バイパス・転車台 | 390 | 車庫（8）、跨座式モノレール（110）、懸垂式モノレール（212）、左折バイパス（314。`ingame/left_turn_diag_sample.nut`）、転車台（416。`ingame/turntable_sample.nut`） |
| 踏切・リニア | 480・520 | 踏切の線路 5 種×道路 4 種と pak128 との組（x=8、y=480。東西の線は x=191 まで、南北の線は x=12 を y=626 まで）、狭軌の踏切（x=270。`narrow_crossing_sample.nut`。約 115×122 マス）、リニア 3 種とガイド・チューブ（x=110、y=520。約 152×88 マスなので 2 区画ぶん） |
| 路面電車の低床ホーム | 660 | x=8（`ingame/tram_platform_sample.nut`。#1092。約 92×19 マス）、駅の上屋・駅舎・跨線橋（x=110、y=662。`ingame/station_sample.nut`。#1330。35×15 マス） |
| 水路の踏切・狭軌・架線・色と景観の補助 | 720 | 水路の踏切（8）、狭軌（110）、路面軌道の架線（212）、路面の色と黄色の中央線（314）、ラウンドアバウト・盛土の建物（416） |
| 斜張橋に見せる飾り | 820 | 線路・道路の高架の東西と南北（x=8。`ingame/stayed.nut`。地形を上げ下げして敷く）、道路の電柱（x=212。`ingame/road_pole_sample.nut`）、プラットホーム（x=310、y=850。`ingame/platform_sample.nut`。#691）、6 車線の T 字路（x=416。`ingame/marking6t_sample.nut` を 1 向きだけ） |
| 高速道路の分岐・合流・空港・料金所 | 920 | 分岐・合流の本線の列の 5 部品を地上と高架で（x=8。`ingame/expwy_main_sample.nut`）、空港の道（110。`ingame/airport_sample.nut`）、エプロン（162。`ingame/airport_apron_sample.nut`）、料金所（212。`ingame/tollgate_sample.nut`）、滑走路と路肩（290。`ingame/airport_runway_sample.nut`）、滑走路の端の建物（330。`ingame/airport_runway_end_sample.nut`）、大型の駐機場と 3×3 の格納庫（390。`ingame/airport_large_sample.nut`。#1046） |

- 前後を撮る: [`ingame/before_after.sh`](ingame/before_after.sh)（#197）。カタログの保存データを、前と後の pak の組で別々に起動し、同じ座標を等倍で撮る（`SPOTS_FILE` で座標を渡す）。使い方はスクリプトの冒頭。前の画像は最初に消さず、画像は一時の名前（`.<名前>.new.png`）に撮って、撮れたときだけ置き換える。撮れなかった物は、前の画像も消して `OUT/.failed` に名前を書き、終了コード 1 で終わる。回の途中は `OUT/.incomplete` がある（最後まで撮れたら消える。残っていれば画像の一部は前の回の物）。`SKIP_DONE=1` を付けると、pak・`SPOTS_FILE`・`LAYOUTS_FILE`・敷く NUT・`WAIT_NUT` より新しい画像を撮り直さない（敷き方や待ちが失敗した回の画像は、古い日時にするので撮り直す。#729）（止まった回の続き。ゲーム本体・`SAVE`・`ZOOM` を替えたときは付けない。敷き方の指定があるときもゲームは起こす）。前後を一度に撮るときの `.incomplete`・`.failed` は `OUT/before/`・`OUT/after/` の下にでき、残っていると `ba_pairs.py` は並べずに止まる。`SPOTS_FILE` を分けて撮るときは `OUT` も分ける（今回の名前に無い画像は消すため）。pak が無い・`SPOTS_FILE` が無い・撮る場所が 0 か所は、何も消さずに 1 で止まる。ゲームを起こせないので、この書き換えは `bash -n` と、撮り終えた画像だけのときの動作（ゲームを起こさずに終わる）だけを確かめた（#571）。`shoot.py` の区画ごとの飛ばしは未対応（撮る道具の `before_after.sh` を通さず `sample_parallel.sh` を呼ぶ）。
  - 複数か所を前後一度に撮る（#227）: `PAKDIR_BEFORE`・`PAKDIR_AFTER` を渡すと、同じ `PORT` で順に 2 回起動して `OUT/before`・`OUT/after` に撮り、`OUT/pairs/` に横に並べる。敷き方は `LAYOUTS_FILE`（NUT と原点・降雪かを 1 行ずつ）、撮る場所は `SPOTS_FILE`（`名前 x y [cx0 cy0 cx1 cy1]`。後ろ 4 つは切り抜きの画素の座標で、最近傍で拡大する。差分から自動では探さない）。書式はスクリプトの冒頭。
  - 敷く NUT の戻りは全文を出し、`OUT/layouts.log`（前後を一度に撮るときは `OUT/before/`・`OUT/after/` の下）にも書く。スクリプトのエラー・応答が無いときは、撮った後に終了コード 1 で終わる（`OUT/.incomplete` が残る）。1 つ 1 つの命令の失敗は戻りの文字列にしか出ないので、ログを読む（#729）。
  - 敷いた後は、建物・駅が工事中の敷地の絵でなくなる（[5000 ticks](../../docs/reference/render-tools-quirks.md#822-ゲーム起動画面保存データ敷き方)）まで待ってから撮る。車両が駅に着くなど、場面ごとに待つ物は `WAIT_NUT`（1 を返すまで約 1 秒おきに流し直す squirrel のファイル。上限 `WAIT_TIMEOUT` 秒、既定 120。工事中の絵を待つ上限は別で、120 秒の固定）で指定する。
  - 並べるときは、違う画素の数と違う所の範囲も出て、`OUT/pairs/diff.tsv` にも書く。画面全体の数は下の端の情報の帯（21 行）を除く。同じ pak を前と後に渡すと、カタログの既定の 6 か所は 0、列車と煙が写る場面は 655 画素だった（2026-12-16、#729）。動く物が写る場面の小さい差は、撮った時点の違いを疑う。
- **地図の大きさに注意**: `ingame/game.sh` の既定の地図（`flat_1024_left_3`）と、`before_after.sh` の地図（`ami_catalog.sve`）は、どちらも 1024 四方で降雪側は x=512〜。敷く場所が違うので、見本の座標（`SPOTS` など）を一方から他方へ流用すると別の所を撮る。座標は、撮る地図で決め直す。`iss_*.sh`・`calib_capture.sh` など一回きりの比べは、前の地図 `flat_512_left_v64`（降雪側は x=256〜、塗って雪にする）のまま。配る案内の画像のうち手順の図（`guide.sh` の `guide.py` の側）も、例外としてこの地図を使う（既定の地図は地面を上げると気候が変わり、斜張橋の手順の上げた地面が周りと違う草になる。#740）
- 流用した見本は [`ingame/catalog.py`](ingame/catalog.py) の `REUSE` に並ぶ。原点（`ORIGINS`・`OX`・`OY`）を `catalog.py` が書き換えて流す（`crossing_sample.nut` の `SNOW` は、区画 M を降雪側に敷かないために書き換える）。
- 分岐の絵の網羅（全方位・近い斜め・坂）は入れていない（撮影用の見本の役目）。ゲーム内の見た目はユーザーが確かめる。

## 今の決まりごと

- **大きな看板に、読める漢字を書かない**（ユーザー、2027-01-02。「漢字の大きな看板は文字を明記しないほうが良いかな。読めると逆に違和感が強い。商店街という名前の商店街ではないので」）。模様や枠にする。停留所名や路面の「止まれ」のような、実物でも決まった字の小さい表示は対象外（#2224）
- **料金所には「一般」「ETC」も書かない**（ユーザー、2027-01-02。「料金所はETC/有人どちらも文字無しにしようか」）。有人は待機所と係員、ETC は車線の両わきの青い帯とアンテナで見分ける（[「料金所の作り」](docs/objects/tollgate.md)。#2230）
- 起動スクリプトは、写した `settings.xml` から使用状況の送信用の記録（`<![CDATA[/registerOTRPUsage?...]]>`）を、起動の前に毎回 [`ingame/strip_usage_log.sh`](ingame/strip_usage_log.sh) で空にする（#235）。OTRP の本体は、この記録が空でないと起動のたびに使用状況を外へ送る（記録は終了のたびに書き出される）。空だと、起動のログ（`-debug 3`）に `statistics log is not send.` が出る。ログは `GAME_ARGS="-debug 3" GAME_LOG=<ファイル>` で残せる（相対パスは起動するときの場所から数える。`game.sh` などはアドオンのフォルダ）（`game.sh`・`before_after.sh`・`sample_parallel.sh`。並列は台ごとに `.<台番号>` が付く）。検証環境（GAME_DIR）の `settings.xml` は変えない。起動と停止（写しの作成・上の記録の除去・起動・待ち・閉じる）は `ingame/game_lib.sh` の 1 か所にあり、`ingame/` の起動するスクリプトは全部これを使う（#243）。以前 GAME_DIR で直接起動して使用状況を送っていた `sample_check.sh`・`ex_check.sh` は、写し（`work/sample_game/<PORT>/`・`work/ex_game/<PORT>/`）で起動する形にし、blender-poc の `ingame/switch_check.sh` は（`flat2` と GAME_DIR の直接起動の前提で、今は使えないので）消した。新しく起動するスクリプトも `game_lib.sh` を source して `game_start`・`game_stop` を使う

- 値は次のとおり決めた（2026-11-15）。費用・維持費は pak128 の way と同じ単位（1/100 cr）で、費用は、線路が pak128 の約 0.3〜0.7 倍、道路が約 0.15〜0.6 倍で、路面軌道・運河も pak128 より安い。線路は iss の線路（120 km/h で 50000・1000）より安い。全部の値は 2026-12-03 に確定した（#369）。`blender/ami_dat.py` の `VALUES` と同じにする

| 種類 | 速度 | 費用 | 維持費 | 登場年 |
|---|---|---|---|---|
| 路面軌道 | 80 km/h | 10000 | 200 | 1900 |
| 路面軌道・石畳 | 40 km/h | 8000 | 160 | 1900 |
| 在来線 | 160 km/h | 15000 | 300 | 1900 |
| 弾性まくらぎ直結軌道 | 240 km/h | 30000 | 600 | 1960 |
| フローティング・ラダー軌道 | 360 km/h | 35000 | 700 | 1990 |
| 高速線 | 480 km/h | 40000 | 800 | 2000 |
| 木まくらぎ軌道 | 120 km/h | 12000 | 240 | 1900 |
| 生活道路 | 40 km/h | 5000 | 100 | 1900 |
| 一般道路 | 120 km/h | 8000 | 200 | 1930 |
| 幹線道路 | 240 km/h | 14000 | 350 | 1960 |
| 高速道路 | 360 km/h | 20000 | 500 | 1990 |

### 第 2 弾の物の値

[ADR 0008](../../docs/adr/0008-ami-scope-second-phase.md) で足した物の値は、作る前に次の決め方で決めた（2026-11-21、ユーザーの決定。[#110](https://github.com/128na/simutrans-addon-dev/issues/110)）。値は物ごとの文書の節にある。iss・pak128 の値と並べた比べ方は、記録 [2026-11-21_ami-second-phase-values](../../docs/records/2026-11-21_ami-second-phase-values.md)。

決め方:

- way・way-object は、iss の値を基準にする。iss の補助の物は値が目印（費用 10、速度 65480 など）なので、第 1 弾の同じ種類（壁・歩道・橋脚）の値に合わせる。
- 高架・橋・トンネルの版は、第 1 弾と同じ倍率にする（高架・橋 ×2、トンネル ×4。橋は #369 で ×4 から ×2 にした。2026-12-03）。モノレール・運河に版を作るかは、それぞれの issue で決める
- 車庫・操車場（building）は、`cost`・`maintenance` を省いたり 0 にしたりせず、pak128 の既定値と同じ値を dat に明示する（2026-11-21、ユーザーの決定。省略や 0 は、考慮漏れでクラッシュすることがあるため）。書かないときの値の決まりは [way-addon.md](../../docs/reference/way-addon.md) の 5 章。iss・pak128 は書いていない
  - dat の値は 1/100 cr。車庫の費用は pak128 の `cost_depot_<種類>`（線路・路面軌道・モノレールが 8500 cr、道路が 7000 cr、船が 9000 cr）。
  - 操車場の費用は `cost_multiply_station`（600 cr。面積 1 タイル、level 1 のとき）。維持費は、どちらも `maintenance_building`（1800）。
  - 操車場の下に敷く線路の費用は、別にかかる。
- 登場年は 1900
- 新しい waytype の速さは、pak128 の車両が最高速度で走れる値にする（モノレールの車両は最高 150 km/h、船は 53 km/h）

- モノレールの費用は、在来線の高架と同じにした。iss の値（50000・1000）だと、高速線（40000・800）より高くなるため
- 運河は在来線より高い。pak128 では、運河の費用は線路の 6〜12 倍ある
- 歩道の壁と電柱は、どちらも water の way-object で、1 タイルに 1 つしか置けない。#120 で、柵つきの電柱（速さ 1010）を足して同じタイルに立てられるようにした（[「電柱の作り」](docs/objects/roadside.md)）
- 踏切・標識の値のキー（踏切に費用が無いこと、標識の費用が cr 単位で維持費と速さの上限が無いこと）は、[way-addon.md](../../docs/reference/way-addon.md) の 5 章。標識の「速度制限」は、#122 で最高速度を飾りにし、効き目のある最低速度の標識を別に置くと決めた（[「道路標識の作り」](docs/objects/roadside.md)）

## 残っていること

- v1 では直さない見た目と制限は [v1 の既知の見た目と制限](docs/v1-known-limitations.md)
- できたと言う条件と、その状態（未確認を含む）は [ACCEPTANCE.md](ACCEPTANCE.md)。ベータの既知の課題と、後に回した issue は [ACCEPTANCE.md の「ベータ版（第 1 弾）での扱い」](ACCEPTANCE.md#ベータ版第-1-弾での扱い)
- やり残し・未解決の課題は、このリポジトリの [issue（ラベル `AMI`）](https://github.com/128na/simutrans-addon-dev/issues?q=is%3Aissue+is%3Aopen+label%3AAMI) で追う（[AGENTS.md](../../AGENTS.md) の「TODO・未解決の課題」）。値の決め方は、物ごとの文書（上の「物ごとの作り」）の各節に書く
