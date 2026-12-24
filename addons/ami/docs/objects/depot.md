# AMI の車庫・操車場・転車台の作り

> 運河の船庫 `ami_canal_depot` は、#680 で一度配布から外し、#1138 で戻した（[ADR 0033](../../../../docs/adr/0033-ami-restore-canal.md)）。車庫の床の水の色は、下地の運河の絵 `src/ami_canal.png`（pak128 の運河の青灰）から取る。

車庫と操車場（building）と、転車台・遷車台（道路の way）の作り。全体の案内は [AMI の README](../../README.md)。文中の `ingame/…`・`blender/…`・`docs/…` などのパスは `addons/ami/` から数える。

## 車庫の作り（#112）

- 線路・路面軌道・道路の 3 つ（`ami_rail_depot`・`ami_tram_depot`・`ami_road_depot`。`blender/catalog.py` の `DEPOTS`）と、モノレールの `ami_monorail_depot`（#113。入口の幅は線路と同じ 3.4、高さも同じ 26px。玉野の 4 両編成が入口で切れずに出た。`docs/monorail_depot_vehicle.png`。このあとの `docs/` の車庫の画像は、#1231 の描き直し前の見た目）と、リニアの `ami_maglev_depot`（#371。入口は線路と同じ幅。[「リニアの作り」](maglev.md)）と、船の `ami_canal_depot`（#114。入口の幅 7.0。pak128 の船は幅がタイルの大半あるため。車庫は運河の行き止まりに建てる。pak128 の船が入口から出た。`docs/canal_depot.png`）と、狭軌の `ami_narrow_depot`（#370。入口の幅 3.0。試しの狭軌の気動車が入口から出た。`docs/narrow_wood_ground.png`。[「狭軌の作り」](narrow.md)）。[ADR 0008](../../../../docs/adr/0008-ami-scope-second-phase.md) の第 2 弾の物で、手本は blender-poc の料金所の作り（1 タイルの building に奥と手前の絵）
- 大きさは、箱積み駅舎の箱 1 段（1 タイル × 高さ 2 段 = 32px。[#140](https://github.com/128na/simutrans-addon-dev/issues/140)）に収める（2026-11-21、ユーザーの決定）。軒・屋根・庭の小物を含めて、奥の絵も手前の絵も、128px のセルの六角形 (64,32)(128,64)(128,96)(64,128)(0,96)(0,64) の中に描く。奥の絵の上端は y32 で、本体が絵から出す建物の高さは 2 段になり、高架（2 段）を上に引ける（下の「高架」）
- 形（#1231）: 種類ごとに、屋根の形・壁の材料・口の脇の小物を変える（下の表）。形は `tools/blender/sheetlib/depot_kinds.py`、部品と描く流れは `depot_model.py`（`depot_model_sheet`）。入口の壁の面はタイルの端から 0.1 内で、足元の土台はタイルの端まで出し、地面より約 1px 下から立ち上げる。入口の高さは 26px（pak128 の車両の車体はいちばん高いもので 25px。測り方は記録）。入口の幅は線路 3.4・路面軌道 3.2・道路 4.6（タイル 10）で、`tools/blender/sheetlib/depot.py` の `DEPOT_SHAPES` の値

  | 種類 | 屋根 | 壁 | 会社の色 | 庭の小物 |
  |---|---|---|---|---|
  | 線路 | 青みの濃い灰の折板の切妻、天窓 6 枚 | 白いパネル、連なる高窓 | 口の門形の枠、軒の下の帯 | 機器の箱、台に並べた車輪 |
  | 道路 | 波板のかまぼこ | クリーム色 | 給油場の屋根、口の枠、裏の窓の上の帯、整備室の戸 | 給油機 2 台、ドラム缶、タイヤ |
  | 路面軌道 | 赤い瓦の切妻 | 白い壁、上の丸い窓、正面は段の付いた看板の壁 | 腰のタイル | 街灯、生け垣 |
  | 狭軌 | 腰折れのさびたトタン | 縦張りの板 | 破風、裏の両開きの戸、窓の鎧戸、口の横木 | 丸太、水槽、枕木、ドラム缶 |
  | モノレール | 肩の丸い白い殻に濃い骨、棟の天窓 | 横に連なる窓 | 口の枠、腰の帯 | なし |
  | リニア | 白い弓形、棟に暗いガラスの帯 | 縦の羽根 | 口の側の屋根の縁、軒の下の帯、裏の帯 | なし |
  | 運河 | 緑の板葺きの緩い切妻 | 横張りの板、白い枠の窓 | 破風、壁に掛けた小舟 | 係船柱、浮き輪 |

  - 前の絵（#998。越屋根と縦長の高窓の 1 つの箱）からの置き換え。選んだ案と落とした案は [refine-picks.md](../../../../docs/reference/refine-picks.md#車庫の描き直し1231)、案の比べは [記録](../../../../docs/records/2026-12-24_ami-depot-ideas.md)
  - 口の壁の面より手前に出る物（破風の板など）は、口の上では下の端を口の高さより下げない。下げると、口を通る車両の車体の上の端を隠す（狭軌と運河の破風は `depot_kinds.py` の `_front_barge` で止める）
  - `depot_sheet`（`depot.py`）の 1 つの箱の形は、AMI では使わない。pak256 が呼ぶので残す
  - 灰色の段をそろえる後処理（`blender/render.py` の `LEVEL_GREYS`）を掛ける
  - リニアの会社の色は、手前に来るガイドウェイの壁（高さ約 1.5。重なるのは想定どおり。#413）に隠れない所に置く。口が手前の向き（南・東）では側面の帯がほとんど隠れるので、口の側の屋根の縁（面の高さ 0.37 ≈ 3px）を会社の色にした。裏の帯は高さ 2.18〜2.58
- 夜の灯り（#1231）: 壁の窓は一部だけが灯る（`window_dark`）。リニアの棟のガラスは `#6B6B6B`（`grey1`。夜も暗くならない灰）で、壁の窓より 1 段暗く見せる。口の中の way の上には、半透明の `#4D4D4D` の灯りを置く（`depot_model.py` の `GLOW_LEVEL`。31 段の 11 段まで）。運河は水が砂に見え、モノレールは桁だけが光って見えたので置かない（`NO_GLOW`）。灯りのある 5 枚のシートは RGBA になる。アイコンには灯りを出さない（`blender/icons.py` の `cell_rgba`）
- 絵: 道の出る向き（layout 0〜3 が南・東・北・西。本体の決まりは [way-addon.md](../../../../docs/reference/way-addon.md) の 5 章）ごとに、奥の絵（北・西の壁と奥の壁の内側）と手前の絵（南・東の壁と屋根）。手前の絵は車両の後に描かれ、車庫に出入りする車両を隠す。庭の地面は奥の絵で、下の way の絵の形を抜く（道路と運河の舗装は抜かずに覆う）。雪の絵は屋根・庭・小物の上を白くした版（シートの 3・4 行目）。アイコンとカーソルはシートの 5 列目の行 0・1（`tools/blender/sheet_rows.py` の `DEPOT_ICON_CELL`・`DEPOT_CURSOR_CELL`。`blender/icons.py` が layout 0 の絵から作る。札の字は「庫」）
- 中の床（#500。2026-12-03、ユーザーの決定「way を抜いた床」）: 入口が手前の向き（layout 0・1）の奥の絵に、壁の内側の地面と敷居を足す。足さないと戸口の奥に下の地面が見える。色は明るいコンクリートで、影や暗さは付けない（運河の船庫は水面。色は下の水路の絵の色の中央値）。下の way の行き止まりの絵が塗っている画素は抜くので、way は戸口の奥まで見える。抜く形は車庫の種類ごとの 1 つの way（`blender/catalog.py` の `DEPOT_FLOOR_WAYS`）の pak128 のシートから取る（256 は 2 倍に拡大してから、抜く形を 1px 縮める。拡大した形は 256 の way の縁より粗く、そのまま抜くと跨座式の桁の縁に沿って下の地面が点々と透けた。#535、2026-12-04、ユーザーの判断 253。運河の船庫は縮めない）。その way のシートを描き直したら車庫も描き直す。幅の違う way の上では、抜いた形と way が合わず、床が way の端を少し隠すか、草が残る。pak128 の細い線路（`Rail_060_Tracks`）は端に草が少し残るだけだが、道路の車庫は AMI の道路がタイル全体を塗るので床が残らず、細い道路（`Road_030`）では戸口の奥の草が直す前と同じに見える（`docs/500_depot_floor/other_width.png`）。AMI の way でも、抜く形に使う way より形が違う物（`ami_maglev_beam`・`ami_monorail_suspended_center`・`ami_maglev_tube_single`・`ami_rail_slab`）では草が残る（コミットした絵を重ねた合成で確かめた。ゲームでは未確認。beam は直す前とほぼ同じ）。128 で way のシートと車庫を同じ回の `render_parallel.py` に渡すと、`blender/render_after.py` の順で way を描き終えてから車庫が始まる（#539。256 は `src/` を読むだけなので順は要らない）。敷居はタイルの端まで、幅は土台の開きに合わせる。床は車両より先に描かれるので、出入りする車両は欠けない。確認画像（描き直し前の見た目）は `docs/500_depot_floor/`（`south_*`・`east_*` は左から変更前・変更後・pak128 の車庫。`_main` は上から線路・路面軌道・道路・船、`_rest` は狭軌・モノレール・リニア。`vehicle_doorway.png` は出庫中の車両、`other_width.png` は pak128 の線路と道路を戸口に敷いた所。`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64.sve`）
- 下の way の絵: 道路の行き止まりの絵はタイル全体を塗り、地面より 1px 下に描かれる。土台を 1px 下へ延ばして隠すが、2px にすると六角形の外へ出る。六角形の内側に残る隙間は、描いた後に塞ぐ（pak128 だけ。`tools/blender/sheetlib/depot.py` の `_depot_cover_lower_edge`。#499）。六角形のすぐ外の画素は覆わないので、建物の手前の下の縁に 1 列おきの点が残る（[前後（左が前。6 倍）](../499_road_edge/closed_edge.png)・[入口のある面](../499_road_edge/door_edge.png)。[既知の制限](../v1-known-limitations.md)）
- 路面軌道の車庫は、路面軌道だけの行き止まりに建つ（道路の上の路面軌道の行き止まりは way が 2 本のタイルなので建たない。本体の決まり）
- 高架: AMI の高架の線路（`ami_rail_ballast_elev_single`）を、AMI の車庫と pak128 の `TrainDepot` の上（2 段上のタイル）に敷けた（`docs/depot_elevated.png`）。pak128 には高架の運河が無いので、箱の 2 段目の代わりに高架の線路で見た
- 値: 費用 線路・路面軌道・モノレール・リニア・狭軌 850000・道路 700000・船 900000、維持費 1800、登場年 1900、引退 2999 年（`blender/ami_dat.py` の `DEPOT_VALUES`。値の決め方は[「第 2 弾の物の値」](../../README.md)）。`noinfo=1`・`noconstruction=1`・`needs_ground=1`。`noconstruction=1` で、建てた直後の「工事中の穴」の絵を出さない（#466。確認画像 `docs/466_depot/`。描き直し前の見た目。左が AMI の車庫、右が工事中の pak128 の `TrainDepot`。2026-12-03、`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64.sve`）
- pak は種類ごとの pak（`ami_rail.pak`・`ami_tram.pak`・`ami_road.pak`・`ami_monorail.pak`・`ami_maglev.pak`・`ami_narrow.pak`）に入る（`build.py` の `KINDS` の名前の頭）
- 検査: `check.sh` が `check_depot.py` を回す。dat の building の絵の塗った画素が六角形の中か（画素の中心で判定）と、奥の絵の上端が y32 より下かを見る。車庫の dat に `noconstruction=1` があるかも見る（#486）
- 見本は `ingame/depot.sh`（`ingame/depot.nut`）。ゲームの写し（`work/depot_game/<PORT>/`）を起動し、AMI の車庫と pak128 の車庫（`TrainDepot`・`TramDepot`・`CarDepot`）を、AMI の way の上に 4 つの向きで並べ、壁の基盤の版と架線つきの壁の上にも建てる。`SNOW=1` で降雪側、`CAPTURE=1` で撮る、`CAPTURE=1 VEH=1` で車庫から編成を出して続けて撮る。使い方はスクリプトの冒頭。`depot.sh` から流すと、狭軌・モノレール・リニアの行も足す（#500。`depot.nut` の `EXTRA`。カタログの区画には足さない）
  - 確認画像（描き直し前の見た目。2026-11-21、`OTRPv64_3.exe`、`flat_512.sve`）: `docs/depot_<種類>_<気候>.png`（左が pak128 の車庫、右が AMI の車庫。向きは 4 つ）、`depot_rail_wall_catenary.png`（壁の基盤の版と架線つきの壁の上）、`depot_vehicle.png`（降雪側で車庫から出る機関車と牛車。入口の中の車両が壁と屋根に隠れる）、`depot_elevated.png`
  - 1930 年の路面軌道には電化の要らない車両が無いので、路面軌道の車庫から出る車両は見ていない

## 操車場の作り（#115）

- 線路の操車場 `ami_rail_yard` 1 つ（building の `stop`。`blender/catalog.py` の `RAIL_YARD`）。[ADR 0008](../../../../docs/adr/0008-ami-scope-second-phase.md) の第 2 弾の物。荷を扱わない駅の建物で、線路の上に建てると、乗客も郵便も扱わない駅になる。時刻表に入れた列車はそこへ行って止まり、折り返す。乗客の駅の隣に建てると、その駅の一部になる（2026-11-22 にゲームで見た。本体の決まりは [way-addon.md](../../../../docs/reference/way-addon.md) の 5 章）
- 見た目は線路の脇の構内通路（2026-11-22、ユーザーの決定。[#115](https://github.com/128na/simutrans-addon-dev/issues/115)）。線路の奥の側（南北の線路なら西、東西の線路なら北）に、低い歩み板（グレーチング）と黄色の柵を置き、隣に駅の建物が無い端には階段を付ける。全部を奥の絵にするので、止まった車両は通路の上に描かれる。通路の線路の側の縁は、pak128 の乗客の駅（`train_platform_early`）のプラットフォームの線路の側の縁（線路の中心から約 1.0。タイル 1 辺 = 10）にそろえ、乗客の駅の隣では一直線に並ぶ（2026-11-22、ユーザーの指摘「プラットフォームの線路寄りに合わせるとよい」。`docs/yard115_pax_edge_zoom.png`）。歩み板は道床の肩の上に載り、柵は線路の壁とほぼ同じ位置に来る。壁つきの線路（基盤の版と壁）の上にも建つ
- 精細化（#998。2026-12-20、ユーザー「全部おすすめで」）: 柵の横の棒を太くし（0.15 → 0.22）、歩み板の縁に暗い桁を足した。雪の版は、桁を明るめ（0.50）にし、中ほどの横の棒を明るい黄色にした（ほぼ黒の桁が柵と合わせて太い線に見えたため）。値は `blender/render.py` の `YARD_LOOK`（`yard_sheet` の `look`。渡さなければ前の見た目）。[記録](../../../../docs/records/2026-12-20_ami-depot-refine-round1.md)
- タイルの継ぎ目の影（#1033）: シートは 1 タイルずつ描くので、つながる側の隣のタイルの通路を「カメラに映さず影だけ落とす」物として足して描く（`yard.py` の `_yard_neighbours`）。無いと隣の柵の影が来ず、手前の端の床が継ぎ目ごとに明るい三角になる。隣が乗客の駅の建物のときも、配置では区別できないので同じ影が落ちる。つながる端は、歩み板（床・縁の桁・夏の筋・雪の踏まれた帯。脚は元から 1 タイルの中に収まる）だけをタイルの辺から `YARD_SEAM_EXT`（0.15）だけ外へ延ばして描く（辺の画素が輪郭の薄い画素として捨てられ、継ぎ目に下の地面が透ける斜めの切れ目が出たため。ホームの `SEAM_EXT` と同じ。重なりは隣と同じ色）。柵は延ばさない（延ばすと、隣が乗客の駅のとき、手すりが相手の砂利の上へ 1〜2px はみ出した）。配置では相手が乗客の駅か操車場か区別できないので、乗客の駅との境でも床だけは延び、砂利の上へ斜めに 1px ほど出る（`docs/1033_yard_shadow/*_YP_boundary.png`。受け入れた欠点）。前後の画像は `docs/1033_yard_shadow/`（左が変更前。`sim-WinGDI64-OTRPv64.exe`、`flat_1024_left_3.sve`、`ingame/yard_sample.nut`。256 は `pak256poc`）
- 大きさは車庫と同じく箱積み駅舎の箱 1 段に収める（歩み板の上面は約 4px、柵の上端は約 11px）。寸法は `tools/blender/sheetlib/yard.py` の定数
- 絵: `dims=1,1,8` の 8 つの配置（ビット 0 が線路の向き、ビット 1・2 が南・東と北・西の隣に駅の建物が無いこと。並びは `yard.py` の冒頭）ごとに、夏と雪の奥の絵（シートの 1・2 行目）。雪の絵は歩み板を白くした版。アイコンとカーソルはシートの 9 列目（`blender/icons.py` が layout 6 の絵から作る。札の字は「操」）
- 建つのは地上の直線の線路だけ。斜め（「No through station here!」）と坂（「Stops on slope require a slope-capable descriptor!」）には本体が建てない。高架の線路の上には建つが、絵は地上用なので、通路が高架の脇に浮いて見える（`docs/yard115_elevated_zoom.png`。高架用の版を作るかは [#159](https://github.com/128na/simutrans-addon-dev/issues/159)）
- 値: 費用 60000（600 cr）、維持費 1800、登場年 1900、引退 2999 年、`level=1`（`blender/ami_dat.py` の `YARD_VALUES`。値の決め方は[「第 2 弾の物の値」](../../README.md)）。`noinfo=1`・`noconstruction=1`・`needs_ground=1`。下に敷く線路の費用は別にかかる
- pak は `ami_rail.pak` に入る（`build.py` の `KINDS` の名前の頭）
- 検査: `check.sh` が `check_depot.py` を回す（車庫と同じく、絵が六角形の中か、奥の絵の上端が y32 より下か、`noconstruction=1` があるか）
- 見本は `ingame/yard_sample.nut`（撮る場所は `sample_spots.sh` の `YARD_SPOTS`）。`sample_parallel.sh` に `NUT=ingame/yard_sample.nut` を付けて流す。区画は 1 タイルと 3 タイル（南北・東西）、乗客の駅の隣、並べた留置線、壁つきの線路、列車（車庫から出して操車場で止める）、斜め・坂・高架の試し。駅になること・乗客と郵便を扱わないこと・隣の駅とつながることを `[check]` で返す
  - 確認画像（2026-11-22、`OTRPv64_3.exe`、`flat_512.sve`）: `docs/yard115_temperate_Y1.png`（南北の 1 タイルと 3 タイル）、`yard115_snow_YE.png`（東西）、`yard115_pax_snow_zoom.png`（乗客の駅の隣。通路が駅の側へ続き、階段は反対の端だけ）、`yard115_pax_edge_zoom.png`（乗客の駅との境の拡大。プラットフォームと通路の線路の側の縁がそろう）、`yard115_temperate_YG.png`（並べた留置線）、`yard115_temperate_YW.png`（壁つきの線路）、`yard115_train_zoom.png`（止まった機関車が通路の上に描かれる）、`yard115_elevated_zoom.png`（高架の上）
  - 建てたときに引かれた額は 576 cr と 640 cr（2 か所）。本体は dat の `cost` をそのまま使う（[way-addon.md](../../../../docs/reference/way-addon.md) の 5 章）。600 cr からのずれは測り方の問題で、建設費はずれていない（スクリプトの所持金が 32 ビット float で、残高が大きく負の `flat_512` では 64 cr 刻みに丸められる。純資産の差は 60000。記録 [2026-11-22_ami-yard-cost-float32.md](../../../../docs/records/2026-11-22_ami-yard-cost-float32.md)、[#160](https://github.com/128na/simutrans-addon-dev/issues/160)）

## 転車台・遷車台の作り（#314）

- 名前は `ami_rail_turntable` 1 つ（`blender/catalog.py` の `RAIL_TURNTABLE`）。手本は iss の転車台とトラバーサー（`../refs/iss/src/util/rail_misc/table.dat`。iss の文書 `docs/technique/index.md` の「転車台とトラバーサー」）。iss と同じく 1 つの way で、つながりの無い 1 タイルに敷くと転車台、直線に敷くと遷車台（トラバーサー）になる
- 本体での種類と動き（2026-11-26、`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64.sve` で iss の `iss_util_rail_misc.pak` を敷いて確かめた）:
  - obj は way、waytype は道路（`road`）。回る・動く絵は無い。本体は way の絵をつながる向き（ribi）だけで選ぶ（`descriptor/way_desc.h` の `get_image_id`）ので、1 タイル（ribi 0）が `image[-]`、直線が `image[ns]`・`[ew]`、端が `image[s]` などになる
  - 線路とはつながらない。線路の行き止まりの隣に置く（線路の端には車止めが出る）。線路を横切らせると、どちらを先に敷いても、そのタイルは踏切になる（線路 × 道路の踏切が速さで選ばれる。[way-addon.md](../../../../docs/reference/way-addon.md) の 5 章）。道路を突き当てると道路とはつながる
  - 速さ 65535 は、本体が道路を自動で選ぶとき（橋・トンネルの上の way、町の道路など。`bauer/wegbauer.cc` の `weg_search` は、求める速さ以下でいちばん速い物を選ぶ）に選ばれないための値（iss と同じ）
  - iss はカーブ・T 字・坂の絵を持たず、敷くとそのタイルの way は見えない（絵の番号が空）
- AMI の作り（形と寸法は `tools/blender/sheetlib/turntable.py` の定数）:
  - 転車台（`image[-]`）: ピットのまわりのコンクリートの輪（幅 0.9。タイルの角は地面が見える。#331 で四角から輪にした）に、半径 4.6 の丸いピット（深さ約 4px、縁に黄色の帯、床に桁の車輪が走る円のレールと中心の支点）。桁は東西に渡し（iss と同じ向き）、上にまくらぎとレール、西の端の北の側に運転室。桁とピットはタイルの中心に置き、線路の基準面では動かさない（動かすと桁がピットの中心から外れる）。なので南北の線路の間に置くと、桁の向きが合わない（`TT` の区画の (9,2)）
  - 遷車台: つながる向きに延びるピット（床に台車の走るレール 2 本、閉じた辺は壁と黄色の帯）。北・西の端（`image[s]`・`[e]`）に台車（橙）を置き、台車の上に、ピットを横切る向きの線路と運転室を載せる（iss と同じ）。台車の線路は、両脇の線路のタイルのレールと画面で一直線になるよう、線路の基準面の下げ（`datums["rail"]`）のうち線路に直角な成分だけ動かす（ピットに沿って動くだけなので壁の間に収まる）
  - カーブ・T 字・十字は、ピットの分かれ目（床のレールを両方の向きに、閉じた辺は壁）を描く（iss には無い。見えない way を残さないため）。坂・斜め・分岐の絵は持たない（坂に敷くと見えない。iss と同じ）
  - 全部の絵を奥の絵（`image`）と手前の絵（`frontimage`）の両方に同じセルで置く（iss と同じ。#567）。路面軌道は同じタイルに 2 本目の way として重なる（`dataobj/objlist.cc` の `add` が、路面軌道を必ず 2 本目に並べる）。本体は 1 本目、2 本目の順に奥の絵を描き（`boden/grund.cc` の `display_boden`）、手前の絵は車両のあとで逆順（2 本目→1 本目）に描く（`objlist_t::display_obj_fg`）ので、奥の絵だけだと転車台の穴の上に路面軌道のレールが乗る。手前の絵にも置くと、転車台が路面軌道より前に出る。代わりに、転車台・遷車台のタイルの上の車両（路面電車、踏切になったタイルを通る列車）は、手前の絵に隠れて見えない（ゲームで確かめた。`docs/567_turntable_tram/vehicles_compare.png`、`ingame/turntable_vehicle_sample.nut`）。ユーザーの判断 317 で受け入れた（手前の絵を持たない版では、路面軌道の線路が穴の上に乗る）。同じタイルの架線・標識の手前の絵も、way より後に並ぶので、重なる所は隠れうる（影響の大きさは未確認）。確認画像は `docs/567_turntable_tram/`（`ingame/turntable_tram_sample.nut`）
  - 雪の絵は、ピットの床・まわりのコンクリート・運転室の屋根・まくらぎを白くした版（iss には無い）
  - 汚しと精細化（#331。系統 `wave5` の精細化のラウンド 1〜3。`blender/refine/round_wave5.py`〔#1076 で外した。main の `ca112775` にある〕。iss の転車台・遷車台と並べた見本（`TIT`・`TIV`）で、なじみも見た。経緯は [記録](../../../../docs/records/2026-11-26_ami-wave5-refine-round1.md)、前後の画像は [docs/331_refine/](../331_refine/)）:
    - まわりのコンクリートの輪は、線路の基盤と同じ打ち放しの肌（`render.py` の `TRACK_SURFACE`。段 2）で、色は 0.50（前は一色の 0.60 の四角。草の中で浮いた）
    - ピットの床は、砂利と泥の細かいまだら（±25%、粒は約 1px。大きなしみは、遷車台の長いピットでタイルごとに同じ形で並んで見えたので付けない）
    - 縁の黄色の帯は幅 0.36（約 2.6px。前の 0.18 は約 1.3px でまわりに埋もれた。リファレンスの 12 章の誇張）
    - 運転室の 4 面に、窓の暗い帯（高さ 0.25 ≈ 2px）
    - 材質は `render.py` の `TURNTABLE_SKIN` から `turntable_sheet` の `skin` で渡す（名前は `turntable.py` の `_M_*`）。形の寸法は `turntable.py` の `COPING_W`・`TT_APRON_W`・`HUT_WINDOW`
    - 試して採らなかった物: ピットの壁の床際の汚れ・まわりの四角の肌だけの差し替え・桁と台車の塗装の汚れ（等倍で見分けられない）
  - 線路の全種類で共通の 1 つ。線路とは車止めをはさんでつながらず、桁と台車は自前の床なので、種類ごとに変える所が無い。台車のレールは、線路の種類が同じに持つレールの断面（`blender/render.py` の `RAIL_IN`・`RAIL_OUT`・`RAIL_Z1`）と走行面の基準面（`_DATUMS["rail"]`。スラブの `_SLAB_DATUMS` も `rail` は同じ）で描くので、どの種類の線路と並べてもレールの位置と高さがそろう。画面で並べて見たのはバラストだけ（水路の踏切の線路の床と同じ考え方）。旧描画位置（#26）の版も作らない（台車の線路のずらしだけが違い、つながらないので目立たない）
- 値: 費用 1000（10 cr）、維持費 100、速さ 65535、登場年 1900（iss と同じ。`blender/ami_dat.py` の `TURNTABLE_VALUES`）
- pak は `ami_rail.pak` に入る（名前の頭 `ami_rail_`）。道路の way なので、ゲームの中では道路の道具の一覧に並ぶ（iss の文書の「道路ツールを使用しています」と同じ。メニューの画面では見ていない）。アイコンは線路の色で、左上に「転」
- 見本は `ingame/turntable_sample.nut`（撮る場所は `sample_spots.sh` の `TURNTABLE_SPOTS`）。`sample_parallel.sh` に `NUT=ingame/turntable_sample.nut` を付けて流す。区画は転車台（東西・南北の線路の行き止まりの間と単独）、南北・東西の遷車台（両脇から線路を突き当てる）、十字・T 字・カーブ、線路を横切らせた試しと、iss の転車台・遷車台と並べた所（`TIT`・`TIV`。#331。`EXTRA_PAKS` で `../refs/iss/release/pak128/iss_util_rail_misc.pak` を足す。無ければ iss の分は敷かない）。ラウンドの版は `SUFFIX` で転車台の名前だけを差し替える。敷いたタイルの向きと、絵が空でないことを `[check]` で返す
  - 確認画像（2026-11-26、`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64.sve`）は `docs/314_turntable/`: `TT_*`（転車台）・`VN_*`（南北の遷車台）・`VE_*`（東西の遷車台）・`VX_*`（十字）・`VX2_temperate`（カーブと T 字の一部）・`VC_temperate`（線路を横切らせると踏切になる）。`_x4` は 4 倍の拡大（`TT_turntable_x4`・`VN_carriage_x4` と雪の版）
