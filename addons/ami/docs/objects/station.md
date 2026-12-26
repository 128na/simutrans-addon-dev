# AMI の駅の上屋・駅舎・跨線橋の作り

在来線の駅の 10 物の作り（#1330・#1379・#1451・#1452）と、[都市の駅の建物](#都市の駅の建物1455)（#1455）。範囲に入れた理由は [ADR 0038](../../../../docs/adr/0038-ami-include-station-buildings.md)・[ADR 0044](../../../../docs/adr/0044-ami-urban-canopy-platforms.md)・[ADR 0050](../../../../docs/adr/0050-ami-add-station-stair-platforms.md)、遊ぶ人向けの建て方は [player-guide.md](../player-guide.md#駅の上屋駅舎跨線橋)。文中の `ingame/…`・`blender/…`・`checks/…` は `addons/ami/` から、`tools/blender/…` はリポジトリの直下から数える。

## 物と値

| 名前 | 種類 | 配置 | 費用 | 維持費（月） | level | 容量 | 描くモジュール（`tools/blender/sheetlib/`） |
|---|---|---|---|---|---|---|---|
| `ami_rail_platform_canopy` | `stop`・`track` | 112 | 1200 cr | 36 cr | 2 | 64 | `station_canopy.py` |
| `ami_rail_platform_canopy_folded` | `stop`・`track` | 112 | 1200 cr | 36 cr | 2 | 64 | `station_canopy.py` |
| `ami_rail_platform_canopy_skylight` | `stop`・`track` | 112 | 1200 cr | 36 cr | 2 | 64 | `station_canopy.py` |
| `ami_rail_platform_stairs_folded` | `stop`・`track` | 112 | 1200 cr | 36 cr | 2 | 64 | `station_canopy_stairs.py` |
| `ami_rail_platform_stairs_skylight` | `stop`・`track` | 112 | 1200 cr | 36 cr | 2 | 64 | `station_canopy_stairs.py` |
| `ami_rail_platform_escalator_folded` | `stop`・`track` | 112 | 1200 cr | 36 cr | 2 | 64 | `station_canopy_stairs.py` |
| `ami_rail_platform_escalator_skylight` | `stop`・`track` | 112 | 1200 cr | 36 cr | 2 | 64 | `station_canopy_stairs.py` |
| `ami_rail_footbridge` | `stop`・`track` | 16 | 1200 cr | 36 cr | 2 | 64 | `station_bridge.py` |
| `ami_rail_footbridge_reverse` | `stop`・`track` | 16 | 1200 cr | 36 cr | 2 | 64 | `station_bridge.py`（`way=-1`） |
| `ami_rail_station` | `extension`・`track` | 4（入口が南・東・北・西） | 1000 cr | 36 cr | 2 | 64 | `station_house.py` |

- 値は pak128 の式にそろえた: 費用は level × 600 cr（付属の建物は 500 cr）、維持費は level × 18 cr（どちらも dat の値。維持費は、地図の 1 か月の長さで変わる）、容量は level × 32。屋根の無い低いホームは level 1（600 cr・18 cr・32）。level 2 は、pak128 の屋根のある小さい駅 `train_small_station_early` と 1 マスの駅舎 `Almuthof_StationBlg` と同じ
- 10 物とも旅客と郵便を扱い、登場年は低いホームと同じ 1900 年。`ami_rail.pak` に入る
- 配置の番号は低いホームと同じ（[platform.md](platform.md)）。上屋つきホームは 112 配置の全部（平地・斜め・坂。OTRP 専用。#1354、[ADR 0041](../../../../docs/adr/0041-ami-canopy-platform-slopes-diagonals.md)）、跨線橋は 0〜15（平地の直線だけ）
- 共通の色と材質は `station_parts.py`。トタンの赤さび色は上屋と跨線橋、薄緑の鉄骨も両方、クリーム色は駅舎と跨線橋で共通にして、1 つの駅に見せる

## 決まり

