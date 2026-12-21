# 作業ログ: 道路の信号機の精細化のラウンド 1（#1065）

（2026-12-21）

## 目的 / 発端

#1065。道路の信号機 `ami_sign_traffic_light`（左側通行用）と `ami_sign_traffic_light_rhd`（右側通行用）を、精細化のラウンドで磨く。進め方はスキル `refine-rounds`（ADR 0029）。この記録はスキルの 4 章（案をまとめて描く）までと、5 章の選ぶ画面を作ったところまで。部品ごとの選択はユーザーが行う。
回す観点は、ユーザーが決めた 8 つ（1・3〜9。2 と 10 は外す）。案は各観点 2〜3 個と「変えない」。

土台は今の本番（`addons/ami/blender/render.py` の `SHEETS` が呼ぶ `tools/blender/sheetlib/roadsign.py` の `trafficlight_sheet` → `trafficlight3d.py`）。
新しい系統 `traffic_light`（`addons/ami/blender/refine/round.py` の `FAMILIES`、`round_traffic_light.py`）の `apply` が、描くプロセスの中でだけ `trafficlight3d` の `_jp_pole`・`_jp_head`・`_jp_ped` を、同じ関数を写して案の差分を足した物に差し替える（モジュールは `sys.modules["sheetlib.trafficlight3d"]` から引く）。
`src/`・`dist/`・`render.py`・`sheetlib` は変えていない。共有の `sheetlib` に口は足していない。

### 足場の確かめ（`0null`・`0copy`）

- `0null`（何も変えない）で 2 物を描き、`src/` とセル（256px）ごとに RGBA の画素で比べた。差のあるセルは 2 物とも (4,0)・(4,1) だけ（左側通行用 1267 画素・右側通行用 1260 画素）で、ほかのセルは画素まで一致した。(4,0)・(4,1) はアイコンとカーソルのセル（`src/ami_sign_traffic_light.icon_cells.txt` の行・列）で、`src/` の物は `blender/icons.py` が後から書いた絵なので違って当たり前
- `0copy`（写した関数だけで描く。案の鍵は無し）も同じ結果（同じセル・同じ画素数）。写した関数は、鍵が無いときは本番と同じ形を作る。案の差は差分の鍵だけから出ている
- 1 シートの描画は約 37〜39 秒（32 セル。灯の夜に光る色のマスクの描画を含む）

## 意味の木

画面での大きさは PX = H/16 を高さ 1px として、`trafficlight3d.py` の値から読んだ。

| 物 | 部品 | 画面での大きさ | 今の絵 | このラウンド |
|---|---|---|---|---|
| 柱 | 肌・継ぎ目 | 太さ約 1.7px・高さ 41px | 亜鉛めっきの灰の一色（標識の柱と同じ材質） | 観点 1 |
| | 足元の台・笠 | 足元は太さ 1.5 倍・高さ約 1px | あり | 観点 1（1b） |
| 腕 | 腕 | 太さ約 1px | 柱と同じ材質 | 観点 7（錆。7c） |
| | 長さ | — | — | 外した（寸法の誇張） |
| 灯器 | 箱 | 12×4.6px | 暗い灰 | 寸法は外した |
| | 庇 | 約 1px | 灯ごと | 観点 3 |
| | レンズ | 直径 3px・間隔 3.7px | 点いた灯は夜に光る色、消えた灯は暗い色 | 観点 4 |
| | 背板 | 箱より約 0.9px 大きい | 明るい灰 | 観点 5 |
| | 点灯の輝き | — | 光る色の円盤だけ | 観点 8 |
| 歩行者用 | 箱・灯 | 4.4×5.6px（灯 3.2×2.2px） | 上が赤・下が青 | 観点 6 |
| | 人形の図柄 | 灯が 3×2px | 無し | 外した（入らない） |
| 付く物 | 制御箱・配線の管 | 約 3×4px・管は 1px 未満 | 無し | 観点 9（新しい部品） |
| 状態 | 汚れ・錆 | 根元の帯約 3px | 無し | 観点 7 |
| | 雪の付着 | — | 季節の絵が無い | 外した（本体に口が無い。roadsign は季節の絵を持たない） |

外した葉（描かない。ユーザーの決定）: 雪の付着（季節の絵が無く、本体に口が無い）、人形の図柄（3×2px に入らない）、灯の色の変更（夜に光る色 #891 を崩さない）、寸法の誇張（灯器の箱・柱・腕の長さ）、256。観点 2 と 10 は外した。
似た物の表（`docs/reference/refine-picks.md`）は、道路の電柱（#875 の 6・7）と標識（8）、料金所の信号灯（T6）を下敷きにした。信号機そのものの行は無い。

## 観点と案

案はどれも同じ土台（空の辞書）に、その観点の差分だけを載せた（`round_traffic_light.py` の `LEAVES`）。描いた対象はどの案も 2 物の全部のセル（組 0〜3 × 番号 0〜7。柱 1 本の 0〜3 と 2 本の 4〜7）。左側通行用と右側通行用に同じ案が効く。奥側の柱は灯器の裏が見えるので、背板の縁（観点 5）は裏にも効く作り（背板と同じ厚みの枠）にした。

