# 1 マス複線の調べのスクリプト（#1103）

OTRP の車両の寄せ（way の `vehicle_offset`）で、1 マスに 2 本の線路を描けるかを調べたスクリプト。結果は [記録](../../../../docs/records/2026-12-22_ami-double-track-survey.md)。

- 実行する場所は `addons/ami/`。出力は git 管理外の `work/1103/` に書く（スクリプトはこの場所を読み書きするので、ここにある `.nut`・`.py` を `work/1103/` に写して流す）。
- 環境変数 `SIMUTRANS_DIR` に本体のリポジトリの場所を入れる（MCP クライアントを読む）。MCP のポートは 47300（信号の試しは 47301）。
- 順番: `gen_overlay.py`（確認用の色の線の way-object）→ `makeobj pak128 ovl.pak ovl.dat` → ゲームを起動（`EXTRA_PAKS=work/1103/ovl.pak`）→ `build_all.sh`（`layout.nut`・`trains.nut`）→ `capture.py`・`bg.py` → `measure.py`・`diag.py`（画素の測定）→ `jump.py`・`jump_m.py`（角の飛び）→ `diag2.nut`・`diag2.py`・`hd.py`（画面で横向きの斜め）→ `crops.py`・`summary.py`（まとめ画像）。`signal.nut`・`signal_run.py` は信号の条件、`track_pos.py` は列車の位置の記録。
