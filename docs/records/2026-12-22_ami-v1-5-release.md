# AMI v1.5 を公開するまでと、右側通行の地図での見え方

> 由来: [#1131](https://github.com/128na/simutrans-addon-dev/issues/1131)・[v1.4 の版の記録](2026-12-22_ami-v1-4-release.md)

## 目的 / 発端

v1.4 の後に足した物と直し（[#1087](https://github.com/128na/simutrans-addon-dev/issues/1087)）を v1.5 として配る（タグ `ami-v1.5`）。配るのは pak128 の zip と旧描画位置の zip で、256 の zip は出さない。ユーザーは候補の zip（`v1.5-rc1`）を受け取り、テストプレイの後の公開を承認した。テストプレイで出た指摘は次の版で扱う。公開は [ami-v1.5](https://github.com/128na/simutrans-addon-dev/releases/tag/ami-v1.5)（43263dcc から組んだ。正式版）。

## 分かったこと（事実）

### v1.4 との差

タグ `ami-v1.4` と 78bb82b7（候補を組んだコミット）の `addons/ami/src/` を比べた。

- 物は 402 → 412。増えた 10、無くなった物・名前の変更・値の変更は 0
- 増えた物: `ami_tram_platform`・`ami_tram_platform_curve`、`ami_mark_expwy_lane_diverge`・`_merge`、`ami_mark_junction6_in_bp`・`_out_bp`、`ami_wall_road_lane_back`・`_front`、`ami_wall_road_median_hedge`・`_planter`
- 画素が変わったシートは 10: 1 車線の高速道路の 2（`ami_road_expressway_lane_back`・`_front`。曲がり・斜めなどの絵とアイコン）と、路面表示の 8（`center_yellow`・`lane4`・`lane6_a`・`_b`・`_m`・`paving_red`・`_blue`・`_green` の坂のコマ）
- スクリプトツール `ami_place_auto` は、6 車線の十字の左折バイパスと、Shift を押したときの 1 車線の枝の分岐・合流（地上だけ）を置けるようになった

### 配る pak と保存データ

v64（`sim-WinGDI64-OTRPv64.exe`）の写しで、候補（`v1.5-rc1`）の pak を確かめた。

- `ingame/beta_check.sh` は、種類別の pak が `ok 351 items`、旧描画位置が `ok 61 items`。AMI の物の警告・エラーは無い
- v1.4（タグから組み直した pak）で敷いて保存し、候補の pak で開いた。タイルの物の種類と個数は、種類別の pak が 308 種・2878 個、旧描画位置が 64 種・546 個で、どちらも一致した。見た目は比べていない
- 公開した zip は 43263dcc から組み直した。候補の zip との違いは、`ami_readme.txt` と `ami_lineup.txt` の 1 行目の版の名前だけ（旧描画位置も同じ）
- ダウンロードし直した zip は、組んだ物と一致した

| zip | 大きさ | SHA-256 |
|---|---|---|
| `ami-v1.5.zip` | 42,061,459 B | `d3aacd17e89eb227d0fee60dcb2e2b2c2bab6b57c26755e5e0ddc473464f3a48` |
| `ami-v1.5-old.zip` | 3,998,696 B | `be0bb458d1823c30758ea9fa2cfcfb971002733d1d4ede7e393989bb45082376` |

### 右側通行の地図

`flat_1024_left_3` の写しの `drive_on_left` を書き換えて（`settings.get_drive_on_left()` が `false`）確かめた。

- `ami_place_auto`（分岐・合流、左折バイパス、十字・T 字、組み合わせ）は、左側通行の手本と同じ物を同じ向きに置いた（c908a9cf の pak）。この道具の確かめでは、絵が右側通行に合うかは見ていない（枝が 1 車線の分岐・合流の走行は [marking.md](../../addons/ami/docs/objects/marking.md) に別の確かめがある）
- 同じ場所に左右の地図で置いて画面を比べると（78bb82b7 の pak、温暖側）、絵は同じで、次の物は側が合わない
  - 踏切: 停止線が出る側の車線にあり、閉じた絵の遮断機は出る側をふさぐ（一般道路とコンクリートまくらぎ）
  - 料金所（出入口 1 車線ずつ）: 路面の矢印が車の向きと逆になり、遮断棒は入口側になる
  - 両方向の横断歩道の標識: 停止線が出る側の車線にある
- 料金所（同じ向きの 2 車線）の絵は、通行の側で変わらない（画面は有人の南北だけ）。一方通行の横断歩道の標識は停止線が全幅で、通行の側に依らない作り（撮っていない）

[既知の見た目と制限](../../addons/ami/docs/v1-known-limitations.md) には、交差点の路面表示の 1 行に続けて、上の 3 つの 1 行を足した。

## 推測・未確認事項

- 本家 125.0.1 と OTRP v63.3 では、この版を読み込んでいない（ユーザーの判断）
- v1.3 以前の版の保存データは、この版では開いていない
- サムネイル（`addons/ami/docs/thumbnail/thumbnail.png`）は撮り直していない
- 踏切・料金所・横断歩道の画面の比べと `ami_place_auto` の確かめでは、車両（道路）を走らせていない

## 確かめに使ったコマンド

アドオンのディレクトリで:

```bash
python -X utf8 pack/build.py
python -X utf8 pack/release.py --check
python -X utf8 pack/release.py --version v1.5 --paks ami_rail ami_tram ami_road ami_monorail ami_maglev ami_narrow ami_extra ami_scenery
python -X utf8 pack/release.py --version v1.5-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail
# 候補は版を v1.5-rc1（旧描画位置は v1.5-rc1-old）にして --extract を付けて組み、展開した pak を確かめた
GAME_DIR=<検証用のフォルダ> PORT=<ポート> PAKS="<展開した pak>..." bash ingame/beta_check.sh
GAME_DIR=<検証用のフォルダ> PORT=<ポート> OLD_DAT_DIR=<v1.4 の src> OLD_PAKS="..." NEW_PAKS="..." bash ingame/save_compare.sh
```

右側通行の写しの作成と撮影は使い捨てのスクリプトで行った。

## 結果どうしたか

v1.5 を公開した。
