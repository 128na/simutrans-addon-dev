# AMI の和風の旅館の案（#1527）

## 目的 / 発端

[#1527](https://github.com/128na/simutrans-addon-dev/issues/1527)（本番は [#1508](https://github.com/128na/simutrans-addon-dev/issues/1508)）。温泉街の主役になる旅館の見本を、クラウドの Claude Code で描いた。どの案にするかはまだ選んでいない。本番の絵（`addons/ami/src/`）・`tools/blender/` は変えていない。

## 勧める案

**A・B・D を 1×1 の 3 物、C を 1×2 の 1 物として、4 つとも種類にする。** 高さ（2 階・3 階）、棟の向き（A は通りと平行、B・D は直角）、屋根の色（瓦・銅板の緑）が違い、並べても同じ物のくり返しに見えない。1 つに絞るなら B。階ごとの手すりと障子の列で、等倍でも旅館と分かる。

| 案 | 作り | 良い所 | 弱い所 |
|---|---|---|---|
| A | 1×1、木造 2 階。瓦の入母屋、下屋の庇、切妻の車寄せ。藍ののれん・提灯 2 つ、松と石灯籠の前庭 | 今の木造の駅舎と瓦・壁の色がそろい、どこに置いても合う | 2 階の窓が手すりと軒にはさまれて細い。東の面の手すりは、下の端がぎざぎざに見える |
| B | 1×1、木造 3 階。2・3 階に縁側と手すりが回り、障子が並ぶ。入母屋の妻が正面、唐破風の玄関に赤いのれん | 輪郭と窓の列がいちばん旅館らしい。夜の窓がよく映える | 高さが 81px あり、すぐ後ろの物を隠す。裏（北）の面は縁側が無く、おとなしい |
| C | 1×2。望楼を載せた本館と、黄土の壁の離れを渡り廊下でつなぐ。間は池・松・灯籠の庭、離れの前に板塀 | 主役になる大きさ。庭と望楼で、ほかの建物と見間違えない | 正面が南のとき、渡り廊下が松と離れに隠れてあまり見えない。正面が北・西では庭が見えない |
| D | 1×1、木造 2 階（色と棟の違いの案）。切妻の妻が正面、銅板の緑の屋根、べんがら色の壁、玄関は片側 | A と並べたときに一目で違う。妻の漆喰と縁側が正面に出る | 雪では緑の屋根が隠れ、違いが形だけになる。緑が草の色にやや近い |

### A

![A の 4 向き・夏・雪・夜・雪の夜（等倍）](2026-12-26_ami-ryokan-ideas/turns_a_1x.png)

![A の 4 向き・夏・雪・夜・雪の夜（3 倍）](2026-12-26_ami-ryokan-ideas/turns_a_3x.png)

### B

![B の 4 向き・夏・雪・夜・雪の夜（等倍）](2026-12-26_ami-ryokan-ideas/turns_b_1x.png)

![B の 4 向き・夏・雪・夜・雪の夜（3 倍）](2026-12-26_ami-ryokan-ideas/turns_b_3x.png)

### C

![C の 4 向き・夏・雪・夜・雪の夜（等倍）](2026-12-26_ami-ryokan-ideas/turns_c_1x.png)

![C の 4 向き・夏・雪・夜・雪の夜（3 倍）](2026-12-26_ami-ryokan-ideas/turns_c_3x.png)

### D

![D の 4 向き・夏・雪・夜・雪の夜（等倍）](2026-12-26_ami-ryokan-ideas/turns_d_1x.png)

![D の 4 向き・夏・雪・夜・雪の夜（3 倍）](2026-12-26_ami-ryokan-ideas/turns_d_3x.png)

### 今ある物との並び

木造の駅舎・木立と同じ縮尺で並べた合成（ゲームの画面ではない）。

![今ある物との並び（等倍）](2026-12-26_ami-ryokan-ideas/beside_1x.png)

![今ある物との並び（2 倍）](2026-12-26_ami-ryokan-ideas/beside_2x.png)

### 8 段の色に落とした絵

左が元の色、右が各色を 8 の倍数へ切り捨てた絵。屋根の筋・壁・障子の見分けは残る。

![A の 8 段の色](2026-12-26_ami-ryokan-ideas/steps_a_3x.png)

![B の 8 段の色](2026-12-26_ami-ryokan-ideas/steps_b_3x.png)

![C の 8 段の色](2026-12-26_ami-ryokan-ideas/steps_c_3x.png)

![D の 8 段の色](2026-12-26_ami-ryokan-ideas/steps_d_3x.png)

## 分かったこと（事実）

### ゲームの画面

クラウドの OTRP（`setup-cloud-game.sh` の版）で、試しの pak を今の `ami.pak` に足して撮った（等倍）。4 案の向き 0〜3 のうち、A は 0〜3、B・D は 0〜2、C は 0〜3 を置いた。合否の判定はしていない。

![ゲームの昼](2026-12-26_ami-ryokan-ideas/game_day.png)

![ゲームの夜](2026-12-26_ami-ryokan-ideas/game_night.png)

![ゲームの雪](2026-12-26_ami-ryokan-ideas/game_snow.png)

![ゲームの雪の夜](2026-12-26_ami-ryokan-ideas/game_snownight.png)

1 マスの A・B・D は、1 段の坂 2 向きと 2 段の坂に建った。敷地は土台の菱形に収まる。

![坂に建てた A・B・D](2026-12-26_ami-ryokan-ideas/game_slope.png)

### 縮小の下見

`tools/zoom_preview.py`（上から等倍・3/4・1/2・1/4）。1/2 以下では、灯る障子どうしがつながって 1 つの白い面になる。

![A の縮小](2026-12-26_ami-ryokan-ideas/zoom_a.png)

![B の縮小](2026-12-26_ami-ryokan-ideas/zoom_b.png)

![C の縮小](2026-12-26_ami-ryokan-ideas/zoom_c.png)

![D の縮小](2026-12-26_ami-ryokan-ideas/zoom_d.png)

### 作り方の比べ

本体は `128na/simutrans` の `OTRP-KUTAv6`（2026-12-26 に raw で取得。コミットの番号は取れていない）。**名所の建物を勧める。**

| 作り方 | 長所 | 短所 | 確かめた場所 |
|---|---|---|---|
| 名所の建物（`type=cur`・`passengers=0`・`chance=0`） | 今ある木立や高架下の建物と同じ仕組み。駅が要らず、町の人口を変えない。坂の 1 マスにも建つ | 持ち主が公共になる。建物の名前が、近くに作る駅の名前の候補になる | `descriptor/writer/building_writer.cc` 137〜140 行（`build_time` が無いと郊外の名所）、`simtool.cc` 7890 行（持ち主）、`simhalt.cc` 1285〜1288 行（駅名）。坂は上のゲームの画面 |
| 名所の建物で `passengers` を付ける | 観光客の行き先になる | 飾りとして何軒も並べると、行き先が旅館に偏る | `simcity.cc` 2320〜2326 行（重みは `passengers` の値と町からの距離） |
| 町の建物（`res`・`com`） | 町の一部になる | 手で建てると町の人口が増え、町の成長でも勝手に建つ | `simtool.cc` 7896〜7900 行、`bauer/hausbauer.cc` 1483〜1506 行 |
| 駅の付属の建物（`extension`） | 駅の定員が増える。プレイヤーの持ち物になる | 駅の隣にしか建たない | [駅の建物の文書](../../addons/ami/docs/objects/station.md)の「決まり」。本体の行は未確認 |

- 雪の絵は、季節の絵を 2 枚（夏・雪）にすれば、雪線より上と寒帯で出る（`obj/gebaeude.cc` 486〜493 行）
- 2 マスの C は、2 つのマスの「最高点」か「底の高さ」がそろう所にだけ建つ（`simworld.cc` 4905 行の読み。C を坂で試してはいない）
- 費用はマスの数を掛けて引かれる（`simtool.cc` の `tool_build_house_t::work_on_ground` の `book_construction_costs`）

### 名前・値段・維持費・物の数の案

| 案 | 名前（日本語） | 名前（英語） | 費用（1 マス） | 維持費 |
|---|---|---|---|---|
| A | 旅館（瓦・2 階） | Ryokan Inn (tiled, 2F) | 600 cr | なし |
| B | 旅館（瓦・3 階） | Ryokan Inn (tiled, 3F) | 900 cr | なし |
| C | 旅館（庭つき・1×2） | Ryokan Inn with Garden (1x2) | 800 cr（計 1600 cr） | なし |
| D | 旅館（銅板の屋根・2 階） | Ryokan Inn (copper roof, 2F) | 600 cr | なし |

- 数は 4 物。駅名に入ることがあるので（[#1496](https://github.com/128na/simutrans-addon-dev/issues/1496)）、訳名に「(AMI)」を付けない。かっこの中も駅名に出るので、短くするなら「旅館」「旅館 本館」のように分ける
- 値段は、木造の駅舎（1000 cr）より安く、木立（10 cr）より高い所に置いた目安。維持費なしは、今ある名所の建物の `.dat` と同じく `maintenance` を書かない形

### 本番に移すときの手がかり

- 形は `ideas.py`、部品と色は `parts.py`、描く流れは `draw.py`。屋根（入母屋・切妻・下屋）は、どの向きの面にも同じ間隔（0.625 = 横 4px）で筋を付ける `Builder.plane` に集めた。寺社や町家にも使える
- 高さ: 1 階の壁は 2.42（駅舎の軒と同じ）、2 階から上は 1 階あたり約 2.15〜2.6。棟の上端は A が 59px、B・C が約 81px、D が約 60px
- 部品: 手すりの横木は 2px・束の間隔は 8px、障子の桟は 2px・紙は 3〜5px。手すりを高く（6px）すると障子が隠れたので 5px 以下にした
- 灯り: 日なたの面の障子・提灯・行灯・灯籠は `light_white`（夜 `#FFFFE3`）、日陰の面は上半分だけ `window_dark`（夜 `#D3C380`）。`window_lit1`（`#C1B1D1`）は昼に藤色に見えて落とした。部屋の一部は灯さない紙にする
- 玄関の足元の光は、手前の絵に置いた半透明の `#4D4D4D`。シートは RGBA になる
- 銅板の緑は (0.205, 0.375, 0.300)、べんがらは (0.50, 0.170, 0.095)、黄土は (0.66, 0.475, 0.235)（どれも描画の材質の値）。瓦・漆喰・木は `station_parts.py` の物
- 描いたセル: `ryokan_a.png`・`ryokan_b.png`・`ryokan_d.png` は列 0〜3 = 正面が南・東・北・西。`ryokan_c.png` は 1 向きに 2 列（地図の y・x の小さい順）。行 0・1 = 夏・雪、行 2・3 = 夏・雪の足元の光。`.dat` の書き方は `make_dat.py`
- pak は `makeobj pak256` で作る（セルが 256px のため）。`pak128` で作ると絵が 128px に切られて崩れた
- 残る弱い所: 上の表のほか、敷地の菱形の角に透ける画素が 1 つ残る（`draw.py` の「透け」）。アイコンとカーソルは描いていない

### かかった時間

描画の用意が 15 秒、ゲームの用意が約 2 分。描画は 1 案（4 向き・夏と雪）が 52〜67 秒。着手から撮影まで約 18 分。描画の用意・ゲームの用意・撮影は、どれも手順のまま通った。

- 本体のコミットの番号は、GitHub の API がこのリポジトリの外を断ったので取れなかった
- 撮影の nut の `gui.set_zoom` は、等倍が 3（1 は 1.5 倍）

## 推測・未確認事項

- 手元の描画・手元のゲームでは見ていない。絵の縁と影は手元と違う
- 高架の下や上、車両の通る道のすぐ隣での重なり、C の坂、地図の回転、アイコンは見ていない
- B の 3 と D の 3（正面が西）は、ゲームに置いていない（合成だけで見た）
- 実物・ほかの作者のアドオンの絵との比べはしていない（クラウドに無い）

## 確かめに使ったコマンド

`IDEAS` は `docs/records/2026-12-26_ami-ryokan-ideas` の絶対パス。作業用のフォルダで流した。

```bash
blender -b --factory-startup --python-exit-code 1 --python $IDEAS/draw.py -- a b c d
python3 $IDEAS/compare.py sheets img
python3 $IDEAS/make_dat.py sheets
(cd sheets && for k in a b c d; do makeobj pak256 ryokan_$k.pak ryokan_$k.dat; done)
makeobj merge test.pak <addons/ami>/dist/ami.pak sheets/ryokan_?.pak
# addons/ami で。夜は DAYNIGHT_LEVEL=4、雪は ryokan_snow.nut、坂は ryokan_slope.nut
PAK=<test.pak> SCREEN=900x620 bash ingame/cloud_shot.sh $IDEAS/ryokan.nut out.png
```

## 結果どうしたか

案の絵・試しの dat・スクリプト・見比べの画像を [2026-12-26_ami-ryokan-ideas/](2026-12-26_ami-ryokan-ideas/) に置き、マージしない下書きの PR にした。案の選びと本番の絵は [#1508](https://github.com/128na/simutrans-addon-dev/issues/1508) で決める。
