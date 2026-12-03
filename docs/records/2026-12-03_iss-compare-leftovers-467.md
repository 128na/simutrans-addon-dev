# 作業ログ: #447 で比べ漏れた物の iss との比べ（#467）

（2026-12-03）

## 目的 / 発端

#447 の記録に載っていないか、撮っていなかった物を、iss の完成品と AMI で比べる（#467。ユーザーが起票を選んだ。判断 176・177）。水路の踏切、`rail_tunnel2`、狭軌・モノレール・リニアのトンネル、降雪側の iss の車庫、橋脚（pier2・3・6、`iss_wte_pier*`）、遷車台、ほかの種類の車庫。絵・dat は変えない。iss は CC BY 4.0（128na）。

方法: `addons/ami/ingame/iss_rest.sh`（区画は `iss_rest.nut`）が、iss の pak と AMI を別のゲームの同じ座標に敷いて撮り、`ingame/iss_side.py` で左右に並べる。`addon_check` の写し（ポート 47400・47401）、`dist/ami.pak` はこのブランチの基点の origin/main から作った。zoom 3。128 だけ。

判断の番号: #447 の起票の案のうち、起票されたのは車庫の工事中の絵（#466）と、この比べ漏れ（#467）だけ。路面の色・トンネルの坑口・行き止まりの柵・高架の壁の高さ・車庫の色・転車台は「今のまま」（判断 176・177。進捗管理から伝えられた内容）。

## 分かったこと（事実）

画像（左が iss、右が AMI。画像にラベルは無い）: [水路の踏切](../../addons/ami/docs/447_iss_compare/rest_crossing_water_temperate.png)（上が線路、左下が道路）・[トンネル](../../addons/ami/docs/447_iss_compare/rest_tunnel_temperate.png)・[車庫](../../addons/ami/docs/447_iss_compare/rest_depot_temperate.png)（モノレール・リニア・狭軌・船）・[降雪側の車庫](../../addons/ami/docs/447_iss_compare/rest_depot_snow.png)・[橋脚](../../addons/ami/docs/447_iss_compare/rest_pier_temperate.png)・[遷車台](../../addons/ami/docs/447_iss_compare/rest_traverser_temperate.png)。

### `rail_tunnel2` と #447 群 2 の訂正

- `rail_tunnel2.ai` の描き出し（参照資料の `iss_ai_layers/rail_tunnel2/all.png`）は、**丸い開口の坑口**の絵で、水路がつながる版と、細い（翼だけの）版を含む。狭軌のトンネルだけの絵ではない。群 2 の記録の「`rail_tunnel2`（狭軌のトンネル）」は誤り。[iss-ai の比べ](2026-12-02_iss-ai-compare.md)の「水路つきと細い版」が、描き出しと合う。
- iss の完成品の `release/pak128/tunnel/rail/tunnel_surface.png` は、同じ丸い開口の坑口が 8 行並ぶ。`iss_tt_0360_ffu` は 0 行目、`iss_tn_0060`（狭軌）は 6 行目、跨座式・懸垂式のモノレールは 4・5 行目を使う（各 `tunnel.dat`）。水路のトンネルの pak の物は見つからない（`tunnel.dat` に `waytype=water` は無い）。
- **群 2 の記録の「線路の坑口 `iss_tt_0360_ffu` は箱で AMI と一致」も誤り**。ゲームで撮ると、iss の線路の坑口は丸い開口と丸みのある屋根で、AMI の箱と違う（[トンネル](../../addons/ami/docs/447_iss_compare/rest_tunnel_temperate.png)の 1 段目）。群 2 で箱と確かめたのは道路の `iss_tr_0120`。

### 比べた結果

