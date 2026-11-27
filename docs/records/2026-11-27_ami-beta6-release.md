# AMI 第 6 弾のベータ版（beta.6）を配る準備

> 由来: [#374](https://github.com/128na/simutrans-addon-dev/issues/374)（第 6 弾の管理）・[ADR 0007](../adr/0007-ami-beta-distribution.md)・[前の版の記録](2026-11-24_ami-beta3-release.md)（beta.4・beta.5 の記録は無く、GitHub のリリースの説明が残っている）

## 目的 / 発端

第 6 弾で足した狭軌・リニア・路面軌道の架線・景観の補助と、beta.5 の後の直しを、beta.6 として配る。前の版は beta.5。

## 分かったこと（事実）

組み合わせは、beta.5 までの種類別の 7 本に `ami_maglev`・`ami_narrow` を足した 9 本（進捗管理の判断）。景観の補助は `ami_scenery`、ラウンドアバウトの路面表示は `ami_road`、路面軌道の架線は `ami_tram` に入る。

`addons/ami/` で `python -X utf8 build.py` の後（2026-11-27、main の 4c7cefc。#413 の直しの前の試し）:

- `python -X utf8 release.py --version beta.6 --paks ami_rail ami_road ami_tram ami_extra ami_monorail ami_canal ami_scenery ami_maglev ami_narrow --extract`: `work/release/ami-beta.6.zip`（23,431,721 B）。9 本、`ami_readme.txt`、`ami_license.txt`、`ami_lineup.txt`、`thumbnail.png`、`pak128/text/ja_ami.tab`・`en_ami.tab`
- `python -X utf8 release.py --version beta.6-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail --extract`: `work/release/ami-beta.6-old.zip`（3,877,500 B）

物の数は 9 本で 231 個（rail 47・road 56・tram 3・extra 58・monorail 14・canal 3・scenery 20・maglev 26・narrow 4）、旧描画位置が 56 個。タグ `ami-beta.5` の `src/` の dat の `name=`（旧描画位置を含む）と比べると、42 個が増え、消えた名前は無い。

ゲームでの読み込み（`addon_check` の写し、`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64.sve`。展開した pak をそのまま `PAKS` に渡した）:

- 種類別の 9 本: `ok 231 items`、AMI の物の警告なし
- 旧描画位置: `ok 56 items`、警告なし

## 推測・未確認事項

- 本家 125.0.1 と `OTRPv64_3.exe` では確かめていない
- サムネイル（`docs/thumbnail/thumbnail.png`）は 2026-11-21 の絵のままで、後の版で足した物は写っていない

## 結果どうしたか

- README の「配る形」に beta.6 のコマンドを足した
- GitHub のプレリリース（タグ `ami-beta.6`）は、ユーザーの承認の後に作る
