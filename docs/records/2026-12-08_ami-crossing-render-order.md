# 256 の全対象を 1 回で描くと踏切が落ちる（#539・#472）

## 目的 / 発端

作りたての作業ツリーで 256 の全対象を `render_parallel.py` で 1 回で流すと踏切が落ちた（#539。#472 は同じ回で描くと 3 枚落ちると記録していた）。#539 では、同じ回で `ami_road_trunk` の PNG の保存が 1 回「Invalid argument」で失敗した。

## 分かったこと（事実）

- 直す前（ec9f607a）の再現（2026-12-08、256 の 281 対象を 1 回で）: 踏切の 8 枚のうち 7 枚が、始めて 2〜4 秒で落ちた。
  - `ami_crossing_road_general`・`_road_trunk`・`_road_expressway`: `[crossing] 道路のシートが無い（先に描く）: …/src256/ami_road_<道路>.png`
  - `ami_crossing_canal_rail`・`_canal_road_local`・`_canal_road_general`・`_canal_road_expressway`: `[canal_crossing] 写すシートが無い（先に描く）: …/src256/ami_canal.png`
  - `ami_crossing_road_local` は通った（下の `src256/ami_road_local.png` だけがコミットされているため）。
- 原因: `render_parallel.py` は渡された順に始めるだけで、`SCALED_TARGETS` は名前順なので、`ami_crossing_*` が `ami_road_*` より先に始まる。128 は `src/` の PNG がコミットされているので落ちないが、描き直し中なら古いシートを写しうる（[way-addon.md](../reference/way-addon.md) の #256 の例）。
- #472 の「3 枚」がどれかは、当時の記録が無く特定できない。上のとおり、落ちる枚数は作業ツリーに残っているシートで変わる。
- 128 の車庫も、床を抜くのに別の対象の `src/` のシートを読む。
- Windows では、ほかのプロセスが mmap で開いているファイルを書き直そうとすると、`OSError 22 Invalid argument` になる（Python で確かめた）。

## 推測・未確認事項

- 「Invalid argument」は、直す前と後の描画では再現しなかった。原因の見当は、`ami_road_trunk` の保存中に、別の対象（道路のトンネルのアイコンなど、中の way のシートを読むもの）が同じ PNG を開いていたことだが、Blender の画像の読み込みが mmap を使うかは確かめていない。トンネルや twin の壁のアイコンの読み込みは、今回の順には入れていない。

## 結果どうしたか

- `tools/blender/render_order.py` を足し、`render_parallel.py` が入口の隣の `render_after.py` の順を守るようにした。先の対象は同じ回に入っているときだけ待ち、失敗したら後の対象は始めずに失敗にする。
- AMI の順は `addons/ami/blender/render_after.py`（踏切 → 道路、水路の踏切 → 運河と道路、128 の車庫 → 床の way）。
- 確かめ: 直した後の 256 の全対象は 1 回で全部通った（並列 4 本、3028 秒）。踏切・道路・運河の 13 対象は、直す前に 2 回に分けて描いた出力と一致した（`src256/` の 26 ファイルはバイト、`work256/` の 1222 ファイルは画素）。128 の全 281 対象（並列 4 本、2831 秒）と `icons.py`（全部）の後、`src/` はコミット済みとバイトで同じ。
