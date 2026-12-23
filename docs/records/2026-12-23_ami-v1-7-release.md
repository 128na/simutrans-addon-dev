# AMI v1.7 を公開するまで

> 由来: [#1142](https://github.com/128na/simutrans-addon-dev/issues/1142)・[v1.6 の版の記録](2026-12-23_ami-v1-6-release.md)

## 目的 / 発端

v1.6 の後に足した物と直しを v1.7 として配る（タグ `ami-v1.7`）。配るのは pak128 の zip と旧描画位置の zip で、256 の zip は出さない。ユーザーは 2026-12-23 に、zip の確かめに問題が無ければそのまま公開する形で、公開の準備を始めることを決めた。公開の前に、配る物の確かめとコードの見直しを並行して行った（見直しで見つかった利用者向けの文書の抜けは公開の前に足し、ほかは [#1189](https://github.com/128na/simutrans-addon-dev/issues/1189) で扱い、公開は待たせない）。公開は [ami-v1.7](https://github.com/128na/simutrans-addon-dev/releases/tag/ami-v1.7)（タグは [PR 1188](https://github.com/128na/simutrans-addon-dev/pull/1188) のマージのコミット 456cf9a0。正式版）。

## 分かったこと（事実）

### v1.6 との差

タグ `ami-v1.6` と v1.7 の `addons/ami/src/` の dat を `pack/dat_diff.py` で比べた。

- 物は 427 → 445。増えた 18、無くなった物・画像以外の値の変更は 0
- 増えた物: 街灯 9（`ami_wall_road_*_light`）、4・6 車線用の信号機 5（`ami_sign_traffic_light_mast_*`・`ami_sign_traffic_light_stop`）、左折バイパスの角の部品 4（`ami_mark_bypass_sw`・`_nw`・`_ne`・`_se`）
- 絵のシートは、足した 16 枚と変わった 46 枚（一覧は [#1142 のコメント](https://github.com/128na/simutrans-addon-dev/issues/1142#issuecomment-7991925357)）
- 利用者から見た変更の一覧は[敷き方の詳しい説明の変更履歴](../../addons/ami/docs/player-guide.md#変更履歴)

### 配る pak と保存データ

v64（`sim-WinGDI64-OTRPv64.exe`）の写しで確かめた。pak は d4cc5008 の内容から組んだ（配る物の元は 456cf9a0 と同じ）。公開した zip は、訳の説明を直した後（2656a72f）に組み直した物で、その前の zip と中身が違うのは `ja_ami.tab`・`en_ami.tab` だけだった。

- `ingame/beta_check.sh` は、種類別の pak が `ok 384 items`、旧描画位置が `ok 61 items`。AMI の物の警告・エラーは無い
- v1.6（タグから組み直した pak）で敷いて保存し、v1.7 の pak で開いた（`ingame/save_compare.sh`。`OLD_DAT_DIR`・`OLD_NUT` にタグ `ami-v1.6` の dat と `beta_check.nut` を渡した）。タイルの物の種類と個数は、種類別の pak が 333 種・3001 個、旧描画位置が 64 種・546 個で、どちらも一致した。見た目は比べていない
- zip の中のファイルは、組んだ pak と元のファイルに 1 つずつ照らして一致した
- ダウンロードし直した zip の SHA-256 は、組んだ物と一致した

| zip | 大きさ | SHA-256 |
|---|---|---|
| `ami-v1.7.zip` | 43,196,181 B | `b1d5ffeac0d159872c775fc4462870583145101de6658f5aa87d76de1e82fbf4` |
| `ami-v1.7-old.zip` | 4,224,864 B | `29e19d418a8b34ff8bc59a44c1f08f9da4dce4afd5fcaa2ec09eb26984a54471` |

## 推測・未確認事項

引いた: 対象外（この版で見ていない範囲の一覧。ゲーム内の見た目はユーザーが確かめる）

- 本家 125.0.1 と OTRP v63.3 では、この版を読み込んでいない
- v1.5 以前の版の保存データは、この版では開いていない
- [既知の見た目と制限](../../addons/ami/docs/v1-known-limitations.md)の街灯の項は、足したときの確認の結果から書き、公開の準備では撮り直していない
- サムネイル（`addons/ami/docs/thumbnail/thumbnail.png`）は撮り直していない

## 確かめに使ったコマンド

アドオンのディレクトリで:

```bash
python -X utf8 pack/build.py
python -X utf8 pack/release.py --check
python -X utf8 pack/release.py --version v1.7 --paks ami_rail ami_tram ami_road ami_monorail ami_canal ami_maglev ami_narrow ami_extra ami_scenery --extract
python -X utf8 pack/release.py --version v1.7-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail --extract
python -X utf8 pack/dat_diff.py <v1.6 の src> src
GAME_DIR=<検証用のフォルダ> PORT=<ポート> PAKS="<展開した pak>..." bash ingame/beta_check.sh
GAME_DIR=<検証用のフォルダ> PORT=<ポート> OLD_DAT_DIR=<v1.6 の src> OLD_NUT=<v1.6 の beta_check.nut> OLD_PAKS="..." NEW_PAKS="..." bash ingame/save_compare.sh
```

## 結果どうしたか

v1.7 を公開した。