- 1 マスに駅の建物は 1 つなので、跨線橋はホーム・階段・橋の半分を 1 マスにまとめた `stop` にする（本体の `simtool.cc` の `tool_station_aux` が前の建物を置き換える。コードの読み、2026-12-25）
- 跨線橋の絵は、線路の方向の隣で 3 通りになる（番号と下りる向きは `ami_rail_footbridge` の物。逆向きは下の項。端のビット。本体の `hausbauer.cc` は、南か東に駅が無いと 2、北か西に駅が無いと 4 を残す。コードの読み、2026-12-25、#1374）
  - 両端とも隣が無い（配置 6・7・14・15）: 橋と橋脚だけ。ホームの床も階段も無い。橋脚はマスの両端に立てて、下を通過線が通れるようにする。長さ 1 マスのホームに置いた物もこの絵になる
  - 南か東の端（2・3・10・11）: 階段を折り返す。橋の位置は変えず、中ほどの踊り場まで端の側へ下り、橋の下を通って続くホームの側へ下りる
  - それ以外（0・1・4・5・8・9・12・13）: 階段は東西の線路なら東へ、南北の線路なら南へ下りる
- 橋の位置はどの配置でも同じにする。端のマスを線路の方向に反転すると、向かいの橋と通路がずれる（落とした案。2026-12-25、#1374 の見本をゲームで比べた）。`station_bridge_sheet` の引数 `way` は、橋の位置と階段の向きをまとめて反転する符号で、`ami_rail_footbridge` は `+1`、逆向きの `ami_rail_footbridge_reverse` は `-1`（`blender/catalog.py` の `RAIL_FOOTBRIDGES`。[#1379](https://github.com/128na/simutrans-addon-dev/issues/1379)）
- 逆向きの跨線橋（2026-12-25、#1379）
  - 折り返し階段は、西か北の端（4・5・12・13）。橋だけの配置（6・7・14・15）は同じ番号で、橋が東（南）へ寄る。2 つの物は橋の位置が 6.7（タイル 1 辺 = 10）違うので、1 本の橋の中では混ぜない
  - 架線の柱との間隔は、今の物と左右対称で同じ。AMI の柱は x = 0、pak128 の柱はタイルの境 x = ±5 で、橋の壁は x = 2.15〜4.55、橋脚の根元は 4.65 まで。`ClassicCatenary` と `ami_wall_rail_single_catenary` を張ったゲームの画面でも重ならない
  - カメラの側の長い壁に階段が付かないので、窓は 6 つを 10/6 間隔で並べ、壁を境の外へ 0.16 出す（橋だけの配置と同じ）
  - 奥のホームの階段は橋の陰に隠れる。階段の下の口を x = -2.25 から -3.9 へ延ばすと、屋根の端が橋の棟の向こうに最大 7px 覗くが、同じ色の屋根のこぶに見えて階段と読めず、入れていない（[比較](../1379_footbridge_reverse/stair_trial.png)）
  - 東西の線路では、橋の影が東の隣のマスへ出るので、自分のマスには橋脚のそばの影だけが残る（今の物の南北の線路と同じ）
  - 階段の口はカメラの反対を向くので、口の灯りは置かない（下の「夜は」の「階段の口が灯る」は `ami_rail_footbridge` の物）
  - 奥のホームの折り返し階段の下の段には窓を付けない（橋の下に 2px 覗いて、夜に光る点になる）
- 上屋つきホームは、低いホーム `ami_rail_platform` へは建て直せない（「Upgrade must have a higher level」。Ctrl を押さずに、定員が同じか小さい物を上に建てるため）。変えるときは撤去してから建てる（本体 `simtool.cc` の `tool_station_aux`、c0e87f65a。2026-12-26 にゲームでも確かめた）
- 高架の 3 面 6 線でも、上屋つきホームは建つ。跨線橋は高架 2 線の試しの区画で建った（2026-12-26、#1447 の場面。見た目が高架の床と合うかは、見て決めていない）
- 駅舎（`extension`）は隣に駅が無いと建たないので、ホームの後に建てる。駅舎は 4 配置なので、後からホームを足しても面は変わらない（本体の `simtool.cc` の `tool_station_aux`。コードの読み、2026-12-25）
- 手前の面の屋根（`frontimage`）は、止まっている車両の後に描かれる。屋根が線路に寄って高いと、車両の側面が隠れる。軒の内端が線路の中心から 2.70・高さ 2.66（タイル 1 辺 = 10）では車両がほぼ隠れ、3.10・2.38 で窓が出た（pak128 の車両。2026-12-25、#1320）
- 赤さびの上屋の軒の縁は、雪でも赤さび色のまま残す。縁まで白くすると、雪の地面と見分けられない（2026-12-25、ゲームの画面で比べた）
- 跨線橋が線路に落とす影は半透明の黒（濃さ 88）で、奥の絵の地面に置く。シートは RGBA になる。アイコンとカーソルは不透明にするので、影を外す（`blender/icons.py`）
- 跨線橋は、本体が高さを数える奥の絵の上端が y22（2 段）で、手前の絵の上端は y9。2 段上の高架は引けてしまい、橋と重なる見込み（コードの読み。ゲームでは試していない）。遊ぶ人には、上に高架を引かないように書いた
- 跨線橋の通路（床・壁・屋根）は、両側ともタイルの境（中心から 5.0）まで延ばす（`station_bridge.py` の `U_END`）。本体は隣の建物の向きや名前を区別しないので、どの端も隣の橋とつながる形にする。ホームの側を 4.5 で止めると、背中合わせ・同じ向きの並びで境に隙間が出た（2026-12-25、#1347）
  - 瓦棒は 10 本で間隔 1.0（両端は半間隔）。境をまたいでも等間隔になる。窓の間隔（9.5/6）と位置・数は、延ばす前のまま
  - 落とした案: 窓を 10/6 間隔に広げる（意匠が変わる）、妻壁を境の内に残して屋根だけ延ばす（境の壁に溝が残る）、奥のホームの外の端の水切りを雪でも付ける（赤さび色が目立つ。夏だけ付ける）
