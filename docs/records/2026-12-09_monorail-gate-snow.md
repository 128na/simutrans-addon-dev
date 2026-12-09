# 作業ログ: 跨座式の高架の門型の柱の梁の上面を雪にする（#560）

## 目的 / 発端

pak256 の依頼（#560）。雪の絵で、門型の柱（描き分けのキー `mono_gate`）の梁が灰色のままだった。pak256 は自分の道具で材質を差し替えていた（`tools/ami_way_blender.py` の `snow_gate_top`）。

## 分かったこと（事実）

2026-12-09。

- `snow_skin` は部品の名前で材質を引く。門と片側の脚と腕の柱はどちらも部品の名前が `mono_pier` だったので、門だけを `mono_gate_pier` に分け、`MONO_SNOW_SKIN` に門の雪の材質を足した。材質は夏の柱の写しで、法線の z が 0.9 を超える面だけを `MONO_SNOW_RGB` にする（pak256 の差し替えと同じ作り）。
- 128: `monorail_parts.py` の部品を使う AMI の対象（名前に monorail・maglev を含む 40 対象）を描き直し、git の `src/` と差が無かった。
- 256: 同じ 40 対象を変更の前後に描き、`src256/` のファイル（バイト）が一致した。「前」の最初の描画では、トンネル 2 つと給電 2 つのアイコンの欄が、読み元のシートがまだ無くて空いた。その 4 対象を変更前のコードでもう一度描くと一致した。
- 見本: `ami_monorail_straddle_elev_center` の描き分けを写して `mono_gate` と、`mono_gate_ends` を足した物を、pak256 の寸法（`infra/monorail/dims.json`）で 256 で描いた。変わったのは雪の行だけで、夏の行は一致した。
- 比べを 40 対象に絞ったのは、変えたのが `monorail_parts.py` だけで、土台（`sheetlib.py`・`core.py`・`cells.py`）に触れていないため。

画像（シートのセル。ゲームの画面ではない）:

| 物 | 画像 |
|---|---|
| `mono_gate` | [gate_mid](2026-12-09_monorail-gate-snow-screens/gate_mid.png) |
| `mono_gate` と `mono_gate_ends` | [gate_ends](2026-12-09_monorail-gate-snow-screens/gate_ends.png) |

## 推測・未確認事項

- ゲーム内では撮っていない。
- pak256 は `AMI_COMMIT` を上げるときに `snow_gate_top` を外す必要がある（残すと、部品の名前の確かめで止まる）。pak256 の側では試していない。

## 結果どうしたか

#560 の PR。