| 観点 | 案 | 差分（`apply` が足す物） |
|---|---|---|
| 1 柱の肌と継ぎ目 | a | 高さ 13px・27px に、柱より 0.04 太い暗い帯（高さ 1px） |
| | b | a + 足元の台を太さ 2.3 倍・高さ 2.2px に |
| | c | 柱・腕・笠・足元の材質を ±8% のまだら（世界座標の粒、約 2.6px） |
| 3 灯器の庇 | a | 庇の張り出しと厚みを 1.5 倍（下の縁の高さは同じ） |
| | b | a + 灯器の面の下の縁に暗い帯（高さ約 0.7px） |
| 4 レンズ | a | 灯のまわりに黒い枠（幅 0.4px、厚み 0.06） |
| | b | a（枠の厚みを 0.12 にして前へ出す）+ 消えた灯の中に 0.55 倍に暗い小さな円（半径 0.62 倍） |
| 5 背板の縁 | a | 背板のまわりに白の枠（幅約 1px） |
| | b | 同じ枠を黒で |
| 6 歩行者用 | a | 灯ごとに庇 |
| | b | 灯を 3.2×2.2 → 3.6×2.6px |
| | c | a + b |
| 7 汚れ・錆 | a | 柱の根元に高さ約 3px の汚れの帯（足元の台も） |
| | b | a + 灯器の上面に暗い汚れ |
| | c | b + 腕を錆の色のまだら（粒約 1px） |
| 8 点灯の輝き（夜） | a | 点いた灯の半径 1.5 → 1.8px（消えた灯は 1.5px のまま） |
| | b | a + 点いた灯のまわりに同じ夜に光る色の 1px の輪 |
| 9 制御箱 | a | 柱の、腕と反対の側の根元（下の縁 1.2px）に灰の箱（0.36×0.22、高さ 4px） |
| | b | a + 箱の上から柱に沿って高さ 14px まで上る管（太さ約 0.6px） |

比べ方（`addons/ami/blender/refine/traffic_light_compare.py`）:

- セル: 草の緑の上に、一般道路（`ami_road_general`）のセル → 信号機のセルの順に重ねた。左側通行用の番号 0（直線の道路の上）・番号 6（十字）、右側通行用の番号 4（十字）を組 0（東西が青）で、点灯の確かめに左側通行用の番号 6 を組 2（東西が黄）で。最近傍 6 倍（記録の画像は十字の 2 セルを 4 倍）。昼と夜
- 十字路: 中心に十字のタイルと信号機（左側通行用は番号 7 → 6、右側通行用は番号 5 → 4。way-addon.md の 13.3）、4 つの腕に直線の道路を置いた姿を、等倍と 3 倍で。左側通行用・右側通行用 × 昼・夜。ゲームの画面ではなくシートのセルを重ねた物（形は 2026-12-20 の撮影 `2026-12-20_ami-traffic-light-ingame/lamps-4x.png` と同じ並び）
- 夜: 本体の夜の暗さ 4（way-addon.md の 8.2.2）のとおり、夜に光る色（赤 FF211D・黄 FFFF53・緑 01DD01）の画素はそのまま、ほかは赤・緑 0.75^4・青 0.83^4 倍
- 数: 2 物のシート（アイコン・カーソルの行を除く 64 セル）で土台と違う画素の数と、違う画素の差（RGB の最大の差）の中央値。点灯の見え方は、夜に光る色の画素の数（土台 693）で比べた

判断に使った拡大の画像（列 = 左側通行用の番号 6・右側通行用の番号 4、行 = 土台と案。落とした案も入れた）:

- 観点 1: [pole-x4.png](../../addons/ami/docs/refine/traffic-light-round1/pole-x4.png)
- 観点 3: [hood-x4.png](../../addons/ami/docs/refine/traffic-light-round1/hood-x4.png)
- 観点 4: [lens-x4.png](../../addons/ami/docs/refine/traffic-light-round1/lens-x4.png)
- 観点 5: [plate-x4.png](../../addons/ami/docs/refine/traffic-light-round1/plate-x4.png)
- 観点 6: [ped-x4.png](../../addons/ami/docs/refine/traffic-light-round1/ped-x4.png)
- 観点 7: [dirt-x4.png](../../addons/ami/docs/refine/traffic-light-round1/dirt-x4.png)
- 観点 8（昼と夜）: [glow-x4.png](../../addons/ami/docs/refine/traffic-light-round1/glow-x4.png)
- 観点 9: [box-x4.png](../../addons/ami/docs/refine/traffic-light-round1/box-x4.png)

## 案ごとの評価

数は「土台と違う画素の数（1 セル平均）・差の中央値・夜に光る画素の数（土台 693）」。等倍の見え方は、十字路の等倍の絵を目で見た判断。