- 夜は、駅舎と跨線橋の窓、灯り、自動販売機、階段の口が本体の特殊色で灯る（折り返し階段の端の 4 配置は、下の口が橋の下を向くので、口の灯りは無い）
- 上屋の灯具の下の床には、街灯と同じ半透明の発光色（`#4D4D4D`）の光を置く（2026-12-26、#1419。`station_canopy.py` の `_pool`・`_add_lights`）
  - 1 画素は不透明か半透明のどちらかなので、床と光は別の絵にする。床が奥の絵の配置は光を手前の絵に、床が手前の絵の配置は光の所の床だけを奥の絵へ移し、手前の絵のその画素を光にする。奥へ写せない下の辺の 2px には光を置かない（床だけを抜くと、下の地面が 1px 覗いた。`tests/test_station_dat.py` で数える）。奥と手前に分ける配置（40〜47・96〜103）は、手前の絵に光を書き足す
  - 奥の絵の 2 段目（`backimage` の高さ 1）に光を置く作りは使えない。本体の `get_drawn_height` が建物を 8 段高く数え、上に高架を引けなくなる（コードの読み）
  - 手前の絵は車両の後に描かれるので、光は線路の側へ寄せない。光の画素は、斜めと坂も含めて線路の中心から 1.8 より外に置く（`tests/test_station_dat.py` で 1.75 以上を確かめる。車両は線路の中心から 1.9 あたりまで重なる見込み）。南北・東西の駅に長い列車を停めて、直す前の pak との画素の差を見たところ、変わるのは床の上だけで車体には無かった（2026-12-26、OTRP v64、夏の昼・夜と雪の夜）
  - 光は手前の絵なので、光の上を通る架線は、そこだけ黄土色がかる。本体の建物を隠す表示では、床と上屋が消えて光だけが残る（コードの読み）
  - 光の下の床は先に明るくし、昼に光の灰色が重なった後で元の色に戻す（`_under_glow`。下見の計算で、昼のずれは夏が緑の 4、雪が 12 以内）。明るい雪は戻しきれないので、3 色を同じだけ 1 段（8）暗くする（青だけが下がると、クリーム色のしみに見えた）。暗くする画素は光の縁ほど不規則に減らす（一様だと灰色の円に見えた）。アイコンも光を重ねて作る（`blender/icons.py`）
  - 灯具の無い斜めの角の三角には光も無い（`platform_layout.py` の `canopy_lit`）

## 斜めと坂の上屋（#1354）

