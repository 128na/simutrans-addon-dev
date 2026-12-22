# 1 マス複線の調べのスクリプト（#1103）

OTRP の車両の寄せ（way の `vehicle_offset`）で、1 マスに 2 本の線路を描けるかを調べたスクリプト。結果は [記録](../../../../docs/records/2026-12-22_ami-double-track-survey.md)。

- 実行する場所は `addons/ami/`。出力は git 管理外の `work/1103/` に書く（スクリプトはこの場所を読み書きするので、ここにある `.nut`・`.py` を `work/1103/` に写して流す）。
- 環境変数 `SIMUTRANS_DIR` に本体のリポジトリの場所を入れる（MCP クライアントを読む）。MCP のポートは 47300（信号の試しは 47301）。
- 順番: `gen_overlay.py`（確認用の色の線の way-object）→ `makeobj pak128 ovl.pak ovl.dat` → ゲームを起動（`EXTRA_PAKS=work/1103/ovl.pak`）→ `build_all.sh`（`layout.nut`・`trains.nut`）→ `capture.py`・`bg.py` → `measure.py`・`diag.py`（画素の測定）→ `jump.py`・`jump_m.py`（角の飛び）→ `diag2.nut`・`diag2.py`・`hd.py`（画面で横向きの斜め）→ `crops.py`・`summary.py`（まとめ画像）。`signal.nut`・`signal_run.py` は信号の条件、`track_pos.py` は列車の位置の記録。

## 見本の段（`s_*`）

値 13 の見本（`blender/double_track_sample.py` が作る `double.pak`）を敷いて撮るスクリプト。流し方は上と同じで、`work/1103/` に写して流す。

1. `python -X utf8 blender/double_track_sample.py work/1103/sample` で pak を作り、`EXTRA_PAKS=work/1103/sample/double.pak` でゲームを起動する。
2. `s_layout.nut`・`s_trains.nut` を区画ごとに流す（行頭の `WAY`・`Y`・`XB`・`ZB` を書き換える。夏は `0 40 / 0 110`、雪は `512 40 8 / 512 110 8`）。
3. `s_capture.py`（背景と 1 本ずつのコマ）→ `s_meet.py <straight|hdiag|corner|slope1|slope2>`（すれ違い）。角で 2 本が並ぶ所は `s_pass.py 10`（`s_meet.py corner` は角に着く前に撮り終える）。T 字・十字の枝があると分岐のマスで対向の列車が止まるので、すれ違いは枝の無い線で撮る。
4. `s_joint.py`（`s_joint.nut` の区画。今の線路・壁・架線・基盤との重なり）。
5. `s_measure.py`（直線の車両と絵のレールの位置）、`s_crops.py`・`s_crops2.py`（切り出し）。
6. `s_summary.py`（案 A と B の比較の JPEG）。結果は [見本の記録](../../../../docs/records/2026-12-22_ami-double-track-sample.md)。