| 観点 | 案 | 名前 | 良い所 | 悪い所（欠陥・くどさ・そろい） |
|---|---|---|---|---|
| pole | a | 継ぎ目の帯 2 か所 | 1728（27.0）・38・693。等倍で柱に 2 つの節の点が読める | 欠陥なし。帯は柱より約 0.3px 太いだけで、1px の点に見える |
| pole | b | 継ぎ目 + 足元の台を太く | 3672（57.4）・47・693。根元が締まり、柱が立っている所が分かる | 欠陥なし。足元の台が明るい灰の 3〜4px の塊になり、十字の白線の上では白線と溶ける |
| pole | c | 艶のまだら ±8% | 13349（208.6）・2・693 | **等倍で見分けられない**（差の中央値 2、最大 7）。6 倍でもほぼ見えない |
| hood | a | 庇を 1.5 倍 | 2349（36.7）・3・634 | **等倍で見分けられない**。点いた灯の上が庇に隠れ、光る画素が 9% 減る（灯が小さく見える） |
| hood | b | 庇 1.5 倍 + 面の下の影の帯 | 2941（46.0）・5・634 | **等倍で見分けられない**。影の帯は暗い灯器の上で見えない。光る画素は a と同じだけ減る |
| lens | a | 黒い枠 | 1252（19.6）・4・639 | **等倍で見分けられない**。灯器が暗い灰なので黒い枠が出ない。光る画素が 8% 減る |
| lens | b | 黒い枠 + 消えた灯の凹み | 1735（27.1）・12・564 | 欠陥なし。消えた灯が沈んで暗くなり、昼に灯が 3 つ並ぶ形が読みにくくなる。光る画素が 19% 減る |
| plate | a | 白の縁 | 5321（83.1）・16・693。等倍で灯器の外形が暗い路面の上でも読め、奥の灯器の裏も板として見える | 欠陥なし。背板が約 2px 大きく見える。明るい縁は灯器の箱の大きさの印象を変える |
| plate | b | 黒の縁 | 5365（83.8）・59・693。草の上の裏の灯器は縁取りでくっきりする | 欠陥なし。暗い路面の上では黒い縁が消える（多くの灯器は路面の上） |
| ped | a | 庇 | 934（14.6）・13・600 | **等倍で見分けられない**。灯の上が隠れて光る画素が 13% 減る |
| ped | b | 灯の誇張 3.6×2.6px | 953（14.9）・11・766。点いた灯が等倍で 1 回り大きい | **欠陥（落とした）**: 面が横を向いた歩行者用（左側通行用の番号 6 の手前の柱など）で、灯の厚みの縁が箱の脇に 1px の赤・緑の点として浮く。十字路の等倍でも見える |
| ped | c | 庇 + 灯の誇張 | 1260（19.7）・9・649 | **等倍で見分けられない**。b の浮いた点は庇で隠れて消えたが、光る画素は土台より 6% 少ない |
| dirt | a | 柱の根元の汚れの帯 | 1416（22.1）・96・693。等倍で柱の足元が暗く締まる | 欠陥なし。路面の上では暗い帯が路面に溶け、草の上でだけ目立つ |
| dirt | b | 根元 + 灯器の上面 | 3827（59.8）・15・693 | 上面の汚れは暗い灯器の上で、等倍では a と見分けられない |
| dirt | c | 根元 + 灯器の上面 + 腕の錆の筋 | 7403（115.7）・16・693。腕に錆の点が出る | 欠陥なし。腕が桃色がかった点線に見え、1px の腕にはくどい。柱は錆びていないので、腕だけ錆びて見えてそろわない |
| glow | a | 点いた灯を半径 1.8px | 405（6.3）・42・762。夜の等倍で点いた灯が 1 回り大きく読める（昼も） | 欠陥なし。消えた灯（1.5px）と大きさがそろわない（点いた灯だけが大きい）が、等倍では気付きにくい |
| glow | b | 半径 1.8px + 同じ色の 1px の輪 | 1352（21.1）・94・1276。夜は灯が大きな光の塊になる | **欠陥（落とした）**: 輪が灯器の上の縁と背板を越え、裏が見える奥の灯器の背板の上に光る色の点が出る（裏から灯が漏れる）。昼も灯が塊に見えてくどい |
| box | a | 箱 1 つ | 1764（27.6）・255・693。等倍で柱の根元に灰の箱が読める | 欠陥なし。箱は柱の面に接して置き、食い込み・すき間は 4 倍で見えなかった。奥の側に付く向きでは柱の陰で半分隠れる |
| box | b | 箱 + 配線の管 | 2336（36.5）・64・693 | 管は等倍で a と見分けられない（柱が 1px 太く見えるだけ） |

## 落とした案と理由

| 観点 | 選んだ案（おすすめ） | 落とした案 | 理由 |
|---|---|---|---|
| pole | a（おすすめ） | — | |
| hood | 変えない（おすすめ） | — | |
| lens | 変えない（おすすめ） | — | |
| plate | a（おすすめ） | — | |
| ped | 変えない（おすすめ） | b | 横を向いた歩行者用で、灯の縁が箱の脇に 1px の光る点として浮く（はみ出し）。庇と組んだ c では隠れる |
| dirt | a（おすすめ） | — | |
| glow | a（おすすめ） | b | 輪が背板の上の縁を越え、裏が見える奥の灯器に光る点が漏れる（はみ出し）。輪を灯器の高さの中に収めれば直る見込みだが、値の直しになるので試していない |
| box | a（おすすめ） | — | |

落とした 2 案は `round_traffic_light.py` の `DROPPED` に鍵を残した（`traffic_light_compare.py --dropped` で並べ直せる）。選ぶ画面には出していない。

## AI のおすすめ（等倍で効くかを一番の物差しにした）

| 観点 | おすすめ | 理由（一言） |
|---|---|---|
| 1 柱の肌と継ぎ目 | a | 継ぎ目の帯が等倍で柱の節として読める。足元の台（b）は白線の上で塊になる。まだら（c）は見えない |
| 3 灯器の庇 | 変えない | 大きな庇は点いた灯を隠す（光る画素 −9%）。等倍で庇そのものは見分けられない |
| 4 レンズ | 変えない | 黒い枠は暗い灯器の上で出ず、灯を小さくする。凹みは消えた灯を沈め、3 灯の形が読みにくくなる |
| 5 背板の縁 | a（白） | 暗い路面の上で灯器の外形が読める。黒は路面の上で消える |
| 6 歩行者用 | 変えない | 残った案（a・c）は等倍で見分けられず、灯を少し隠す |
| 7 汚れ・錆 | a | 根元の帯は等倍で足元を締める。上面（b）は見えず、腕の錆（c）はくどい |
| 8 点灯の輝き | a | 夜の等倍で灯が大きく読める（光る画素 +10%）。夜に光る色は崩していない |
| 9 制御箱 | a | 等倍で根元の箱が読める。管（b）は見えない |