- 坂の屋根は、床の坂に沿わせる（柱は鉛直）。水平の段にする案は、二段の坂で屋根がうろこ状になり、落とした
- 斜めの屋根は細くする（軒は線路の中心から 3.10〜3.97。平地は 3.10〜4.90）。閉じた斜めの 2 本の線路の真ん中（3.535）に対して対称なので、島式では両側の屋根が同じ画素で重なる。直線と同じ幅にする案は、島式で屋根が互い違いに重なってぎざぎざになった。画面の横の斜めの屋根は、平地と同じ高さにする。0.50 下げると手前の軒は車両の窓を隠さないが、直線との境に段と隙間が出たので戻した（配置の番号からは、隣が直線か斜めかを区別できないので、端だけは上げられない）。手前の屋根は、客車の窓の下端を約 1px 隠す（2026-12-25）
- 配置 40〜47 は上屋を手前の絵にする（奥の絵だと、同じマスの車両だけが屋根の上に描かれる）。96〜103 は屋根だけを手前の絵にする（`tools/blender/platform_layout.py` の `canopy_split`）
- 建物の高さは 2 段になった（16 配置のときは 1 段）。本体は全配置の最大を使うので、平地の上屋も 2 段。二段の坂の屋根まで奥の絵に入れると 3 段になる。2 段上の高架は、平地と二段の坂 × 南北・東西 × 奥・手前の 8 通りで引けた（2026-12-25。平地は旧 16 配置の pak でも同じ結果。旧 pak の上屋は坂に建たないので、坂は比べていない）。一段の坂と斜めの上屋の上の高架は試していない
- 本家 Simutrans は 16 に切り詰めるので駅のメニューに出ない（起動は本家のフォルダの写しに今の pak を入れて、落ちないのを確かめた。2026-12-25）。16 配置の pak で建てた保存データは、112 配置の pak で 16 個とも同じ向き・同じ画素で開けた
- 箱の外へ出る画素は、縦の斜め（16〜31）だけ上限 80（`checks/check_depot.py` の `OVERHANG_LAYOUTS`。実測は夏 60〜75・雪 61〜79）
- 分かっている見え方: 画面の横の斜めと直線の屋根の奥の境は、軒の角が約 3px ずれ、付け根に 1〜2px の切り欠きが出る。縦の斜めは蛍光灯が屋根に隠れて夜に灯りが見えない。縦の斜めが途中で切れると、屋根の脇に床の小片が約 7×10px 見える。南北の線路から縦の斜めへ続く駅は、本体がホームの側を決めるので、境で左右が入れ替わって屋根が切れることがある

## 都市型の上屋（#1451）

- 2 物とも `ami_rail_platform_canopy` と値・配置・小物が同じで、屋根・柱・灯りだけが違う（`tools/blender/sheetlib/station_canopy_city.py`。`station_canopy.py` の `Look` で差し替える）。A（`_folded`）は折板の平屋根と白い縁、C（`_skylight`）は外へ上がる勾配と明かり取りの帯
- 色の値は `tools/blender/sheetlib/station_parts.py` の `CITY_…`、寸法（屋根の高さ・勾配・筋・縁・灯り）は `station_canopy_city.py` の `FOLDED`・`SKYLIGHT` と先頭の定数にまとめる。同じ駅に置く部品（階段の囲い・駅ビル・乗り場の平屋根。#1452・#1454・#1455）は、A の値に合わせる
- A の白い縁は、雪では暗くする（`CITY_FOLDED_EDGE_SNOW`）。C の明かり取りは雪で暗い青灰色にする（`CITY_SKYLIGHT_GLASS_SNOW`）
- 屋根の線路の側の軒は 3.10、下の面の高さは 2.18（赤さびの上屋の軒 3.10・2.38 と同じ窓の見え方）。手前のホームの屋根はタイルの箱の外の列を切る（`_trim_front`。斜めと 96〜103 は切ると必要な画素まで消えるので対象外）

## 階段・エスカレーターのあるホーム（#1452）

- 4 物は、都市型の上屋と屋根・柱・灯り・値が同じで、小物（ベンチ・自動販売機・時計・駅名の板）の代わりに階段かエスカレーターを置き、床に開口を抜く（`tools/blender/sheetlib/station_canopy_stairs.py`。`Look` の `fittings`・`open_floor` で差し替える）
- 差し替えるのは平地の直線（配置 0〜15）だけ。斜め・坂（16〜111）は都市型の上屋と同じ画素
- 下る向きは、東西の線路は東、南北は南。逆向きは、手前の段に隠れて踏面が段に見えない
- 端のマスは、屋根の下だと段が 1〜2 段しか入らないので、開口を柱の内側の屋根の無い側へ移す（雨ざらしになる。2026-12-26、見本とのゲームの外の比べ）
- 夜は段鼻・踏段・側板の一部を、夜も暗くならない灰色にする。窓の色（`window_dark`）を使うと、灯具の色と 1 画素に混ざって青や赤の灯りになる（理由は `station_canopy_stairs.py` の先頭）
- 画像（OTRP v64、2026-12-26）: [夏](../1452_stairs/summer.png)・[雪](../1452_stairs/snow.png)・[夜](../1452_stairs/night.png)、寄りの 2 倍の[夏](../1452_stairs/zoom_summer.png)・[夜](../1452_stairs/zoom_night.png)
- 建て直し: 今の上屋と定員が同じなので、上に建てるには Ctrl が要る（上の「決まり」）。Ctrl ＋クリックは範囲指定の始まりになるので、同じマスをもう 1 回クリックする（`simtool.cc` の `tool_build_station_t::do_work`。スクリプトは `work(pl, p, p, 名前)` と `set_flags(2)` で、OTRP v64 の 4 物で確かめた。2026-12-26）

