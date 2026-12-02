# 作業ログ: iss の完成品と AMI の比べ 群 1 線路（#447）

（2026-12-02）

## 目的 / 発端

#447（#441 の残り）の群 1 のうち、線路の way と架線。iss の完成品（`../refs/iss/release/pak128/iss_rail_way.pak` ほか）と AMI を、ゲームの中で同じ区画・同じ倍率（`gui.set_zoom(3)`）で並べて撮った。絵・dat は変えない。ラウンドアバウト（#444）とチューブ（#443）はほかの作業者が直しているので比べない。iss は CC BY 4.0（128na）。画像の iss 側はその完成品をゲームで撮ったもの（形と色の参考として載せる）。

方法: `addons/ami/ingame/iss_compare.sh`（区画は `iss_lineup.nut`。`sample.nut` の A・F・C・B・D・E と同じ座標）で、iss と AMI の way を別のゲームに同じ区画で敷いて撮る。`.ai` の層は部品の層で、AMI の完成した絵と重ならない（[iss-ai-source.md](../reference/iss-ai-source.md)）ので、完成品はゲームで見る。ゲームは `addon_check` の写し（ポート 47400〜47403）。`dist/ami.pak` は origin/main（PR #451 のマージ後）から作った。

## 分かったこと（事実）

対: iss 木まくらぎ `iss_wtg_0120_single` ↔ AMI `ami_rail_ballast`、iss コンクリートまくらぎ `iss_wtg_0240_single` ↔ `ami_rail_concrete`、iss フローティングラダー `iss_wtg_0360_ladder_single` ↔ `ami_rail_ladder`、iss スラブ `iss_wtg_0360_slab_single` ↔ `ami_rail_slab`。温暖側の輪と十字（区画 B）を 4 対並べた: [g1_ways_B_temperate.png](../../addons/ami/docs/447_iss_compare/g1_ways_B_temperate.png)（左が iss、右が AMI）。スラブの行き止まり・1 タイル・斜め・輪: [g1_slab_AFC_B_temperate.png](../../addons/ami/docs/447_iss_compare/g1_slab_AFC_B_temperate.png)。架線: [g1_catenary_iss_vs_ami.png](../../addons/ami/docs/447_iss_compare/g1_catenary_iss_vs_ami.png)（左が iss、右が AMI。画像にラベルは無い。撮り方は、既存の `ingame/crossover_wall.sh` を `SETS="ami_cat iss_cat" MODES=main LINES="bf:0" CAPTURE=1` で撮ったもの（組 `bf` = back + front の複線）。iss は way `iss_wtg_0240_back`・`_front` に架線 `iss_ot_new_position_catenary_back`・`_front`、AMI は way `ami_rail_ballast_base_back`・`_front` に `ami_wall_rail_back_catenary`・`_front_catenary` を重ねた組（`crossover_wall.nut` の `iss_cat`・`ami_cat`）。`iss_compare.sh` では撮れない）。

| 見る所 | iss | AMI | 分類 |
|---|---|---|---|
| 道床の幅（目測。画像から測っていない） | 道床がタイルの幅の大半を占める | 細い帯（iss の半分ほどに見える） | 分からない（AMI の道床の幅の根拠は確かめていない） |
| 道床の色 | 木まくらぎは濃い茶の砕石、コンクリート・ラダー・スラブは青みの灰（ゲームで撮った絵から。元の層は `way/rail/brown.png`・`gray.png`） | 4 種とも明るい灰 | 分からない（AMI は 4 種を灰でそろえている可能性。ADR・記録の根拠を確かめる） |
| レールとまくらぎの見え方 | 赤茶のまくらぎが道床の上で目立ち、レールは明るい | まくらぎの色が灰に近く、レールとの差が小さい | 直す候補（見える要素: まくらぎの色）。ただし zoom 3 では差が小さく、zoom 1 は撮っていない。zoom 1 で見分けにくければ直す、そうでなければ「分からない」 |
| カーブの形 | 円弧 | 斜めの直線を折った形（八角形のような角） | 分からない（AMI の斜めのカーブ（`diag_curves`）の決めは確かめていない。意図の可能性） |
| T字・十字の分岐 | 転轍の線が円弧でつながる | 斜めの線の簡素な分岐 | カーブと同じ（分からない） |
| 行き止まり | 車止め（白と黒の標識）つき。道床がタイルの端まで | 小さな車止めつき | 分からない |
| 1 タイルだけの way（区画 F） | 十字の線を描いた道床つきの 1 タイル | 道床のない小さな板だけ | 分からない（AMI の 1 タイルの絵の決めは確かめていない） |
| 架線（複線の基盤の版どうし。単線の比べとは条件が違う） | 白く細い柱と腕、たるんだ線（ちょう架線のたるみ） | 灰色の門型の柱、線は直線 | 分からない（AMI の柱は門型に見える。根拠は確かめていない） |

## 推測・未確認事項

- 「意図して違える」と「分からない」の根拠（ADR・記録の番号）は、この比べでは確かめていない。起票案 2 で埋める（`docs/reference/way-addon.md` と AMI の記録を読む）。
- 壁（`rail_wall`）・橋脚（`rail_pier`・`util_pier*`）・高架・分岐の追加画像は、群 1 では撮っていない。壁と高架は基盤の版と一緒に敷くので `iss_compare.sh` ではまだ撮れない（`sample.nut` の WALLED を iss の way 名に合わせる必要がある）。
- 降雪側（`snow_*`）は撮ったが並べていない（`work/cmp447/`。作業の場所）。
- リニア・チューブ・モノレールは iss の `rail.ai` にあり、AMI の `ami_maglev_*`・`ami_monorail_*` と対応する。`rail` の隠しレイヤーのうち `4-4 marine軌道`・`5-1 マグレブ軌道` は表示のレイヤーで PDF にも出る。チューブの `tube 塗り` 前・奥（隠し）は #443 の領域なので比べていない。マリン軌道は、斜めの形（三角の行き止まり）だけで円弧のカーブのセルが無く、AMI の「リニアはカーブも斜めの直線」と同じ作りに見える（絵では `render` で確かめた）。

## 結果どうしたか

起票の案（ユーザーに聞く前の案。起票はしない）:

1. 題: AMI 線路: まくらぎの色をレールと見分けやすくする（4 種）。受け入れ条件: 区画 B と行き止まりで、まくらぎとレールが遠目（zoom 1）で見分けられる。check:user あり（ゲーム内の見た目）。256 への影響: 値は共通で、128 と 256 のシートの描き直しが要る（`src256` が別に要るかは未確認）。ただし zoom 1 で見分けにくいと確かめてから起票する。
2. 題: AMI 線路: 道床の幅・色・カーブの形・1 タイルの絵の根拠を確かめる調べ（iss との差の確認）。受け入れ条件: ADR・記録で決めた根拠を引く。違いが意図でなければ直す案を足す。check:user なし（調べ）。256 への影響: なし（調べだけ）。
3. 題: iss_compare.sh を、壁・高架・橋脚に広げる（群 1 の残り）。受け入れ条件: 壁・橋脚を iss の名前で敷いて撮れる。check:user なし。256 への影響: なし（道具）。