止める合図: 8 観点のうち 3 つ（3・4・6）がおすすめで「変えない」、ほかも差は 1〜3px。選んだ組の後に次のラウンドを回す価値は小さい見込み（推測）。

### 等倍で「変えない」と見分けられなかった案

pole c、hood a・b、lens a、ped a・c（と落とした案を除く）。dirt b は a と、box b は a と、等倍では見分けられない。

## 描いた枚数と時間

- 足場の確かめ: `0null`・`0copy` で 4 シート（1 シート 37〜39 秒。0null は枠待ち 34 秒を含めて 77 秒、0copy は 40 秒）
- 案: 19 版 × 2 物 = 38 シート。`combine.py traffic_light`（`SHEET_JOBS=6`）で 401 秒（2026-12-21 の 16 時台。ほかの作業者の描画と枠 16 を分け合った）。1 版（2 シート）は 56〜206 秒（枠待ちを含む）
- ゲームは起動していない。256 は描いていない

## ためた判断（部品を選ぶときにユーザーに出す）

1. 観点 8a（点いた灯だけ半径 1.8px）は、消えた灯（1.5px）と大きさがそろわない。消えた灯も 1.8px にする形は試していない（灯の間隔 3.7px に対して直径 3.6px で、灯どうしがほぼ接する）
2. 観点 8b は輪のはみ出しで落とした。輪を灯器の高さ（4.6px）の中に収める・裏から隠すなどの直しは、値・形の直しなので試していない。夜の輝きをもっと強く見せたいなら、次の試しの候補
3. 観点 6b は横から見た灯の縁のはみ出しで落とした。灯の厚み（0.05）を箱の面の中へ沈めれば直る見込み（試していない）。歩行者用を大きく見せたいなら、その形で試し直す
4. 観点 5 の白い縁（5a）は、灯器が約 2px 大きく見える。灯器の箱の寸法の誇張は外した葉なので、その決定と食い違わないかを確かめたい
5. 観点 9 の制御箱は、柱の「腕と反対の側」に付けた。奥に付く向き（画面の奥を向く面）では柱の陰で半分隠れる。歩道の側に向けるなど置く向きの決め方は、選んだ後に決めたい
6. 観点 1b・7a・9a はどれも柱の根元を変える。組むと足元に台・汚れ・箱が重なる（組んだ版は描いていない。スキルの 6 章で確かめる）

## 確かめていないこと

- ゲームの画面（この段では起動していない）。十字路はシートのセルを重ねた物で、車両との重なり（前と奥に分かれる描く順）・雪の地面の上・坂のタイルは見ていない
- 番号 1〜3・5・7 のセル、組 1・3 は、選ぶ画面と画像に並べていない（数は全部のセルで数えた）
- くどさの物差し（`busy_measure.py`）は流していない（信号機には物差しが無い）
- 256 の絵
- 選んだ組を重ねた版
- 本番の作りの問題: 描く前に気づいた物は無い

## 確かめに使ったコマンド

<!-- combine:begin 道具（combine.py）が書き直す。手で書き足さない -->

- 系統: `traffic_light`（`addons/ami/blender/refine/`）。ラウンドの番号: 1
- 土台のコミット: `98399b527`

| 観点 | 鍵 | 案 | 土台との差分 | 描いた対象 |
|---|---|---|---|---|
| pole（柱の肌と継ぎ目） | `1_pole_a` | 継ぎ目の帯 2 か所 | `{'seam': (13, 27)}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| pole（柱の肌と継ぎ目） | `1_pole_b` | 継ぎ目 + 足元の台を太く | `{'seam': (13, 27), 'foot': (2.3, 2.2)}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| pole（柱の肌と継ぎ目） | `1_pole_c` | 艶のまだら ±8% | `{'pole_mottle': 0.08}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| hood（灯器の庇） | `1_hood_a` | 庇を 1.5 倍 | `{'hood': 1.5}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| hood（灯器の庇） | `1_hood_b` | 庇 1.5 倍 + 面の下の影の帯 | `{'hood': 1.5, 'head_shade': True}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| lens（レンズ） | `1_lens_a` | 黒い枠 | `{'lens_rim': 0.4}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| lens（レンズ） | `1_lens_b` | 黒い枠 + 消えた灯の凹み | `{'lens_rim': 0.4, 'lens_recess': True}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| plate（背板の縁） | `1_plate_a` | 白の縁 | `{'plate_rim': (236, 237, 233)}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| plate（背板の縁） | `1_plate_b` | 黒の縁 | `{'plate_rim': (22, 22, 24)}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| ped（歩行者用） | `1_ped_a` | 庇 | `{'ped_hood': True}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| ped（歩行者用） | `1_ped_b` | 灯の誇張 3.6×2.6px | `{'ped_lens': (3.6, 2.6)}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| ped（歩行者用） | `1_ped_c` | 庇 + 灯の誇張 | `{'ped_hood': True, 'ped_lens': (3.6, 2.6)}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| dirt（汚れ・錆） | `1_dirt_a` | 柱の根元の汚れの帯 | `{'grime': ('foot',)}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| dirt（汚れ・錆） | `1_dirt_b` | 根元 + 灯器の上面 | `{'grime': ('foot', 'head')}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| dirt（汚れ・錆） | `1_dirt_c` | 根元 + 灯器の上面 + 腕の錆の筋 | `{'grime': ('foot', 'head', 'arm')}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| glow（点灯の輝き（夜）） | `1_glow_a` | 点いた灯を半径 1.8px | `{'lit_r': 1.8}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| glow（点灯の輝き（夜）） | `1_glow_b` | 半径 1.8px + 同じ色の 1px の輪 | `{'lit_r': 1.8, 'glow_ring': 1.0}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| box（制御箱） | `1_box_a` | 箱 1 つ | `{'ctrl_box': True}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |
| box（制御箱） | `1_box_b` | 箱 + 配線の管 | `{'ctrl_box': True, 'conduit': True}` | ami_sign_traffic_light ami_sign_traffic_light_rhd |

