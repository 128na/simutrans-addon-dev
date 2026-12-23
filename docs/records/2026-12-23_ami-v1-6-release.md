# AMI v1.6 を公開するまで

> 由来: [#1101](https://github.com/128na/simutrans-addon-dev/issues/1101)・[v1.5 の版の記録](2026-12-22_ami-v1-5-release.md)

## 目的 / 発端

v1.5 の後に足した物と直しを v1.6 として配る（タグ `ami-v1.6`）。配るのは pak128 の zip と旧描画位置の zip で、256 の zip は出さない。公開の前に、配る物の確かめとコードの見直しを並行して行い（見直しで見つかった物の片付けは [#1158](https://github.com/128na/simutrans-addon-dev/issues/1158) で扱い、公開は待たせない）、ユーザーが 2026-12-23 に公開を承認した。公開は [ami-v1.6](https://github.com/128na/simutrans-addon-dev/releases/tag/ami-v1.6)（タグは [PR 1157](https://github.com/128na/simutrans-addon-dev/pull/1157) のマージのコミット 93b874fe。正式版）。

## 分かったこと（事実）

### v1.5 との差

タグ `ami-v1.5` と v1.6 を組んだ `addons/ami/src/` の dat を比べた。

- 物は 412 → 427。増えた 15、無くなった物・名前の変更・画像以外の値の変更は 0
- 増えた物: `ami_canal_scenic`・`ami_canal_depot`・`ami_rail_ballast_double` と、盛土の建物の部品 12
- 画素が変わったシートは数えていない
- 利用者から見た変更の一覧は[敷き方の詳しい説明の変更履歴](../../addons/ami/docs/player-guide.md#変更履歴)

### 配る pak と保存データ

v64（`sim-WinGDI64-OTRPv64.exe`）の写しで確かめた。pak は 9c1e7270 の内容から組み、公開した zip はマージの前の 7566e5d0（配る物の元は 93b874fe と同じ）で組んだ。

- `ingame/beta_check.sh` は、種類別の pak が `ok 366 items`、旧描画位置が `ok 61 items`。AMI の物の警告・エラーは無い
- v1.5（タグから組み直した pak）で敷いて保存し、v1.6 の pak で開いた。タイルの物の種類と個数は、種類別の pak が 318 種・2964 個、旧描画位置が 64 種・546 個で、どちらも一致した。見た目は比べていない
- 今の `ingame/beta_check.nut` は水路の踏切を景観の運河で敷くため、景観の運河の無い v1.5 の pak では敷けない。敷く側だけ、タグ `ami-v1.5` の `beta_check.nut` を一時的に使った（道具の直しは [#1159](https://github.com/128na/simutrans-addon-dev/issues/1159)）
- 景観の運河を AMI の 8 種（線路は木まくらぎ・バラスト・コンクリート・はしご・スラブ、道路は生活・一般・高速）で横切ると、どれも AMI の跳ね橋になり、跳ね橋のマスとの境に水面の段が見えた
- 公開の直前に `ami_readme.txt` の説明を足して zip を組み直した。pak は `beta_check.sh` を通した物と同じ中身。組み直すと、中のファイルが同じでも zip の SHA-256 は変わる
- ダウンロードし直した zip は、組んだ物と一致した

| zip | 大きさ | SHA-256 |
|---|---|---|
| `ami-v1.6.zip` | 43,181,891 B | `ba01e6bf805fda54d404eb3f008ee51c1ded327826fdf31ab9801a6ffca8e2d8` |
| `ami-v1.6-old.zip` | 4,224,131 B | `65c4c49000bf5e8ff8165186878f3050214b4aa9f089f59fbdfd1018fbc55487` |

## 推測・未確認事項

- 本家 125.0.1 と OTRP v63.3 では、この版を読み込んでいない
- v1.4 以前の版の保存データは、この版では開いていない
- サムネイル（`addons/ami/docs/thumbnail/thumbnail.png`）は撮り直していない
- pak128 の線路・道路が景観の運河を横切る場合の跳ね橋は見ていない

## 確かめに使ったコマンド

アドオンのディレクトリで:

```bash
python -X utf8 pack/build.py
python -X utf8 pack/release.py --check
python -X utf8 pack/release.py --version v1.6 --paks ami_rail ami_tram ami_road ami_monorail ami_canal ami_maglev ami_narrow ami_extra ami_scenery --extract
python -X utf8 pack/release.py --version v1.6-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail --extract
GAME_DIR=<検証用のフォルダ> PORT=<ポート> PAKS="<展開した pak>..." bash ingame/beta_check.sh
GAME_DIR=<検証用のフォルダ> PORT=<ポート> OLD_DAT_DIR=<v1.5 の src> OLD_PAKS="..." NEW_PAKS="..." bash ingame/save_compare.sh
```

dat の比べは使い捨てのスクリプトで行った。

## 結果どうしたか

v1.6 を公開した。