| 対象（iss ↔ AMI） | 見えた差 | 分類 | 根拠 |
|---|---|---|---|
| 水路の踏切・線路（`iss_cwt_0050x0120` ↔ `ami_crossing_rail_concrete_canal`） | iss は桁のある暗い床、AMI は細い白い欄干と線路の床 | 意図して違える | `addons/ami/docs/objects/crossing.md` 24〜28 行付近（#117。2026-11-22、ユーザーが推奨案で決めた跳ね橋の作り）。開いた絵だけ撮った |
| 水路の踏切・道路（`iss_cwr_0050x0050` ↔ `ami_crossing_road_general_canal`） | iss は灰色の床と桁、AMI は道路の路面と両側の白い欄干 | 意図して違える | 同じ節の 27 行付近 |
| 水路の踏切・狭軌（`iss_cnt_0050x0060` ↔ なし） | AMI に狭軌と運河の踏切は無い（撮っていない） | 対応なし | `narrow.md` 35 行付近 |
| `rail_tunnel2` の水路つきの版（↔ なし） | iss の完成品の pak に水路のトンネルは見つからず、AMI にも無い | 対応なし | 上の節。細い（翼だけの）版は坑口の部品で、下の各トンネルの行に含む |
| 空港の車庫（`iss_uad_depot` ↔ なし） | AMI に無い（撮っていない） | 対応なし | #447 群 4 の記録 |
| 線路のトンネル（`iss_tt_0360_ffu` ↔ `ami_rail_slab_tunnel`） | iss は丸い開口、AMI は箱 | 分からない（問い 1） | AMI の坑口は blender-poc のトンネル（`rail.md` 263 行付近）。判断 177 の「坑口は今のまま」は高速道路の問いへの答えで、線路に及ぶかは分からない |
| 狭軌のトンネル（`iss_tn_0060` ↔ `ami_narrow_ballast_tunnel`） | 同上 | 分からない（問い 1 に含める） | `narrow.md` 17 行付近: 在来線の坑口と同じ作り |
| 跨座式モノレールのトンネル（`iss_tm_0120_straddle` ↔ `ami_monorail_straddle_tunnel`） | 同上 | 分からない（問い 1 に含める） | 丸くしない理由は見つからない |
| 懸垂式モノレールのトンネル（`iss_tm_0120_suspended` ↔ なし） | iss は丸い坑口に懸垂式の柱と桁が入る | 対応なし | `monorail.md` 35 行付近: 桁の高さが坑口に入らないので作らない。ただし同じ行の「iss も懸垂式専用のトンネルを持たない」は、`iss_tm_0120_suspended`（`tunnel/monorail/tunnel.dat`）があるので誤り（起票案 2） |
| リニアのトンネル（`iss_tg_1200_linear` ↔ `ami_maglev_guideway_tunnel`、`transrapid` ↔ `beam`、`marine` ↔ `tube`） | iss は 3 つとも丸い開口、AMI は 3 つとも箱 | 分からない（問い 1 に含める） | 丸くしない理由は見つからない。対の取り方は見た目の近さ |
| 車庫（モノレール・リニア・狭軌・船。`iss_umd`・`uud`・`und`・`uwd_depot` ↔ `ami_*_depot`） | iss は白い壁とうねのある屋根、AMI は灰の壁と平らな屋根 | 意図して違える | 判断 176（車庫の色は今のまま） |
| 降雪側の車庫 | AMI は屋根が白い車庫が出る。iss は車庫が出ない | 意図して違える（AMI は雪の絵を持つ） | `depot.md` 車庫の節（雪の絵は屋根と笠木を白くした版）。iss が出ない理由は下 |
| 橋脚の単柱（`iss_wsg_pier2` ↔ `ami_pier_rail`） | iss は細い柱、AMI は太い箱型 | 分からない（#447 群 2 の案 2 に含まれ、起票されなかった） | `rail.md` 238 行付近（blender-poc の高架の橋脚と同じ） |
| 橋脚の壁（`iss_wsg_pier3` ↔ なし） | 高架の下がつながった壁になる | 対応なし | AMI に連続した壁の橋脚は無い |
| 橋脚の丸柱（`iss_wsg_pier6` ↔ `ami_pier_rail_gate`） | iss は丸い柱、AMI は角柱と梁 | 意図して違える（柱の形） | `rail.md` 225・239 行付近: 門型の手本は pier5・6、柱は正方形の断面 |
| 道路の橋脚（`ami_pier_road`） | 幅の広い壁状の柱 | 対応なし（iss に道路専用の橋脚は無い） | `road.md` 94 行付近 |
| 高架の橋脚の way（`iss_wte_pier1`〜`3` ↔ なし） | 線路の無い高架の床と脚（箱の脚・細い柱・壁） | 対応なし | AMI には橋脚だけの高架の way が無い（`ami_*_elev_*` は線路つき） |
| 遷車台（`iss_wrg_turntable_traverser` ↔ `ami_rail_turntable`） | iss は橙の桁と黄の縁、AMI は茶の桁と薄い黄の縁。形と並びは近い | 意図して違える | 判断 176（転車台は今のまま） |