実行したコマンド（`addons/ami/` で）:

```
python -X utf8 blender/refine/combine.py traffic_light
```

- 案 19 版を描いた回: 401 秒（描き終えた対象は飛ばす）

<!-- combine:end -->

## 選んだ組

（ユーザーの選びを待つ。選ぶ画面は `addons/ami/work/rounds/traffic_light/pick/pick.html`。git 管理外）

## 選んだ組（2026-12-21、追記）

ユーザーが選んだ組: `pole=a,hood=0,lens=0,plate=0,ped=0,dirt=a,glow=a,box=a`（柱の継ぎ目 a・汚れ a・点灯の輝き a・制御箱 a。庇・レンズ・背板の縁・歩行者用は変えない）。
ためた判断へのユーザーの決定: 点いた灯と消えた灯の大きさの違い（ためた判断 1）は a のまま。輪（2）と歩行者用（3）の直しは試さない。制御箱の向き（5）は今のまま（腕と反対の側）。背板の縁（plate）は入れない。次のラウンドは回さない。

### 描いた物と時間

- `python -X utf8 blender/refine/combine.py traffic_light "pole=a,hood=0,lens=0,plate=0,ped=0,dirt=a,glow=a,box=a"`（`addons/ami/` で）。2 物（`ami_sign_traffic_light`・`ami_sign_traffic_light_rhd`）を 1 版。描画 84 秒、pak まで 89 秒（16 時台。枠 16 が埋まっていた時間を含む）。出力は `work/rounds/traffic_light/round1/src/` と `work/rounds/ami_traffic_light_round1.pak`（物の名前は `ami_sign_traffic_light_round1`・`ami_sign_traffic_light_rhd_round1`）
- `combine.py` は「単独の版が描かれていない」と言って `compare_<観点>.png` の単独の欄を空けた。案を描いた後に `round_traffic_light.py` の `recommend`・`why` と `DROPPED` を書き足した（851a47f9）ので、コードの控えが変わったため（`apply` は変わっていない）。単独の版は下のとおり `round1_<観点>_<案>/src/` の物と画素で直に比べた
- 256 は描いていない
- ゲームの撮影: 起動・敷く・16 組を撮る・閉じるの 1 回が約 4〜6 分。左右 × 昼夜の 4 回（2 台ずつ並べて流した）

### 単独の案との画素の一致（観点どうしの干渉）

土台（`src/`）・組んだ版・単独の 4 版（`round1_pole_a`・`dirt_a`・`glow_a`・`box_a`）を RGBA の画素で比べた（アイコン・カーソルのセル (4,0)・(4,1) を除く）。

| | 左側通行用 | 右側通行用 |
|---|---|---|
| 組と土台の差の画素 | 2348 | 2337 |
| どの案も変えない所で、組が土台と違う画素 | 0 | 0 |
| 継ぎ目 a だけが変えた画素で、組が単独と違う画素 | 0 / 864 | 0 / 864 |
| 輝き a だけが変えた画素で、組が単独と違う画素 | 0 / 204 | 0 / 201 |
| 汚れ a だけが変えた画素で、組が単独と違う画素 | 16 / 384 | 4 / 404 |
| 箱 a だけが変えた画素で、組が単独と違う画素 | 36 / 572 | 36 / 564 |
| 汚れ a と箱 a の両方が変えた画素 | 324 | 304 |

- 継ぎ目と輝きは、ほかの観点と干渉しない（単独の版と画素まで同じ）
- 干渉は汚れ a × 箱 a の足元だけ（32 セルすべて、1 セル 2〜19 画素）。汚れの帯は柱より 0.02 太い箱なので、柱の面に接して置いた制御箱の中へ 0.01 食い込み、箱の柱の側の列の下 3〜4px が汚れの色（例 (82,84,81)）になる。箱の下が汚れて見える形で、すき間・はみ出しではない。最近傍 8 倍: [combined-foot-x8-lhd.png](../../addons/ami/docs/refine/traffic-light-round1/combined-foot-x8-lhd.png)・[combined-foot-x8-rhd.png](../../addons/ami/docs/refine/traffic-light-round1/combined-foot-x8-rhd.png)（番号 0〜3、組 0。列は土台・汚れ a 単独・箱 a 単独・組んだ版）
- 組 0〜3 × 番号 0〜7 の全セルを 3 倍で土台と並べて見た（画像は記録に付けていない）。左側通行用と右側通行用で、継ぎ目の高さ・汚れの帯・箱の向き（腕と反対の側）・点いた灯の大きさはそろっている。奥の柱の箱は、ラウンドの時の見立てのとおり柱の陰で半分隠れる

### 評価（前 = 今の本番の絵）

