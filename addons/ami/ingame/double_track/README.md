# 1 マス複線の調べのスクリプト（#1103）

OTRP の車両の寄せ（way の `vehicle_offset`）で 1 マスに 2 本の線路を描く `ami_rail_ballast_double` の、敷いて撮る道具と信号の確かめ。調べの結果は [記録](../../../../docs/records/2026-12-22_ami-double-track-survey.md)。値ごとの比べ（0・8・10・13）に使った調べの段の道具は消した（#1158。要るときは git の履歴の `9c1e7270` から取り出す。流す順番もその版のこの README にある）。

- 実行する場所は `addons/ami/`。出力は git 管理外の `work/1103/` に書く。ここにある `.nut`・`.py` は `work/1103/` に写して使う。`s_measure.py` は撮った絵を相対の場所で読むので `work/1103/` で流す。ほかは `addons/ami/` から流す。
- 環境変数 `SIMUTRANS_DIR` に本体のリポジトリの場所を入れる（MCP クライアントを読む）。MCP のポートは 47300（信号の試しは 47301）。
- `signal.nut`・`signal_run.py` は信号の条件の確かめ。`measure.py` は `s_measure.py` が読む画素の測定の関数。

## 見本の段と本番の確かめ（`s_*`）

値 13 の 1 マス複線（`ami_rail_ballast_double`）を敷いて撮るスクリプト。流し方は上と同じで、`work/1103/` に写して流す。見本の段の結果（案 A・B の違い）は [見本の記録](../../../../docs/records/2026-12-22_ami-double-track-sample.md) にある（案 B の物はもう無い）。

1. `python -X utf8 pack/build.py` で pak を作り、ゲームを起動する。
2. `s_layout.nut`・`s_trains.nut` を区画ごとに流す（行頭の `WAY`・`Y`・`XB`・`ZB` を書き換える。夏は `0 40`、雪は `512 40 8`）。
3. `s_capture.py`（背景と 1 本ずつのコマ）→ `s_meet.py <straight|hdiag|corner|slope1|slope2>`（すれ違い）。角で 2 本が並ぶ所は `s_pass.py 10`（`s_meet.py corner` は角に着く前に撮り終える）。T 字・十字の枝があると分岐のマスで対向の列車が止まるので、すれ違いは枝の無い線で撮る。
4. `s_joint.py`（`s_joint.nut` の区画。今の線路・壁・架線・基盤との重なり）。
5. `s_measure.py`（直線の車両と絵のレールの位置）。
6. `s_drive_side.nut`（通行の左右と保存の確かめ。下）。

## 通行の左右と、保存して開き直したときの寄せ

通行の向きは地図の保存データの設定で、動いているゲームからは変えられない。右側通行の地図は次のように作る。

1. 検証用の写しの `config/simuconf.tab` に `saveformat = xml` を足して起動する（検証用のフォルダには書かない）。`ingame/game.sh` の写しでは、`pak128/config/simuconf.tab` にも足し、`NO_SETTINGS=1` で起動しないと XML にならなかった（足した 2 つの写しは `EXTRA_PAKS="<手元の写し>=../../config/simuconf.tab <手元の写し>=../../pak128/config/simuconf.tab"` で上書きできる。OTRP v64、2026-12-28、#1675）。保存したファイルは bzip2 で包まれる。
2. 寄せ +13 の線（y=40）と -13 の線（y=48）を x=20〜40 に敷き、`world.save_game(名前)` で保存する。
3. 保存した XML の設定で、経済の係数（`<i16>`・`<i32>` の 10 組）の直後の `<bool>` が左側通行の値。`true` を `false` に書き換えた写しを作る。
4. その写しを `-load` して `s_drive_side.nut` を流す。先頭に `left=false` と出る。寄せが残っていれば、列車は 2 本の線路に分かれて走る。線路の情報窓にも値が出る。

## 線路の自動選択の比べ（`s_weg_search.*`）

線路の無い所に橋や `way=` の無いトンネルを架けると、本体が線路を自動で選ぶ（AMI のトンネルは `way=` があるので選ばない）。`ami_rail_ballast_double` を入れる前と後で選ばれる線路を比べる。`addons/ami/` で流す。

1. 上の 1 と同じく `saveformat = xml` で起動し、保存した XML を `work/1103/weg/base.xml` に置く。
2. `python -X utf8 ingame/double_track/s_weg_search.py drop dist/ami.pak work/1103/weg/before.pak` で「前」の pak を作る。`... s_weg_search.py year work/1103/weg/base.xml work/1103/weg/y1915.sve 1915` で年を入れた地図を作る（年 0 は時代の設定が無効）。
3. `PAK` を `before.pak` と `dist/ami.pak` で替えて、`ingame/game.sh` を `SAVE_FILE=work/1103/weg/y1915.sve NUT=ingame/double_track/s_weg_search.nut` で 2 回流し、出力を比べる。`COPY_DIRS="config font themes text script music pak128"` で、検証用のフォルダのほかのアドオンを外す。`game.sh` には `GAME_DIR`・`PORT` を渡し、1 回ごとに `STOP` で止める。
