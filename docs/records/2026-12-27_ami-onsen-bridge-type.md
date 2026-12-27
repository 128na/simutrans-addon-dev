# 温泉街の橋を高架の道から橋に変える（#1594）

ユーザーの指摘（v1.17.1 の確認）は、温泉街の橋 4 物にカーブや交差点の作り込みが無いことと、高架下の表現がマスの境で切れること。作る予定が無いなら橋の属性にするという提案に沿って、`obj=bridge` に変えた。段 1 の調べた結果は [issue のコメント](https://github.com/128na/simutrans-addon-dev/issues/1594#issuecomment-8111731160)。

## 決めたこと

- 長さは反り橋 1 マス（`max_length=2`）、木の小橋 3 マスまで（`max_length=4`）。まっすぐだけ。
- 前の版の高架の way は、同じ名前でアイコン無しのまま残す。前の版の保存データの橋が別の道に化けないようにするため。
- 木の小橋は端の親柱をやめ、手すりの柱をマスの両縁に半分ずつ置いた。影は手前の桁に沿う 1 本の帯にした。
- 端の絵は、坂の床と手すりだけの形にした。反り橋も端は反らせない。

## ゲームで確かめたこと

手元のゲーム（OTRPv64、`addon_check` の写し、`flat_1024_left_3.sve`）で、`addons/ami/ingame/onsen_bridge_sample.nut` を流した。

- 南北・東西の橋、深さ 1 段と 2 段の溝、木の小橋の 3 マス、Ctrl で床を上げた形、夏・雪・夜。車は道路用の橋を往復した。
- 反り橋の 3 マス分の指定は架からなかった。
- 通りを橋の後に通すと、橋の口は十字につながる。先に通りが通っている岸には架からない（1 回押すと「Tool has no effects」、2 点で指すと何も起きない）。
- 坂の岸（1 段・2 段）からの架け方は、絵の作業のときに 4 橋 × 7 形 × 南北・東西で架かることを見た。

確かめていないこと: 歩く人を橋に通すこと（町を足しても橋の道に現れなかった。道路用の床の幅と欄干の位置は #1564 の決めから変えていない）。Ctrl で上げた橋を車が渡ること。

残る粗:

- 南北の橋の奥の端で、坂に落ちる影の縁に三角の段が見える。雪の上で目立つ。
- 中間の脚と影は 2 段下の地面に合わせた絵なので、深さ 1 段では脚の先が地面の下に描かれ、2 段の溝を Ctrl で上げた形では水面に届かない。
- 反り橋の端との境は、行灯の柱と端の柱が 2 本並ぶ。

## 画像

直す前との並び（右は下描き。本番の絵は、木の小橋の柱の位置と細かい点を直してある。反り橋の中間は下描きと同じ）。

![木の小橋の前後](2026-12-27_ami-onsen-bridge-type/compare_wood.png)

![反り橋の前後](2026-12-27_ami-onsen-bridge-type/compare_arch.png)

夏。南北、東西、3 マス、旅館の通り、Ctrl で上げた形。

![南北](2026-12-27_ami-onsen-bridge-type/game_ns.png)

![東西](2026-12-27_ami-onsen-bridge-type/game_ew.png)

![3 マス](2026-12-27_ami-onsen-bridge-type/game_long.png)

![旅館の通り](2026-12-27_ami-onsen-bridge-type/game_street.png)

![Ctrl](2026-12-27_ami-onsen-bridge-type/game_ctrl.png)

雪と夜。

![雪の南北](2026-12-27_ami-onsen-bridge-type/snow_ns.png)

![雪の Ctrl](2026-12-27_ami-onsen-bridge-type/snow_ctrl.png)

![夜の南北](2026-12-27_ami-onsen-bridge-type/night_ns.png)

![夜の旅館の通り](2026-12-27_ami-onsen-bridge-type/night_street.png)

端の絵（拡大）。

![反り橋の端](2026-12-27_ami-onsen-bridge-type/ends_arch.png)

![木の小橋の端](2026-12-27_ami-onsen-bridge-type/ends_wood.png)
