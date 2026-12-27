# ADR: AMI のロープウェイは別の pak にし、車両はゴンドラだけを入れる

> ステータス: Accepted (2026-12-27)
> 由来: [#1513](https://github.com/128na/simutrans-addon-dev/issues/1513)・[#1548](https://github.com/128na/simutrans-addon-dev/issues/1548)・見本の記録 [2026-12-26_ami-ropeway-ideas](../records/2026-12-26_ami-ropeway-ideas.md)

## 背景と問題

[ADR 0053](0053-ami-include-mountain-resort-items.md) の番号 12 で、ロープウェイ（走らせる車両を含む）を範囲に入れた。AMI は車両を持たないアドオンで（[ADR 0017](0017-ami-scope-narrow-gauge-and-linear.md)）、索・支柱・駅だけでは何も走らない。索は monorail の軌道なので、ほかのモノレールとつながる。

## 決定

- v1.18 で、索（way）・支柱 2 種（way-object）・山麓と山頂の駅・駅舎・ゴンドラ 2 種（交走式・循環式）を、`ami_ropeway.pak` の 1 つにまとめる。全部入りの `ami.pak` には入れない
- 車両はこのゴンドラだけにし、ほかの車両は ADR 0017 のまま入れない
- 配る zip には、ほかの種類の pak と同じ `pak128/` に入れる。要らない人は `ami_ropeway.pak` を消す

## 検討した代替案と却下理由

| 案 | 却下理由 |
|---|---|
| `ami.pak` にも入れる | 車両が要らない人が外せない。モノレールの車庫の一覧にゴンドラが必ず出る |
| 索と駅は AMI、ゴンドラは別のアドオン | 索・駅だけでは何も走らず、2 つを入れないと遊べない |
| 別の zip にする | 導入の手間が増える。pak の削除で外せるので要らない |

## 影響・トレードオフ

- `pack/build.py` の「全部入り」は、種類別の pak から `ami_rail_old.pak` と `ami_ropeway.pak` を除いた物になる
- モノレールの車両がロープウェイの索を走り、ゴンドラがモノレールの桁を走ることもできる（本体の仕組みで分けられない）
- AMI の全部入りだけを入れた人は、ロープウェイを使えない