| 観点 | 前と比べて | 理由 |
|---|---|---|
| ① 欠陥 | 同じ | 新しい欠け・はみ出し・すき間は無い（セルの 8 倍とゲームの 4 倍で見た）。干渉は汚れと箱の足元の 300 画素ほどで、箱の下が汚れて見えるだけ。坂で柱が浮く所（前から。`v1-known-limitations.md`）は、浮いた柱の下端に濃い帯と箱が付くので、浮きが前より目に付く（下の「ゲーム」） |
| ② 写実 | 良くなった | 意味の木の部品のうち、柱の継ぎ目・根元の汚れ・制御箱を描き足し、点いた灯を少し大きくした。庇・レンズ・背板の縁・歩行者用は省いたまま |
| ③ くどさ | 少し悪くなった | 路面の上の柱は等倍でほとんど変わらない。草と雪の上の柱は、足元に濃い帯と灰の箱が重なって 3×4px ほどの塊に見える（雪の上がいちばん目立つ。昼の雪の十字・丁字で、奥の柱の根元が黒い点になる）。継ぎ目の 2 つの点は等倍で柱の節に読め、くどくはない。物差し（`busy_measure.py`）は信号機に無いので流していない |
| ④ そろい | 同じ | 左右・番号 0〜7・組 0〜3 で同じ描き方。点いた灯（1.8px）と消えた灯（1.5px）の大きさの違いは選んだとおり残る。奥の柱の箱が半分隠れるのも選んだとおり |

足元のくどさ: 塊に見えるのは草と雪の上の柱だけで、路面の上では路面に溶ける。止めるほどの欠陥ではないと見る（推測。判断はユーザー）。

### ゲームで撮った所

環境: `addon_check` の v64 の exe を `ingame/game.sh` の写し（`work/game/<ポート>/`）で起動。左側通行は `flat_1024_left_3.sve`、右側通行は、その写しの `drive_on_left` の 1 バイト（展開後の 1038 バイト目。0 から数えて）を `'1'` → `'0'` にした保存データを、作業用の偽の GAME_DIR（scratchpad。中身は `addon_check` へのジャンクション、`save/` だけ実物）に置いて読んだ（ゲームで `settings.get_drive_on_left()` が `false`）。今の pak（`dist/ami.pak`）に、組んだ版の pak（`work/rounds/ami_traffic_light_round1.pak`）を `EXTRA_PAKS` で足し、同じ地図に今の物（原点の y）と組んだ版（y + 40）を同じ形で敷いた。見本は `ingame/traffic_light_sample.nut`・`traffic_light_drive.nut`・`traffic_light_slope_sample.nut` の物の名前と原点だけを変えた写し。撮るのは `ingame/state_shot.py`（今と組んだ版の 1 組を同じ信号の状態の中で撮る）。ポート 47306・47307、昼と夜（`DAYNIGHT_LEVEL=4`）で 4 回起動し、どれも閉じて写しを消した。`addon_check` には書いていない。等倍は `gui.set_zoom(3)`。

| 画像 | 見せる物 |
|---|---|
| [ingame-day-lhd.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-day-lhd.png) | 左側通行・昼・等倍: 温暖の十字・丁字・直線・角、雪の十字・丁字（左 今 / 右 組んだ版） |
| [ingame-day-lhd-x4.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-day-lhd-x4.png) | 同じ、十字の温暖と雪を 4 倍 |
| [ingame-day-rhd.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-day-rhd.png)・[ingame-day-rhd-x4.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-day-rhd-x4.png) | 右側通行（右側通行用）の同じ場面 |
| [ingame-night-lhd.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-night-lhd.png)・[ingame-night-lhd-x4.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-night-lhd-x4.png) | 左側通行・夜 |
| [ingame-night-rhd.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-night-rhd.png)・[ingame-night-rhd-x4.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-night-rhd-x4.png) | 右側通行・夜 |
| [ingame-drive.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-drive.png)・[ingame-drive-x4.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-drive-x4.png) | バスが往復する十字（左側通行・右側通行）。バスの位置は今と組んだ版で違う（別の十字の別の車） |
| [ingame-slope.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-slope.png)・[ingame-slope-x4.png](../../addons/ami/docs/refine/traffic-light-round1/ingame-slope-x4.png) | 左側通行・昼: 1 段・2 段の丘の坂、東西・南北の橋（4 倍は 1 段の丘） |
| [combined-cross-x4.png](../../addons/ami/docs/refine/traffic-light-round1/combined-cross-x4.png) | ゲームではなくシートのセルを重ねた十字路（4 倍。左右 × 昼夜） |

ゲームで見て分かったこと:

- 車との重なり: バスが柱の前と奥を通る所で、組んだ版も今と同じ描く順（柱と箱が前の絵の物はバスの上、奥の物はバスの下）。撮った 8 組（左右 × 2 つの信号の状態 × 2 回）で、箱がバスの上に浮く・切れる所は無かった
- 夜: 点いた灯の画素は今と同じ値（赤 (248,32,24)・黄 (248,252,80)・緑 (0,220,0)）で、昼と夜で同じ。光る色は崩れていない。十字の 1 画面の光る画素は、今 30 → 組んだ版 32（赤か緑が +2。黄の 1 枚は 28 → 31・28 → 32）。夜は柱・箱・汚れが暗くなり、足元の変化はほとんど見えない（雪の上だけ黒い点）
- 雪: 雪の地面の上の柱は、根元の汚れの帯と箱が白い地面の上で黒い点（3×4px ほど）に見える。温暖の草の上より目立つ
- 坂: 前からの浮き沈み（2 本の柱の一方が坂の段ぶん浮き、もう一方が沈む。#891）はそのまま。浮いた柱の下端に濃い帯と箱が付き、宙に箱が浮いて見えるので、浮きが前より目に付く。沈んだ柱は箱が路面に切られて見えない。橋の中ほどは今と同じく路面の縁に立つ
- 右側通行: 右側通行用の組んだ版も、腕は道路の内側、箱は腕と反対の側で、左側通行用と同じに見える

