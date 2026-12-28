# 作業ログ: 新交通の精細化のラウンド 1（#1730）

（2026-12-28）

## 目的 / 発端

[#1730](https://github.com/128na/simutrans-addon-dev/issues/1730)。新交通（[作り](../../addons/ami/docs/objects/guideway.md)）の軌道・駅・車両が、v1.16 までの AMI の高架・モノレールと並べると平らに見えた。コンクリートの走行路にタイヤの黒い帯が通り、使い込まれて見える姿にする。あわせて高架駅の屋根を両側のホームに掛ける。選んだのは進捗管理。

## 意味の木

- 軌道
  - 走行路: 轍（黒い帯 2 本ずつ）、横の継ぎ目、雨だれ
  - 案内軌条・分岐: 当たりの明るい線と油の黒。分岐側の擦れは描くだけの絵なので省いた
  - 駅の前後: 制動の黒ずみ
  - 中央の通路・手すり: 轍の案に含めた（通路の縞を弱める）
  - 桁・柱: 側面の水の跡、柱の雨筋
- 駅
  - 床、壁・柵、屋根（折板の筋。形は先に別で選んだ）
  - 小物（ベンチ・札・案内板・自販機）は 1〜2px なので省いた
- 車両
  - 屋根の上の空調と筋、床下の台車の影
  - 窓・灯・帯は #1702 で決着したので変えない
- 状態
  - 雪は轍だけ足した。夜の灯は変えない

## 観点と案

回す前に、屋根の形 3 案（A: 両側に同じ平らな屋根、手前は柱 1 本）と観点 12 個を出した。進捗管理の答え: 屋根は A、観点は 1〜11（12 の「通路の格子を別に直す」は外した）。観点ごとの案は下の道具の表。

## 案ごとの評価

段 2 は、各案をシートの 1 セルと組んだ版で見比べた。等倍で差が見えにくかったのは floor・wall（屋根の下）、pier（細い筋）、brake（手前の屋根の下に隠れる）。water は升ごとに同じ形が並ぶ。

## 選んだ組

選んだ組: `rut=3,guide=1,joint=2,brake=1,water=2,floor=1,wall=2,roofmat=1,carroof=1,under=1,pier=1`

選んだ人の言葉（2026-12-28。進捗管理。手直しの指示の抜き出し）:

> 1. 轍（いちばん大事）: 今の組は等倍で「きれいな縦の縞」に見え、汚れに見えない。帯の濃さを長さ方向にむらを付け（濃い所と薄い所が 0.3〜1 升の長さで移る）、縁を 1px ぼかす。
> 2. 中央の格子: 弱めすぎて、等倍で舗装した道路に見える。今（土台）の横板の明暗の半分ほどを残し、格子と分かるようにする。
> 3. joint=2 の雨だれは薄く。
> 4. roofmat=1 は青みが強く（中略）青みを半分にし、明るい灰の金属に寄せる。
> 5. 雪: 轍は雪の絵にも入れる。
> 6. 角と T・十字の升で、轍が格子模様に直交して目立つ。交わる所は半分に薄める。

手直しは 3 回まで描いた。1 回目で指示 1〜6 を入れ、2 回目で錆の点と雨だれの横棒を直し、3 回目で轍を細くして濃淡の差を弱めた（太いと、残った明るいコンクリートが白いにじみに見えた）。

## 落とした案と理由

| 観点 | 選んだ案 | 落とした案 | 理由 |
|---|---|---|---|
| rut | 3 帯に濃い芯＋通路の縞を弱める | 1 黒い帯、2 帯に濃い芯 | 進捗管理の選択 |
| guide | 1 当たり面と油の線 | 2 脇の太い油の帯 | 進捗管理の選択 |
| joint | 2 継ぎ目と下の雨だれ | 1 横の継ぎ目 | 進捗管理の選択 |
| brake | 1 薄め | 2 濃い | 進捗管理の選択 |
| water | 2 下の縁の帯と継ぎ目下 | 1 細い縦の筋 | 進捗管理の選択 |
| floor | 1 タイル目と点字 | 2 目地と踏み跡 | 進捗管理の選択 |
| wall | 2 柵を曇りガラス風 | 1 外の面の目地と雨だれ | 進捗管理の選択 |
| roofmat | 1 青みの金属と折板の筋（青みは半分に） | 2 明るい銀と軒の汚れ | 進捗管理の選択 |
| carroof | 1 大きい空調と筋 | 2 空調 2 つ | 進捗管理の選択 |
| under | 1 台車の影 | 2 裾の汚れ | 進捗管理の選択 |
| pier | 1 頭の下の雨筋 | （1 案） | |

## 評価の表（前のラウンドと比べて）

土台（ラウンド前の絵）との比べ。ゲームの画面（OTRP v64、等倍、昼・夜・雪）。

| 観点 | ① 欠陥 | ② 写実 | ③ くどさ | ④ そろい |
|---|---|---|---|---|
| rut | 同じ | 良くなった。走行路が道路と違って見える | 悪くなった。直線が長いと縞がにぎやか | 雪にも 2 本を入れてそろえた |
| guide・joint・water・pier | 同じ | 良くなった（近くで見て分かる程度） | 同じ | 同じ |
| brake | 同じ | ほぼ同じ。手前は屋根の下で見えない | 同じ | 同じ |
| floor・wall | 同じ | ほぼ同じ。屋根の下で差が小さい | 同じ | 同じ |
| roofmat（屋根の形を含む） | 同じ | 良くなった。両側の屋根で駅らしい | 同じ | 奥と手前が同じ屋根 |
| carroof・under | 同じ | 良くなった | 同じ | 同じ |

濃淡の無い広い面の割合（進捗管理の道具 `grain_check.py`（このリポジトリには無い）の測り方。目安は 0.15 未満。2026-12-28 に描いたシートで測った。進捗管理が目安を「隣との差が 4 前後」からこの値に替えた）:

| シート | 前 | 後 |
|---|---|---|
| ami_guideway_way（夏） | 0.16 | 0.01 |
| ami_guideway_nopillar（夏） | 0.17 | 0.01 |
| ami_guideway_station（夏） | 0.03 | 0.01 |
| ami_guideway_station（雪） | — | 0.05 |

車両のシートは面が小さくて測れない。値を通すための一律の粒は足していない。この値では汚しの良し悪しは分からないので、合否は等倍の見た目で決めた。

画像（左が土台、右が選んだ組）:

- [駅（昼・すれ違い）](2026-12-28_ami-guideway-refine-round1-images/station_base_new.png)
- [駅（左: 夜、右: 雪の昼。どちらも選んだ組）](2026-12-28_ami-guideway-refine-round1-images/station_night_snow.png)
- [6 車線の道路の中央](2026-12-28_ami-guideway-refine-round1-images/track6_base_new.png)
- [角・T・十字](2026-12-28_ami-guideway-refine-round1-images/corner_base_new.png)
- [v1.16 までの跨座式モノレール・在来線の高架の版との並べ](2026-12-28_ami-guideway-refine-round1-images/compare_older.png)

## 分かったこと（事実）

- 同じ高さの屋根を手前のホームに掛けても、手前の列車の窓の帯は見える（屋根の上は隠れる）
- 轍の帯を太くすると、帯の間に残る明るいコンクリートが、にじんだ白い筋に見える
- ラウンドの pak は物の名前が変わるので、ゲームで撮るときは描いた組を `src/` に写してから pak を作った

## 推測・未確認事項

- 地図を回した向き、256 の絵（この物には無い）、本家と v64 より前の版は見ていない

## 確かめに使ったコマンド

`addons/ami/` で:

- `python -X utf8 blender/refine/combine.py guideway "<組>"`
- `python -X utf8 ../../tools/blender/render_parallel.py ami_guideway_way ami_guideway_nopillar ami_guideway_station ami_guideway_car`
- `python -X utf8 pack/build.py`
- ゲームの画面は `ingame/game.sh`（`GAME_ARGS="-screensize 1280x800"`、夜は `DAYNIGHT_LEVEL=4`）

<!-- combine:begin 道具（combine.py）が書き直す。手で書き足さない -->

- 系統: `guideway`（`addons/ami/blender/refine/`）。ラウンドの番号: 1
- 土台のコミット: `ebafda0a2`（描くコードか src/ に未コミットの変更あり）

| 観点 | 鍵 | 案 | 土台との差分 | 描いた対象 | 外形の差（土台と不透明な画素の形が違うセル・画素） | 雪/夏の変化画素（向きごと） |
|---|---|---|---|---|---|---|
| rut（走行路の轍） | `1_rut_1` | 黒い帯 | `{'rut': 'plain'}` | ami_guideway_nopillar ami_guideway_way | 8 セル・10718 画素 | — |
| rut（走行路の轍） | `1_rut_2` | 帯に濃い芯 | `{'rut': 'core'}` | ami_guideway_nopillar ami_guideway_way | 8 セル・10726 画素 | — |
| rut（走行路の轍） | `1_rut_3` | 帯＋通路の縞を弱める | `{'rut': 'core', 'weakslat': True}` | ami_guideway_nopillar ami_guideway_way | 8 セル・10726 画素 | — |
| guide（案内軌条の擦れ） | `1_guide_1` | 当たり面と油の線 | `{'guide': 'shine'}` | ami_guideway_nopillar ami_guideway_way | 20 セル・10746 画素 | — |
| guide（案内軌条の擦れ） | `1_guide_2` | 脇の太い油の帯 | `{'guide': 'oil'}` | ami_guideway_nopillar ami_guideway_way | 16 セル・10726 画素 | — |
| joint（継ぎ目と雨だれ） | `1_joint_1` | 横の継ぎ目 | `{'joint': 'line'}` | ami_guideway_nopillar ami_guideway_way | 4 セル・10702 画素 | — |
| joint（継ぎ目と雨だれ） | `1_joint_2` | 継ぎ目と下の雨だれ | `{'joint': 'drip'}` | ami_guideway_nopillar ami_guideway_way | 4 セル・10702 画素 | — |
| brake（駅の前後の制動の黒ずみ） | `1_brake_1` | 薄め | `{'brake': 'light'}` | ami_guideway_station | 10 セル・8661 画素 | — |
| brake（駅の前後の制動の黒ずみ） | `1_brake_2` | 濃い | `{'brake': 'heavy'}` | ami_guideway_station | 10 セル・10090 画素 | — |
| water（桁の側面の水の跡） | `1_water_1` | 細い縦の筋 | `{'water': 'thin'}` | ami_guideway_nopillar ami_guideway_way | 6 セル・10708 画素 | — |
| water（桁の側面の水の跡） | `1_water_2` | 下の縁の帯と継ぎ目下 | `{'water': 'band'}` | ami_guideway_nopillar ami_guideway_way | 14 セル・10810 画素 | — |
| floor（駅の床の材質） | `1_floor_1` | タイル目と点字 | `{'floor': 'tile'}` | ami_guideway_station | 2 セル・1519 画素 | — |
| floor（駅の床の材質） | `1_floor_2` | 目地と踏み跡 | `{'floor': 'wear'}` | ami_guideway_station | 2 セル・1519 画素 | — |
| wall（駅の壁と柵） | `1_wall_1` | 外の面の目地と雨だれ | `{'wall': 'joint'}` | ami_guideway_station | 6 セル・1523 画素 | — |
| wall（駅の壁と柵） | `1_wall_2` | 柵を曇りガラス風 | `{'wall': 'frost'}` | ami_guideway_station | 2 セル・1519 画素 | — |
| roofmat（屋根の材質） | `1_roofmat_1` | 青みの金属と折板の筋 | `{'roofmat': 'blue'}` | ami_guideway_station | 18 セル・1952 画素 | — |
| roofmat（屋根の材質） | `1_roofmat_2` | 明るい銀と軒の汚れ | `{'roofmat': 'silver'}` | ami_guideway_station | 18 セル・1952 画素 | — |
| carroof（車両の屋根） | `1_carroof_1` | 大きい空調と筋 | `{'carroof': 'ribs'}` | ami_guideway_car | 6 セル・96 画素 | — |
| carroof（車両の屋根） | `1_carroof_2` | 空調 2 つ | `{'carroof': 'units'}` | ami_guideway_car | 2 セル・46 画素 | — |
| under（車両の床下） | `1_under_1` | 台車の影 | `{'under': 'bogie'}` | ami_guideway_car | 8 セル・190 画素 | — |
| under（車両の床下） | `1_under_2` | 裾の汚れ | `{'under': 'grime'}` | ami_guideway_car | 6 セル・52 画素 | — |
| pier（柱の水の跡） | `1_pier_1` | 頭の下の雨筋 | `{'pier': True}` | ami_guideway_way | 4 セル・5318 画素 | — |

実行したコマンド（`addons/ami/` で）:

```
python -X utf8 blender/refine/combine.py guideway
python -X utf8 blender/refine/combine.py guideway "rut=3,guide=1,joint=1,brake=1,water=1,floor=1,wall=2,roofmat=1,carroof=1,under=1,pier=1"
```

- 案 22 版を描いた回: 64 秒（描き終えた対象は飛ばす）
- 案 22 版を描いた回: 66 秒（描き終えた対象は飛ばす）
- 組 rut=3,guide=1,joint=1,brake=1,water=1,floor=1,wall=2,roofmat=1,carroof=1,under=1,pier=1（128）を描いた回: 21 秒

<!-- combine:end -->

## 結果どうしたか

選んだ組を本番の `guideway.py`・`guideway_station.py` に入れ、選ぶための描き分けと `round_guideway.py` は外した（外す前のコードは、この issue の PR のコミット「ami: roof both guideway platforms and add refine round 1 cases (#1730)」）。選んだ値は [refine-picks.md](../reference/refine-picks.md)。
