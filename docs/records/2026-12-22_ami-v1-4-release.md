# AMI v1.4 を公開するまでと、v1.3 の保存データの開き直し

> 由来: [#1069](https://github.com/128na/simutrans-addon-dev/issues/1069)・[v1.2 の版の記録](2026-12-20_ami-v1-2-release.md)・v1.3 の公開は [#1061](https://github.com/128na/simutrans-addon-dev/issues/1061)（記録なし）

## 目的 / 発端

v1.3 の後の高精細化と直しを v1.4 として配る（タグ `ami-v1.4`。2026-12-22、ユーザー「公開する」）。配るのは pak128 の zip と旧描画位置の zip で、256 の zip は出さない。公開は [ami-v1.4](https://github.com/128na/simutrans-addon-dev/releases/tag/ami-v1.4)（3c577c15 から組んだ。正式版）。

## 分かったこと（事実）

### v1.3 との差

タグ `ami-v1.3` と 3c577c15 の `addons/ami/src/`（`ex_donors.dat` を除く dat と全部の PNG）を比べた。

- 物は 402 → 402（増減 0）。dat の値の変更は 0
- 画素が変わったシートは 12: `ami_air_stop_large`・`ami_crossing_canal_rail`・`ami_crossing_canal_road_{local,general,expressway}`・`ami_hangar_3x3`・`ami_hangar_3x3_bay`・`ami_mark_bypass_{a,b}`・`ami_rail_platform`・`ami_sign_traffic_light`・`ami_sign_traffic_light_rhd`

### 配る pak と保存データ

v64（`sim-WinGDI64-OTRPv64.exe`）の写しで確かめた。

- 候補の zip を展開した pak で `ingame/beta_check.sh` は、種類別の pak が `ok 341 items`、旧描画位置が `ok 61 items`。AMI の物の警告・エラーは無い
- v1.3 の pak で同じ物を敷いて保存し、候補の pak で開いた。タイルの物の種類と個数（x 0〜179、y 0〜511、高さ -3〜4）は、本体が 308 種・2878 個、旧描画位置が 64 種・546 個で、どちらも一致した。見た目は比べていない
- 公開した zip は、候補の zip と版の名前の行（`ami_readme.txt`・`ami_lineup.txt`）だけが違う。ダウンロードし直した zip のハッシュは、組んだ物と一致した

### 歩道と運河の跳ね橋

どの道路・線路に AMI の跳ね橋が付くかを敷いて確かめ、説明の文を直した（値は [crossing.md](../../addons/ami/docs/objects/crossing.md)、[#1104](https://github.com/128na/simutrans-addon-dev/pull/1104)）。

## 推測・未確認事項

- 本家 125.0.1 と OTRP v63.3 では、この版を読み込んでいない（ユーザーの判断）
- v1.2 と v1.0 の保存データは、この版では開いていない
- サムネイル（`addons/ami/docs/thumbnail/thumbnail.png`）は撮り直していない

## 確かめに使ったコマンド

アドオンのディレクトリで:

```bash
python -X utf8 pack/build.py
python -X utf8 pack/release.py --check
python -X utf8 pack/release.py --version v1.4 --paks ami_rail ami_tram ami_road ami_monorail ami_maglev ami_narrow ami_extra ami_scenery
# 候補の zip を確かめるときは、版を v1.4-rc2 にして --extract を付けて展開した
python -X utf8 pack/release.py --version v1.4-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail
GAME_DIR=<検証用のフォルダ> PORT=<ポート> PAKS="<展開した pak>..." bash ingame/beta_check.sh
```

保存データの開き直しは使い捨てのスクリプトで行った（道具にするのは [#1107](https://github.com/128na/simutrans-addon-dev/issues/1107)）。

## 結果どうしたか

v1.4 を公開した。
