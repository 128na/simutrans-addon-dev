# 調査/作業ログ: v1.17 の題材を、今あるアドオンで足りない物の多さで並べる

## 目的 / 発端

[#1490](https://github.com/128na/simutrans-addon-dev/issues/1490)。次の版の題材を選ぶ。2026-12-26 のユーザーの決定:「他者作品含む既存アドオンでカバーできないものが多いシーンを優先しつつ順次実装で」。前の題材の比べは[地方拠点駅の記録](2026-12-23_ami-scenery-station.md)。

## 分かったこと（事実）

### 決めた順

2026-12-26、進捗管理が次の順に決めた。ユーザーの決め方が「足りない物の多い順」なので、点の順のままにした。

1. 山あいの観光地
2. 港・漁港
3. 寺社と門前町

手間が大きい分は、題材の中で作る物を選んで小さくする。鳥居・石灯籠・社・町並みは寺社の題材にも使える。

### 題材の点

点は「無い」= 1、「半分」= 0.5 の和。手間は見積もり。

| 順 | 題材 | 点 | 無い／半分 | 物の数 | 手間 | 主な仕組み | AMI の使い回し |
|---|---|---|---|---|---|---|---|
| 1 | 山あいの観光地 | 8.5 | 6／5 | 15 | 大 | 建物・橋 | 木造の屋根・河原・木立・盛土 |
| 2 | 港・漁港 | 7.5 | 5／5（対象外 1） | 15 | 中 | 1 タイルの建物・way-object | 景観の運河・船庫・高架下の店・ベンチ・街灯 |
| 3 | 寺社と門前町 | 7.0 | 4／6 | 15 | 大（小物だけなら中） | 名所の建物・way-object | 参道の歩道と階段・木立・柵 |
| 4 | 郊外の広い公園 | 6.5 | 4／5 | 15 | 中 | 名所の建物 | 花壇・植え込み・木立 |
| 4 | 住宅地と里道 | 6.5 | 3／7 | 15 | 中 | 名所の建物・way-object | 里道・電柱・柵・駐車場 |
| 6 | 高速の休憩所・IC | 5.0 | 2／6 | 13 | 中 | 建物・停留所・way-object | 料金所・駐車場・広場の小物 |
| 6 | 車両基地（電車区） | 5.0 | 1／8 | 14 | 中 | 停留所・建物 | 車庫・操車場・架線・転車台 |
| 8 | 貨物駅・工場 | 3.0 | 1／4 | 15 | 小 | 建物 | 操車場・柵・照明 |

点は見積もりで、数え方で順位が変わる。車両基地の「半分」8 のうち 7 は、他の作者の物の名前だけが根拠で、これを「無い」に数えると 8.5 になる（港・漁港を抜き、山あいと並ぶ）。貨物駅・工場の「足りる」の多くは他の作者の物で、数えない方針なら点が大きく上がる。

### 物ごとの内訳の読み方

- **「足りる」と書いた物は、名前の実在は手元の pak で確かめた。絵は見ていない。雪の絵は、建物の絵の季節の数（2 以上）からの推定。**
- 「手元の pak」は、他の作者のアドオンを多く入れた検証用のフォルダの pak を読んだもの（ゲームは起動していない）。作者名は pak の copyright。
- 「JP 史」は [pak128-jp-historical-addons](https://github.com/Phystam/pak128-jp-historical-addons)（CC0。時代物）。
- 「無い」は調べた範囲で見つからない意味で、無いとは言い切れない。
- 寺社・公園・住宅地の表には、表に入れていないが見つからなかった物がある（社務所、提灯・のぼり、カーブミラー、消火栓、防火水槽、集会所）。数えると点は上がる。
- 雪の絵を持てない AMI の way-object と標識は、雪が目立つ物（生け垣・ベンチ・柵）を「半分」、細い物（電柱・街灯）を「足りる」にした（作業者の判断）。

## 物ごとの内訳

### 山あいの観光地

| 物 | 判定 | どのアドオン・出典 | 備考 |
|---|---|---|---|
| 温泉旅館（和風） | 無い | 手元の pak の一覧を hotel / ryokan / inn / 旅館 で検索 | `Hotel_route_inn_A/B`・`Hotel_alfa-1_A/B`・`Toyoko-inn_A/B`（713）はビジネスホテルの名前で、和風の旅館とは数えない。pak128.japan 向けの `ホテル バニラリゾート` はある（pak128 では未確認） |
| 共同浴場・外湯 | 半分 | `JPN_Public_Bath1`（Zkou2）季節1・灯Y。`hot_spa`（713）季節1・灯Y | 雪なし。向き未確認 |
| 足湯・源泉の湯けむり | 無い | 手元の pak の一覧を spa / onsen / yu / 足湯 で検索、wikiwiki の建物ページ | |
| 土産物屋の町並み | 半分 | `zk2_Machiya_com01`〜`com08`（Zkou2）季節1・灯n。NS / EW の向き違いあり | 町家の商店。雪と灯なし。土産物の店先かは絵を見ていない |
| 茶屋・食事処 | 半分 | `zk2_Machiya_cur_chyamise`（Zkou2）季節1・灯n | 雪と灯なし |
| 神社の社殿 | 半分 | `gobanboshi_oomiwajinja`（Gobanboshi）3×3・向き4・季節1・灯Y | 雪なし。3×3 の大きな社。小さい社・祠は見つからない |
| 寺 | 足りる | `JPN_Zen_Temple1`・`JPN_Hydrangea_Temple`（Zkou2）季節2 | 灯n。向き未確認 |
| 鳥居・石灯籠・参道の石段 | 無い | 手元の pak の一覧を torii / jinja / lantern / 鳥居 で検索、Web 検索 | |
| ロープウェイ（駅舎・支柱・ゴンドラ） | 無い | 手元の pak の一覧を rope / cable / gondola / funicular で検索、Web 検索 | 本体にロープウェイの仕組みは無いので飾りになる。forum に 2013 年の pak128 ケーブルカーの話題があるが中身は未確認 |
| 渓流の河原 | 足りる | AMI `ami_riverbed_gravel`（向き4・季節2）、`ami_riverbed_grass`・`ami_riverbed_reed`（向き4・季節5） | 灯は不要 |
| 滝・岩壁 | 無い | 手元の pak の一覧を falls / waterfall / cliff / rock で検索 | 本体の `deco_rock`、`Patricks_Rock`・`ROCK_0` という岩はあるが滝・崖の壁ではない |
| 歩行者の吊り橋 | 半分 | `suspension_bridge_parts1`〜`4`（J3。way と way-object） | 大きな道路の吊り橋の部品と読める名前。細い歩行者用ではないのは推測。絵は見ていない |
| 展望台 | 無い | 手元の pak の一覧を observ / view / 展望 で検索 | `OBSERVATORY` は天文台の名前なので数えない |
| 山の林（雑木・常緑） | 足りる | AMI `ami_grove_bright`・`ami_grove_deep`・`ami_grove_open`（向き4・季節5）。pak128 の樹木 | |
| 木造の駅舎・駅前のバス停とタクシー乗り場 | 足りる | AMI `ami_rail_station`（季節2・灯Y）、`ami_stop_shelter_wood_bus`・`_taxi`（向き16・季節2・灯Y） | `gobanboshi_hanyoustation-moku*` は季節1 |

### 港・漁港

| 物 | 判定 | どのアドオン・出典 | 備考 |
|---|---|---|---|
| 岸壁・桟橋（船の停留所） | 足りる | pak128 `ShipStop`・`Bulk_Dock`・`Crate_Goods_Dock`・`Long_Goods_Dock`（infrastructure.water_all.all.pak）1×2・向き4・季節2・灯Y | `JHSDF_gampeki_01`〜`03`は季節1・灯n |
| 防波堤・消波ブロック | 半分 | `poko_harbour_tetrapod1_1`〜`3`（pokkonpee）向き4・季節1 | 雪なし。コンクリートの堤体そのものは見つからない |
| 灯台 | 足りる | pak128 `Lighthouse_0`・`Lighthouse_1`（special_buildings.landscape.all.pak）季節2・灯Y | 防波堤の先の赤白の小さい灯台かは絵を見ていない |
| 魚市場（荷さばき場） | 無い | 手元の pak の一覧を market / fish / seri / 市場 で検索、wikiwiki | `MARKET_PLACE_0` は一般の市場の名前。pak128.japan 向けに `水産市場・試作品`（休日自衛隊）がある（pak128 では未確認） |
| 水産加工場 | 足りる | pak128 産業 `old_fish_cannery`（3×2・向き4・季節2・灯Y）。`cannery` は季節1 | `cannery` が魚の缶詰かは未確認 |
| 漁場・生けす | 足りる | pak128 産業 `fish_swarm`・`fish_pond`（季節1） | 水面の物なので雪は要らないと判断。灯n |
| 製氷・冷蔵庫 | 半分 | `warehouse_a`〜`e`（713）季節1・灯n | 汎用の倉庫。製氷の塔は見つからない |
| 漁具倉庫・番屋 | 無い | 手元の pak の一覧を fisher / gyoko / net / 漁 で検索 | |
| 網干し場・漁網・浮子・魚箱の山 | 無い | 同上、Web 検索 | |
| 係留した漁船（飾り） | 対象外 | — | 水面に建物は建たない（[川と堤防の記録](2026-12-25_ami-scenery-river.md)）。車両の漁船は数えない |
| 浮桟橋 | 半分 | `yone_Port_FloatingPier13`・`14`（yone）季節1 | 雪なし。向き未確認 |
| 船揚場（斜路） | 無い | 手元の pak の一覧を slip / shipyard で検索 | |
| 係船柱・浮標 | 無い | 手元の pak の一覧を bollard / buoy / beacon で検索 | |
| 漁村の民家 | 半分 | `zk2_Machiya_res01`〜`res09`（Zkou2）季節1・灯n | 雪と灯なし。漁村らしい板壁かは絵を見ていない |
| 市場の食堂 | 半分 | `Restrant_A1`〜`B2`（713。灯は A1 が Y）季節1 | 雪なし |

### 寺社と門前町

| 物 | 判定 | どのアドオン・出典 | 備考 |
|---|---|---|---|
| 神社の社殿 | 半分 | `gobanboshi_oomiwajinja`（3×3、向き 4、Gobanboshi）（手元の pak）、`Nara_Shrine_Nagare` ほか （JP 史） | 前者は雪なし・灯なし。後者は 5 季節だが時代物 |
| 鳥居 | 半分 | `Kamakura_Hachimangu_Torii_Stop` （JP 史） | 停留所の形だけで時代物。単独の鳥居は 手元の pak に無い |
| 参道の石畳 | 足りる | `ami_sidewalk`（灰色の敷石）・`ami_sidewalk_tile` （AMI） | |
| 石段 | 足りる | `ami_sidewalk` の坂の階段 （AMI）（roadside.md） | 雪の階段あり。一部の向きは段が見えない |
| 石灯籠 | 無い | 手元の pak を lantern・toro・灯籠、（JP 史） の dat も検索 | |
| 手水舎 | 無い | 手元の pak を temizu・手水 | |
| 狛犬 | 無い | 手元の pak を komainu・狛 | |
| 寺の本堂 | 足りる | `JPN_Zen_Temple1`（3×3）・`JPN_Hydrangea_Temple`（Zkou2）（手元の pak） | 雪あり。夜の灯は検出なし。向きは 1〜2 |
| 山門 | 半分 | `Kamakura_Zen_Sanmon`（2×1、5 季節）、`asuka_chumon` （JP 史） | 時代物。Zkou2 の寺に含まれるかは未確認 |
| 鐘楼 | 半分 | `asuka_shoro`（停留所）（JP 史） | 時代物 |
| 五重塔・塔 | 足りる | `Pagoda01`（Rmax500 & mEGa、雪と灯あり）（手元の pak） | 日本風かは見ていない（自信が低い）。（JP 史） に薬師寺の塔もある |
| 玉垣・築地塀 | 半分 | `Kamakura_Karesansui_Wall_Straight`・`_Corner` （JP 史）、`brick_wall` （手元の pak） | 玉垣そのものは無い。（JP 史） の塀は `retire_year=2999`、枯山水の塀 |
| 墓地 | 無い | 手元の pak を cemet・grave・墓・friedhof | `Friedhof`・`Alter_Friedhof_Schwerin` はドイツの墓地で日本の墓地に使えないと判断 |
| 鎮守の杜 | 足りる | `ami_grove_deep` （AMI）、pak128 の木 | 大木（御神木）は別に無い |
| 門前の茶屋・土産物店 | 半分 | `zk2_Machiya_cur_chyamise`・`zk2_Machiya_com01〜08` ほか（Zkou2）（手元の pak） | 町家は 24 物すべて雪なし。一部に灯 |

### 郊外の広い公園

| 物 | 判定 | どのアドオン・出典 | 備考 |
|---|---|---|---|
| 公園の一体の区画（芝生と園路） | 半分 | `np-cur-park-1〜4`（BUIL、wa）（手元の pak） | 2×2〜4×4、雪あり。夜の灯は検出なし。固定の大きさ。中身は見ていない |
| 園路 | 足りる | `ami_road_narrow_dirt` 土の道、`ami_sidewalk*` 歩道 （AMI） | |
| ベンチ | 半分 | `ami_sign_plaza_bench` （AMI） | 歩道の上だけ。雪なし |
| 案内板・時計 | 半分 | `ami_sign_plaza_board`・`_clock` （AMI） | 夜は光る。歩道の上だけ。雪なし |
| 公園の灯 | 足りる | `ami_sidewalk_light_center`・`_front`・`_back` （AMI） | 歩道の上。夜の見え方は今回確かめていない |
| 花壇 | 足りる | `ami_flowerbed_*` 6 物 （AMI） | 5 季節（ADR 0049） |
| 植え込み | 足りる | `ami_shrubbery_azalea`・`_grass` （AMI） | 同上 |
| 木立 | 足りる | `ami_grove_bright`・`_deep`・`_open` （AMI） | 同上 |
| 桜並木・桜 | 半分 | `sakuraStreet`（WYOB、Shirakami）（手元の pak） | way-object で雪なし。季節の変化は未確認 |
| 池・噴水 | 無い | 手元の pak を pond・fountain・池・噴水 で検索 | `ami_canal_scenic` は水路で池の形ではない |
| 遊具・砂場 | 無い | 手元の pak を playground・swing・slide・遊具 で検索 | `np-cur-park` に描かれているかは未確認 |
| あずまや | 無い | 手元の pak を azumaya・gazebo・pavil・東屋 | |
| 公衆トイレ | 無い | 手元の pak を toilet・トイレ・便所 | |
| 柵・入口の車止め | 半分 | `ami_wall_sidewalk_*` 歩道の柵 （AMI）、`np-fence-miscway`（WAY、wa）（手元の pak） | 雪なし（way-object）。車止めと門は見つからない |
| 運動場（野球・テニス） | 足りる | `np-cur-baseballfield`（wa、雪あり）、`tennis_court`（mEGa、雪と灯あり）（手元の pak） | 中身は見ていない。テニスは欧州作者 |

### 住宅地と里道

| 物 | 判定 | どのアドオン・出典 | 備考 |
|---|---|---|---|
| 戸建て・低層の住宅 | 足りる | `JPN_res_zk2_*` 64 物（BUIL、Zkou2）（手元の pak） | 全部に雪あり。多くに夜の灯（001〜012 では 006〜008 が検出なし）。戸建てと集合住宅の内訳は見ていない |
| ブロック塀・板塀 | 半分 | `brick_wall`・`concrete_wall`（WAY、128na/pak128）、`ami_wall_sidewalk_*` （手元の pak）（AMI） | way として敷く物。雪は未確認（AMI の方は無し） |
| 生け垣 | 半分 | `ami_sidewalk_hedge_back`・`_front` （AMI） | 歩道の way-object。雪なし |
| 電柱 | 足りる | `ami_road_pole_*`・`ami_sidewalk_pole_*` （AMI） | |
| 里道・路地 | 足りる | `ami_road_narrow_paved`・`_narrow_dirt` （AMI） | |
| 水田 | 半分 | `tanbo`（713）、`Tanbo_Spring/Summer/Autumn/Winter(_e)`（Shirakami）（いずれも WAY）（手元の pak） | 季節は別々の物で手で敷き替える。雪は未確認 |
| 畑・家庭菜園 | 無い | 手元の pak を farm・畑・hatake で検索 | 見つかったのは産業の畑（`grain_field` など）、温室 `GREEN_HOUSE`、（JP 史） の古代の畑作の産業だけ |
| 用水路 | 半分 | `ami_canal_scenic` （AMI） | タイル幅の運河で、用水路には大きい |
| 庭先の車庫・カーポート | 半分 | `ami_parking_car_c`・`_empty` （AMI） | 送迎の駐車場（植え込みつき）。屋根が無い |
| 郵便ポスト | 半分 | `JPN_Mailbox1〜3`（Zkou2）（手元の pak） | 駅の付属の建物。雪なし・灯なし |
| 個人商店 | 足りる | `JPN_com_zk2_*` 30 物（Zkou2）（手元の pak） | 雪あり。店の大きさは見ていない（自信が低い） |
| 自販機 | 無い | 手元の pak を vending・自販 | |
| ゴミ集積所 | 無い | 手元の pak を gomi・ゴミ・trash | |
| 児童公園 | 半分 | `np-cur-park-1`（wa、2×2、雪あり）（手元の pak） | 1 マスの日本の児童公園は見つからない（`french_park_1` は欧風）。中身は見ていない |
| 庭木・屋敷林 | 足りる | `ami_grove_*` （AMI）、pak128 の木 | |

### 高速の休憩所・IC

| 物 | 判定 | どのアドオン・出典 | 備考 |
|---|---|---|---|
| 料金所のブース・屋根（有人・ETC） | 足りる | AMI `ami_tollgate_{staffed,etc}_{opposite,same}`（AMI、docs/objects/tollgate.md） | 1 タイル 2 車線の 4 物。多車線の本線料金所は並べる形（並べた見た目は未確認） |
| 料金所脇の管理棟・事務所 | 無い | 手元の pak の BUIL を office・事務 で検索。郵便局・ヤード事務所だけ | 町の小さい建物で代用できる可能性はある（未確認） |
| SA・PA の商業棟（売店・食堂） | 半分 | `Restrant_A1/A2/B1/B2`（713） | 名前は飲食店。SA の形ではない。向き・雪・夜・大きさは未確認 |
| トイレ棟 | 無い | 手元の pak を toilet・WC・トイレ・便所で検索。AMI にも無い | `CP_*_WC`（Shirakami・Ebi）は中身不明で数えていない |
| 屋台・自販機の並び | 半分 | AMI `ami_viaduct_shop_a/b` | 高架下向きの形。地上の単独の売店としては合わない可能性（絵は見ていない） |
| ガソリンスタンド | 半分 | `Gas_StationBlg`（Raven、pak128 本体）、`JGS-ENEOS-L-cur`（HAYATO & Shirakami） | 前者は駅の付属の建物。雪・向きは未確認 |
| 普通車の駐車マス | 足りる | AMI `ami_parking_car_{a,b,c,empty}` | 4 向き・雪・夜あり（docs/objects/parking.md）。本来は送迎用 |
| 大型車（トラック・バス）の駐車マス | 半分 | AMI `ami_stop_rotary_bus` | 停留所の停車枠。大型車が停まっている版は無い |
| 案内板・地図の看板 | 足りる | AMI `ami_sign_plaza_board`・`ami_sign_plaza_clock` | 歩道に置く標識。夜は光る |
| ベンチ・植え込み・木立 | 足りる | AMI `ami_sign_plaza_bench`・`ami_shrubbery_*`・`ami_flowerbed_*`・`ami_grove_*` | |
| 照明柱（本線・駐車場） | 足りる | AMI `ami_wall_road_*_light`（中央分離帯の街灯）・`ami_sidewalk_light_center` | ハイマストの高い照明は無い（項目にしていない） |
| 出口・SA の案内標識 | 半分 | `iss_sr_exit_info`・`iss_sr_entrance_info`・`iss_sr_direction_info_*`（iss_road_sign.pak）、pak128 `autobahn_*_entrance/exit`（Fabio Gonella） | 絵は見ていない。pak128 の物はドイツ風の名前。門型（道路をまたぐ）の大型標識は見つからない |
| 防音壁 | 半分 | AMI `ami_wall_road_*`、`iss_or_side_wall_*` | AMI は側壁（線路の側壁で高さ 1.2、道路も同じ系統）。背の高い遮音壁の版は見つからない。SomethingIndustrial の `Viaduct_Noise_Wall`（refs）は線路用で pak64/96 |

### 車両基地（電車区）

| 物 | 判定 | どのアドオン・出典 | 備考 |
|---|---|---|---|
| 車庫（入出庫の建物） | 足りる | AMI `ami_rail_depot` | ほかに `iss_*_depot`、`wa-depot-*` |
| 検修庫（複数線にまたがる長い棟・通り抜け） | 半分 | AMI `ami_rail_depot` を並べて代用 | 1 タイルの車庫で、通り抜けの形ではない |
| 車両の洗浄装置（洗車機） | 無い | 手元の pak を wash・Wasch・洗車 で検索。AMI にも無い | |
| 構内通路・点検台 | 足りる | AMI `ami_rail_yard`（操車場） | 歩み板と黄色の柵、雪の版あり（docs/objects/depot.md） |
| 構内の架線・架線柱 | 足りる | AMI `ami_wall_rail_*_catenary`（twin を含む） | |
| 転車台・遷車台 | 足りる | AMI `ami_rail_turntable` | |
| 構内の柵・外周のフェンス | 足りる | AMI `ami_wall_sidewalk_*` | 歩道の way を脇に敷いて重ねる |
| 車止め | 半分 | `wa-yard-carstop-1/2`（wa_retouched_by_Maka） | 雪・夜・向き未確認。AMI の `ami_wall_rail_center` は行き止まりの壁で車止めではない |
| 投光器（構内の照明塔） | 半分 | `np-miscext-light`（wa） | 名前だけ。照明塔かは不明 |
| 事務所・乗務員詰所 | 半分 | `np-miscext-yard-office-1/2`・`wa-containers-office-1`（wa） | 貨物ヤード向けの名前 |
| 信号扱所 | 半分 | `Stellwerk1`（TonyBzt） | ドイツ風と推測 |
| 変電所 | 半分 | `hendensho`（713）、`np-cur-substation`（wa） | |
| 資材置き場（車輪・レール・まくらぎ） | 半分 | `A9_material_yard0〜8`（J3）、`Lagerplatz_Sand`（RedRabbit） | 鉄道の資材かは不明 |
| 給油・給水の設備 | 半分 | `DieselTankStelle`（TonyBzt）、`np-miscext-tank-1〜3`（wa） | 電車区だけなら優先度は低い |

### 貨物駅・工場

| 物 | 判定 | どのアドオン・出典 | 備考 |
|---|---|---|---|
| コンテナの置場 | 足りる | `np-miscext-container-1`・`2`、`np-miscext-jr-container-1`〜`3`（wa）向き4・季節2 | `wa-containers-*` は季節1 |
| 荷役の門型クレーン | 足りる | `np-miscext-transfer-crane`（wa）向き4・季節2 | 灯n |
| 貨物ホーム・上屋 | 足りる | `np-railstop-freight-1`〜`3`・`np-railstop-freight-roof`（wa）向き2〜16・季節2 | 灯n。`wa-freight-platform*` は季節1 |
| 仕分け線・側線の見た目 | 足りる | AMI `ami_rail_yard`（操車場。向き8・季節2） | |
| 構内の事務所 | 足りる | `np-miscext-yard-office-1`・`2`（wa）向き4・季節2・灯Y | |
| フォークリフト | 足りる | `np-miscext-forklift`（wa）向き4・季節2 | |
| 構内の照明塔 | 半分 | `np-miscext-light`（wa）向き4・季節1・灯Y | 雪なし |
| 貨物の倉庫 | 足りる | `yone_Port_MojiShedNo1`（季節2・灯Y）・`yone_Port_SteelWarehouse`（季節2） | 向き未確認。`warehouse_a`〜`e`・`Modern_Warehouse` は季節1 |
| 工場の建屋 | 足りる | `A9Fac_S/M/L`・`A9Fac4-1`〜`4`（J3）季節2・灯Y（確かめたのは `A9Fac_L`） | 向き未確認。pak128 の産業の多くは季節1 |
| タンク・ガスホルダー | 足りる | `np-miscext-tank-1`〜`3`（wa。季節2）、`JPN_Gasholder_L12/L14`（Zkou2。季節2・灯Y） | タンクは灯n |
| 単体の煙突 | 無い | 手元の pak の一覧を chimney / smoke / stack / 煙突 で検索 | 産業や `A9Fac` の絵に煙突が含まれる可能性はある（絵は見ていない） |
| 配管・コンベア | 半分 | `OilPipe`・`CoalConveyor`（MMSomething）季節1 | 雪なし。向き未確認 |
| 資材置場 | 足りる | `A9_material_yard0`〜`8`（J3）季節2 | 向き未確認 |
| 工場の塀・門・守衛所 | 半分 | AMI `ami_sidewalk_fence`（歩道の柵。way-object） | 塀の代わりにはなる。高いコンクリート塀・門・守衛所は見つからない |
| トラックの荷さばき場 | 半分 | `LKW_Laderampe_1`〜`4`・`LKW_Ladezone` 向き2〜8・季節1 | 雪なし。欧州向けの名前で、日本の見た目かは未確認 |

## 推測・未確認事項

- ロープウェイ: 本体に仕組みは無いので飾りになる。ワイヤーがマスをまたぐ作り（way-object か橋の流用）は確かめていない。
- 滝と岩壁: 名所の建物を坂の上に置けるかは確かめていない。水際の坂に建物を建てるとマスが平らに持ち上がる（[川と堤防の記録](2026-12-25_ami-scenery-river.md)）。
- 防波堤と船揚場: 水面には建物を建てられないので、陸側の物か way で作る。どれで作れるかは確かめていない。
- 鳥居: 道をまたぐ形を way-object か標識で作れるかは確かめていない。
- 公開の配布ページは、まとめサイトの一部が 429・404 で読めなかった（pak128 の建物・自然・Infrastructure の一部）。そこに該当の物がある可能性は残る。
- 他の作者の物は、名前と作者だけで判断した物がある（`suspension_bridge_parts*`・`A9Fac*`・`zk2_Machiya_*`・`Pagoda01`・`np-cur-park` など）。

## 結果どうしたか

題材の順は上のとおり。次の作業（山あいの観光地の場面を今ある物で作り、足りない物を番号つきの画像で出す）は進捗管理が issue にして割り当てる。