## 都市の駅の建物（#1455）

駅の隣に建てる大きめの付属の建物。範囲に入れた理由は [ADR 0045](../../../../docs/adr/0045-ami-include-city-station-buildings.md)。駅の字と 2 階の渡りは付けず、駅でない施設に見えてもよい形にした（2026-12-26、ユーザーの決定）。

| 名前 | 大きさ | 形 | 費用 | 維持費（月） | 容量 |
|---|---|---|---|---|---|
| `ami_rail_station_glass` | 2×1 | ガラス張りの 2 階と白い門形の正面・時計 | 4000 cr | 144 cr | 256 |
| `ami_rail_station_vault` | 2×1 | アーチの大屋根と中央の入口・時計 | 4000 cr | 144 cr | 256 |
| `ami_rail_station_colonnade` | 1×1 | 列柱の平屋根と寄棟の小ホール | 2000 cr | 72 cr | 128 |

- どれも `extension`・`track`、level は 1 マスあたり 4（dat の費用 200000・維持費 7200。本体が費用と維持費にマスの数を掛け、容量はマスごとに足す）、登場年は 1960 年。旅客と郵便を扱う。`ami_rail.pak` に入る
- 配置は 4 向き。2×1 は、入口が東か西の向きで 1×2 になる
- 描くモジュールは `tools/blender/sheetlib/station_building.py`、シートの並びは `tools/blender/sheet_rows.py` の `STATION_BUILDING_*`（奥の絵の夏・雪と、足元の光の手前の絵の夏・雪の 4 行）。階の積み方・屋根・庇・入口・時計は部品にしてあり、階を増やした建物にも使える
- 夜は、窓と入口が本体の特殊色で灯り、足元に半透明の光がこぼれる
- 色は `station_building.py` の中で決めていて、都市型の上屋の `CITY_…`（上の「都市型の上屋」）は使っていない
- 256px の絵は描いていない（`src256/` は dat だけ）
- 画像（OTRP v64、等倍、2026-12-26。#1455）: [高架の駅の前](../1455_station_building/front.png)・[地上の駅の横](../1455_station_building/ground.png)（それぞれ夏・雪・夜）、地図の回転 [高架の前](../1455_station_building/rotation_front.png)・[地上の横](../1455_station_building/rotation_ground.png)、[4 向きの描画](../1455_station_building/layouts.png)（ゲームの外の合成）
- ガラスと大屋根は、本体が数える建物の高さのため、上に地面から 1 段の高架を引けない。庇と柱と木造の駅舎の上には引ける（2026-12-26、OTRP v64、`ami_rail_slab_elev_back`。本体の条件は `brueckenbauer.cc` の `get_height_clearance`）

## 大きい駅の建物（#1467）

4〜6 階建ての 3 物。仕組み・年代・向きは上の 3 物と同じで、描くモジュールは `tools/blender/sheetlib/station_building_large.py`（部品は `station_building.py` を使う）。値は [ADR 0052](../../../../docs/adr/0052-ami-include-large-station-buildings.md)。

| 名前 | 大きさ | 形 | level |
|---|---|---|---|
| `ami_rail_station_block` | 2×2・4 階 | ベージュの壁と茶の縦格子、角の吹き抜けと屋上の庭 | 6 |
| `ami_rail_station_slab` | 4×1・5 階 | 横長の白い板状と、れんがの柱の中央部 | 7 |
| `ami_rail_station_tower` | 2×1 | 薄い砂色の 2 階の低層部と、白い塔（6 階） | 6 |

