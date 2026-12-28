# AMI: 農家の母屋（#1789）の資料と案の経緯

2026-12-29。形の決め値は [作りの文書](../../addons/ami/docs/objects/farmhouse.md)、範囲は [ADR 0065](../adr/0065-ami-include-farmhouse.md)。

## 公開の資料で確かめたこと

多くは文化財の解説で、上層の農家が中心。全国の平均ではない。

| 点 | 分かったこと | 出典 |
|---|---|---|
| 屋根（入母屋・瓦） | 兵庫のつし二階で周囲に下屋、和歌山の平屋で正面の軒を低く葺き下ろす例 | 文化遺産オンライン [箟家](https://online.bunka.go.jp/heritages/detail/598063)・[小西家](https://online.bunka.go.jp/index.php/heritages/detail/161557)・[森家](https://online.bunka.go.jp/heritages/detail/517407) |
| 屋根（切妻のつし二階） | 愛知の例 | [中村家（愛知県）](https://www.pref.aichi.jp/uploaded/attachment/398125.pdf) |
| 大きさ | 建築面積は和歌山の平屋 101㎡、愛知のつし二階 241㎡。熊本の上層農家は桁行 13〜18m | 上の各出典、[江藤家](https://online.bunka.go.jp/heritages/detail/191813) |
| つし二階 | 屋根裏の低い物置の階 | [JAANUS](https://aisf.or.jp/~jaanus/deta/t/tsushinikai.htm) |
| 向き・入口・縁側 | 南向きの例が多い。大戸口は土間への主な出入口。南に広縁の例 | [高根沢町史](https://adeac.jp/takanezawa-lib/texthtml/d100030/mp000030-000010/ht001670)、[館山の展示解説](https://tateyama-field-museum.jp/archives/5808) |
| 庭先 | 前庭は穀物の筵干しと農作業の場。南に庭、背後に井戸、周りに屋敷林 | [愛媛県史](https://www.i-manabi.jp/system/regionals/regionals/ecode:2/49/view/6470)、高根沢町史 |
| 壁 | 白漆喰の妻壁、縦の板張りの例 | 上の箟家・小西家、[旧下里家](https://www.city.komatsu.lg.jp/material/files/group/13/kyuukudarikejuutakushuoku.pdf) |

資料で確かめられず、絵の演出として決めたもの: 寄棟の瓦葺きの実例、軒の出と高さの寸法、庭先の柿の木、土の庭先の直接の記述。高さは推測で決めた。

## 案の経緯

| 段 | 内容 | 結果 |
|---|---|---|
| 1 | 入母屋の平屋と寄棟の中二階を、1 升と 2 升の 4 案で粗く立体にし、ゲームで田・土蔵・町家と並べた | 2 升の入母屋の平屋と 1 升の寄棟の中二階の 2 版（進捗管理） |
| 2 | 庭先を暖かい土にして広げ、縁側の障子を下屋の前へ出し、季節・夜を足した | 下の「確かめたこと」の画面で合格（進捗管理） |

段 1 は下描き 4 案、段 2 は描いて見る直し 3 回と、庭先の土の縁の直し 1 回。観点ごとの案を回す精細化のラウンド（スキル refine-rounds）は回していない。

## 確かめたこと

2026-12-29、OTRPv64、地図 `flat_1024_left_3.sve` の写し。場面は [`farmhouse_sample.nut`](../../addons/ami/ingame/farmhouse_sample.nut)。

- 村（田・土蔵・木立・道）、5 軒並び、向き 4 つ
- 夏・秋・冬・春・降雪側の雪・夜
- 地図の回転（2 升の版のマスの境に継ぎ目は見えない）
- 単色の面の検査（`checks/check_flat.py --base origin/main --values`）: 単色の割合は入母屋が夏 0.06・雪 0.20、中二階が夏 0.03・雪 0.09。入母屋の雪は「等倍の画面で見る」の帯（0.15〜0.30）で、雪の画面で見た
- 256px の絵は試しに描けることだけを見て、リポジトリには入れていない。見た目は見ていない

本家 125.0.1 と、前の版の保存データは見ていない。

旅客は、町家を 0 と決めた考え方（[#1765 の記録](2026-12-28_ami-visitor-passengers.md)）に合わせて 0。維持費も 0。