### 直した欠点・直せなかった欠点

- 撮った画像で直したのは、4 倍の切り抜きで手前の柱の根元が切れていた所（切り抜く範囲を下へ広げて作り直した）と、等倍の並べのラベルが画像の幅で切れていた所（折り返した）。絵そのものは直していない（組は変えない）
- 直していない: 汚れと箱の干渉（箱の下が汚れの色）、雪の上の足元の黒い点、坂で浮いた柱の下の箱。どれも選んだ組の形から出る物で、直すには汚れの帯の太さ・箱の置き方を変える（組を変える）ことになるため。本番に入れる前にユーザーが決める

### 確かめていないこと

- 256 の絵（描いていない）
- 組んだ版で車が信号で止まる動き（dat は変えていないので前と同じ見込み。`traffic_light_drive.py` は流していない）
- くどさの物差し（`busy_measure.py`。信号機には物差しが無い）と `sheet_audit.py`
- 雪の坂（坂と橋は温暖だけで撮った。右側通行用の坂・橋も撮って、左側通行用と同じく浮いた柱の下に箱が付くのを見たが、画像には入れていない）
- 番号 1〜3・5・7 のセルは、ゲームでは十字・丁字・直線・角に出る物だけを見た（全セルはシートの 3 倍で見た）

## 本番に入れた（2026-12-21、追記）

ユーザーの決定「汚れを外して入れる」（2026-12-21）で、選んだ組から根元の汚れ（`dirt=a`）を外した `pole=a,hood=0,lens=0,plate=0,ped=0,dirt=0,glow=a,box=a` を本番に入れた。汚れを外した理由は、上の「ゲームで撮った所」のとおり、雪・草の上で汚れの帯と制御箱が重なって柱の根元が黒い点（3×4px ほど）に見え、坂で浮いた柱の下端も濃く見えたため。

sheetlib の既定は今までの絵のままにし、新しい値は `addons/ami/blender/render.py` から渡す（口を足した）。

| 観点 | sheetlib（既定は今までの絵） | render.py |
|---|---|---|
| 継ぎ目 a | `trafficlight3d.py` の `trafficlight_sheet(..., seam=())`・`_jp_pole(..., seam=())`、`SEAM_RGB`・`SEAM_GROW` | `TRAFFIC_LIGHT_SEAM_PX = (13, 27)` |
| 輝き a | `trafficlight_sheet(..., lit_r=None)`・`_jp_pole(..., lit_r=None)`・`_jp_head(..., lit_r=None)`（None は `LENS_R`。消えた灯は `LENS_R` のまま） | `TRAFFIC_LIGHT_LIT_R_PX = 1.8` |
| 箱 a | `trafficlight_sheet(..., ctrl_box=False)`・`_jp_pole(..., ctrl_box=False)`、`CTRL_BOX_W`・`_T`・`_H`・`_Z0`・`_RGB` | `TRAFFIC_LIGHT_CTRL_BOX = True` |

`roadsign.py` の `trafficlight_sheet` も同じ 3 つの引数を `trafficlight3d` へ通す。形・寸法・色はラウンドの `apply` の写しと同じ（継ぎ目と箱は柱・歩行者用の後に足す、の順も同じ）。
`round_traffic_light.py` から、ラウンド 1 の鍵（`LEAVES` の 8 観点の案・`DROPPED`・`0copy`）と `apply` の中身を外し、`ROUND_SETTINGS` を `0null` だけにした。冒頭に入れたことと、外す前のコミット `ac762e10`（件名 "ami: record the traffic light refine round 1 picked combination and its in-game shots (#1065)"）を書いた。案を並べる道具 `blender/refine/traffic_light_compare.py` は `LEAVES`・`DROPPED` を読むので一緒に外した（同じコミットにある）。

### 確かめ

1. **ラウンドの組の版（汚れなし）との比べ**: 外す前に `combine.py traffic_light "pole=a,hood=0,lens=0,plate=0,ped=0,dirt=0,glow=a,box=a"` で汚れなしの組の版を描き（2 対象、46 秒）、本番のコードで描いた 2 シートと RGBA の画素で比べた。差はアイコン・カーソルのセル (4,0)・(4,1) だけ（左側通行用 1285 画素・右側通行用 1277 画素。`icons.py` の前の仮の絵と後の絵の違い）で、ほかの 32 セルは全画素が同じ。写し漏れは無い
2. **前（HEAD）との差**: アイコン・カーソルを除いて、左側通行用 1964 画素・右側通行用 1933 画素が変わった（32 セルすべて）。アイコンも `icons.py` が描き直した（継ぎ目の点と大きくなった灯が、アイコンの切り抜きに入る）。`checks/check_icons.py` の `--only`・`--fresh` は通った
3. **変えていないシートのバイト同一**: 128 の全対象（366 対象。`render_parallel.py --list` を `--skip-existing --shard 1/4`〜`4/4` で）を描き直し、`icons.py`（全部）を流してから `git status addons/ami/src` を見た。変わったのは信号機の 2 シートの PNG と `icon_cells.txt` の 4 ファイルだけで、ほかの PNG（追跡している 374 枚のうち 372 枚。道路標識・横断歩道の標識・道路と歩道の電柱・道路の壁・橋脚・踏切を含む）と dat は HEAD とバイト単位で同じ。366 対象とも ok。描き直しは 16:52〜17:24 の約 32 分（組ごとに 955・251・366・340 秒。1 組目はほかの作業者の描画と枠 16 を分け合った）と `icons.py` 55 秒
4. **`sheet_audit.py`**: 2 つの dat と参照するシートを、前（HEAD）と後で別のフォルダに写して流した。どちらも「OK セル 64 候補 0」で、印は増えていない
5. **ゲームで撮った所**: 上の「ゲームで撮った所」と同じ環境・同じ撮り方（今の `dist/ami.pak` に、汚れなしの組の版の pak を `EXTRA_PAKS` で足す。本番のシートと画素で同じ〔上の 1〕）。撮ったのは昼の雪の十字・丁字、坂（1 段・2 段の丘）と、雪の坂（同じ丘を降雪側の x+512 に敷いた。前の撮影では撮っていない）を、左側通行（左側通行用）と右側通行（右側通行用）の両方。ポート 47310・47311、2 回起動して、どれも閉じて写しを消した。`addon_check` には書いていない。右側通行の保存データは、前と同じく `drive_on_left` の 1 バイトを直した写しを、作業用の偽の GAME_DIR（scratchpad。`addon_check` の各フォルダへのジャンクションと、`save/` だけ実物）に置いて読んだ（ゲームで `settings.get_drive_on_left()` が `false`）

