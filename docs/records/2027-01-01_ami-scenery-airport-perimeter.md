# 調査ログ: 大型空港の外周に足りない物を洗い出した（#2079）

## 目的 / 発端

[#2006](https://github.com/128na/simutrans-addon-dev/issues/2006)（大型空港の仕上げ）で「この版では作らない」とした、外周の柵・ホテル・立体駐車場・除雪車の車庫・銘板と吹き流しを、今ある物で外周を作ってから「作る・今ある物で足りる・作らない」に分けた（[#2079](https://github.com/128na/simutrans-addon-dev/issues/2079)）。進め方はスキル `scenery-survey`。調べだけで、絵・`.dat`・配る物は変えていない。

## 分かったこと（事実）

### 場面

国際空港の見本（[`airport_international_sample.nut`](../../addons/ami/ingame/airport_international_sample.nut)）の周りに、場周道路と柵・西の端の滑走路の端・車庫・道の北の建物・田畑と木立を今ある物で足して撮った（`flat_1024_left_3.sve`、OTRP v64_3_1、2027-01-01。昼・雪・夜）。何も足す前は、見本が道の北に駐車場・並木・畑を敷く所を除き、滑走路とエプロンの外は草地だった。

外周だけを組んだ見本は [`addons/ami/ingame/airport_perimeter_sample.nut`](../../addons/ami/ingame/airport_perimeter_sample.nut)。作る物の仮の絵を置いて見る場所に使う。

下の画像は、国際空港の見本に手で足した場面の物で、上の台本では同じ画面にならない。画像の中の「作る」などの字は、進捗管理の判断の前の案（判断は下の表）。

![西の端（昼）](2027-01-01_ami-scenery-airport-perimeter/west_day.png)

![西の端（雪）](2027-01-01_ami-scenery-airport-perimeter/west_snow.png)

![ターミナルの北（昼）](2027-01-01_ami-scenery-airport-perimeter/north_day.png)

![ターミナルの北（雪）](2027-01-01_ami-scenery-airport-perimeter/north_snow.png)

![車庫の比較（昼）](2027-01-01_ami-scenery-airport-perimeter/depot_day.png)

![車庫の比較（雪）](2027-01-01_ami-scenery-airport-perimeter/depot_snow.png)

![柵の代わりの比較](2027-01-01_ami-scenery-airport-perimeter/fence_compare.png)

![角の升に柵を敷かなかった角](2027-01-01_ami-scenery-airport-perimeter/corner.png)

![角の升まで柵を敷いた 4 つの角（左上 北西・右上 北東・左下 南西・右下 南東）](2027-01-01_ami-scenery-airport-perimeter/corner_laid.png)

![夜に街路灯つきの分離帯を重ねた所](2027-01-01_ami-scenery-airport-perimeter/night_lamps.png)

### 柵の代わり

- 落石防護柵（`ami_wall_road_rockfall_*`）がいちばん背が高く、雪でも見える。ただし道の way-object なので、道の無い升には置けない（エプロンの北・貨物地区の端は囲えない）。曲がりの版が無い（[road.md の該当節](../../addons/ami/docs/objects/road.md#山道のガードレールと落石防護柵1511)）。角の升まで敷くと、北西と南東の角は柵が車道を斜めに横切り、北東と南西の角は柵がほぼ無くなる（`corner_laid.png`。2027-01-01、OTRP v64_3_1）。撮った場面と見本の台本は角の升に敷いていないので、角が切れて見える（`corner.png`）
- ガードレール・コンクリートの壁・歩道の柵・生け垣・板塀・築地塀は、低いか和風で、場周柵に見えない

### そのほか

- 道と駐車場の夜の暗さは、街路灯つきの中央分離帯（`ami_wall_road_center_divider_light`・`ami_wall_road_center_planter_light`）を道に重ねると足りる
- 除雪車の車庫は、AMI の道路の車庫（`ami_road_depot`）が雪でも屋根が白くなって自然。pak128 の車庫は古く見え、屋根が白くならない
- 立体駐車場は無い。pak128 の `parking_(catchemnt_area_ext)` は道の上の平らな停留所
- pak128 の商業の建物をホテルの代わりに置くと、様式が混ざる（`north_day.png`）

## 判断と根拠

進捗管理の判断（2027-01-01。理由は [#2079 のコメント](https://github.com/128na/simutrans-addon-dev/issues/2079)）。範囲は全体管理に諮り、承認の後に進捗管理が起票する。

| 番号 | 物 | 判断 | 理由 |
|---|---|---|---|
| 1 | 外周の柵（場周柵） | 作る | 空港の敷地の境がどこにも無いのが、いちばん目立つ欠け。落石防護柵は道の升にしか立たず、道の角で切れ、低い（角については上の「柵の代わり」のとおり） |
| 2 | 門と守衛所 | 作る | 柵とそろいで、工場・港・倉庫にも使える |
| 3 | 吹き流し | 作る | 小さく、滑走路の脇が空いているのを埋める |
| 4 | 立体駐車場 | 今回は作らない（この 3 つの後に、別に決める） | 外周より駅前・商業地の物。置き方の仕組みも決まっていない |
| 5 | ホテル | 作らない | 街の建物の話で、手間が大きい。画像を見た Opus のサブエージェントは「作る（中）」で、意見が分かれた |
| 6 | 除雪車の車庫 | 作らない（今ある物で足りる） | AMI の道路の車庫で足りる |
| 7 | 空港の銘板 | 作らない | 効きが小さい。案内板 `ami_sign_plaza_board` があるが、1 倍では字が読めない |
| 8 | 道と駐車場の照明 | 作らない（今ある物で足りる） | 街路灯つきの分離帯 |

ほかに、貨物の倉庫は貨物上屋（[ADR 0072](../adr/0072-ami-include-airport-cargo-area.md)）で足り、外側の空き地は田畑・木立・家で埋まる。無線・レーダーの施設は後回し、高架の車寄せは [ADR 0071](../adr/0071-ami-airport-curbside-stop.md) で別の形（浅い庇の停留所）にしたので作らない。

「作らない案」（今の落石防護柵と車庫で作り、置き方を遊ぶ人向けの文書に書く）は、角の切れと道の無い辺が残るので採らなかった。

## 次にやること

- 柵と門を道の要らない 1×1 の飾りの建物（4 向き: 直線・角・端・門）にする案は、まだゲームで試していない。起票したら、最初に仮の絵で、直線・角・道との取り合いと、1 升の帯が不自然に見えないかを試す
- 選んだ 3 物の範囲は全体管理に諮り、承認の後に ADR と起票（進捗管理が割り当てる）