- 本体の高さの段（`backimage` の h）は使わず、1 段の絵に収まる（高さは夏で 77・100・105px。2026-12-26）
- 3 物とも、真上に高架を引けず、高架の下にも建たない（「Tile not empty.」。本体の `bauer/wegbauer.cc` と `descriptor/building_desc.cc` の高さの計算。2026-12-26、OTRP v64）
- 高架の駅の正面に建てたとき、すぐ後ろの 1 列の列車が隠れる割合は、商業棟 51%・板状 86%・塔 49%（描いた絵からの計算。今のガラスは 4%。2026-12-26）
- 値段の表示: 本体の建てる道具の吹き出し（`simtool.cc` の `tool_build_station_t::get_tooltip`）は値段・維持費・定員にマスの数を掛けるが、駅の施設を建てる窓（`gui/halt_edit.cc`）は 1 マスあたりの値を出す
- 建てた値段をスクリプトで測るときは `get_construction()` を使う。`get_current_cash()` は、所持金が大きい地図では 1000 前後の単位に丸まる（2026-12-26、OTRP v64）
- 画像（OTRP v64、等倍。2026-12-26）: [駅前の夏・雪・夜](../1467_large_station_building/done_front_summer_snow_night.png)・[線路の奥と駅の端](../1467_large_station_building/done_far_side_and_ends.png)・[地図の回転（2 倍）](../1467_large_station_building/done_rotation_x2.png)

## 確かめ方

- `ingame/station_sample.nut`: 東西と南北の相対式の駅（東と南の端に逆向きの跨線橋）、駅舎の 4 向き、上屋 1 マス・2 マス、低いホームとの並び、列車の停車。温暖側と降雪側に敷く
- 箱 1 段に収まるかは `checks/check_depot.py`（跨線橋は背が高いので、奥の絵の上端が y17 より下かだけを見る。上屋と駅舎は、はみ出してよい画素の数を決めてある）
- dat のキーが指すセルは `tests/test_station_dat.py`
- 画像（112 配置の上屋。OTRP v64、等倍と 2 倍、2026-12-25）: 前（16 配置）と後（112 配置）を並べた [昼](../1354_canopy/day.png)・[雪](../1354_canopy/snow.png)・[夜](../1354_canopy/night.png)
- 画像（OTRP v64、等倍、2026-12-25）: [夏](../1330_station/summer.png)・[雪](../1330_station/snow.png)・[夜](../1330_station/night.png)・[南北の線路](../1330_station/north_south.png)・[入口が北の駅舎](../1330_station/house_north.png)（跨線橋の通路を延ばす前の物。延ばした後は [跨線橋の並び](../1347_truss_footbridge/footbridge.png)、#1347。どれも #1374 の前の絵）
- 画像（#1374 の後の跨線橋。OTRP v64、等倍。上が前、下が後、2026-12-25）: [夏・東西](../1374_footbridge/summer_ew.png)・[夏・南北](../1374_footbridge/summer_ns.png)・[雪](../1374_footbridge/snow_ew.png)・[夜](../1374_footbridge/night_ew.png)
- 画像（逆向きの跨線橋。OTRP v64、等倍、2026-12-25、#1379）: [両端で使い分けた駅](../1379_footbridge_reverse/both_ends.png)・[夏](../1379_footbridge_reverse/summer.png)・[雪](../1379_footbridge_reverse/snow.png)・[夜](../1379_footbridge_reverse/night.png)・[列車の通過](../1379_footbridge_reverse/trains.png)・[混ぜて建てた橋](../1379_footbridge_reverse/mixed.png)
- 画像（都市型の上屋。夏・雪・斜めは左から赤さびの上屋・折板・明かり取り。夜は折板・明かり取り。つなぎ目・停車・高架は続けて敷いた場面の全体。高架は駅のマスの壁を外して pak128 の架線を張った物。夏・雪・斜め・夜は `ingame/platform_sample.nut` を `SUFFIX=_canopy_folded`・`_canopy_skylight` で撮った。OTRP v64、等倍、2026-12-26、#1451）: [夏](../1451_city_canopy/summer.png)・[雪](../1451_city_canopy/snow.png)・[斜め](../1451_city_canopy/diagonal.png)・[夜](../1451_city_canopy/night.png)・[続けて建てたつなぎ目](../1451_city_canopy/joint.png)・[列車の停車](../1451_city_canopy/trains.png)・[高架](../1451_city_canopy/elevated.png)