| 画像 | 見せる物 |
|---|---|
| [prod-feet-x8.png](../../addons/ami/docs/refine/traffic-light-round1/prod-feet-x8.png) | 柱の足元の 8 倍: 今・選んだ組（汚れあり。前の撮影）・本番（汚れなし）。左右 × 雪の十字の奥と手前・坂で浮いた柱 |
| [prod-ingame-snow-lhd.png](../../addons/ami/docs/refine/traffic-light-round1/prod-ingame-snow-lhd.png)・[prod-ingame-snow-lhd-x5.png](../../addons/ami/docs/refine/traffic-light-round1/prod-ingame-snow-lhd-x5.png) | 左側通行・昼・雪の十字と丁字（等倍）、十字の 5 倍（左 今 / 右 本番） |
| [prod-ingame-snow-rhd.png](../../addons/ami/docs/refine/traffic-light-round1/prod-ingame-snow-rhd.png)・[prod-ingame-snow-rhd-x5.png](../../addons/ami/docs/refine/traffic-light-round1/prod-ingame-snow-rhd-x5.png) | 右側通行の同じ場面 |
| [prod-ingame-slope-lhd.png](../../addons/ami/docs/refine/traffic-light-round1/prod-ingame-slope-lhd.png)・[prod-ingame-slope-lhd-x5.png](../../addons/ami/docs/refine/traffic-light-round1/prod-ingame-slope-lhd-x5.png) | 左側通行・昼・坂と雪の坂（等倍。5 倍は 1 段の丘） |
| [prod-ingame-slope-rhd.png](../../addons/ami/docs/refine/traffic-light-round1/prod-ingame-slope-rhd.png)・[prod-ingame-slope-rhd-x5.png](../../addons/ami/docs/refine/traffic-light-round1/prod-ingame-slope-rhd-x5.png) | 右側通行の同じ場面 |

ゲームで見て分かったこと（左右とも同じ）:

- 黒い点: 雪の十字・丁字の柱の根元の黒い点は消えた。足元の、今の絵と違う画素のうち、輝度 70 未満の画素は、切り抜き 1 つ（45×45px）につき汚れありの 4〜13 から 1〜4 に減り、いちばん暗い画素の輝度は 39〜56 から 62〜65 に上がった（残った暗い画素は継ぎ目の帯と箱の影の側）
- 箱: 雪の上でも明るい灰の 2×4px ほどの小さな箱で、黒い塊には見えない。柱の色に近く、等倍では柱の根元が少し太く見える程度
- 坂: 浮いた柱（前からの浮き。#891）の下端に箱が付いたまま浮く。箱は明るい灰で、汚れありの版のような濃い塊は無く、浮きの見え方は今の絵（柱だけが浮く）に近い。沈んだ柱は前と同じく箱が路面に切られて見えない
- 継ぎ目の帯は、汚れありの版と同じく、柱の 2 つの節の点に見える。灯の大きさ・夜に光る色は前の撮影から変わらない（夜は撮り直していない）
- 汚れを外した以外に、前の撮影と違う所は見えなかった

### 256 への影響

- 継ぎ目・点いた灯の半径・制御箱は世界の単位の形（PX = H/16）なので、`SHEET_PAK_SIZE=256` の dat も同じコードで描き、256 でも同じ形を 2 倍の細かさで描く見込み。描き直しが要るのは 256 の `ami_sign_traffic_light`・`ami_sign_traffic_light_rhd` の 2 シート（とアイコン）。256 は描いて確かめていない（シートの PNG はコミットしない）

### 確かめていないこと（本番に入れた段）

- 256 の絵（描いていない）
- 夜の画面・車が通る十字・橋の上は撮り直していない（汚れなしの組の版の pak は、汚れの帯が無いことだけが前の撮影の版と違う。夜は柱・箱が暗くなる）
- ゲームの画面は、汚れなしの組の版の pak（本番のシートと画素で同じ）で撮った。`pack/build.py` で本番の pak を作り直しての撮影はしていない
- 車が信号で止まる動き（dat は変えていない）
- `check.sh`（流していない。ruff と `addons/ami` の unittest 190 件、`check_icons.py` の信号機の 2 物は通った）
