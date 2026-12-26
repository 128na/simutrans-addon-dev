# ADR: AMI の範囲に歩道・広場の小物を入れる

> ステータス: Accepted (2026-12-26。ユーザーの決定「押すと向きが変わる標識」「幅の広い案内板も入れて 3 種」)
> 由来: [#1456](https://github.com/128na/simutrans-addon-dev/issues/1456)（段の管理は [#1446](https://github.com/128na/simutrans-addon-dev/issues/1446)）

## 背景と問題

都市の駅前の場面に、時計・案内板・ベンチが無い。AMI の範囲（[ADR 0015](0015-ami-scope-back-to-iss.md)）には歩道の上の小物が無いので、範囲を広げる決定が要る。

## 決定

- `ami_sign_plaza_clock`（時計つきの案内板）・`ami_sign_plaza_bench`（ベンチ）・`ami_sign_plaza_board`（幅の広い案内板）の 3 物を入れる
- 仕組みは歩道（`waytype=water`）に置く標識（`obj=roadsign`・`free_route=1`）。もう一度置くと向きが変わる
- 建設費は way-object の街灯と同じ水準（20 cr・10 cr・10 cr）。維持費なし。1900 年から
- 名前の頭は `ami_sign_` にそろえ、`ami_scenery.pak` に入れる

## 検討した代替案と却下理由

- way-object: 柵・街路樹・街灯と同じ枠（1 マスに 1 つ）を使うので、重ねられない。向きを選べない
- 信号機: 道のつながりが 2 本のマスにしか置けない
- 建物: 歩道のマスには建たない

## 影響・トレードオフ

- 行き止まり・坂・孤立したマスでは絵が崩れる（[「歩道・広場の小物の作り」](../../addons/ami/docs/objects/roadside.md#歩道広場の小物の作り1456)）
- クリックで出る行き先の設定の窓は、歩道では意味が無い
- 歩道は `ami_extra.pak`、小物は `ami_scenery.pak` に入るので、両方を入れて使う
