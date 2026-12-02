# AMI 第 7 弾のベータ版（beta.7）を配る準備

> 由来: [#423](https://github.com/128na/simutrans-addon-dev/issues/423)（第 7 弾の管理）・[ADR 0007](../adr/0007-ami-beta-distribution.md)・[前の版の記録](2026-11-27_ami-beta6-release.md)

## 目的 / 発端

第 7 弾で直したリニアのカーブと斜めの継ぎ目（#418）、足した斜張橋の補助（#382）、狭軌・リニア・景観の精細化の本番への反映（#373）を、beta.7 として配る。前の版は beta.6。

## 分かったこと（事実）

組み合わせは beta.6 と同じ種類別の 9 本（`ami_rail`・`ami_road`・`ami_tram`・`ami_extra`・`ami_monorail`・`ami_canal`・`ami_scenery`・`ami_maglev`・`ami_narrow`）。#422 の後は、`--paks` に `KINDS` の pak を並べ忘れると `release.py` が止まる。止まらずに通った。

配る zip は、main（209ee4cf）の内容を `addons/ami/` で `python -X utf8 build.py` した後に作った（2026-12-02）:

- `python -X utf8 release.py --version beta.7 --paks ami_rail ami_road ami_tram ami_extra ami_monorail ami_canal ami_scenery ami_maglev ami_narrow --extract`: `work/release/ami-beta.7.zip`（23,759,440 B、SHA256 `0a54a9ae33d218817787f2b0949604bec0ecdf29862d23bb7f52503b9a460bc6`）。9 本、`ami_readme.txt`、`ami_license.txt`、`ami_lineup.txt`、`thumbnail.png`、`pak128/text/ja_ami.tab`・`en_ami.tab`
- `python -X utf8 release.py --version beta.7-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail --extract`: `work/release/ami-beta.7-old.zip`（3,877,630 B、SHA256 `79b4cc1d0cc87a41d0321db3f6c7d815b323c6dd460b86d936180a047c5801d2`）

物の数は 9 本で 235 個、旧描画位置が 56 個（ゲームで敷けた数）。タグ `ami-beta.6` の `src/` の dat の `name=` と比べると、4 個が増え（`ami_stayed_rail_back`・`ami_stayed_rail_front`・`ami_stayed_road_back`・`ami_stayed_road_front`）、消えた名前は無い（dat の `name=` は 393 → 397）。リニア・狭軌・景観の絵は、名前を変えずに描き直した。

ゲームでの読み込み（2026-12-02、`addon_check` の写し、`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64.sve`。`release.py --extract` で展開した pak をそのまま `PAKS` に渡した。`ingame/beta_check.sh`）:

- 種類別の 9 本（MCP ポート 47325）: `ok 235 items`、AMI の物の警告なし
- 旧描画位置（ポート 47326）: `ok 56 items`、警告なし

起動したゲームは、スクリプトの終了で閉じた（残りのプロセスなし）。

## Release の説明の案（beta.6 からの変更）

> AMI ベータ第 7 弾。`ami-beta.7.zip` の `pak128/` の pak を、ゲームの `addons/pak128/` に置く（beta.6 までの AMI の pak は先に外す）。旧描画位置の線路を使う保存データは `ami-beta.7-old.zip`。
>
> 増えた物:
> - 斜張橋に見せる補助の way（`ami_stayed_rail_back`・`ami_stayed_rail_front`・`ami_stayed_road_back`・`ami_stayed_road_front`）。高架の線路・道路の脇に置く（`ami_scenery.pak`）
>
> 直した所:
> - リニア: カーブを斜めの直線で描き、斜めの継ぎ目の隙間と角の線を直した
> - 狭軌・リニア・景観の絵を精細にした（名前は変えていない）
>
> 無くなった物: なし。保存データへの影響: 名前の変更が無いので、beta.6 の保存データはそのまま読める見込み（ゲームでの読み込みは新しい保存データへの敷設で確かめた）。
>
> 既知: 同梱のサムネイルは 2026-11-21 の絵のままで、後の版で足した物は写っていない。本家 125.0.1 では確かめていない（OTRP v64 の exe でだけ確かめた）。

## 推測・未確認事項

- 本家 125.0.1 では確かめていない。配る readme の「動作確認」の版は書き換えていない
- beta.6 の保存データを beta.7 で開いた確認はしていない（名前の増減から、読める見込みとした）
- サムネイル（`docs/thumbnail/thumbnail.png`）は古いまま

## 結果どうしたか

- README の「配る形」の直近の記録を beta.7 にした
- GitHub のプレリリース（タグ `ami-beta.7`）とタグは作っていない。ユーザーの承認の後に作る。タグは zip を作った main の 209ee4cf に打つ
