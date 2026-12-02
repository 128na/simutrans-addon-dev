# 作業ログ: iss の完成品と AMI の比べ 群 1 線路（#447）

（2026-12-02）

## 目的 / 発端

#447（#441 の残り）の群 1 のうち、線路の way と架線。iss の完成品（`../refs/iss/release/pak128/iss_rail_way.pak` ほか）と AMI を、ゲームの中で同じ区画・同じ倍率（`gui.set_zoom(3)`）で並べて撮った。絵・dat は変えない。ラウンドアバウト（#444）とチューブ（#443）はほかの作業者が直しているので比べない。iss は CC BY 4.0（128na）。画像の iss 側はその完成品をゲームで撮ったもの（形と色の参考として載せる）。

方法: `addons/ami/ingame/iss_compare.sh`（区画は `iss_lineup.nut`。`sample.nut` の A・F・C・B・D・E と同じ座標）で、iss と AMI の way を別のゲームに同じ区画で敷いて撮る。`.ai` の層は部品の層で、AMI の完成した絵と重ならない（[iss-ai-source.md](../reference/iss-ai-source.md)）ので、完成品はゲームで見る。ゲームは `addon_check` の写し（ポート 47400〜47403）。`dist/ami.pak` は origin/main（PR #451 のマージ後）から作った。

## 分かったこと（事実）

対: iss 木まくらぎ `iss_wtg_0120_single` ↔ AMI `ami_rail_ballast`、iss コンクリートまくらぎ `iss_wtg_0240_single` ↔ `ami_rail_concrete`、iss フローティングラダー `iss_wtg_0360_ladder_single` ↔ `ami_rail_ladder`、iss スラブ `iss_wtg_0360_slab_single` ↔ `ami_rail_slab`。温暖側の輪と十字（区画 B）を 4 対並べた: [g1_ways_B_temperate.png](../../addons/ami/docs/447_iss_compare/g1_ways_B_temperate.png)（左が iss、右が AMI）。スラブの行き止まり・1 タイル・斜め・輪: [g1_slab_AFC_B_temperate.png](../../addons/ami/docs/447_iss_compare/g1_slab_AFC_B_temperate.png)。架線: [g1_catenary_iss_vs_ami.png](../../addons/ami/docs/447_iss_compare/g1_catenary_iss_vs_ami.png)（iss の `iss_ot_new_position_catenary` と AMI の `ami_wall_rail_*_catenary`。基盤の版の複線）。

| 見る所 | iss | AMI | 分類 |
|---|---|---|---|
| 道床の幅 | タイルの幅の 7 割ほど（道床がほぼタイルいっぱい） | 約 3〜4 割（細い帯） | 分からない（AMI の道床の幅の根拠は確かめていない） |
| 道床の色 | 木まくらぎは濃い茶の砕石、コンクリート・ラダー・スラブは青みの灰（`brown.png`・`gray.png`） | 4 種とも明るい灰 | 分からない（AMI は 4 種を灰でそろえている可能性。ADR・記録の根拠を確かめる） |
| レールとまくらぎの見え方 | 赤茶のまくらぎが道床の上で目立ち、レールは明るい | まくらぎの色が灰に近く、レールとの差が小さい | 直す候補（遠目でレールの方向が分かりにくい。見える要素: まくらぎの色） |
| カーブの形 | 円弧 | 斜めの直線を折った形（八角形のような角） | 意図して違える可能性が高い（AMI の `diag_curves`。way-addon.md の決まりを確かめる） |
| T字・十字の分岐 | 転轍の線が円弧でつながる | 斜めの線の簡素な分岐 | カーブと同じ（意図） |
| 行き止まり | 車止め（白と黒の標識）つき。道床がタイルの端まで | 小さな車止めつき | 分からない |
| 架線 | 白く細い柱と腕、たるんだ線（ちょう架線のたるみ） | 灰色の門型の柱、線は直線 | 意図して違える可能性が高い（根拠は確かめていない。AMI の柱は門型に見える） |

## 推測・未確認事項

- 「意図して違える」と「分からない」の根拠（ADR・記録の番号）は、この比べでは確かめていない。次の起票のときに、`docs/reference/way-addon.md`・ADR 0005・#16・#17 の記録を読んで埋める。
- 壁（`rail_wall`）・橋脚（`rail_pier`・`util_pier*`）・高架・分岐の追加画像は、群 1 では撮っていない。壁と高架は基盤の版と一緒に敷くので `iss_compare.sh` ではまだ撮れない（`sample.nut` の WALLED を iss の way 名に合わせる必要がある）。
- 降雪側（`snow_*`）は撮ったが並べていない（`work/cmp447/`。作業の場所）。
- リニア・チューブ・モノレールは iss の `rail.ai` にあり、AMI の `ami_maglev_*`・`ami_monorail_*` と対応する。`rail` の隠しレイヤーのうち `4-4 marine軌道`・`5-1 マグレブ軌道` は表示のレイヤーで PDF にも出る。チューブの `tube 塗り` 前・奥（隠し）は #443 の領域なので比べていない。マリン軌道は、斜めの形（三角の行き止まり）だけで円弧のカーブのセルが無く、AMI の「リニアはカーブも斜めの直線」と同じ作りに見える（絵では `render` で確かめた）。

## 結果どうしたか

起票の案（ユーザーに聞く前の案。起票はしない）:

1. 題: AMI 線路: まくらぎの色をレールと見分けやすくする（4 種）。受け入れ条件: 区画 B と行き止まりで、まくらぎとレールが遠目（zoom 1）で見分けられる。check:user あり（ゲーム内の見た目）。256 への影響: 色の値だけ。シートの再描画が要る。
2. 題: AMI 線路: 道床の幅と色の根拠を確かめる調べ（iss との差の確認）。受け入れ条件: ADR・記録で決めた根拠を引く。違いが意図でなければ直す案を足す。check:user なし（調べ）。
3. 題: iss_compare.sh を、壁・高架・橋脚に広げる（群 1 の残り）。受け入れ条件: 壁・橋脚を iss の名前で敷いて撮れる。check:user なし。
