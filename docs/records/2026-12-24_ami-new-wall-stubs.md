# 新描画位置の線路の壁の、分岐の角の暗い縦線と欠片を消す（#1259）

（2026-12-24）

## 目的 / 発端

#1254 の見比べで、新描画位置の線路の壁の T 字・十字に、壁から離れた 1px の暗い縦線と、奥の壁の上の明るい 3〜4px の欠片が出た。旧描画位置は [#1006](2026-12-20_ami-old-wall-stubs.md) で直してあった。
#1259 は、壁のシート 8 枚が今の描画コードの出力と違うという #1248 の作業中の報告からも起票されていた。

## 分かったこと（事実）

- 8 枚の食い違いは無かった。壁を書く 20 対象を描き直すと 8 枚が違うが、違うセルは `icon_cells.txt` に載るアイコン・カーソルのセルだけで、`blender/icons.py` を流すと 8 枚とも一致した（main 4641b6ff）。
- 新描画位置にも `wall_stubs_min` を 0.5 で指定するだけだと、`pack/build.py` が「継ぎ足した絵がおかしい（`ami_wall_rail_front_catenary` の 26〜29 番が空）」で止まった。0.35・0.2 でも同じ。
- 原因は、短い壁を削ると部品の範囲の中心がずれ、手前と奥の分け方（`near_camera`）が入れ替わること。削る前の中心で分けると止まらない。
- 0.5 では暗い縦線は消えるが、十字・T 字の角をつなぐ壁の両端の出っ張り（笠木の上の明るい欠片と裾の暗い足）は残った。隣の腕の直線の壁の切れ（長さ 0.71）が、角をつなぐ壁の端に重なっていた。新描画位置だけ閾値を 0.75 に上げると、旧描画位置と同じ平らな形になった。`ami_rail_ballast_base_single` の分岐のセルで数えた切れの長さは、消える側が最大 0.71、残る側が最小 2.54。
- 直した後に変わったのは、壁の 8 枚の T 字・十字（分岐を固定した版を含む）のセル。旧描画位置のシートは変わらない。
- 全 420 対象を描き直して `blender/icons.py` まで流すと、コミットした絵との差は無かった（main a4f47ebd を含むブランチで。2026-12-24）。

## 推測・未確認事項

- 同じ見本で撮ったのは、バラストとコンクリート道床（夏・雪・昼・夜、壁だけと架線つき）。高架・橋は壁の way-object が同じ絵なので撮っていない。
  - 引いた: `tools/blender/sheetlib/sheetlib.py:522`（`write_walls` が偽の高架・橋は、壁を地上と同じ way-object で重ねる）

## 確かめに使ったコマンド

`addons/ami` で。

```bash
python -X utf8 ../../tools/blender/render_parallel.py <壁を書く 20 対象>
blender -b --factory-startup --python-exit-code 1 --python blender/icons.py
python -X utf8 pack/build.py
GAME_DIR=<検証用のフォルダ> BASE_PORT=47500 TRACK=ami_rail_ballast PAK=<前か後の pak> SPOTS="S_B:3:37 SE_B:3:187" DAYNIGHT_LEVEL=4 bash ingame/sample_parallel.sh
```

## 結果どうしたか

`render.py` で新描画位置の線路の壁にも `wall_stubs_min`（0.75。旧描画位置は 0.5 のまま）を指定し、描き分けに `wall_stubs_keep_side` を足した。前後の画面は [バラスト](../../addons/ami/docs/1259_rail_wall_stubs/ballast_junction.png)・[コンクリート道床の架線つき](../../addons/ami/docs/1259_rail_wall_stubs/slab_catenary_junction.png)・[出っ張りと T 字の拡大](../../addons/ami/docs/1259_rail_wall_stubs/fragment_and_tee.png)。
