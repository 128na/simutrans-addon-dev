# AMI のモノレールの作り

跨座式・懸垂式のモノレールと、その電化の作り。全体の案内は [AMI の README](../../README.md)。文中の `ingame/…`・`blender/…`・`docs/…` などのパスは `addons/ami/` から数える。

## 跨座式モノレールの作り（#113）

- 物: 地上の `ami_monorail_straddle`、高架の 3 版 `ami_monorail_straddle_elev_front`・`_center`・`_back`（`system_type=1`）、トンネル `ami_monorail_straddle_tunnel`（中の way は地上の版）、車庫 `ami_monorail_depot`（[「車庫の作り」](depot.md)）。waytype は `monorail_track`。並びは iss の跨座式（`../refs/iss/src/way/monorail/straddle.dat`・`../refs/iss/src/tunnel/monorail/tunnel.dat`）に合わせた（2026-11-21、ユーザーの決定「軌道配置は ISS と合わせる」）。橋・基盤の版・壁は作らない（iss にも無い）
- 桁: 打ち放しのコンクリートの箱。幅 0.85、上面は way の高さから 0.7（iss の地上の桁を画面で測った値。記録）。地上の版は桁の下面が地面、高架の版は桁を下へ深くして高さ 1.6。跨座式の車両（pak128.japan の車両）は車体の下端が地面の高さに描かれ、裾が桁の上の部分を隠す
- 高架の柱: 桁がタイルを出入りする辺ごとに、その辺の角に柱を立て、柱の頭から辺の中点の桁の下へ腕を渡す（iss と同じ並び）。版は柱を立てる側で、`front` は手前（南北の線は東、東西の線は南）、`back` は奥、`center` は両側。行き止まりは、タイルの端の側へ延ばした桁の端にも同じ柱と腕（下の「行き止まりの桁の端」）。iss は柱をタイルの角ちょうどに立てるが、AMI はタイルの内側に面を合わせて立て、隣のタイルの柱と背中合わせにする（門型の橋脚と同じ。角に立てると、絵がタイルの持ち分で切られて柱が半分になる）。複線は、西（北）の線を `back`・東（南）の線を `front` にすると、柱が外側に並ぶ（`docs/monorail_elev_pair.png`）
- 絵の並び: 線路の通常の版と同じシート（`sheetlib` の `track_sheet`。部品は `tools/blender/sheetlib/monorail_parts.py`）。カーブは斜めの絵（iss と同じく、dat の `image[sw]` などが斜めのセルを指す）。近い斜めの絵は無い（iss の dat にキーが無い）。分岐の絵（`image[nse1]` などの 1・2）は iss と同じく入れた。ゲーム（`sim-WinGDI64-OTRPv64.exe`）は `monorail_track` の T字でも 1・2 を自動で選ぶ（版による条件は [way-switch-images.md](../../../../docs/reference/way-switch-images.md) の 9.2）。分岐の追加画像（ex 画像）は無い
- T字・十字の桁の影（#535。2026-12-04、ユーザーの判断 252）: 3 方向以上につながるセル（T字・十字と、分岐の絵）は、桁が影を落とさない。曲がりの桁の影が直線の桁の側面に落ちて、暗い三角に見えた。直線・カーブ・斜め・行き止まりの桁の影はそのまま。地上と高架の跨座式で同じ（`render.py` の `junction_no_shadow`）。ゲームでの前後（左が前。等倍と 4 倍）: [128](../535_monorail_junction/535_junction_128.png)・[256](../535_monorail_junction/535_junction_256.png)、256 の車庫の戸口は [depot.md](depot.md) の中の床（[画像](../535_monorail_junction/535_depot_256.png)）
- 行き止まりの桁の端（[#1137](https://github.com/128na/simutrans-addon-dev/issues/1137)）: 桁（上面の雪の板も）は、常電導の桁と同じ所（タイルの辺から 0.22 内。超電導の端の壁の内側の面の位置）まで延ばす（地上・高架の版。`tools/blender/sheetlib/track_parts.py` の `_to_end_wall`）。高架の端の柱と腕は、柱の外の面を桁の端にそろえて立てる（`monorail_parts.py` の `beam_pier_paths`）。懸垂式と、電化の way-object も同じ所にそろえる。2026-12-23 にユーザーが見本を承認した。前後の画像は [夏](../1137_monorail_end/summer.jpg)・[雪](../1137_monorail_end/snow.jpg)・[車両を末端まで走らせた所](../1137_monorail_end/vehicle.jpg)
- 行き止まりの車止め（[#685](https://github.com/128na/simutrans-addon-dev/issues/685)。2026-12-16、ユーザーの決定「C 緩衝器と標識」）: 地上と高架の全版の、桁の端（タイルの端の側。#1137）に、緩衝器（両脇の支え・受けの梁・緩衝板）と標識灯の柱を黒（灯の面は白）で立てる（在来線の車止めと同じ組。`tools/blender/sheetlib/endstop_parts.py`）。灯の面は、在来線と同じく夜に光る（[#726](https://github.com/128na/simutrans-addon-dev/issues/726)）。標識だけ・緩衝器だけの案は採らなかった。リニアの 3 方式にも同じ物を置く。電化の way-object とトンネルには付けない
- タイルの持ち分（#375。2026-11-27、ユーザーの判断 91）: 桁は高さのある部品（`tall`）で、タイルの辺で切り（余白 `MONO_TALL_PAD` = 0.05）、各タイルが自分の桁を地面より上（`MONO_RISE` 行）まで描く。斜めの桁の幅は直線の 1/√2（辺で断面がそろう。画面では直線とほぼ同じ太さ）。前は、奥のタイルが手前の隣の分まで桁を延ばして描いていて、直角の曲がりの角の先に桁の端が出た。斜めの形の曲がりをやめて軸向きに進んでから斜めに曲がる形にする案（判断 86）は、曲がりが 3 つ続く所・T 字や十字の隣で段ができたので、やめた。柱と腕は本体の層のままなので、桁の影は腕に落ちない（ユーザーの判断 91 で消えたままにした。気になれば [#373](https://github.com/128na/simutrans-addon-dev/issues/373) で見る）。電化の way-object（`ami_monorail_power`）の部品と絵は変えていない（太くした幅に合わせると、画面で縦向きの斜めで給電レールが消えた。斜めの桁との位置関係は約 0.03 ずれる）
- 軌道の細部（[#1356](https://github.com/128na/simutrans-addon-dev/issues/1356)。2026-12-25、進捗管理の決定。ユーザーのテストプレイの指摘「軌道が味気ない」）: 形の変わる部品を足した。部品は `monorail_parts.py` の「軌道の細部（#1356）」の節。寸法の単位はタイル 1 辺 = 10（等倍の 1px ≈ 0.15）。画像: [夏の 2 倍](../1356_monorail_parts/summer_2x.png)・[雪の斜め](../1356_monorail_parts/snow_diag.png)（直す前と後）・[車両](../1356_monorail_parts/vehicle.png)（左が前、右が後）・[夜](../1356_monorail_parts/night.png)
  - 跨座式（地上・高架）: タイルの境の桁の継ぎ目。上面の継手の板（沿う 0.44・厚み 0.10、色 0.20/0.21/0.225）、桁の端の壁（沿う 1.1・側面から 0.13）、目地（沿う 0.24・側面から 0.16、色 0.055/0.055/0.06）。高架は支承（0.58 × 0.46 × 高さ 0.34）も置く
  - 跨座式の高架と懸垂式の柱: 腕の下のハンチ（跨座式 2.2 × 深さ 1.0、懸垂式 1.7 × 1.25）と、柱の根元の根巻き（柱から 0.34 張り出す。色 0.45/0.45/0.43）
  - 跨座式の地上: 桁の足元の砕石（半幅 1.38 ± 0.26・高さ 0.13）と草（高さ約 0.62、3 色）。雪の絵は草を描かない（雪の色の株は灰色の石に見えた）
  - 懸垂式: 桁の側面の縦の補剛リブ（1 タイルに 8 本・沿う 0.24）と、タイルの中央の添接板（沿う 1.5。上面は桁の色に寄せた 0.54/0.54/0.525）。斜めの向きは添接板を付けない（雪で黒い破線に見えた）。分岐では細部に影を落とさせない（`junction_no_shadow`）。手前・奥の絵の振り分けは桁にそろえる（`Part.follow`。細部の範囲の中心で分けると、T 字でリブが手前の絵に入り、車両の上に描かれた）
  - 雪の斜め・T 字・十字・分岐の砕石は、影の側を雪の地面に近い明るさにした（そのままだと等倍でギザギザの暗い壁に見えた。夏と直線の雪は同じ）
  - 跨座式の車庫は、床を way の絵でなく桁だけの形で抜く（way の絵で抜くと、砕石と草の輪郭で床の縁がギザギザに欠ける）。`SHEET_ONLY` の試し描きでは way の絵で抜くので、縁がギザギザに出る
  - 落とした案: 「付帯設備」（高架の桁脇のケーブル受け・地上のケーブルトラフ、懸垂式の桁の上の通路と手すり。地上は太い舗装の帯に見え、手すりは車庫の屋根から突き出た）、地上の桁の受け台（等倍で点線に見えてうるさい）、桁と柱の雨だれ（桁がむらに見える）。桁の上面の色だけの案は #1067 で落としている
  - 電化の way-object とトンネルの絵は変えていない（アイコンのセルは way の絵を読むので変わる）
- 雪の絵: 桁の上面だけを白くする（iss の跨座式は雪の絵を持たない。AMI のほかの way にそろえて足した）。高架の柱の腕と頭の上面も桁と同じ雪にする（`monorail_parts.py` の `MONO_PIER_SNOW_SKIN`。#1245）。柱の側面は夏と同じ
- 色と汚し（#154）: 第 1 弾の高架の躯体・橋脚・壁（中性の灰）と見分けるため、桁と柱を少し暖かい灰にし、柱を桁より暗くした（#154 では 8%。#569 で、桁と柱が混ざって見えるという指摘から差を広げ、桁 0.72・柱 0.40 にした。色味は同じ。ユーザーが案 A を選んだ、2026-12-09。常電導リニアの高架の柱も同じ材質なので一緒に変わる）。柱と腕は下ほど暗くする（地際の汚れ。柱の下端〔地面より 0.5 単位下〕で 45%、下端から 3.5 単位で 0。地面の高さでは約 39%）。懸垂式も同じ。線路・道路の橋脚と橋の柱は、#1220 で別の灰に替えた（[線路](rail.md)の「橋脚の形と色」「橋の柱の色」）。値は `sheetlib/monorail_parts.py` の `MONO_*`、作りは `tiled_concrete_material` の汚しの引数。ユーザーが案 A＋C を選んだ（2026-11-22。案の比べは `docs/weather_cases_*.png`、直す前と直した後は `docs/weather_before_after_*.png`。見本は `ingame/weathering_lineup.nut`）
- 高架と地上のつなぎ方（#375。本体の決まりで、AMI の版の作りではない。決まりは [way-addon.md](../../../../docs/reference/way-addon.md) の「高架の way と地上の way のつながり」。2026-11-27、OTRPv64、`flat_512_left_v64`、pak128、スクリプトで敷設。車両は走らせていない）: 高架の版は、置いた所の地面の高さ + `way_height_clearance`（pak128 は 2）に置かれ、地面が坂なら高架のタイルも坂になる。
  - つながる: 高架の端の下を平らな地面のままにして、隣のタイルを 1 タイルずつ持ち上げて段差（垂直の壁）の台地にする（`command_x.set_slope` の `all_up_slope` を 2 回）。台地の地面の軌道を高架の端へ敷くと向きがつながる（`ami_monorail_straddle` と pak128 の `Schwebebahn_p_ground` の両方で同じ。[`375_elev_connect_128.png`](../375_elev_connect_128.png)）
  - つながらない: 地面の頂点を上げて作る台地・丘（`grid_raise`）。台地の手前のタイルが坂になり、その上の高架も坂で持ち上がって、台地の高さと合わない
  - ほかに、高架の上から下り坂で始まる橋（pak128 の `Schwebebahn_p_bridge`）を挟んでもつながる。AMI にはモノレールの橋が無い
- アイコン: 背景は紫（モノレール。`blender/icon_info.py` の `WAY_BG`）。高架の版は右下に版の字（前・中・後）と左下に高架の記号
- 値: 150 km/h、地上 30000・600、高架 60000・1200（地上の 2 倍）、トンネル 120000・2400（4 倍）、登場 1900（#110 の一覧。`blender/ami_dat.py` の `VALUES`）
- pak は `ami_monorail.pak`（`build.py` の `KINDS`。車庫も入る）
- 角と接続の前後の画像（#375。2026-11-27、OTRPv64、`flat_512_left_v64`、pak128 と pak256。左が直す前）: 直角の曲がり [`375_corners_128.png`](../375_corners_128.png)・[`_256`](../375_corners_256.png)、3 つ・4 つ続く曲がり・T 字と十字の隣・斜めの走りと端 [`375_bends_128.png`](../375_bends_128.png)・[`_256`](../375_bends_256.png)、高架（center）[`375_elevated_128.png`](../375_elevated_128.png)・[`_256`](../375_elevated_256.png)。直した後の高架の front・back と降雪側 [`375_corner_front_back_snow_128.png`](../375_corner_front_back_snow_128.png)、sw・ne・se の電化 [`375_power_128.png`](../375_power_128.png)、車両の走る所 [`375_vehicle_256.png`](../375_vehicle_256.png)、1 段・2 段の坂 [`375_slopes_128.png`](../375_slopes_128.png)、トンネルの口（256） [`375_tunnel_256.png`](../375_tunnel_256.png)。256 の直角の角の外側には、幅 1px の端面が残る
- 見本は `ingame/monorail.sh`（`ingame/monorail.nut`）。ゲームの写し（`work/monorail_game/<PORT>/`）を起動し、地上（車庫と輪・十字・斜め・行き止まり）、高架の 3 版（直線・L 字・T字・斜め・行き止まり）、複線、トンネルを敷き、電化の要らない車両の編成を輪で走らせる。`EXTRA_PAKS` で、借りた車両の pak を写しの中にだけ入れられる。`SNOW=1` で降雪側、`CAPTURE=1` で撮る。使い方はスクリプトの冒頭。温暖側・降雪側をまとめて撮るだけなら `ingame/sample_parallel.sh` に `NUT=ingame/monorail.nut`（懸垂式は `NUT=ingame/suspended_sample.nut`。[README の「導入と検証」](../../README.md#導入と検証)）
  - 確認画像（2026-11-22、`OTRPv64_3.exe`、`flat_512.sve`）: `docs/monorail_ground_temperate.png`（地上の輪・十字・車庫の口の T字）、`monorail_elev_front.png`・`monorail_elev_center.png`・`monorail_elev_back.png`・`monorail_elev_pair.png`、`monorail_tunnel_diag.png`（左がトンネル、右が地上の斜め）、`monorail_snow.png`（降雪側の地上と高架 `front`）、`monorail_vehicle.png`・`monorail_vehicle_zoom.png`（地上を走る編成）、`monorail_depot_vehicle.png`（車庫から出る編成）
  - 車両は、ユーザーが動作の確かめに渡した pak128.japan の跨座式の車両（玉野の 4 両編成。battery）を、写しの中にだけ入れて走らせた。リポジトリには入れていない。高架の上は、直線の走行だけを後で見た（`docs/1137_monorail_end/vehicle.jpg`。曲がりと坂は見ていない）

## 懸垂式モノレールの作り（#116）

- 物: 地上の 3 版 `ami_monorail_suspended_front`・`_center`・`_back` と、高架の 3 版 `ami_monorail_suspended_elev_front`・`_center`・`_back`（`system_type=1`）。waytype は `monorail_track`（跨座式と同じ。車庫は跨座式の `ami_monorail_depot` を使う。跨座式の way とつながるはずだが、ゲームでは見ていない）。並びは iss の懸垂式（`../refs/iss/src/way/monorail/`）に合わせ、支柱は way の絵に持たせた（iss と同じ。2026-11-22、進捗管理の決定。[#116](https://github.com/128na/simutrans-addon-dev/issues/116)）。版は柱を立てる側で、`front` は手前（南北の線は東、東西の線は南）、`back` は奥、`center` は両側（門型）。複線は、西（北）の線を `back`・東（南）の線を `front` にすると柱が外側に並ぶ（`docs/susp116_temperate_P.png`）
- 形: 桁は I 形の鋼桁（#568。跨座式のコンクリートの四角い桁を吊った形と見分けるため）で、下面は way の高さから 2.8（画面で約 22px）、上面は 4.1（約 32px）。断面は、上の板（幅 1.3・厚み 0.3。上面だけはコンクリートの色で、雪の絵で白くする）・ウェブ（幅 0.28）・下の走行面の板（幅 0.9・厚み 0.3）の 1 本の輪郭を押し出す（`monorail_parts.py` の `_susp_section`。鋼の色は `SUSP_BEAM_RGB`）。柱はタイルごとに 1 組で、桁の上に載る梁から下ろす。奥の側（北・西）の辺の柱と梁は、タイルの外へ `MONO_TALL_PAD` だけ出す（背中合わせの隣の柱の側面が 1px 見えて、柱に筋が出た。#659）。高架の版は柱を高架の段（2 段）の分だけ下へ延ばす
  - 断面の経緯（#568）: v1 のユーザーの指摘「跨座式の軌道をつるしているだけ」を受け、断面の案 3 つを 128 のゲームで比べ、ユーザーが案 c（I 形の鋼桁）を選んだ（2026-12-09、判断 306）。ほかの案は、a が箱桁に下のスリット（コンクリート。跨座式の桁との見分けが小さい）、b が逆 U 字の鋼桁（下が開いて内側の走行面が上から見えない）。試しの途中で、箱を並べて 1 つに結合した断面は、タイルで切る処理（ブーリアン）が壊れて桁の側面が消えた（面で接した箱どうし）。断面は 1 本の輪郭で押し出す
  - 桁の高さは、最初は iss の地上の桁（下面 約 25px・上面 約 35px）に合わせた。ユーザーが渡した懸垂式の車両（pak128.japan の Higashiyama_1A）を走らせると、屋根の吊り具の先と桁の下面の間が約 3px 空いた（pak128 の懸垂式 `Schwebebahn_p_ground` は桁の下面が車両の屋根に接する）ので、桁を 0.4（約 3px）下げた（2026-11-22。`docs/susp116_vehicle_zoom.png`）
- 絵の並び: 線路の通常の版と同じシート（`sheetlib` の `track_sheet`。部品は `tools/blender/sheetlib/monorail_parts.py` の `suspended_parts`・`suspended_pier_fills`）。桁と奥の柱は奥の絵（`image`）、手前の柱は手前の絵（`frontimage`）に描く。手前の柱が車両の前に、桁と奥の柱が車両の後ろに描かれる（シートは 16 行。夏の 8 行は奥 0〜3・手前 4〜7、雪の 8 行は奥 8〜11・手前 12〜15）。カーブは斜めの絵（跨座式と同じセルの並び）。直角の曲がりの角の段は、#375 では懸垂式を直していない。近い斜めの絵・分岐の追加画像は無い
- 斜めの桁は、跨座式（#375）と同じく幅を直線にそろえ、高さのある部品の余白を 0.05 にする（`suspended_parts()`・`tall_pad`。角の段が消える。#373）
- 雪の絵: 桁の上面と、柱の頭・梁の上面を白くする（側面は夏と同じ。`monorail_parts.py` の `suspended_snow_skin`）。高架の `center`（両側の柱）の奥の側の斜めのセルだけは、雪を梁の上の薄い板にして、柱の内側の面で止める（`suspended_pier_fills` の `diag`・`snowcap`。`TRACK_PROFILES` の `snow_groups`）。柱の頭まで雪にすると、手前のタイルの奥の絵として後から描かれた雪が、奥のタイルの柱の前に白い点で出た（色を付けた版を v64 で撮って出元を確かめた）。L 字の角は斜めと同じセルの絵を使う（dat の `image` と `diagonal` が同じ）ので、同じ形になる。斜めは点が升ごとに並ぶので削り、L 字の角は 1 か所ずつなので灰色の頭を受け入れて、シートの並びと dat は分けない（進捗管理の判断、2026-12-24）。地上（点が出ない）と、直線・行き止まり・坂・T字・十字は柱の頭まで雪にする（削っても隣の直線の雪で点が残り、柱の頭が灰色になる）。T字・十字と、直線が角・分岐につながる所では、点が 1 か所ずつ残ることがある（等倍ではほぼ見えないので受け入れた。#1258、2026-12-24）
- 行き止まり（#1137）: 桁の端は跨座式と同じ所（タイルの辺から 0.22 内）で、端の柱と梁も、柱の外の面を桁の端にそろえて立てる。手前と奥の絵の分けはタイルの中心から測る（`render.py` の `end_from_edge`。無いと、延ばした桁が手前の絵に入る）
- 行き止まりの車止め（#685）: 跨座式と同じ物を上下逆にして、桁の端の下面から吊る。右上と左上の端（画面）は、緩衝器の上の部分が桁の陰になり、下の部分と灯が見える
- 色と汚し: 柱は跨座式と同じ（上の「跨座式モノレールの作り」。#154）。地上の版も柱の下端から汚す。桁は鋼の色（`SUSP_BEAM_RGB`）で、まだらと汚しは同じ材質の作り（`mono_concrete`）。暖かい灰の色味（`MONO_TINT`）が掛かるので、ほぼ中性の灰（約 0.42）になり、柱と同程度の暗さ。上面の板だけは桁のコンクリートの明るい色（雪の絵で白くする面）
- トンネルは作らない: トンネルの穴の高さ（2 段 − 0.6 ≒ 3.5）に、桁の上面（4.1）が入らない。iss も懸垂式専用のトンネルを持たない（`monorail_track` に共通のトンネルはある）。AMI の跨座式のトンネル（`ami_monorail_straddle_tunnel`）に懸垂式の way をつなぐことはできるはずだが、ゲームでは見ていない
- アイコン: 背景は紫（モノレール）、右下に版の字（前・中・後）。高架の版は左下に高架の記号。跨座式とは絵で見分ける（#549）
- 値: 150 km/h、地上 30000・600、高架 60000・1200（地上の 2 倍）、登場 1900（#110 の一覧。跨座式と同じ。`blender/ami_dat.py` の `VALUES`）
- pak は `ami_monorail.pak`
- 見本は `ingame/suspended_sample.nut`（`ingame/game.sh` で流す。降雪側は `SNOW=1`）。地上・高架の 3 版の直線・L 字・T字・斜め（G・E）、複線（P）、坂（S）、車庫と輪（V）を敷き、タイルの way の名前と向き（ribi）を `[check]` の行で期待と比べる。V の輪と車庫の口、G・E の center と S の坂には懸垂式用の電化を張り、V では懸垂式の車両を輪で回す。区画 W（y = 102〜111）には、跨座式の地上の way（南北・東西・L 字・斜め）と高架の center の東西に、跨座式用の電化を張る。電化は、タイルの way-object の名前を `[check]` の行で比べる
  - 確認画像（2026-11-22、`OTRPv64_3.exe`、`flat_512.sve`）: `docs/susp116_temperate_G.png`（地上の center）、`susp116_temperate_E.png`（高架）、`susp116_temperate_P.png`（複線）、`susp116_temperate_S.png`（坂）、`susp116_snow_G.png`・`susp116_snow_E.png`（降雪）、`susp116_vehicle.png`・`susp116_vehicle_snow.png`・`susp116_vehicle_zoom.png`（輪を回る車両。電化の物を足す前の、見えない試験用の電化で撮った）、`susp116_power_suspended.png`（懸垂式用の電化。いちばん寄せた画面）、`susp116_power_vehicle.png`（懸垂式用の電化を張った輪を回る車両）、`susp116_power_straddle.png`・`susp116_power_straddle_elev.png`（跨座式用の電化。地上と高架）
  - 断面を I 形にした後（#568、2026-12-09、128、`flat_512_left_v64`）の確認画像は、直す前（左）と後（右）を並べた `docs/susp568_temperate_G1_ew.png`（直線）・`susp568_temperate_G1_LT.png`（L 字・T 字）・`susp568_temperate_G1_diag.png`（斜め）・`susp568_temperate_E1_ew.png`（高架）・`susp568_snow_G1_ew.png`（降雪）・`susp568_temperate_V.png`（輪を回る車両と電化）。128 の全対象と 256 の全 281 対象を前後で比べ、違うのは懸垂式の 6 枚と電化の 1 枚だけだった
  - 懸垂式の車両を止めて前後で撮った画像（#568、2026-12-09、128、zoom 3、左が前・右が後）: `docs/susp568_vehicle_straight.png`（地上の直線）・`susp568_vehicle_nw.png`（nw のカーブ）・`susp568_vehicle_se.png`（se のカーブ）・`susp568_vehicle_stair.png`（階段）・`susp568_vehicle_elev.png`（高架の直線）・`susp568_vehicle_power.png`（電化区間）。どの場所も車両の屋根は桁の欠片に覆われず、吊り下がりも前後で同じ位置。nw のカーブだけ、角の欠片が手前の絵に移って集電装置の先を隠す。階段と ne・sw のカーブ中心は、代用の車両（yoshi_wup1950）が斜めの絵を持たず車両が描かれないため、屋根との重なりは未確認
  - 車両は、ユーザーが渡した Higashiyama_1A を、ゲームの写しの中にだけ入れて走らせた（リポジトリには入れていない）。この車両は電車（`engine_type=electric`）で、電化した way しか走れない。pak128 にはモノレールを電化する物が無いので、下の「モノレールの電化の作り」の物を足した。見本の輪に懸垂式用の電化（`ami_monorail_suspended_power`）を張ると、Higashiyama_1A が車庫を出て輪を回った（2026-11-22、温暖側と降雪側。試験用の電化の物は入れずに確かめた。`docs/susp116_power_vehicle.png`）。電化の物を足す前は、配らない見えない試験用の電化の way-object を写しの中にだけ入れて走らせた。比べるために、pak128 の懸垂式の way（`Schwebebahn_p_ground`）の輪に、Higashiyama_1A と電化の要らない pak128 の懸垂式の車両（`yoshi_wup1950`）を走らせた（`yoshi_wup1950` を AMI の懸垂式で走らせては見ていない）。高架の上は、直線の走行だけを後で見た（`docs/1137_monorail_end/vehicle.jpg`。曲がりと坂は見ていない）

### 町の中で使うときの確かめ（#1849 の風景）

2026-12-29、OTRPv64、`flat_1024_left_3.sve`。台本は `ingame/canal_gallery_sample.nut`。

- 景観の運河の水の升の真上には、高架の懸垂式（`…_suspended_elev_center`）を敷けなかった（本体のメッセージは空）。運河の隣の列と、格子点を下げて水にした川の上には敷ける（柱が水面に立つ）。
- pak128 の懸垂式の駅 `Suspended_Monorail_Bahnhof_Modern` は、高架の跨座式の升の上にも建つ（屋根つきのホームに見える）。跨座式の駅は pak128 にも AMI にも無い（AMI の高架駅 `ami_guideway_station` は新交通用で、この場面では使っていない。跨座式の高架に建つかは確かめていない）。
- pak128 のモノレールの車両（`PMNV*`・`yoshi_wup*`）は吊り下げの形で、跨座式の桁では屋根の吊り金具が浮く（2026-12-29）。`yoshi_wup02`・`196202`・`196502` は、絵に吊り金具が見当たらない（跨座式の桁での見え方は見ていない）。

## 懸垂式の坂の柱（#1831）

- 物: way-object の `ami_monorail_suspended_pillar`（`own_waytype=monorail_track`。電化しない）と `ami_monorail_suspended_power_pillar`（`own_waytype=electrified_track`。給電を兼ねる）。地上の線路は、奥の地面や建物が後から描かれて奥の柱と梁が消える（[way-addon.md](../../../../docs/reference/way-addon.md) の描画順）。way-object はその後に描かれるので、消える分を描き足せる
- 絵: 描画せず、地上の way のシートから組み立てる（`blender/suspended_pillar.py`）。柱と梁は「中」と「前」のシートの差分。坂の絵は桁の上の面も含める（直線の平らな絵にも含める。丘の頂上の平らなマスで桁が切れるため）。南と東の隣のマスの桁に重なる分は抜く（way-object は隣の way より後に描かれる。平らな直線は、桁の端も抜く）。「前」の版も坂と丘の頂上で桁の上の面が欠けるが、この柱を張ると戻る（奥の柱が増える。2026-12-30、v64_3、pak128 で確かめた）。シートは夏の 8 行だけ（way-object は季節の絵を持てない）
- way-object を線の途中でやめたマスは、本体が行き止まりの絵（列 5〜8）を引く。下はまっすぐ続く way なので、列 5〜8 には同じ向きの直線（列 2・3）の柱を入れる（`suspended_pillar.py` の `END_CELLS`）。行き止まりの形の柱のままだと、二重に見えた。引き換えに、線路の本当の行き止まりに張ると梁に小さな段差が出る。北と東のカーブの欠片は、角だけ外すと残り、角と前後の 1 マスを外すと出ない（2026-12-30、v64_3、pak128。坂と頂上の端は 256 でも見た）。平らな直線の桁の端を奥の隣の分まで抜いても、欠片は変わらなかった。電化する線は、先に線全体へふつうの給電（`ami_monorail_suspended_power`、最高速度 1100）を張り、要る所だけ給電＋柱（1101）を重ねる。外したマスにもふつうの給電が残る
- 「前」の版の絵は作らない（柱は手前にあって消えない）
- 最高速度: 柱は給電の 1 下（給電をドラッグすると置き換わって電化する）、電化と柱は 1 上（給電の上を張り替えられる）。本体は、同じか遅い way-object を Ctrl を押さないと置き換えない（`obj/wayobj.cc` の `extend_wayobj`、`simtool.cc` の way-object の道具。v64_3 で、敷いて張り重ねて確かめた）
- 確認画像: `docs/1831_suspended_wayobj/prod_*.png`（左が前、右が後。2026-12-30、v64_3、pak128。`prod_256.png` は 256 の後だけ）

## モノレールの電化の作り（#116）

電車のモノレール（Higashiyama_1A など）を走らせるための way-object。pak128 にモノレールを電化する物が無いので足した。透明にせず、電化したタイルが目で分かる軽い装飾にした。物の数と形は、2026-11-22 に進捗管理がユーザーの答え（「81 おすすめで」）を受けて案 1（方式ごとに 1 つ、計 2 つ）で決めた（[#116](https://github.com/128na/simutrans-addon-dev/issues/116)）。

- 物: どちらも `waytype=monorail_track`、`own_waytype=electrified_track`（電化）
  - `ami_monorail_power`（跨座式用）: 跨座式の桁の両の側面に、給電レールと碍子を付ける
  - `ami_monorail_suspended_power`（懸垂式用）: 懸垂式の桁の下の板の縁（下面の両脇）に給電レールを付け、柱ごとに碍子を付ける。桁の形の holdout は I 形の断面（#568）
- **見た目が合うのは、それぞれの方式の way の上だけ。** 跨座式の桁と懸垂式の桁は高さが違うので、跨座式用を懸垂式の way に張る（またはその逆）と、給電レールが桁から離れて浮く。電化としては、どちらもどの `monorail_track` の way でも働く
- 形: 部品は `tools/blender/sheetlib/monorail_parts.py` の `power_parts`・`power_insulator_fills`。桁は描かず、桁の形の holdout（描画では透明になり、後ろの物を隠す）を置いて、奥の側のレールが桁に隠れるようにした。給電レールのうち、画面で奥と決まる側は、細い部品の印（`Part.thin`）を付けない。`thin` の部品は、`thin` の部品だけで描き直して足すので、付けると holdout で隠れた分が桁の上の面に黒い線で戻る（[#1145](https://github.com/128na/simutrans-addon-dev/issues/1145)）。T字・十字と分岐の絵だけは、影の出ない `thin` の holdout も足し、ほかの経路の桁の上の面をレールが横切らないようにした。跨座式用・懸垂式用とも同じ（懸垂式は、画面で縦向きの斜め〔sw・ne〕に線が残る）。手前の絵が変わるのは T字・十字と分岐の絵のセルだけで、手前のレールと碍子は、別の経路の桁に重なる所が消える。雪の 2 段の坂の下りは、桁の奥の縁が雪と見分けにくい。この 3 つは 2026-12-23 にユーザーが承知した。手前のレールと碍子は手前の絵（`frontimage`）、奥のものは奥の絵（`backimage`）に描く。行き止まりは、レール・holdout を桁と同じ所まで延ばし、碍子を桁の端に立つ柱の真ん中の所に付ける（#1137）。シートは 8 行（奥 0〜3・手前 4〜7）。雪の絵は持たない（レールと碍子に雪が積もる面が無い）。#1145 の前後の画像（左が前）: 跨座式の[夏](../1145_monorail_power/straddle_summer.jpg)・[雪](../1145_monorail_power/straddle_snow.jpg)・[分岐の拡大](../1145_monorail_power/straddle_junction.jpg)、懸垂式の[夏](../1145_monorail_power/suspended_summer.jpg)・[雪](../1145_monorail_power/suspended_snow.jpg)・[拡大](../1145_monorail_power/suspended_zoom.jpg)
- 分岐の絵（#1150）: 桁が分岐の絵（`image[nse1]` など。T字は隣の形で自動で出るほか、予約と固定の道具でも出る。条件は [way-switch-images.md](../../../../docs/reference/way-switch-images.md) の 9.2）のとき、電化も同じ番号の絵でレールを合わせる。電化のシートの分岐のセル（列 10〜14）を指すだけで、描き足しは無い。跨座式用の `[new2]`・`[nsw2]`・`[nsew2]` は奥のセルに何も描かれないので、奥の絵も手前のセルを指す（空の絵だと本体が通常の T字・十字の奥の絵に戻し、桁の無い所にレールが浮く。[way-addon.md](../../../../docs/reference/way-addon.md) の 6 章）。前後の画像（上から 夏の前・後、雪の前・後。左から根元の 4 向きと十字、上段と下段が固定の道具の値 1・2）: 跨座式の[地上](../1150_monorail_power_junction/straddle_ground.jpg)・[高架](../1150_monorail_power_junction/straddle_elevated.jpg)、懸垂式の[地上](../1150_monorail_power_junction/suspended_ground.jpg)・[高架](../1150_monorail_power_junction/suspended_elevated.jpg)
- アイコン: 背景は紫（モノレール）で右上に稲妻。跨座式用と懸垂式用は、下に見せる軌道の絵で見分ける（#549）
- 値: 費用 4000・維持費 100・登場 1900、速さ 1100（`blender/ami_dat.py` の `MONORAIL_POWER_VALUES`。線路の架線と同じ）。速さは、電化した編成の最高速度を縛らないよう、モノレールの way（150 km/h）より大きくした
- pak は `ami_monorail.pak`
- 見本と確認画像は、上の「懸垂式モノレールの作り」の見本（区画 V・G・E・S に懸垂式用、区画 W に跨座式用）