橋脚の画像の段の並び: 区画の行は上から `pier2` ↔ `ami_pier_rail`、`pier3` ↔ `ami_pier_rail_gate`、`pier6` ↔ `ami_pier_road` が同じ位置に並ぶ（画像の 1 段目は上の 2 行、2 段目は下の 2 行が写る）。表の「`pier6` ↔ 門型」は、別の行に写った物どうしを見比べた結果。3・4 段目は `iss_wte_pier1`〜`3`（AMI 側は何も敷いていない）。

車庫の画像では、リニアの車庫が画面の端で切れていて、全体は写っていない。

### 降雪側で iss の車庫が出ない理由

`../refs/iss/release/pak128/building/depot/depot.dat` は、`backimage` の向き 2・3 だけ季節の番号が 1（`backimage[2][0][0][0][0][1]`）で、ほかの `backimage`・`frontimage` は 0。本体の makeobj（`simutrans/descriptor/writer/building_writer.cc` の季節の数を調べる所）は、どれかの向きに季節 1 の画像があると建物全体を季節 2 つにし、無い所は空にする。降雪では季節 1 の絵を使う（`obj/gebaeude.cc`）ので、`frontimage` と向き 0・1 の `backimage` が無くなる。今回撮った向き 0・1 の車庫が消えるのは、これで説明できる。向き 2・3 の降雪（群 4 の画像）で背景も見えなかった理由は確かめていない。AMI の問題ではなく、iss の dat の書き方の問題。

## 推測・未確認事項

- 水路の踏切の閉じた絵（船が通るとき）は撮っていない。
- トンネルは東西の向きと、坑口の外だけ。内側と車両は撮っていない。
- `rail_tunnel2.ai` と `rail_tunnel.ai` のどちらが release の坑口の元かは、突き合わせていない（形が `rail_tunnel2` の描き出しと同じに見える、まで）。
- 降雪側は車庫だけを並べた。zoom 1 は撮っていない。
- 空港の車庫は AMI に無い（#447 の記録どおり）。

## 結果どうしたか

「直す」に分ける差は無かった。起票の案（起票はしない）:

1. 題案: 「AMI の線路・狭軌・モノレール・リニアのトンネル: 坑口を iss のような丸い開口にするか」。選んでもらうこと: 今のまま（箱）か、丸い開口にするか（判断 177 が線路などにも及ぶなら起票しない）。受け入れ条件（「直す」を選んだ場合）: 坑口が丸い開口になり、車両と架線・壁が坑口を通る所で欠けない。check:user あり。256 への影響: トンネルの全シートの描き直し。
2. 題案: 「iss のトンネルについての文書の記述を直す」（`monorail.md` の「iss も懸垂式専用のトンネルを持たない」と、`docs/reference/way-addon.md` 168 行の「線路の坑口と同じタイルいっぱいの箱」）。受け入れ条件: `iss_tm_0120_suspended` があることに合わせ、作らない理由（桁の高さ）は残す。`way-addon.md` の「線路の坑口」がどの坑口を指すかを確かめて直す（指す物は未確認）。check:user なし。256 への影響: なし（文書だけ）。

参考（このリポジトリの外）: iss の車庫の dat の季節の番号は、iss の側の直しになる（iss は参照用で、変えない）。
