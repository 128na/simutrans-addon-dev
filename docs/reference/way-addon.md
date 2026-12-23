# way アドオンの知見（本体の描き方・dat の決まり・手本の作り）

線路・道路・側壁・高架・橋・トンネルなどの way 系アドオンを作って分かった「決まり」をまとめる。
本体（Simutrans）と手本（pak128 標準・SIS・iss）の作りを、ソース・画像・ゲームで確かめたもので、このリポジトリのコードを読んでも分からない。

- 作業の手順は書かない。手順はスキル（[way-addon-build](../../.claude/skills/way-addon-build/SKILL.md)・[way-calibration](../../.claude/skills/way-calibration/SKILL.md)・[refine-rounds](../../.claude/skills/refine-rounds/SKILL.md)）にある
- 調べた経緯は書かない。経緯は `docs/records/` と各アドオンの README にある
- 各項目に「どこで確かめたか」と、数値には測った日付を書く。新しい手本・新しい本体では測り直す

## どの文書を読むか

まずこの文書（どの way でも要る決まり）を読み、することに応じて次を足す。章の番号は通し番号で、分けた章は下の見出しに行き先がある。

| すること | 読む文書 |
|---|---|
| way の絵を作る・`.dat` を書く・手本を引く（どの way でも） | この文書の 1〜7 章。5 章は物の種類ごとの小見出しから引く |
| way-object（壁・架線など）を重ねる | この文書の 10 章 |
| 分岐（switch・ex）の絵を作る・直す | [way-switch-images.md](way-switch-images.md)（9 章） |
| 部品の大きさ、描き込みの量、線の太さを決める | [way-detail-measures.md](way-detail-measures.md)（11・12・14 章） |
| 道路の信号機を作る・直す | [traffic-light.md](traffic-light.md)（13 章） |
| Blender で描く、ゲームを起動して敷く・撮る、画像を読んで判定する、pak の大きさを変えるときに dat の数値を合わせる（8.2.5） | [render-tools-quirks.md](render-tools-quirks.md)（8 章） |

## 1. 手本の置き場所

作るものごとに何を見るかは [refs-index.md](refs-index.md) で引く。

| 手本 | 場所（このリポジトリの隣） | 中身 |
|---|---|---|
| pak128 標準 | `../refs/pak128/` | ソース（dat と画像）。例: `infrastructure/rail_tracks/rail_100_tracks.png` |
| iss のソース | `../refs/iss/src/` | dat と画像の層（`way/` など） |
| iss のビルド済み pak | `../refs/iss/release/pak128/` | まとめた pak（`iss_*.pak`）と、種類別のフォルダ（`way/`・`bridge/`・`tunnel/` など）。git 管理外で、手元にだけある |
| SIS | `../refs/sis/` | pak・dat・元絵・`.blend`。流用はできない（CC BY-NC-SA 4.0）。つなぎ目はゲームでつないで撮って比べる |
| 本体のソース | `../simutrans/` | `descriptor/`・`bauer/`・`script/api/` |

## 2. 本体の描き方と持ち分（どの画素をそのタイルが描くか）

本体は地面を先にまとめて描き、物を奥から描く。カメラは南東にある。

- **平らな部分**: 持ち分は地面の菱形。奥のタイルが手前へはみ出した絵は、手前の平らな地面が先に描かれるので、約 1 行（＋半行）までしか残らない。
  持ち分を 2 行以上ずらすと、継ぎ目に草の線が出る。坂のタイルは地面を後から描き直すので、奥からのはみ出しを消す
- **地面の菱形いっぱいに舗装を敷く建物**: 輪郭の半透明の画素を捨てて組むと（下の「高さのある部品」と同じ扱い。`sheetlib` の `_depot_render_layer`）、手前の 2 辺に沿って 1 画素おきに地面の草が見える（pak128 で 1 マス約 68 画素）。菱形の中で透明なまま残る画素を舗装の色で埋める（`sheetlib/viaduct.py` の `_fill_edge`。OTRPv64 のゲームで確認、2026-12-23、#1183）。pak256 で同じ組み方をするときにも当てはまると見ている（pak256 では確かめていない）
- **高さのある部品**（壁・躯体）: 持ち分の全体を上へ広げる。奥のタイルの絵の上に出る（建物と同じ）。
  タイルの境の切り口の面は取る（残すと暗い縦線になる）。輪郭の半透明の画素は捨てる（黒い点線になる）。
  取った口からは壁の中（影で暗い）が見え、隣のタイルの壁が後から描かれないと残る。斜めのタイルの手前の絵は隣の行き止まりの奥の壁の絵より後に描かれ（セルを 1 枚ずつ重ねて切り分けた経験則。本体のソースの描画順とは突き合わせていない）、
  画面で縦向きの斜めの壁の口が 1px の暗い縦線で見えた。その壁だけ裏面を描かずに描く（口が透明になる）。端の壁と画面で横向きの斜めの壁は、
  口から見える暗い色が切り口の面の代わりになっているので変えない（`sheetlib` の `cull_diag_wall_ends`。[記録](../records/2026-11-21_ami-wall-diag-end-seam.md)、2026-11-21）
  壁を way の絵に焼き込む版（AMI の超電導・チューブ式）のカーブを画面で縦向きの斜めの形にすると、隣の直線・行き止まりのセルの壁の端の切り口は
  そのカーブのセルでは隠れない（壁を真横から見る）。西の隣の分は、`sw` のカーブのセルに壁を少し延ばして覆える（`curve_end_stubs`。
  延長が長いと先の切り口が外の縁にはみ出す。AMI のリニアは 0.2 で、0.3 以上は 256 で暗い列が出た）。
  斜めのセルに同じ延長を足すと斜めの並びの中に壁の欠片が出るので、直線 → 斜めの並びの継ぎ目の筋は直線のセルを変えない限り消えない
  （シートのセルを重ねて数えた。ゲームの画面とも合った。2026-12-01、#418）
- **坂の下・床の下が見える絵**: 平地に立つ坂（橋の Ramp）は坂の面から地面まで、坂から始まる橋（Start）は地面を下げた形、高架は床から既定の高さ（pak128 は 2 段）下の地面まで（5 章の表）
- **坂の面より下を描かない絵**: トンネルの坑口は坂の面だけ（と躯体の高さだけ上）。way や坑口の絵は地面の上に重なるので、
  隣の丘に隠れるはずの面（坑口の高い側の辺の下）まで持ち分に入れると、丘の上にはみ出して見える
- **隣の way とつながる絵**（坑口・橋の端など）: 持ち分の手前の 2 辺は線路と同じ量だけ広げ、つながる部分（床・基盤）は
  隣と同じ基準面に乗せて、タイルの辺まで伸ばす。どれか 1 つ欠けると辺に 1 画素おきのすき間が出る
  - **線路の坑口は、つながる way がはみ出さない作りでも手前の辺を 1 行はみ出させる**（道路の坑口は `spill` 0 のまま）（#649、2026-12-11、pak128）。旧描画位置の線路の way は `spill=0` だが、
    坑口も 0 にすると覆いの手前の辺が欠けて、丘の側面との境に斜めの線が見えた。基準面を動かさない（`FLAT`）床は口の下辺の 1 行にも届かず地面が見えたので、
    下げた床を足す（`sheetlib` の `floor_skirt`。AMI は `render.py` の `_tunnel_profile` で坑口だけの描き分けにする）
- **タイルの辺の半透明と模様の周期**（2026-12-03、#506）: 辺に半透明の画素（アルファ 8〜254）が残ると、下の地面が混ざる
  （[pak の画像の色と透過](pak-image-color.md) の 2 章）。透ける必要の無い絵は、全画素を不透明か透明にする（同 5 章）。
  路面などの模様は、周期をタイルの 1 辺にすると辺でつながる（`sheetlib` の `core.py` の `tiled_concrete_material`）
- **直線と斜めの境**（2026-12-03、#517。AMI の `v2lab`（試しの道具。削除した。この章で引く `v2lab` のファイルは 34189c81 の時点にある）、OTRPv64、`pak256poc`）: 直線につながる曲がりのタイルは、反対向きの曲がりが続けば
  斜め（`diagonal[...]`）の絵になる（`boden/wege/weg.cc` の `calc_diagonal`）。直線の隣はもう斜めの絵なので、曲がりの絵で幅を変えてつなぐことはできない。
  斜めの道床とまくらぎの幅を 1/√2 にしても（レールは実寸）、道床を地面より下に描くと、境の角に小さな草の楔と出っ張りが残る。
  地面の高さの菱形で切るためと見ている。形を地面の高さまで持ち上げて描き、境の 1 か所（斜め `ne` と東西）のセルを画像の上で重ねると、
  透ける画素が 6 から 0 になった（ゲームには敷いていない。[記録](../records/2026-12-03_ami-v2-diagonal.md)）
- **直線と斜めの境でレールをつなぐ**（2026-12-04、#517。AMI の `v2lab`、pak256 の大きさ。画素の比べと、OTRPv64・`pak256poc` のゲーム）:
  斜めの軌間も 1/√2 にし、レールを画面で 1px の平らな帯にすると、境 8 通りで 2 本が続く。軌間が実寸のままだと段が残る。
  斜めの絵は向きごとに 1 枚で、隣が直線か斜めかでは替わらない（斜めにするかは隣を見て決まる）ので、境の側の端だけを直す絵は出せない（斜めの端を寄せると、斜めの並びが波打つ）。
  レールを全部の層にも描くと隣の画素へにじむので、細い部品の層だけで描いた（[記録](../records/2026-12-04_ami-v2-ground-level-rails.md)）
- **分岐と近い斜めをスクリプトで確かめる**（2026-12-04、#517。AMI の `v2lab`、OTRPv64、`pak256poc`。`addons/ami/v2lab/straight.nut`。v2lab は削除した（34189c81 の時点））:
  近い斜めは、`command_x.build_way` の `straight=true` で敷くと分け合うタイルに 2 本の way が入り、`false` で敷くと十字 1 本の way になって `close1`・`close2` の絵が出る。
  線路の十字の固定（`tool_set_switch_image`）は、値 1 が `nsew2`、値 2 が `nsew1` の番号の絵になった。自動の切り替えは、`nse` の枝の隣が北へ曲がると `nse2`、南へ曲がると `nse1`。
  近い斜めの絵を持つ way は、両隣が分岐の角のタイルにも斜めの絵を使う（`weg.cc` の `check_diagonal`）
- **256 の坂の way を地面の形で切ったら、継ぎ目に地面の画素が出た**（2026-12-04、#517。AMI の `v2lab`、OTRPv64、`pak256poc`、温暖と降雪）:
  坂のセルを地面の四隅を結んだ形で切ると、坂と下の平地の継ぎ目に、4 列おきに地面の画素が出た。温暖の 1 段と 2 段の丘で数えると、広げないとき 20、持ち分を上下に 1px 広げて 10、2px で 0（降雪は 2px で 0 だけを確かめた。数え方は撮った画面の線路の内側の地面色の画素で、道具は残していない）（`addons/ami/v2lab/post.py` の `own_mask`。v2lab は削除した（34189c81 の時点））
- **1 タイルだけの way を敷く**（2026-12-03、#517。OTRPv64、`pak256poc`）: `command_x.build_way` に始点と終点の同じマスを渡すと、どこともつながらない
  1 タイル（`image[-]` の絵）が敷ける。
- **手前/奥**: 東西の線路は北が奥、南北の線路は西が奥。斜めは東寄りが手前。T字は、まっすぐ通る線路に対して決める。
  本体の部品の頂点からは測らない（頂点の多い部品を足すと入れ替わる）。経路が 1 本なら中心線の中心、複数ならタイルの中心から、壁の範囲の中心を測る。行き止まりの端の壁は線路の外へ向く向きで決める。帯の道路の側壁（AMI #1089）は、部品に付けた印 `near_side` で決める（帯はタイルの中心から寄るので、中心から測ると逆になる。`sheetlib` の `mark_strip_walls`）（`sheetlib` の `near_frame`・`near_camera`。[記録](../records/2026-11-19_near-camera-path-centre.md)、2026-11-19）
- **斜めのタイルの並びと、画面で縦向きの斜めの継ぎ目**（2026-11-24、#217）: 斜めの way（`diagonal[...]` の 1 枚の絵）は、曲がりのタイルが交互に並んで 1 本の斜めになる。
  地面の菱形は幅 128・高さ 64 で、`ami_canal_scenic` を `(x,y)=(0,0)` から `(4,4)` へ `command_x.build_way` で敷くと（AMI の `ingame/canal_diag_probe.nut`（#680 で外した）、`OTRPv64`、`flat_512_left_v64`、2026-11-24。景観の運河は今は斜めの絵を持たないので、並びを見るときは pak128 の `canal_020` などに替える。`get_dirs` の値は絵に関係しない）、通った 9 タイルの `get_dirs()` は
  `(0,0)=2`（行き止まり）・`(1,0)=12`・`(1,1)=3`・`(2,1)=12`・`(2,2)=3`・`(3,2)=12`・`(3,3)=3`・`(4,3)=12`・`(4,4)=1`（行き止まり）。
  12（南＋西）が `diagonal[sw]`、3（北＋東）が `diagonal[ne]` の絵で、タイルの画面の位置は `((x−y)·64, (x+y)·32)` なので、
  画面で縦向きの斜めは `sw` のタイルが右の列（間隔 64 行）、`ne` のタイルが左の列（`sw` から 32 行ずれ、間隔 64 行）に交互に並ぶ。
  `sw` の絵は地面の菱形の左半分（頂点が左）、`ne` は右半分（頂点が右）で、2 枚の三角が互いの縦の辺をはさんで 1 本の縦の帯になる（別のタイルの三角がすき間を埋める）。
  同じ向きのタイルは 64 行ごとに並ぶので、壁の高さ・水面の深さで三角を下へ広げると（景観の運河は 13px）、縦の辺は 64 行より長くなり、1 つ下のタイルの三角と重なる。
  `diagonal[close1]`・`[close2]` は 2 本の斜めを 1 枚に描いた絵（`close1` は `nw` と `se` の 2 つの帯、`close2` は `ne` と `sw` の 2 つの帯）。
  **壁を持つ部品は、画面で縦向きの斜めで 2 つの問題が出る**（景観の運河、2026-11-24）: (1) 壁が画面の縦の線になって内側の面が見えず、直線の壁（面が見える）とのつなぎ目で壁・笠石の見え方が連続しない。(2) 隣のタイルの壁が落とす影が自分のセルの水面にも掛かるので、壁を自分のタイルの内側だけで切ると、影の縦の範囲が組のセルでずれ、64 行ごとに明るい楔（横線）が出る（壁を長く取ると楔は消えたが、(1) は残った）。
  iss の運河（`../refs/iss/src/way/water/canal.dat`）は `diagonal` を持たず、`image[sw]` などを L 字のカーブのセル（行 2 の列 5〜8）にして、斜めを L 字のジグザグにしている。AMI の景観の運河もこれに合わせた（`ami_dat.py` の `NO_DIAG`。壁・水面が直線と同じ作りなので連続する）
  iss の運河の行き止まりのセル（`canal.dat` が指す `canal_kt` は、同じフォルダの `canal.png` を読んだ。行 0 の列 5〜8）は、閉じた側に平らな蓋（笠石と同じ明るい面）をかぶせ、水が蓋の下へ消える暗渠になっている（2026-11-24 に絵を読んだ）。AMI の景観の運河は、タイルの半分を蓋にすると広すぎたため（ユーザーの指摘）、辺に、笠石・護岸（辺から 0.35）より 0.1 広い（辺から 0.45）まぐさを付けて、その下に暗い口を描く作りにした（だまし絵）
  （壁を長く取って影をそろえる直し（c17394e）は、(1) が残るので #217 で取り下げた）。
- **高架の way と地上の way のつながり**（2026-11-27、#375。OTRPv64、`flat_512_left_v64`、pak128 の `Schwebebahn_p_ground`＋`Suspended_Monorail_Track` と AMI の跨座式で、スクリプトで敷設。車両は走らせていない）: 高架の way（`system_type=1`）は、置いた所の地面の高さ + `way_height_clearance` に置かれ、地面が坂ならそのタイルの高架も坂になる（本体 `way_builder_t::build_elevated`）。地面の頂点を上げた台地・丘（`grid_raise`）へは、手前の坂で高架も持ち上がるのでつながらない。高架の端の下を平らなままにして、隣のタイルを 1 つずつ持ち上げた段差（垂直の壁。`command_x.set_slope` の `all_up_slope` を 2 回）の台地の地面の way は、高架の端へ敷くと向きがつながる。高架の上から下り坂で始まる橋でもつながる
- **高さのある way の隣どうしの描き方**（2026-11-27、#375。跨座式モノレール。OTRPv64 のゲームで確認）: 地面より高い部品を、持ち分（地面の菱形）で切る層に置くと、奥のタイルは手前の隣の分まで絵を延ばして描くことになる。隣の絵の形（向き）が違うと、延ばした分が外へ出るか、段ができる（直角の曲がりの角、曲がりが続く所、T 字・十字の隣、斜めの走りの端）。曲がりの絵の形を変えても、隣の組み合わせの全部は合わない。高さのある部品（`Part` の `tall`）にして `rise` で持ち分を上へ広げ、タイルの辺で切れば（余白は `track_sheet` の `tall_pad`。跨座式は 0.05）、各タイルが自分の分だけを描くので合う。斜めの部分の幅は、辺で直線と同じ断面になる 1/√2（`Part.width` が `"bed"`）にする。地面に敷く way（レールの高さ）では出ない
- **予想図との差が 0 px** であっても、分かるのは「各タイルが持ち分どおりに描かれている」ことだけ。絵どうしが段差なくつながっているかは別に見る

## 3. 手本の作り（2026-11 時点）

- **SIS・pak128 標準の道路**: 菱形を地面より 1px 下にずらして描き、自分の上の 1 行は奥のタイルのはみ出しで埋める。
  合わせるときは、絵と持ち分を一緒に 1px 下げ、手前の縁を半行広げる
- **線路の新描画位置**（今の pak128・iss）: 下がっているのはレールだけで、道床は地面の位置にある。斜めの絵はタイルの中心に描かれている。
  道床まで下げると、画面で縦向きの斜め（sw・ne）との角に段が出る。道床は地面の位置を基準にし、レールとまくらぎを下げる（横向きの斜めは半分）。
  ただし道床をまったく下げないと、レールが道床の下寄りに見える。blender-poc では道床も 2px 下げて、Rail_100 と同じく道床の中心がレールより約 1px 下になるようにした
- **SIS の新幹線の線路は旧描画位置**（2026-11-22、#26）: レールは地面の位置にある。基準面を動かさず（`datums=R.FLAT`）、持ち分を手前へはみ出させない（`spill=0`）で描いた AMI の旧版（`ami_rail_<種類>_old`）は、SIS（`SIS_ST_TGbl_E01-999B`）と東西・南北の直線・斜めでレールが段なくつながった（`seam_judge.py`、継ぎ目の草 0px。斜めは 2 か所のうち 1 か所の値で、もう 1 か所は 2026-12-17 の判定で草 10px の NG だったが、判定の窓が SIS の土台の角の外まで広がった誤りで、直して草 0px（[記録](../records/2026-12-17_ami-diagonal-seam-ng.md)）。曲がりの継ぎ目の判定は SIS 同士でも NG になった例がある（[記録](../records/2026-11-22_ami-old-slope-seam-baseline.md)）。#783）。新描画位置の版は、同じ継ぎ目でレールが数 px 下にずれて見えた。壁・架線は基準面 `bed`（新は 2px 下）に合わせて描かれるので、旧の基盤・高架には旧用の壁・架線・橋脚が要る（[記録](../records/2026-11-22_ami-old-draw-position-seam.md)。`addons/ami/ingame/seam_slope_check.sh`・`old_seam.sh`）
- **「Rail_100 は道床ごと 4px 下」ではない**（思い込みが外れた例）。重心は道床の幅や陰で 1〜2px 動くので、レールの位置は明るさの断面で比べる
- **描画位置**（ユーザーの言葉、2026-12-04。pak128 の大きさの PNG の画素の話で、3D の寸法にするには換算が要る）:
  - 「新描画位置の線路は旧描画位置の線路を4px下げたもの」
  - 「新描画位置の架線は旧描画位置の架線を4px下げたもの」
  - 「新旧pak128のトラム軌道の位置は新描画位置と同じ」
  - 「pak128Japanの線路は新描画位置の線路と同じ」
  - 「pak128Japanの架線は旧描画位置の架線と同じ」
- 上の「Rail_100 は道床ごと 4px 下ではない」は道床の位置の話、上の言葉の「4px 下げた」は線路の描画位置の話として分けて読む（道床が一緒に下がるかは、上の言葉からは分からない）。
- **描画位置を画素で確かめた分**（2026-12-04、#517。東西の直線のセルで、辺の中点を結ぶ地面の中心線からのレールの行を読んだ。画像だけで、ゲームではない）:

  | 絵（`../refs/`） | レールの行（128 の px。上が負） | 2 本の真ん中 |
  |---|---|---|
  | pak128 `rail_100_tracks.png`、pak128 `tram_track_050_a.png`、pak128.japan 112 の `senro090.png`、iss の `standard_wood.png`＋`standard_fix.png` | 頭の光が −3 と +3 | 0（地面の中心線） |
  | SIS の `SIS_Bullet_Track_G_Ballast_E01-999_B.png` | レールの色が −6〜−5 と 0〜+1（その上の行が少し明るい） | 地面より約 3px 上 |

  新描画位置の線路・pak128 のトラム軌道・pak128.japan の線路が同じ位置なのは、上の言葉と合う。旧（SIS）との差は読み方で約 3px で、4px との 1px の差は詰めていない。架線の位置、ほかの速さや向きのセルは未確認。
- 軌間は絵によって違う。上の 128 の絵はレールの間が 6px（pak256 の大きさのタイル 26.4m に直すと約 2.5m）で、pak256 の `rail.md` の 1.5m（AMI の `v2lab`。削除した。34189c81 の時点）より広い。高さは合っても、pak128 の作りのトラム軌道と v2 を並べるとレールの位置は合わない。
- **斜めの幅**: 道床・車道・白線は、経路からの距離を直線の 1/√2 にすると、タイルの辺で直線と同じ点を通る
- **Rail_100 が手前の継ぎ目**（2026-11-13）: Rail_100 の道床は奥の辺の近くで上の数行が欠けていて、奥のタイルのはみ出しで埋める作りらしい。
  持ち分を菱形どおりに切った線路が奥に来ると、帯の上側に草の線（15〜28px）が出る。奥側の持ち分を手前の 2 辺へ 1 行と半行はみ出させると埋まる。
  相手の作りに合わせてはみ出しを足すと、他の相手（SIS・道路）との継ぎ目も変わりうる
- **Rail_100 は `ImageUp2` を持たない**。急坂には 1 段の坂の絵が出る
- **pak128 標準の線路のカーブは斜めの絵**（2026-11-17、`../refs/pak128/infrastructure/rail_tracks/rail_100_tracks.dat`）: `Image[NE]` などが `Diagonal[NE]` と同じセルを指す。T字は直線と、枝の 2 辺をつなぐ斜めの直線 2 本、十字は直線 2 本と斜め 4 本で、間の道床は埋まっている。分岐の絵（`NSE1` など）は直線と斜め 1 本
- **坑口の形**（pak128）: タイル全体の箱で、屋根は丘の上面。奥の絵（`backimage`）に坑口の全体を描き、手前の絵（`frontimage`）は車両に覆いかぶさる所だけにする（車両より奥の柱・壁を手前の絵に入れると車両が削れる。iss の `../refs/iss/src/tunnel/` と同じ分け方。#546、2026-12-08。AMI の検査は `addons/ami/checks/check_tunnel.py`）
- **iss の跨座式モノレール**（2026-11-22、`../refs/iss/src/way/monorail/straddle.dat` と配布物の `straddle_g.png`・`straddle_e_<版>.png`）: 地上の版は桁だけで、幅は約 0.85、上面は地面から約 0.7（画面の帯 11px）、下面は地面。高架の版は桁がタイルを出入りする辺ごとに、その辺の角に柱を立てて辺の中点の桁の下へ腕を渡す。front は南・東の側、back は北・西の側、center は両側。カーブは斜めの絵、近い斜めのキーと雪の絵は無い。pak128.japan の跨座式の車両は車体の下端が地面の高さに描かれ、裾が桁を隠す（ゲームで確認。[AMI のモノレールの作り](../../addons/ami/docs/objects/monorail.md) の「跨座式モノレールの作り」）

## 4. 厚みのある絵を画面で下げるときの坂（2026-11-13）

形を手前へ動かして下げると、坂では動いた先の高さが変わり、同じ量でも画面の下げ幅が変わる（手前上がりの急坂で 0.5 倍、手前下がりの急坂で 1.5 倍）。

- レールと道床で動かし方を変えると、坂の向きでレールが道床の片側に寄り、急坂でまくらぎが道床に埋もれる
- どの部品も坂を当てる前に動かす。下げ幅は「地面の上での位置のずれ」（平地と同じ量を動かす。辺で隣と同じ点を通る）と
  「形の高さ・基準位置を打ち消す分」（坂の傾きで割り戻して、画面でちょうどその px）に分ける
- 全部を割り戻すと、急坂と平らなタイルの継ぎ目で道床の縁に 1px の段が出た
- 坂の向きで帯の高さが変わる（急坂の奥側は平地の半分）。px の値は同じ向きの坂どうしか、平地との差で比べる

## 5. dat と本体の決まり

### way の絵と dat のキー

| こと | 決まり | 確かめた場所 |
|---|---|---|
| way の手前の絵 | `frontimage`・`frontimageup`・`frontimageup2`・`frontdiagonal` | `descriptor/writer/way_writer.cc` |
| 雪の絵 | 同じキーの `[1]` | 同上 |
| way の坂の番号 | `imageup[12]` 北が高い・`[3]` 南・`[6]` 東・`[9]` 西 | ゲームで確認 |
| アイコンの無い道具 | `icon` の無い way・way-object は道具が作られない（way は、橋などに載せる way を選ぶ `weg_search` からも外れる）。橋・トンネルは道具は作られるが、ツールバーに出ない | `bauer/wegbauer.cc` の `register_desc`・`weg_search`、`obj/wayobj.cc` の `register_desc`、`bauer/brueckenbauer.cc`・`tunnelbauer.cc` の `register_desc`、`gui/tool_selector.cc` の `add_tool_selector`。pak256 の規格 `site/spec/gui.md`（本体 `5505075fd`、コードの読み。2026-12-03、#506） |
| 線路の自動選択（`weg_search`） | 線路の無い所へ橋を架けるときや、`way=` の無いトンネルを掘るときは、求める速さ以下でいちばん速く、アイコンのある線路を選ぶ。同じ速さなら名前の表の並びで先の物が残る。表の棚は名前の先頭 16 バイトの和で決まり、棚の中は名前順（`strcmp`。`tpl/stringhashtable_tpl.h` の `hash`・`tpl/hashtable_tpl.h` の `put`）。同じ速さの way を足すと選ばれる物が変わることがあるので、先に選ばれてほしい物と先頭 16 文字をそろえ、名前順で後ろにする（`ami_rail_ballast_double` は `ami_rail_ballast` の後ろ）（橋は時代の設定に従うので年によって違い、トンネルは時代を見ない） | `bauer/wegbauer.cc`・`bauer/brueckenbauer.cc`・`bauer/tunnelbauer.cc`・`simtool.cc`（`f20199816`）、`addons/ami/ingame/double_track/s_weg_search.nut`（2026-12-22、#1103） |
| `imageup2` の一部だけを書く | way と way-object の writer は、2 段の坂のキーのうち書いてある物だけを順に詰める。先頭や途中を抜かすと後ろが詰まって向きがずれる。後ろを省くと、その向きは way では描かれず、way-object では 1 段の絵になる。4 つ全部書くか全部省く（全部省くと 1 段の絵を使う） | `descriptor/writer/way_writer.cc`・`way_obj_writer.cc`、`descriptor/way_desc.h` の `get_slope_image_id`、`way_obj_desc.h` の `get_front_slope_image_id`・`get_back_slope_image_id`（本体 `5505075fd`、コードの読み。2026-12-03、#506） |
| 地形の坂の番号 | 角の桁は sw=1・se=3・ne=9・nw=27。1 段の北が高い坂は 36、南 4、東 12、西 28（2 段は 2 倍） | blender-poc の `ingame/*.nut` で確認 |

### 1 タイルに 2 本の way・斜め

| こと | 決まり | 確かめた場所 |
|---|---|---|
| 近い斜め（1 タイルずらして並べた斜め 2 本。間隔は TILE/√2） | way の `diagonal[close1]`（北西と南東の角の 2 片）・`diagonal[close2]`（北東と南西）。分け合うタイルが 2 本の way になるのは、直線で敷き（画面では Ctrl、スクリプトの `build_way` は `straight=true`）、allow closed diagonal が入っている（スクリプトの既定）ときで、close の絵の有無は関係しない。2 本はそれぞれ普通の斜めの向き（6 と 9、または 3 と 12）の絵を描く。それ以外の敷き方では十字 1 本の way になり、近い斜めの絵（斜めの絵もある way）があればそれを描く。close 用の別の絵が自動で割り当てられることはない（`f20199816` のコードの読み、2026-12-22） | 本家 r12021（`bc593e19b`）、OTRP の `weg_t::check_close_diagonal`（ribi が 4 方向で close の絵があるときだけ）・`boden/grund.cc` の `weg_erweitern`・`neuen_weg_bauen`、`bauer/wegbauer.cc` の `straight_route_mode && allow_closed_diagonal`。手元の `makeobj`（60.12）はキーを読む。2 本の way は blender-poc の `ingame/close_diag.nut` で敷いてタイルの中身を読んだ（2026-11-14） |
| 閉じた斜め（道路 2 本が 1 タイルを分け合う所。[用語集](simutrans-terms.md#closed-diagonal閉じた斜め)）の道路には、路面軌道を重ねられない（地上も高架も） | タイルに way が 2 本あり、自分の waytype の way がまだ無いと、`check_crossing` が無条件で偽を返す（「no triple crossings」。路面軌道は高架でない desc で高架タイルの高さを指して敷くので、地上と高架で同じ判定を通る。他の waytype の高架の way は、先に `is_elevated_ground_usable` が止める）。路面軌道を道路に重ねても way の枠を 1 つ使うので、道路 2 本で枠が埋まったタイルには載らない。「allow closed diagonal」（設定の `always_allow_closed_diagonal`）の入り切りでは変わらない（許さない側では 2 本目の道路が 1 本目と合わさって十字になり、路面軌道は載る）。先に路面軌道を 1 本の道路に重ねてから 2 本目の道路を引く順は、地上・高架とも成功するが、道路が十字になって閉じた斜めではなくなる。地上と高架で差が出るのは、道路の無い斜めに路面軌道だけを敷く並び（地上は成功、高架は支える道路が無く失敗） | `bauer/wegbauer.cc` の `way_builder_t::check_crossing`（337〜339 行）、`boden/grund.h` の `has_way2`。AMI の `addons/ami/ingame/tram_closed_diag_probe.nut` を温暖・雪で流し、手の経路（`gui.click` で way builder の `ami_tram`）でも地上の道路 2 本が失敗するのを見た（#797、2026-12-17。[記録](../records/2026-12-17_ami-tram-closed-diagonal.md)） |
| 閉じた斜めの階段（斜めの階段 2 本が 1 タイルおきに分け合う並び）の端の曲がりは、「許さない側」では丸い曲線になる。許す側（allow closed diagonal を入れる）では端も斜め | 許さない側（`build_way` の `straight=false`）では、階段が通るタイルは十字 1 本（向き 15）になる。近い斜めの絵を持つ way は、両側が十字の中の曲がりも斜めの絵になる（持たない way は直角カーブ）。階段の端の曲がり（向き 12 など）は、片側が十字、もう片側が行き止まりなので `calc_diagonal` の斜めの条件（片側以上が自分の逆向きで、どちら側も 90 度回した向きでない。近い斜めの絵を持つ way は、両側がそれぞれ逆向きか三方向・十字でもよい）のどちらも満たさず、通常の直角カーブのセル（`image[sw]` など）が出て丸くなる。その曲線のセルは通常の直角カーブと同じなので、dat だけでは斜めに変えられない（変えると全部の直角カーブが変わる）。石畳・路面軌道・道路・線路で同じ。許す側（`straight=true`）は、タイルが way 2 本（向き 3 と 12）で、同じタイルに離れた 2 本の曲がりがあれば常に斜めなので、端も斜め。本体への要望は 128na/simutrans#33 | `boden/wege/weg.cc` の `weg_t::calc_diagonal`（`is_threeway` は三方向と十字の両方）、`set_images`、`check_close_diagonal`（`f20199816`、2026-12-22）。AMI の `addons/ami/ingame/tram_closed_g.nut`・`tram_closed_probe2.nut` を温暖で流し（2026-12-18、`sim-WinGDI64-OTRPv64.exe`、`flat_1024_left_3.sve`）、階段 2 本の向きの表（15 の斜め並び、端は 12）と画面を見た（#798。雪・坂と、手の GUI での入り切りは未確認） |
| 1 タイルに置ける way の数 | 2 本まで（地面のタイルの `has_way2`）。違う waytype の way が交わるタイルには crossing が要る。要らないのは、路面軌道を道路に重ねるとき（`needs_crossing`）と、斜めのカーブ同士でタイルの中心を分け合わないときなど。トンネルの中・高架・モノレールの高架の地面（`monorailboden`）には crossing を作れない | `../simutrans` の `boden/grund.h`・`bauer/wegbauer.cc` の `check_crossing`（2026-11-21、#102） |
| 同じ waytype の別の way（運河と歩道。どちらも water） | 並べて敷くだけならつながらない（way は敷いた経路の向きにだけつながる）。片方を相手のタイルに突き当てる（横切らせる）と、そのタイルは後から敷いた方の way に置き換わり、3 方向につながる（後の way の方が遅いときは、直線〔Ctrl、`straight=true`〕で敷いたときだけ置き換わる。そうでなければ速い way が残り、向きが足される。`simtool.cc` の `tool_build_way_t`・`bauer/wegbauer.cc`、`f20199816`、2026-12-22）。つながると乗り物は相手の way も通る（船が速さ 1 の歩道を通り、遅れなかった）。way の `max_weight` は経路の判定に使われないので、dat では止められない。運河の斜め 2 本を 1 タイルずらして直線で敷くと、分け合うタイルに water の way が 2 本入る（`has_two_ways`） | AMI の `ingame/canal_link.nut`・`ingame/canal.nut`（#680 で外し、#1138 で戻した。斜め 2 本の区画は #1158 で `canal.nut` から消した〔git の履歴の `9c1e7270` にある〕。`OTRPv64_3.exe`、2026-11-22、#114）。`max_weight` は `../simutrans` を検索して、読み込みの外で使われていないことを見た |

### 橋

| こと | 決まり | 確かめた場所 |
|---|---|---|
| 橋の端 | 坂のタイルから始まる橋は `Start`（平らな絵）、平地から立ち上がる橋は `Ramp`（坂の絵）。2 段は `Start2`・`Ramp2` | `descriptor/bridge_desc.cc` |
| 橋の `Ramp[N]` | 北が高い坂の絵（本体の `slope_t::north` は南が高い坂で、そのとき `S` の絵を使う） | 同上 |
| 橋の `Start[N]` | 南が高い坂のタイルで使われる | 同上 |
| 橋の `ramp[n]` と way の坂の番号 | 橋の `ramp[n]`（北が高い）の坂の形は way の `imageup[12]`、`ramp[s]` は `imageup[3]` に当たる。way は数字、橋は文字で書く | 上の `Ramp[N]` の行と way の坂の番号の行（2026-12-03、#506） |
| 平地から立ち上がる橋の高さ | 2 段の坂の地形（pak128）で、橋が `Ramp2` の絵を持つと、平地の端の坂は 2 段（32px）上がり、`Ramp2` が使われる。手前（東・南）へ下る坂の縁は画面でちょうど 45 度、奥（西・北）へ上がる坂の縁は水平になる。`Ramp2` が無い橋（pak128 の `Rail_160_Bridge`）は 1 段の `Ramp` で、坂の縁は横 64px・縦 48px（約 37 度）。`ramp2` は dat に必須ではないが、無い橋は平らな地面から 1 段しか立ち上がれない | `descriptor/bridge_desc.cc` の `get_ramp`。AMI の橋と `Rail_160_Bridge` を `flat_512.sve` で並べて縁を測った（#90、2026-11-21）。`ramp2` の無い橋は `bauer/brueckenbauer.cc` の高さの範囲（`has_double_ramp`。コードの読み）と pak256 の規格 `site/spec/elevated.md`（2026-12-03、#506） |
| 橋脚の手前の絵 | 地図の橋脚は `frontpillar` を描かず、`backpillar` だけを使う（道具の窓の見本は別）。`pillar_asymmetric=1` の橋脚は、その `backpillar` の絵を手前の層（車両の後）に描く。1 つの橋脚を奥と手前の 2 枚に分けられない | `obj/pillar.cc` の `calc_image`（`get_background`）、`obj/pillar.h` の `get_image`・`get_front_image`。見本は `gui/way_edit.cc`（本体 `5505075fd`、コードの読み。2026-12-03、#506） |
| 橋の手前のキー | makeobj（60.12）は、橋の手前の絵のキー（`frontimage`・`frontstart`・`frontramp`・`frontpillar` と、その `2` の付くもの）が無いと、キーごとに警告する。奥のキー（`back*`）は無くても警告しない。手前の絵が要らない橋は、手前のキーを全部、空のセルに向ける | `descriptor/writer/bridge_writer.cc`。AMI の `ami_rail_ballast_bridge` のビルドで見た（2026-11-18） |
| 橋脚の段数 | 橋の高さ（橋の床と地面の差）の段数だけ、橋脚（`pillar`）の絵を 1 段ずつ上へずらして重ねる（`pillar_distance` のタイルごと）。橋脚の絵は 1 段の高さで描く | `bauer/brueckenbauer.cc` の `build_bridge`（OTRP、2026-11-18） |
| 橋の上の way | 橋のタイルの 1 本目の way は絵を描かない（橋の絵が描く）。橋の絵に道床・レールまで描く。スクリプトで読む way の名前は、橋を架けた時の way（`Rail_160_Tracks` など） | `boden/wege/weg.cc` の `calc_image`（`ist_bruecke()` かつ `obj_bei(0)==this`。`f20199816`、2026-12-22）。AMI の見本で読んだ（2026-11-18） |
| 橋の上に載る way | 橋の道具を引いて架けると、橋の上の way は橋の速さ以下で一番速い平地の way（`weg_search`）。同じ速さの way が複数あるとハッシュの順で決まり、別のアドオンの道路が載ることがある（`addon_check` で、AMI の一般道路の橋に blender-poc の `bpoc_expressway_wall_back` が載った）。端のタイルを 1 回押して架けると（スクリプトの `build_bridge_at`）、端のタイルの way が載る。平地の端では、端のタイルの way の向きが 1 方向である必要がある。橋・トンネルのタイルの way は、後から別の way を敷いても置き換わらない | `simtool.cc` の `tool_build_bridge_t::do_work`、`bauer/brueckenbauer.cc` の `build`、`bauer/wegbauer.cc` の `weg_search` と 2787・2895 行付近（OTRP、2026-11-19）。AMI の `ingame/road_struct_sample.nut` の B1・B2・B4 で見た |
| 高架と橋のつなぎ目 | 2 段の坂から始まる橋（`Start2`）の床は高架（2 段）と同じ高さで、高架の端とつながる。高架を先に敷き、後から橋を架けるとつながる。橋を先に架けると、高架を橋の端へ敷けない（スクリプトの `build_way` が空の文字列を返す） | AMI の見本の B4（`flat_512.sve`、`OTRPv64_3.exe`、2026-11-18） |
| 下のマスの物の切り取り | 橋の dat にも `clip_below` はあるが、橋の上に way がある間は way の側の値が効く | [下の「床の下の切り取り」](#床の下の切り取りclip_below) |

見本のスクリプトで坂の向きを逆に指定すると、橋が架からない（絵の問題ではない）。

### 高架

| こと | 決まり | 確かめた場所 |
|---|---|---|
| 高架 | dat は `system_type=1`（waytype が `air` の物は除く。空港の滑走路は `system_type=1` でも高架ではない）。平地に敷くと way は地面の 2 段上（`z+2`）のタイルに乗る（pak128）。スクリプトで高架のタイルに道具を使うときはその高さを渡す | blender-poc の `src/track_elev_*.dat`。`ingame/switch_all.nut` で `get_tile_at_height` を見た（2026-11-14）。`air` の例外は `ingame/beta_check.nut` の `st == 1 && wt != "air"`（#844） |
| 高架の既定の高さ | pak の `simuconf.tab` に `way_height_clearance` が無いと、`height_conversion_factor` と同じ段数になる（本体は pak の simuconf を読む前に 0 にし、0 のままなら factor を入れる）。pak128 は factor が 2 なので 2 段。高架の橋脚と持ち分は 2 段（32 行）下の地面まで描く。ユーザーの simuconf（pak の外）で変えるとその値になり、OTRP では道具ごとに高さを足せる（`height_offset`）。その高さでは橋脚が地面に届かないか、地面に埋まる | `simmain.cc`（`set_way_height_clearance`、2026-11-15）、アドオンを確かめるゲームの pak128 の `config/simuconf.tab`（`height_conversion_factor = 2`）。高さを足す処理は `bauer/wegbauer.cc`・`gui/overtaking_mode.cc` |
| `tram_track` の way は高架にできない | 本体は読むときに `waytype=tram_track` を `track` の `system_type=7` に置き換えるので、dat の `system_type=1` は消える。高架にする飾りは、ほかの waytype にする | `descriptor/reader/way_reader.cc` の `desc->wtyp==tram_wt` の枝。試しの way（`system_type=1`）が 7 になり地面に敷けた（#382、2026-12-01） |
| 高架の道路のタイルに `tram_track` の飾りは重ねられる | 道路の上の路面軌道は「交差が要らない」扱い（`needs_crossing` が偽）で、「高架に交差は作らない」の判定より前に通る。高架の道路（`monorailboden`）の高さ（地面 + 高架の段数）を渡して敷くと、道路と飾りが 1 タイルに並ぶ。地面から続く表示の way と同じ向きの決まり（つながる向きで絵が決まる）で動く | `bauer/wegbauer.cc` の `check_crossing`（`// special case: tram track on road`、`// no crossings on elevated ways`）。AMI の高架の分岐・合流の路面表示をスクリプトで敷いて、名前とつながる向きを読んだ（#664、2026-12-15。手で引く操作は未確認） |
| 高架の道路の直線のタイルに、ほかの waytype の高架の way は重ねられない | 「高架に交差は作らない」で止まる（同じ waytype なら置き換わる）。既存の way が曲がりで向きが重ならず、allow closed diagonal が入っているときは、その前の枝で通る（`f20199816`、2026-12-22）。飾りの way を高架にする案は、本線の高架の道路の上では使えない | `bauer/wegbauer.cc` の `check_crossing`（`// no crossings on elevated ways`）。track の高架を道路の高架の上に敷くと失敗した（#664、2026-12-15） |
| 高架の線路の床に、地面用の `track`・`tram_track` の飾りを敷いても絵が替わらない | 高架のタイルの way と同じ waytype で、敷く側が高架でない way は「変える物が無い」扱い（向きは足される）で、絵の定義（desc）が替わらない。床にした線路の高架が、重ねた路面表示の絵を飲み込む。表示の下の床は、waytype を `road` にした絵の無い高架（AMI の `ami_road_floor_elev` だった。#795 段 (3) で、足場の要らない 5 部品に替わって削除した）にする | `bauer/wegbauer.cc` の `build_track` 内の `change_desc = false` の条件（`gr->get_typ() == grund_t::monorailboden && !(bautyp & elevated_flag) && …get_waytype()==desc->get_wtyp()`）。track の高架の床に表示を重ねると、床の way のままで絵が出なかった（#664、2026-12-15） |
| 高架の way の坂の形 | 高架のタイル（`monorailboden`）は敷いたときの地面の坂を持ち続ける。地面を後で平らにしても坂の絵のまま。坂の絵（`imageup`・`imageup2`）で描き分ける飾りは、地形を凹凸にして敷いて戻す。道路のあるタイルの地面は坂にできない（`set_slope` は `Tile not empty.`） | `bauer/wegbauer.cc` の `build_elevated`。AMI の `ingame/stayed.nut`（OTRPv64、#382） |
| `draw_as_ding` と高架 | 高架の way では効かない。このキーは地面のタイルを物と一緒に描く印を立てるが、印を立てる処理（`calc_back_image`）は高架の床からは呼ばれない | `boden/grund.cc` の `calc_back_image`・`display_if_visible`。有無の違う同じ way を敷いた画面の画素の差が 0（#382、2026-12-01） |
| リニア（`maglev_track`）の高架の飾り | 隣の列に敷いても線路・道路の本線とつながらない（本線を引くと失敗する）。リニアの本線は端のタイルにつながる。速さ 1 の `maglev_track` の高架 way は、リニアの way の既定の物になる（`set_default` が遅い高架の way を選ぶ。コードの読み） | `bauer/wegbauer.cc` の `set_default`・`weg_search`。試しの pak（#382、2026-12-01） |
| 高架の way の雪の絵 | 気候を後から雪に塗っても、高架の way の絵は描き直されない（季節の変わり目まで夏の絵）。ただし、平らな所の盛土は、敷いた後に塗っても雪の絵になった（#617。`scenic_sample.nut`・`weathering_lineup.nut` の旧い順と新しい順で、降雪側の画素の差が 0。2026-12-09）。確かめたのは `scenic_sample.nut` の盛土と `weathering_lineup.nut` の高架が平らなタイルに載る場合で、坂のタイルで夏の絵になるのは #565 で確かめた（画素の差は、画面の上の道具欄と下の時刻を除いた範囲で比べた）。雪の見本は、気候を塗ってから敷く（`set_slope` は気候を戻すので、坂を作った後にもう一度塗る）。坂のある見本の順は「坂を作る → 降雪に塗る → way を敷く」。先に全部を塗ってから坂を作る順は使えない（坂を作ると温暖に戻り、あとから敷いた way が夏の絵になる。この順の再現は試しの nut で確かめただけで、コミットした見本には無い）。坂を作った直後の `get_climate()` は 4、塗り直した後は 7。夏の絵が出たら、まず坂のタイルの気候を読む。#565 の盛土では、この順にすると前後の降雪の坂の画素の差が 0 になった | AMI の `ingame/stayed.nut`（OTRPv64、#382、2026-12-01）、`ingame/embankment_sample.nut`（OTRPv64、#565、2026-12-09。敷いた後に塗る順と、全部を塗ってから坂を作る順は降雪の坂が夏の絵、坂→塗る→敷くは白） |
| タイルの外へはみ出す絵 | 高架の way の絵が隣のタイルへ約 0.25〜0.30 タイルはみ出しても、画面の端で欠けなかった（`gui.jump` の座標を (x+k, y+k)、k = -6〜6 と変えると画面が 64k px 縦にずれる。ずれを合わせて撮影どうしを比べ、重なる所の画素の差が 0） | AMI の斜張橋の線路用（OTRPv64、#382、2026-12-01） |
| `waytype=tram_track` の way（iss・AMI の橋脚） | 本体は `track` の `system_type=7` として読む。線路の網とつながり、線路の way-object も載る。道路のタイルには、平行でも直交でも重ねて敷け、踏切は作られない。地上の線路と同じタイルでは 1 本の way になる: 橋脚の後に線路を横切って敷くと、そのタイルは線路に置き換わり、橋脚とつながる十字になる。線路の後に橋脚を直線（Ctrl、`straight=true`）で横切って敷くと、そのタイルは橋脚（速さ 1）の十字に置き換わり、線路が切れる（直線でなければ速い線路が残り、向きが足される。`f20199816` のコードの読み、2026-12-22）。線路が横切るタイルを飛ばして橋脚を 2 本に分けて敷けば、線路はそのまま通り、橋脚ともつながらない。道路のタイルでは way 2 本になり、道路の十字の向きも残る（pak128 の `Road_050`・AMI の道路で確かめた） | `../simutrans` の `descriptor/reader/way_reader.cc`。AMI の `ami_pier_rail` を `flat_512.sve` で敷いてタイルの中身を読んだ（2026-11-18、`OTRPv64_3.exe`）。道路は `ami_pier_road` を `ingame/road_struct_sample.nut` の区画 P で（2026-11-19） |
| 下のマスの物の切り取り | 高架の way の dat の `clip_below`。`0` で下のマスに載る物を切らない | [下の「床の下の切り取り」](#床の下の切り取りclip_below) |

### 床の下の切り取り（`clip_below`）

高架・橋の床があるマスでは、本体は地面のマスに載る物（木・建物・way など。地面の絵は除く）を、床の高さで横に切って描く（床を突き抜けて見えないようにする）。
ここは本体のソース（OTRP-KUTAv6）の読み、makeobj で作った pak のバイトの比べ、ゲーム（OTRP v64、pak128。AMI の way・橋の全部を `0` にした pak と直す前の pak を同じ保存データで撮り比べた）で確かめた（2026-12-24、#1207）。

| こと | 決まり | 確かめた場所 |
|---|---|---|
| dat のキー | way と bridge の `clip_below`（建物の側のキーではない）。`0` = 切らない、`1` = 切る。書かないと `1` | 本家 125.0 の makeobj 60.12 で、AMI の高架 way と橋の dat に `0`・`1`・無しを入れて pak を作り、バイトを比べた。違いは `0` の 1 バイトだけで、無しは `1` と同じ |
| 対応する makeobj | 本家 125.0 の makeobj 60.12（AMI の CI の版。`addons/ami/ci.env`）は書く。OTRP-KUTAv6 の makeobj のソースはこのキーを pak に書かない（古い版の node を書くので、読む側は送電線を「切らない」、ほかを「切る」にする） | `descriptor/writer/way_writer.cc`（version 6）・`bridge_writer.cc`（version 9）、`descriptor/reader/way_reader.cc`（8 から読む）・`bridge_reader.cc`（11 から読む）。OTRP の makeobj で作った pak は試していない |
| 見る値 | 上の床の**先頭の物**の値。way は並びの先頭に入るので、way がある床では way の値になる。橋の上には way が載るので、道路・線路の橋では橋の dat でなく橋の上の way の値が効く（送電線の橋は way が無いので橋の値）。2 本ある床では、路面軌道でない方、次に waytype の番号が小さい方が先頭 | `simplan.cc` の `display_obj`、`dataobj/objlist.cc` の `add`（`PRI_WAY` = 0、`PRI_BRIDGE` = 2）、`boden/wege/weg.cc`・`obj/bruecke.cc` の `is_clipping_below_needed` |
| 高架に駅の建物などが載る床 | way が先頭のままなので、way の値が効く | 同上。AMI の高架の線路にホーム（`ami_rail_platform`）を載せて、`0` と `1` で画面が変わることを見た（#1207） |
| 床が重なる所 | 下から順に見て、`0` の床は飛ばし、次の床で切る。物の無い床では切る | `simplan.cc` の `display_obj` |
| 切る高さ | 床の高さ（坂の床は北西の角の高さ）で決まる。pak128 で床が 2 段上なら、地面のマスのセルの y64（地面の菱形の上の頂点）より上を切る | 同上の式 `yh`。pak128 は 1 段が 16px（`TILE_HEIGHT_STEP` = 8）。切れる行はゲームの画素では測っていない |
| 表示の設定 | プレーヤーの「no cut」「all cut」「pak dependence」。既定は pak dependence で、dat の値が効くのはこのときだけ。画面の設定の「透明度設定」の「Clip below elevated ways」 | `dataobj/environment.cc`・`gui/display_settings.cc`。`addon_check` の v64 の画面で pak dependence を見た（#1207） |
| 「no cut」の範囲 | 切らなくなるのは、地面のマスの先頭の物が way か、送電線があるマスだけ。建物や木が先頭のマスは、「no cut」でも床の `clip_below` に関わらず切る | `simplan.cc` の `display_obj`（`0` の床を飛ばすのは pak dependence のときだけ）。ゲームでは「no cut」の建物と木は pak dependence の `1` と画素の差が 0、架線つきの地上の線路のマスは切られなくなった（#1207） |
| 橋の dat の値 | 橋の dat だけを `0` にしても、上に way のある橋では画面が変わらない（画素の差が 0）。効くのは橋の上に載る way の値で、線路の橋に pakset の way（`Rail_160_Tracks`）が載ると、AMI の way を `0` にしても切られる | #1207（AMI の線路の橋に `ami_rail_ballast` を載せた形〔`build_bridge_at`〕で、橋の dat だけ `0` は直す前と、way の dat だけ `0` は全部 `0` と、画素の差が 0。`build_bridge` で架けると pakset の way が載った） |

`0` にすると、床の下で欠けていた屋根・ドーム・像の上の部分が出る。その代わり、下の物の高い部分は、**奥（先に描かれた）のマスの床の上に重ねて描かれる**。在来線・道路のような幅のある床では、木の枝・像の頭・屋根の角が床の上に乗って見える。桁の細い跨座式・懸垂式モノレールと常電導リニアでは、水平に切れていた屋根が直り、突き抜けは寄れば分かる程度の物が多い。高さの検査を通る建物（pak128 の天文台・教会・記念像など、2 段の床の下に建つ物）でも、上の部分が床より上に出る（#1207 の撮り比べ）。

AMI は、在来線の高架（`ami_rail_*_elev_*`）と跨座式・懸垂式モノレール・常電導リニアの高架の way に `clip_below=0` を書く。道路・超電導・チューブ式の高架、地上の way、橋、歩道には書かない（2026-12-24、ユーザーが撮り比べで決めた。#1207）。複線・3 線の版（front・center・back）では、手前のマスの建物の屋根の先や像の頭が、線路の間の床に切れ端で出る。常電導リニアでは大きい木が奥の桁に重なる。どちらもユーザーが画像を見て、入れると決めた（2026-12-24）。

撮り比べの画像は [`addons/ami/docs/1207_clip/`](../../addons/ami/docs/1207_clip/) にある。[`fix.png`](../../addons/ami/docs/1207_clip/fix.png) は欠けが直る例、[`out.png`](../../addons/ami/docs/1207_clip/out.png) は床の上に出る例、[`double.png`](../../addons/ami/docs/1207_clip/double.png)（複線）と [`triple.png`](../../addons/ami/docs/1207_clip/triple.png)（3 線）は上が直す前・下が `0`、[`trees.png`](../../addons/ami/docs/1207_clip/trees.png) は大きい木の例（上が直す前・下が `0`、右の列が常電導リニア）。最初の撮り比べでは、坂の高架・重ねた高架・雪・夜・地図の 4 向きでも傾向は同じだった。後から撮った単線のほかの種類・複線・3 線・モノレールと常電導リニアの版は直線の 1 方向だけで、坂・カーブ・別の向きは見ていない。

対象の一覧は `addons/ami/blender/catalog.py` の `NO_CLIP_BELOW_WAYS`。ほかの種類を足すときは、撮り比べてからここに入れる。

切らないと下の物が床を突き抜けて見えうる。床の下に建てられる建物の高さは、下の「建物」の表の「building の高さと高架」
「building を建てられるタイルと高架の下」の 2 行のとおり。ほかに突き抜けに関わるのは次の 3 点（コードの読み。初めの 2 点はゲームでは見ていない）。

- 段は切り捨てで数えるので、n 段上の床の下には、n 段分の高さを最大 15px 超える絵の建物も建つ（pak128。`get_drawn_height`）。
- `frontimage` の高さは数えない（同上。`backimage` だけを見る）。
- 木を植えるときの高さの検査は見当たらない（`obj/baum.cc`・`simtool.cc` を `clearance` で探した）。ゲームでも高架の下に大きい木を植えられ、`0` では床の上に出た（#1207）。

### トンネル

| こと | 決まり | 確かめた場所 |
|---|---|---|
| トンネルの `image[N]` | 北が高い坂のタイル | `descriptor/tunnel_desc.cc` |
| トンネルの坑口 | pak128 では 2 段の坂にしか置けない | `bauer/tunnelbauer.cc` |
| 隣どうしに並べた坑口をつなげる絵（広い坑口） | `backimage`・`frontimage` の向きの後に `l`・`r`・`m` を付けたキー（`backimage[nl][0]` など。無印とあわせて 4 組）。`frontimage[nl][0]`（か `frontimage[nl]`）があると 4 組そろっている前提で読む。1 つも無ければ、並べても無印の絵のまま | `descriptor/writer/tunnel_writer.cc`・`descriptor/tunnel_desc.h`（2026-12-22、コードの読み） |
| `l`・`r`・`m` の選ばれ方 | 高い側の向きを時計回りに 90 度回した隣（北が高い坂なら東、東が高いなら南、南が高いなら西、西が高いなら北）に坑口があれば `l`、その反対の隣なら `r`、両方なら `m`。隣が同じ名前のトンネルで、坂の向きも同じときだけ数える。隣を後から掘る・壊すと選び直す | `obj/tunnel.cc` の `tunnel_t::calc_image`（2026-12-22、コードの読み。ゲームで 4 向きの `l`・`r`・`m` が合うことも見た） |
| 坑口の絵の重なり順 | 奥の絵は way の絵として地面と一緒に描かれ、坂の縁で切り抜かれない。手前の絵はマスごとに車両の後に描かれる。平らな地上の way の絵は物の段より先に描き終わるが、坑口は坂のタイルで `draw_as_obj` が付くので、奥の絵も物の段でマスごとに（奥の隣のマスの車両より後に）描かれる。広い坑口の奥の絵に隣の列の地面まで描くと、先に描かれた隣の列の車両をマスの境で縦に切るので、先に描かれる隣（口が南を向く `n` は西、東を向く `w` は北）の地面の画素は透明にする（隣になりうる絵の全部が奥の絵だけで塗り、色がそのどれか 1 つに近い画素。隣が塗らない画素は、抜くと穴になるので残す）。広い坑口の奥の絵に隣のマスの躯体まで描くと、隣の屋根の奥の縁に 1 画素の出っ張りが出るので、自分のマスの躯体だけを描く。口が手前を向く坑口（`n`・`w`）では、手前のマスの絵が自分のマスの手前側の半分に重なるので、口の中に置く柱や影はマスの境で切れない位置に収める | `simplan.cc` の `planquadrat_t::display_obj`（`draw_as_obj` の分岐）、`draw_as_obj` を付ける `boden/tunnelboden.cc:70`、`boden/grund.cc` の `display_boden`、`obj/tunnel.cc` の `calc_image`（`f20199816`、2026-12-23、コードの読み）。ゲームの写真（OTRPv64）で、2 マスの口の境の 261 画素が、後から描かれる側の絵と全部一致し、透明にすると車両が切れなくなった。ほかは AMI の試作（#1102、2026-12-22、OTRPv64） |

### way-object との重なり

| こと | 決まり | 確かめた場所 |
|---|---|---|
| way-object の坂の絵 | 坂のタイルは `frontimageup`・`backimageup`（2 段の坂は `…imageup2`、無ければ 1 段の `…imageup`。`f20199816`、2026-12-22）だけを使い、平らな絵に代えない。無ければ坂で何も描かれない（絵だけの話で、電化は絵と別に付く）。番号は way と同じ数字（`[3]`・`[6]`・`[9]`・`[12]`） | `obj/wayobj.h` の `get_image`、`obj/wayobj.cc` の `calc_image`・`finish_rd`、`descriptor/way_obj_desc.h`、`descriptor/writer/way_obj_writer.cc`（本体 `5505075fd`、コードの読み。2026-12-03、#506） |
| way の絵と隣のタイルの way-object | 平らな地上では、way の絵は物の段より先に地面と一緒に描く（`display_obj_all` は自分のタイルの way を物の段で描かない。隣のタイルの way を物の段で描くのは、`draw_other_ways`＝坂など `draw_as_obj` のタイルか、地表でないタイルのときだけ）。そのため、way の奥の絵は、同じタイルの way-object だけでなく、隣のタイルの way-object の絵（奥・手前の両方）より下になる。行き止まりの手前の壁を way の奥の絵に置くと、同じタイルと隣のタイルの way-object の手前の側がその壁の上に出て、隣の直線・T字・十字・坂の手前の壁の切り口も暗い縦の線で出る | `boden/grund.cc` の `display_obj_all`（OTRP の fork、2026-12-01、#413）。AMI のリニアのガイドを張ったときと張らないときを同じ区間で撮り比べた（平らな地上はコードの読みと画面で、高架は画面だけで確かめた。出ていた重なりの画像は、取り込まずに閉じた [PR #415](https://github.com/128na/simutrans-addon-dev/pull/415) の「直す前」） |

### 踏切と線路の上の飾り

| こと | 決まり | 確かめた場所 |
|---|---|---|
| 踏切の選ばれ方 | 本体は踏切（crossing）を、2 つの waytype の組と速さだけで選ぶ。way の名前は見ない。同じ組の踏切を `speed[0]`・`speed[1]` の降順（同じなら名前順）に並べて順に比べ、2 本の way の両方で今の候補より悪くない物に差し替える（way ごとには、速さ以上でいちばん遅い物、無ければいちばん速い物がよい）。速さが 2 つとも同じ物どうしは、名前が `strcmp` で後の物になる。同じ名前の踏切は後に読んだ物で置き換わる。登場前・引退後の物は外れる（`compare_crossing`・`register_desc`・`get_crossing`。`f20199816`、2026-12-22）。どの pak の踏切でも候補になるので、別のアドオンの way との組にも出る。踏切の `speed[0]`・`speed[1]` は、その踏切を通る way の速さの上限にもなる。`waytype[0]` は番号の小さい方（道路 1 < 線路 2 < 狭軌 8）にする: 速さ合わせがその順を前提にしていて、逆に書くと速さの違う踏切が選ばれる（AMI の狭軌 × 線路で、240 km/h 以上の線路が 160 km/h に下がった。2026-12-15、#663） | `../simutrans` の `dataobj/crossing_logic.cc` の `get_crossing`、`boden/grund.cc`（踏切を作るところ、2026-11-21、#111） |
| 踏切の絵 | 踏切のタイルでは、2 本の way の絵の上に、踏切の奥の絵（`openimage`・`closedimage`。乗り物より前）と手前の絵（`front_openimage`・`front_closedimage`。乗り物の後）を重ねる（踏切は物の並びで way の後: `PRI_CROSSING`）。pak128 は奥の絵にタイル全面の路面・レールを描き、iss は遮断機と警報機だけを描く。`[ns]`・`[ew]` は `waytype[0]` の way（道路 × 線路なら道路、線路 × 狭軌なら線路）の向き: 本体は `waytype[1]` が南北のとき `[ew]` の絵を使う。添字 `[0]`・`[1]` は OTRP では夏・雪の絵（`calc_image` が雪かどうかを絵の番号に渡す。雪の絵が無ければ夏の絵）。踏切の物の名前は script から読めない（`crossing_t::get_name` は固定の文字）。踏切になったかは way の `is_crossing` で読む | `obj/crossing.cc` の `calc_image`、`descriptor/crossing_desc.h`、`descriptor/writer/crossing_writer.cc`、`dataobj/objlist.cc`。AMI の踏切を `addons/ami/ingame/crossing_sample.nut` で敷いて、道路の向きと絵の向きが合うことを画面で見た（`OTRPv64_3.exe`、2026-11-21、#111） |
| 踏切の開閉と水路の踏切 | 道路・線路と水路の踏切は、ふだんは開いていて（`openimage`。`waytype[0]` の乗り物が通る）、`waytype[1]` の乗り物が来ると閉じる（`closedimage`）。運河の踏切（跳ね橋）は `waytype[1]=water` にすると、船が来たときに閉じた絵（桁を起こした絵）になり、`waytype[0]` の車・列車は桁が下りるまで隣のタイルで待つ。船も、渡っている車・列車が抜けるまで待つ。歩道（`water`）を道路・線路が横切るタイルでは、候補を「0 番目の最高速度、次に 1 番目の最高速度」の降順に並べ、各 way の速さ以上のうち最小の最高速度の踏切が選ばれる。歩道の速さは 1 なので、water 側は速さの小さい候補が勝つ。道路の速さがよく合っていても、water 側の速さが今の候補より大きい踏切には差し替わらない（AMI の水路の踏切の `speed[1]` は 60、pak128 は 25。AMI の水路の踏切は、一般道路 120・高速道路 360 で選ばれ、生活道路 40 と `Road_050` 50 では pak128 の 100/25 が選ばれる。#1056 の実測） | `dataobj/crossing_logic.cc`（OTRP、2026-11-22、#117）。AMI の `ingame/canal_crossing.nut`（#680 で外し、#1056 で戻した）で、船・機関車・車を往復させ、踏切のタイルを通ったことと、閉じた絵を画面で見た。本文の一部は `f20199816` で読み直した、2026-12-22 |
| 線路の上の飾りの way（iss の転車台） | iss の転車台は `waytype=road`・`topspeed=65535`・`system_type=0` の way で、絵は向き（ribi）で選ばれる: 向きの無い 1 タイル（`image[-]`）が転車台、直線と行き止まりが遷車台、十字がピット。速さ 65535 の way は、橋・トンネル・街の道路に載る way を選ぶとき（速さ以下で一番速い way）に、ほかの候補があれば選ばれない。絵の無い向き（iss ではカーブ・T 字・坂）のタイルは、空の絵（`IMG_EMPTY`）になり、何も描かれない。線路が直線のタイル（遷車台）を横切る形は、どちらを先に敷いても踏切になる（`is_crossing` が真）。向きの無い 1 タイル（転車台）は、線路を先に敷いてから置く。後から線路は通せない（`bauer/wegbauer.cc` の `check_crossing` は、横切られる way が直線で行き止まりでないことを求める。`f20199816`、2026-12-22）。道路を突き当てるとつながる | `descriptor/way_desc.h` の `get_image_id`、`bauer/wegbauer.cc` の `weg_search`（OTRP の fork、2026-11-26、#314）。iss の `iss_util_rail_misc.pak` と AMI の `ami_rail_turntable` を `flat_512_left_v64.sve` で敷いてタイルの中身を読んだ（`addons/ami/ingame/turntable_sample.nut`） |
| crossing の値 | 費用・維持費のキーが無い。値は 2 本の way の速さ（`speed[0]`・`speed[1]`）と登場年。この速さは、踏切のタイルの way の速さを縛る。踏切を作るときは、2 本の way の速さにいちばん合う crossing を本体が選ぶ | `descriptor/writer/crossing_writer.cc`・`boden/wege/weg.cc` の 483 行付近・`dataobj/crossing_logic.cc` の `get_crossing`（OTRP、2026-11-21、#110） |

### 建物（車庫・停留所・名所）

| こと | 決まり | 確かめた場所 |
|---|---|---|
| building（車庫・停留所）の費用・維持費 | dat に `cost`・`maintenance` を書かないと、pak の `simuconf.tab` から決まる。車庫の費用は waytype ごとの `cost_depot_<rail/road/ship/air>`（線路・路面軌道・モノレール・リニア・狭軌は `rail`）。停留所（`type=stop`）の費用は `cost_multiply_station` などの値 × level × 面積。維持費は `maintenance_building` × level。level は dat の `level`（無ければ 1）。writer は 1 を引くが、車庫・停留所・拡張・港・工場では 1 を戻す。なので `level` を書かない車庫・停留所は level 1 で、pak128 では車庫の維持費が 1800、停留所の費用が 600 cr × 面積・維持費が 1800。0 にするには `cost=0`・`maintenance=0` を書く。dat に書いた `cost`・`maintenance` は 1/100 cr のまま読む（way と同じ） | `descriptor/writer/building_writer.cc` の 108 行と 222 行付近・`descriptor/building_desc.cc` の `get_price`・`get_maintenance`・`simtool.cc` の停留所の費用（OTRP、2026-11-21、#110）。pak128 の値は `pak128.prototype/config/simuconf.tab` |
| 車庫の向き（layout） | `dims=1,1,4` の車庫は、道の出る向きで layout を選ぶ: 南 0・東 1・北 2・西 3。建てるタイルは平らな行き止まり（way の向きが 1 方向）で、way が 2 本のタイル（道路の上の路面軌道など）・停留所・車庫のタイルには建たない | `simtool.cc` の `tool_depot_aux`（6858 行・6906〜6917 行付近。OTRP、2026-11-21、#112）。AMI の `ingame/depot.nut` で 4 つの向きを建てて画面で見た |
| 荷を扱わない停留所（`type=stop`） | building の `type=stop` で `enables_pax`・`enables_post`・`enables_ware` を書かないと、建てたタイルは荷を何も扱わない駅（halt）になる。時刻表に入れた列車はそこへ行って止まり、折り返す。乗客の駅の隣に建てると、その駅の一部になる。駅の道具として、その waytype のメニューに並ぶ。斜めの線路（2・8・16 配置は「No through station here!」、4 配置は行き止まりでなければ「No terminal station here!」）と、坂に向いた絵を持たない物の坂（「Stops on slope require a slope-capable descriptor!」）には建たない（これは 2・4・8・16 配置の物の話。48・80・112 配置の物は斜めに建ち、坂に建つのは 80・112 だけ。次の行）。平地でも、2・8・16 配置は、直線（行き止まりを含む）か、どこにもつながらない way のタイルだけに建ち、曲がり・T 字・十字には建たない。道路のバス停も同じで、路面表示を重ねていても変わらない（`simtool.cc` の `tool_station_aux` の `is_straight` と `isolated_halt`、`e963310`、2026-12-23。曲がり・T 字・十字は #1173 でゲームでも確かめた）。高架の線路の上には建つ（`needs_ground` は地面の絵を消すかを決めるだけ） | `bauer/hausbauer.cc` の `fill_menu`（273 行付近）・`simtool.cc` の `tool_station_aux`（5460 行付近）・`obj/gebaeude.cc` の 324 行付近（OTRP の fork、`5505075fd`、2026-11-22、#115）。列車が行って止まり折り返すことは、試しの pak（2 つの停車地の間を走らせ、列車の位置を読んだ）で見た。AMI の `ingame/yard_sample.nut` で建て、駅が乗客・郵便を扱わないことと、乗客の駅とつながることを見た。止まった列車の絵は `addons/ami/docs/yard115_train_zoom.png`。本文の一部は `f20199816` で読み直した、2026-12-22 |
| 斜め・坂に建つ停留所（`dims=1,1,48`・`80`・`112`。OTRP のみ） | 駅の建物（`type=stop`）の `dims` の 3 つ目が 48 なら斜めの way（閉じた斜めを含む）に建ち、80 なら加えて一段の坂（二段の坂にも建ち、一段の絵で代用される）、112 なら二段の坂の専用の絵が選ばれる。OTRP だけの機能。本家 125.0.1 では駅のメニューに出ない（エラーの画面は出ず起動はする）。本家のソース（`eb7dafc31`。版の表記は 124.5.1）は駅の配置の数を 1・2・4・8・16 だけ認め、48・80・112 は 16 に切り詰めて（ログに `layouts (illegal) => set to 16`）。カーソルと道具の絵は `2 + 大きさ × 配置の数` 番目の子から引くので、切り詰めた後は別の子を読み、道具が作られないため。2・4・8・16 は、斜めに `No through station here!`（4 配置は `No terminal station here!`）、坂に `Stops on slope require a slope-capable descriptor!` で建たない。番号は 0〜15 が平地、16〜47 が斜め、48〜63・64〜79 が一段の坂（北・西向き・南・東向き）、80〜95・96〜111 が二段の坂。地図を回すと本体が番号を回すので、28 の基本の形を 4 つの向きで描けば 112 が埋まる。読み込みで 48・80・112 を配置の数としてそのまま扱うと明記しているのは `generic_stop`（ほかの型もこの値は切り詰められないが、斜め・坂に建てる道具は停留所の物） | `simtool.cc` の `tool_station_aux`（5582〜5844 行）、`bauer/hausbauer.cc` の `calc_diagonal_station_layout`・`build_station_on_slope_way`（1060〜1335 行）、`obj/gebaeude.cc` の `rotate_layout`（146 行）、`descriptor/reader/building_reader.cc`（193〜201 行）（OTRP の fork、`f20199816`、2026-12-19、#691）。本家の切り詰めは aburch/simutrans の `eb7dafc31` の `src/simutrans/descriptor/reader/building_reader.cc`（`building_reader_t::register_obj`）、道具を作る所は `src/simutrans/builder/hausbauer.cc`（`hausbauer_t::register_desc`）、子の番号は `src/simutrans/descriptor/building_desc.h` の `get_cursor`（125.0.1 のソースそのものは読んでいない）。メニューに出ないことは 125.0.1 でユーザーが起動して確かめた（2026-12-20、#908）。pak128 の駅（16 配置）・AMI の操車場（8 配置）・JP の 112 配置の駅（`../refs/pak128-jp-historical-addons`、CC0）を AMI の線路・道路の斜め・坂・閉じた斜めに建てて確かめた（記録 [2026-12-19_ami-platform-survey](../records/2026-12-19_ami-platform-survey.md)）。高架（壁・橋脚つき・坂の上を含む）と、斜めの階段の途中の坂のタイルにも建つ。坂のタイルに曲がりの way は載らない（`wegbauer.cc` の `check_slope`）ので「斜めの坂」は無い（#907。記録 [2026-12-19_ami-platform-diag-elev](../records/2026-12-19_ami-platform-diag-elev.md)）。本文の一部は `f20199816` で読み直した、2026-12-22 |
| 斜め・坂の停留所の絵の描かれ方（OTRP） | 平地の配置のビット 3 は「ホームの面」（0 = 奥、1 = 手前）で、線路に直角の隣に駅があるとその反対になる。斜めのビット 3 は、本体は隣の駅の値を引き継ぐ・つながらない隣の駅の反対にするだけで、どちらの側の絵かは描く側が決める（本体のコメントは「0 - front, 1 - back」）。OTRP v64_2（プレリリース。版の番号は変わることがあります）からは、引き継ぐときに、画面の縦の斜め（北東・南西の曲がり）とほかの形とで東西が逆の約束として読み替える（`hausbauer_t::get_neighbour_platform_face`。128na/simutrans#40。タグ `v64_2` のコードの読み、2026-12-24）。閉じた斜め（1 タイルに way が 2 本）に建てると、1 つの建物が脚（way）ごとに 2 つの配置の絵を持ち（`tile`・`tile2`）、北西の脚（画面の横の斜めでビット 0 = 1）の台を先に、もう一方を後に描く。奥の絵どうし・手前の絵どうしでこの順で、奥の絵は全部が手前の絵より先（タイルごとに奥の絵 → 車両 → 手前の絵）。なので画面の横の閉じた斜めで、北西の脚の台を手前の絵にすると、その南東へ向く縁の面が、もう一方の台の上面の上に描かれる。閉じた斜めの片方の台が両端の切れた 1 タイルの台（ビット 1・2 が両方 1）で、もう片方が隣とつながっているときは、1 タイルの台を描かない（両方が 1 タイルなら両方描く。本体のコメントは「a single platform is hidden next to a connected one」）。閉じた斜めに 2 本分の台を出すには、片方の線路の階段に建てた後、もう片方の線路の分け合わないタイルにも建て、分け合うタイルのその線路の側の台を隣とつなぐ（つながらないと、上の決まりで 1 タイルの台が描かれない）。台の側（ビット 3）は、隣の駅から引き継ぐので、建てる順で決まる。建物の高さ（その上に高架を引けるか）は全部の配置の絵の最大 1 つで決まり、絵の上端から段 = (64 − 上端) / 16 の切り捨て（128）で出す | `simtool.cc` の `tool_station_aux`（5769 行のコメント）、`bauer/hausbauer.cc` の `calc_diagonal_station_layout`（1060〜1160 行）・`build_station_on_closed_diagonal`（1187 行）、`obj/gebaeude.cc` の `is_single_platform`・`is_platform_shown`（405〜419 行）・`is_back_leg_tile`（630 行）・`display`・`display_after`（695〜727 行）、`boden/grund.cc` の `display_obj_all`（1576 行）、`descriptor/building_desc.cc` の `get_drawn_height`（30 行）・`calc_height_clearance`（161 行）（コードの読み。OTRP の fork、`f20199816`、2026-12-19、#691）。閉じた斜めの建て方は、AMI の `ingame/platform_sample.nut` の区画 DC で、分け合わないタイルに建てる前と後を撮って見た（見本の撮影、2026-12-19、`sim-WinGDI64-OTRPv64.exe`、`flat_1024_left_3.sve`）。AMI の `ami_rail_platform` のシートを、この描く順で way の絵の上に重ねた合成で、島式の境の筋が出る・出ないを見た（[platform.md](../../addons/ami/docs/objects/platform.md)）。ゲームでの撮り直しはしていない |
| 停留所の配置（`dims=1,1,8`） | 通り抜けの停留所は、8 つの配置から本体が選ぶ。ビット 0 が線路の向き（0 = 南北、1 = 東西）、ビット 1（2）が南・東の隣に駅の建物が無いこと、ビット 2（4）が北・西の隣に駅の建物が無いこと。なので 0・1 = 中ほど、2・3 = 南・東の端、4・5 = 北・西の端、6・7 = 1 タイル。隣に建てると、同じ向きの隣の建物の配置も選び直す（建てる順は関係ない）。隣の駅の建物は、ほかの物（乗客の駅など）でもよい | `bauer/hausbauer.cc` の `build_station_extension_depot`（925〜1044 行付近。OTRP の fork、`5505075fd`、2026-11-22、#115）。配置ごとに本数の違う棒の絵を入れた試しの pak を建てて、画面で見た（記録 [2026-11-22_ami-rail-yard](../records/2026-11-22_ami-rail-yard.md)）。本文の一部は `f20199816` で読み直した、2026-12-22 |
| 名所の建物（`type=cur`）を乗客の行き先にしない | `passengers=0` なら行き先の重みが 0 になり、`chance=0` なら地図の作成などで自動に建たない。建物の道具で選んで建てる（`tool_build_house`。持ち主は公共）。名所の一覧には出ない（一覧は `get_passagier_level()` が 0 でない物だけ。`gui/curiositylist_frame_t.cc`。`f20199816`、2026-12-22）。8 layout の名所は、OTRP v64_2（プレリリース。番号は変わることがあります）より前の版では地図の回転で向きが崩れる（8 layout の町の建物でない物は、停留所の表で回る）。v64_2 からは 0〜3 と 4〜7 のそれぞれの中で回る（[128na/simutrans#44](https://github.com/128na/simutrans/issues/44)。[記録](../records/2026-12-23_ami-v642-platform-embankment.md)）。前の版で回して保存した物は、ずれた向きのまま。4 layout の物はどの版でも回る（`(layout + 3) % 4`） | `dataobj/koord.h` の `weight_by_distance`、`simcity.cc` の `add_target_attraction`、`bauer/hausbauer.cc` の `get_random_desc`、`obj/gebaeude.cc` の `rotate_layout`（コードの読み。OTRP、2026-11-27、#372）。建てて向きを画面で見た（AMI の `ingame/scenic_sample.nut` の区画 MB）。v64_2 より前の版の 8 layout の地図の回転は、90 度で 0→1、1→0、2→5、3→2、4→3、5→4、6⇔7 になることをゲームで見た（AMI、2026-12-23、OTRP v64、#1174。本体の直しは 128na/simutrans#44）。v64_2 で 0〜3 と 4〜7 のそれぞれの中で回ることも、ゲームで見た（2026-12-23〜24。[記録](../records/2026-12-23_ami-v642-platform-embankment.md)） |
| 建設の窓の名所の一覧から隠す（`climates=`） | `climates` に実在しない名前（5 文字以上。例 `hidden`。4 文字以下は無視されて水以外の全部の気候になる）を書くと気候ビットが 0 になり、名所の一覧に「気候条件を無視する」を付けても出ない。pak には残るので、置いた物は保存データから読める。建物を写す道具（スポイト）と同じ設定（`"0<向き><名前>"`）では建てられない（気候を見るため。隠した物は「No suitable ground!」になることをスクリプトから建てて見た。スポイトのクリックは試せていない） | `descriptor/writer/building_writer.cc`、`gui/curiosity_edit.cc` の `put_item_in_list`、`simtool.cc` の `tool_build_house_t`（OTRP の fork、`e96331060`、2026-12-23、#1174）。一覧に出ないことと v1.6 の保存データが読めることはゲームで見た |
| 同じタイルの手前の絵の順（車庫と way） | タイルの物の手前の絵（`frontimage`）は、物の並びの上から下へ（`top-1` → 0）描く。物の並びは way・車庫・建物・way-object の順（way が先頭の 0）なので、way の手前の絵は、同じタイルの way-object と建物（車庫など）の手前の絵より後に描かれ、いちばん上に出る。way-object の手前の絵は、建物・車庫の手前の絵より先に描かれ、下になる（`PRI_WAY`・`PRI_DEPOT`・`PRI_BUILDING`・`PRI_WAYOBJ`。`f20199816`、2026-12-22）。車庫に建物の絵で隠したい物は、way・way-object の奥の絵（`image`・`backimage`）に置く（AMI のリニアは行き止まりの手前の壁を奥の絵に移したが、#413 で取り消した。移すと「way の絵と隣のタイルの way-object」の行（way-object との重なり）の重なりが出る。車庫への重なりは想定どおりとした） | `dataobj/objlist.cc` の `objlist_t::display_obj_fg`（「foreground (needs to be done backwards!)」。OTRP の fork、2026-11-27、#394）。AMI のリニアの車庫に、行き止まりの way の手前の側壁が重なり、奥の絵へ移すと隠れた。車庫は高架（z=2）の way の行き止まりにも建つ（`build_depot` が通る） |
| building の絵のキー | `backimage[layout][y][x][高さ][段階][季節]`・`frontimage` も同じ並び。手前の絵は高さ 0 だけ。季節の 1 は雪の絵（絵が 2 つの建物は、雪のときに 1 を使う） | `descriptor/writer/building_writer.cc`、`obj/gebaeude.cc` の `effective_season`（485 行付近。OTRP、2026-11-21、#112） |
| building の高さと高架 | 本体は奥の絵（`backimage`）から建物の高さ（段）を出す: 段 = ((絵の行数 − 1) × セルの幅 + 高さ 0 の絵がセルの中ほどより上に出る px) ÷ 1 段の px（pak128 は 128px のセルで 16px）の切り捨て。全部の layout・タイルのいちばん高いものが建物の `height_clearance`。高架を引くとき、その高さが高架の高さ（pak128 は 2 段）より高い建物（車庫を含む）の上には引けない。なので 128px のセルの座標で奥の絵の上端が y32 なら 2 段で、高架を上に引ける | `descriptor/building_desc.cc` の `get_drawn_height`（30 行付近）と 176 行付近、`bauer/wegbauer.cc` の 636〜645 行付近（OTRP の fork、`d19f266f6`、2026-11-21、#112）。AMI の車庫（上端 y32）と pak128 の `TrainDepot` の上に、AMI の高架の線路を敷けた（`addons/ami/docs/depot_elevated.png`） |
| 高架の下に建てる操作（画面の道具） | 名所の建物の道具は、カーソルのマスだけを使うので、高架の床を押してもその下の地面に建つ。駅の付属の建物の道具は、地面を指していないと何も起きない（床の上を指すと、状態欄の高さが床の高さになる）。高架の下の地面が見えている所を押すと建つ。絵が高架の床の下面（地面から約 27px = 2 段の 32px から床と桁の厚みを引いた値。`sheetlib` の `ELEV_STEPS`・`BASE_H`・`ELEV_BODY_D`）より高いと、床に隠れる | `simtool.cc` の `tool_build_house_t::do_work`・`tool_station_building_aux`（OTRP-KUTAv6 の `e96331060`）。OTRPv64、`flat_1024_left_3.sve`、AMI の高架の線路 2 本とホームで、付属の建物と名所の建物を `gui.click` で建てた（2026-12-23、#1183）。約 27px は寸法からの計算 |
| building を建てられるタイルと高架の下 | 名所・都市建物・駅の付属の建物は、way か駅のあるタイルには建たない（`boden_t::ist_natur`）。橋脚も way なので、橋脚を敷いたタイルには建たない。高架の下は、建物の高さ（上の行の `height_clearance`）の中に床が無ければ建つ。`tool_build_house` の引数の先頭が `1`（気候を無視）のときは、建物の床より上の高さを確かめない（建物の床と同じ高さか下に高架・橋の床があれば、今も建たない。2026-12-24 にコードを読んだ）。断られたときの文は、名所・都市建物が「No suitable ground!」、駅の付属の建物が「Tile not empty.」 | `simworld.cc` の `square_is_free`・`is_building_clearance_ok`、`simtool.cc` の `tool_build_house_t::work_on_ground`・`tool_station_building_aux`、`boden/boden.h`（OTRP-KUTAv6 の `e963310`、2026-12-23）。ゲームでは、AMI の高架の下に pak128 の建物をスクリプトで建てた（#1173、v64。画面の道具では見ていない） |

### 道路の標識と信号（roadsign）

| こと | 決まり | 確かめた場所 |
|---|---|---|
| roadsign の値 | `cost` は cr 単位で、makeobj が 100 倍して書く（way の `cost` は 1/100 cr）。維持費のキーは無い（pak128 の標識の dat にある `maintenance=` は読まれない）。速さの上限のキーも無く、あるのは `min_speed`（最低速度）だけ | `descriptor/writer/roadsign_writer.cc`（OTRP、2026-11-21、#110）。本文の一部は `f20199816` で読み直した、2026-12-22 |
| roadsign の絵の位置 | 絵は 4 枚（`image[0]`〜`[3]` が北・南・西・東へ進む車に向けた標識）。本体は右側通行で、北行きの絵を北東の角（画面の右）、南行きを南西（左）、西行きを北西（上）、東行きを南東（下）に描く絵として扱い、両方向の標識は 2 枚、一方通行は 1 枚を出す。左側通行の設定では本体が `offset_left`（既定 14。単位はタイルの幅の 1/64 で、横はその 2 倍、縦は 1 倍）だけずらし、奥と手前の描き分けも入れ替える（`obj/roadsign.cc` の `calc_image` の「signs for left side need other offsets and other front/back order」の枝）。雪の絵は無い | `obj/roadsign.cc` の `calc_image`、`descriptor/writer/roadsign_writer.cc`（OTRP、2026-11-21、#122）。pak128 の `Minimum80` を置いて画面で見た。本文の一部は `f20199816` で読み直した、2026-12-22 |
| roadsign の効き目（script） | `command_x.build_sign_at` で置く。一方通行の標識を同じタイルにもう一度置くと向きが逆になる。効き目は way の `get_dirs_masked()` で見える（南北の道路 5 が 4・1 に、東西 10 が 8・2 に）。`sign_desc_x` の `is_one_way()` は読めるが、最低速度は読めない（`get_topspeed()` は 0）。最低速度は情報の窓に「最低速度」で出る | AMI の `ingame/roadsign_sample.nut`（OTRP、2026-11-21、#122） |
| 線路の信号（roadsign の `is_signal=1`） | 画像は `image[n]`（番号）で `向き + 状態 * 4`（向きは道路標識と同じ 0〜3、状態 0 が停止・1 が進行。閉塞信号は 8 枚）。電化した線路の上では、画像が 16 枚以上（`get_count()/8 > 1`）のとき offset 8（前方注意・優先信号は 12）の組を使う。8 枚だけなら電化の組は使わず、同じ絵が出る（`obj/signal.cc` の `calc_image`）。左右は `signals_on_left`（既定は右）で、`offset_left` の単位は道路標識と同じ（タイルの幅の 1/64）。雪の絵は無い（roadsign は季節の絵を持たない）。1 マスに標識は 1 つで、線路 × 道路の踏切では信号と道路標識のどちらを先に置いても、後の 1 つは「Tool has no effects」で拒まれる。路面軌道（`tram_track`）の上には信号が置ける。状態は script の `sign_x(x, y, z).get_state()` で読める（列車が通る間 1、通り過ぎると 0） | `obj/signal.cc`・`descriptor/writer/roadsign_writer.cc`（OTRP）。#278 の PR で作った見本（2026-11-25。#292 で AMI から外した。PR 本文と ADR 0014 に経緯） |

### 車両の寄せ（OTRP の `vehicle_offset`。2026-12-22 に確かめた、#1103）

1 マスに 2 本の線路を描いた way（AMI の `ami_rail_ballast_double`）で、方向ごとに車両を左右に寄せる。コードは `f20199816`。

| こと | 決まり | 確かめた場所 |
|---|---|---|
| 値と向き | 画面の「車両オフセット量」は -63〜63。「モード:絶対値」を切ると、進行方向に対して負が左側通行、正が右側通行になる（1 マス複線は -13 / 13）。`.dat` のキーは無く、敷くときに道具で指定する | `gui/overtaking_mode.cc`・`gui/way_edit.cc` の `set_limits`、ゲームで左右の地図を見た |
| スクリプトの引数 | `build_way`・`build_road` の `vehicle_offset` は内部の値で、画面の値の 2 倍に方式の 1 ビット（絶対値なら +1）を足した物。画面の 13 は 26。橋・トンネルの道具はこの引数を読まないので、スクリプトでは寄せを入れられない | `boden/wege/weg.h` の `get_vehicle_offset`、`script/api/api_command.cc` |
| 同時の予約 | 1 マスを対向の 2 列車が同時に予約できるのは、寄せが 0 でなく、方式が絶対値でなく、way の向きが 2 方向のマスだけで、分岐・行き止まりは 1 列車。向き 4 方向（十字）のマスは寄せと別の決まりで、触れない 2 つの曲がり（北西と南東、北東と南西）を通る 2 列車は同時に予約できる（`ribi_t::are_disjoint_bends`。コードの読みで、ゲームでは未確認） | `boden/wege/schiene.h` の `can_co_reserve_offset` |
| 保存 | way の `rdwr` で 1 バイト書く（OTRP の版 52 以上）。XML で保存して読み直すと残った。zstd など他の保存形式も同じ `rdwr` を通る | `boden/wege/weg.cc`、`addons/ami/ingame/double_track/s_drive_side.nut` |
| 近い斜めと 2 列車 | 並べて敷いた斜めの分け合うマスが十字 1 本になると、同じ斜めの線の対向の列車は同時に通れない。2 本の way になる敷き方は、下の「1 タイルに 2 本の way・斜め」の表 | `boden/wege/schiene.h`、`bauer/wegbauer.cc` |
| 通行の左右を変えた地図 | 通行の左右はスクリプトから変えられない。XML で保存して設定の値を書き換える（手順は [`double_track/README.md`](../../addons/ami/ingame/double_track/README.md)） | `script/api/api_settings.cc` の `get_drive_on_left` は読むだけ |

### 名前の訳とスクリプト

| こと | 決まり | 確かめた場所 |
|---|---|---|
| 名前の訳（アドオン） | アドオンの訳は `addons/<pak>/text/<言語>_<名前>.tab`（言語はファイル名の先頭 2 文字）。先頭の 2 バイトが `§`（UTF-8 の C2 A7）なら UTF-8 のファイル。後は「名前の行・訳の行」の繰り返しで、`#` で始まる行は読まない（読まないのは名前の行の位置だけ。空行を 1 つ置くと、そこから後の組が 1 行ずれる）。名前と訳が同じ組と、`%` の書式の指定が名前と合わない組は捨てる。script の `translate(名前)` で読める | `dataobj/translator.cc`（OTRP、2026-11-21、#122。AMI の道路と標識の名前で確かめた。組を捨てる条件は `load_language_file_body` の読み、2026-11-27、#396） |
| way の名前の長さ | ツールバーのツールチップに出るのは最初の改行か 256 バイトまで。線路の情報窓は全文が出て、窓が名前の幅に広がる | `simtool.cc` の `tool_build_way_t::get_tooltip`、ゲームで情報窓を見た（2026-12-22、#1103） |
| スクリプトからの `change_schedule` | OTRP の `script/` を持つゲームでは通る（車両は `addons/ami/ingame/*_train.nut` で走らせ、重なりは `vehicle_shot.py` で撮る）。2026-11-13 に通らなかった経緯は記録 | `addons/ami/ingame/crossing_train.nut` の列車が 2 駅の間を走る（ゲームで確認、2026-12-10、#428）。[records](../records/2026-11-13_otrp-script-change-schedule.md) |

### トンネル専用の way（`system_type=64`。2026-12-03 に確かめた、#477）

- 本体（OTRP）の `systemtype_t` は 0・1・7・255 だけで、64 の特別扱いは無い（`simtypes.h`）。makeobj と読み込みは数字をそのまま保つ。
- 建設メニューは `system_type` が一致する way だけを並べる（`bauer/wegbauer.cc` の `fill_menu`）。menuconf に `ways(<waytype>,64)` が無いので、64 の way はメニューに出ない。
- トンネルは dat の `way=` の way を中と坑口に敷く（`bauer/tunnelbauer.cc`、`bauer/wegbauer.cc`）。坑口に地上の way が先にあれば、そちらが残る。
- スクリプトの `command_x.build_way` では 64 の way を地上にも敷ける（本体が禁じてはいない）。ゲームでの確認は、地上に敷くのでなくトンネルを掘って中の way を読む。
- アイコンの無い way は道具が作られない（「way の絵と dat のキー」の表の「アイコンの無い道具」の行）。iss の中の way はアイコンが無い。
- 地下表示はスクリプトの `command_x` からは切り替えられない。撮るときは、写しの menuconf の主メニューに `simple_tool[15],44,,U` を置いて `gui.click` で押した。

## 6. 側壁・基盤・バリエーションの作り

- 名前の末尾は `single`（両側）・`back`（奥だけ）・`center`（なし）・`front`（手前だけ）。iss・SIS と同じ並べ方
- 壁: 経路から一定の距離の両側。斜めも同じ作りにする（タイルの辺で直線の壁と同じ点を通る）。
  分岐・十字は、ほかの経路の通り道に入る部分を削る（先の経路の壁を残し、重なった切れ端を消す）
  削った残りがタイルの辺まで少ししか無い短い壁は、手前の絵に入った分が隣のタイルの壁の上に暗い塊で出る。本体は手前の絵を後からまとめて重ねるので、タイルごとに重ねた合成の見本では隠れて見えない（見本は奥を全部、次に手前を全部の順で重ねる）。AMI の旧描画位置の線路の壁は描き分けの `wall_stubs_min` で描かない（新描画位置は基準面を手前へ動かすぶん辺で切れて目立たない。2026-12-20、#1006）
- 基盤: 壁のある側は壁で止まり、壁のない側はタイルの端まで埋まる。経路ごとの板を足し合わせる作りは、分岐で壁を突き抜けた
- 行き止まり: 車止め + 端の壁（タイルの幅いっぱいに作り、残した側壁の外側を削る）。並べると 1 つのコの字になる
- 1 タイルだけの軌道: 全面の基盤だけ（すき間埋めの景観用）
- 高架: 側壁の版 + 橋脚 + 床の下の躯体。橋脚は既定の高さ（pak128 は 2 段）下の地面まで描く
- 近い斜め: 壁の無い版（本体・旧・試作）と道路・高速道路は `diagonal[close1]`・`[close2]` を持つ。道路は斜めの 2 片を中心線で切って 1 枚に描く（片を中心線より広げると、2 片の歩道の面が重なる）。側壁・高架の版は持たせない。分け合うタイルが way 1 本になる敷き方（5 章）では、close の絵を持たせると奥と手前が同じ版になって 2 本の間に壁が立つ。直線で敷いて 2 本の way にすれば、奥の線を back、手前の線を front にできる（`f20199816`、2026-12-22）
- 斜めの基盤の壁の無い側: 中心線から TILE/(2√2)（近い斜めの 2 本の真ん中）より外を削る。タイルの角まで塗ると、隣の線のレールを隠し、隣の線の壁の外へ三角に突き出した。切り口は下ほど中心線へ寄る斜めにする。縦に切ると、奥の線の切り口の側面（暗い）が手前の線の床の上に線で見えた（2026-11-14、ゲームで確認）
- 高架の道路の斜めは、壁のある側の床の側面も薄くする（壁の外の面で深さ 0.22 だけ残し、下を中心線へ寄せる。`sheetlib` の `_road_diag_cuts`）。壁のない側は線路と同じ切り口。縦の側面は、1 マスずらして並べた奥の線の床の側面が手前の線の路面にかぶり、敷く順で出たり消えたりして、保存して読み直すと入れ替わった。残るのは壁の下の 1px ほどの重なり（2026-12-23、ユーザーがこの重なりと境の小さな段を了承）。境の段は、直線との境が直す前の約 1px から約 3px に、十字の角が約 4px から約 6px になった（2026-12-23、128 の OTRPv64 で測った。#1140）。床の南の辺の切り口は手前の側面と同じ暗さにする（明るいと、斜めの薄い床との境が白い三角に見えた）
- 高架の back・center の斜めには橋脚を描かない。手前にいつも front の線があり、その橋脚で足りる。描くと、画面で横向きの斜めでは柱が手前の線の床に暗い点線で見えた
- 画面で横向きの斜め（`nw`・`se`）では、手前の壁・手すり（`frontdiagonal`）がその線のレールを隠す。壁から外へずれても画面では縦にしか動かず、壁の高さ（約 9px）がレールとの間（約 7px）より大きいため。1 本だけでも同じで、車両を走らせても絵の欠けや重なりは出なかったので、このままにした（2026-11-14、ユーザーが確認）
- 版を切り替えて敷く順（2026-11-15、`blender-poc` の `track_review.nut` で確認）: 敷いてあるタイルに別の版を敷くと、本体はそのタイルの way の版を新しい版に置き換える（スクリプトの `build_way` は Ctrl を押した扱いで、速さが同じでも置き換える。`simtool.cc` の `tool_build_way_t`、`bauer/wegbauer.cc` の `build_track`）。直角カーブで back の直線と front の直線をつなぐとき、つなぎ（角の手前と角の 2 タイル）を後から敷くと、角の手前のタイルまでつなぎの版になり、back と front が逆に見える。つなぎを先に敷き、直線で角の手前のタイルを上書きする。後から敷いても置き換わらないことがあったので（同じ見本で、降雪側の側壁だけ）、敷いた後に角と手前のタイルの版を確かめる
- 複線の直角のカーブの版（2026-11-21、在来線の基盤の版と壁・架線つきの壁、iss の `iss_wtg_0240_*` で確認。[記録](../records/2026-11-21_ami-double-curve-base.md)）: 基盤の版のカーブのセルは、画面で横向き（`nw`・`se`）なら back が経路の下・front が上を埋め、縦向き（`sw`・`ne`）なら back が経路の右・front が左を埋める。画面で右と左に曲がる角では、外の線と内の線の版が角の前後で入れ替わる（直線の絵は向きだけで選ばれるので、線の途中で版を替えることは避けられない）。角のタイルを南北の辺の版にすると 4 方向ともつながり、東西の辺の版にすると右・左の角に草の穴が開く。画面の道具では、way は Ctrl なしでも速さが同じなら置き換わり（`simtool.cc` の `tool_build_way_t` は Ctrl なしで「速い way を残す」。残すのは今の way の方が速いときだけ。`bauer/wegbauer.cc` の 2906〜2915 行付近）、壁（way-object）は Ctrl なしだと前の版のまま向きだけ足される（`simtool.cc` の 4723 行付近、`obj/wayobj.cc` の `extend_wayobj`。OTRP `d19f266f6`）。なので way は東西の辺を先に敷いて南北の辺で角を上書きし、壁は南北の辺を先に敷く。画面の道具では試していない
- 渡り線を敷くと経路のタイルの版が替わる（2026-11-21、AMI の `ingame/crossover_wall.nut` で確認。`OTRPv64_3.exe`）: 並べた線の間に渡り線を敷くと、渡り線の経路のタイル（両端の T字と、渡り線の端の直線のタイル）の way が、渡り線を敷いた way に置き換わる。線路の道具は Ctrl を押さなくても、既存の way が新しい way より速いときだけ残す（`simtool.cc` の `tool_build_way_t`、3301 行付近の `set_keep_existing_faster_ways(true)`。置き換えの判定は `bauer/wegbauer.cc` の 2905〜2915 行付近）ので、同じ速さの版どうしでも置き換わる。版の基盤が壁の側を壁で止める作り（AMI）では、置き換わったタイルに草の帯と、壁の外へはみ出す基盤が出る。iss の線路は基盤がどの版もタイル全体を塗る（壁は架線の way-object に入っている）ので、置き換わっても見えない（`../refs/iss/release/pak128/way/rail/standard_concrete_g_<版>.png` の直線と T字のセル）。渡り線の後に本線をそれぞれの版で敷き直すと戻る
- 高速道路の側壁（2026-11-14、`blender-poc` で確認）: 手本は iss の都市高速 `wrg_0120_*`（タイルの端に立つコンクリートの壁）。線路と同じ 4 つの版で、壁の選び方も同じ。複数車線は外側の車線に back・front、内側に center を敷く
- 高速道路の高架: 床（路面と基盤）がタイルいっぱいなので、線路と同じ中央の柱は床に隠れて見えない。柱を道の全幅（両側の壁の下）まで長くすると、床の縁の下に見える。基盤の上面を路面の板と同じ高さにすると重なって基盤の色が出るので、路面の板の厚みより下げる
- 高速道路の橋: 線路の橋と同じセルの並びと dat のキーで作れる。手本の iss の都市高速の橋は床の縁が青い桁だが、基盤の側面を青くしても壁の真下に隠れ、ゲームではほとんど見えない（桁を壁の外へ出す必要がある）
- 壁を way-object に分けた道路の行き止まり（2026-11-19、AMI の道路の高架で確認）: way の絵の白線をタイルの辺まで引くと、白線の端が、別に描いた端の壁の下の縁から 1px 出て明るい点に見える。壁を焼き込む版は壁の外側を削る型で消えるが、分けた版は way の絵に壁が無いので消えない。白線は端の壁の内側の面（経路の始点）で止める
- 道路の壁と基盤の版（2026-11-19、AMI で確認）: 地上の道路は路面がタイルいっぱいなので、直線・T字・十字・坂・1 本の斜めは、通常の版に壁の way-object を重ねるだけで合う。合わないのは 2 つ。複線の直角の曲がりでは、通常の版のカーブ（斜めの絵をタイルの半分で切ったもの。#259 で一般・生活道路の通常の版は円弧・L 字になり、出なくなった。高速道路は今も斜め）の間に草の三角が出る。近い斜めでは、分け合うタイルが way 1 本になる敷き方（5 章）だと、通常の版は近い斜めの絵を描くが、壁は十字の絵になる（10 章）。どちらも、近い斜めの絵を持たず、カーブを斜めの形の別のセルに描いて壁の無い側をタイルの端まで延ばした基盤の版（iss の `iss_wrg_0120_*` と同じ持ち方）で直る（近い斜めは直線で敷く）。高架の複線の直角の曲がりも、カーブを斜めのセルのままにすると三角の穴が開く（`f20199816`、2026-12-22）
- way-object のカーブはカーブの形ごとに 1 つ要る（2026-11-25、AMI の #260。ゲームで確認）: way-object は 1 タイルに 1 つで、カーブのセル（`image[sw]` など）も 1 つしか持てない。斜めのカーブの壁を、円弧・L 字の way（基盤の版）に重ねると、壁が路面の外へずれる。形の違う way ごとに、カーブのセルだけが違う壁を持たせる（AMI の `ami_wall_road_single_arc`・`_ell`。直線・T字・十字・坂は同じ絵）
- 基盤・路面の外側を削る型（`sheetlib/assemble.py` の `_beyond_prisms`。2026-11-25、AMI の #260。道路の基盤 single を描き直して確認）: 経路の点が 3 つの L 字（`MiterPath`）は、2 本の直線として削る（始点と終点を結ぶ斜めの線で削ると、タイルの半分が消える）。円弧（点が 5 つ以上）の外側の型は、4 個の大きな柱にまとめる（64 個の薄い柱を 1 つずつ抜くと、路面が扇形に欠け、白線の脇に透明な細いすき間が出る）
- 道路の地上の基盤の版の雪の絵（2026-11-26、AMI の #360。256 の絵を数え、pak256 のゲームで確認）: 路面の板（厚み 0.04）と路肩の雪の板（厚み 0.0115）を壁の外の面で同じ所で切ると、手前を向く辺で路面の板の切り口（影の色の縦の面）が雪の下に 1 行出て、タイルの手前の縁に暗い線になる（256 で目立ち、128 でも高速道路などに出る）。温帯は路面と同じ暗い色なので見えない。雪の絵だけ、路面の板を内で切って（`road_parts.ROAD_SNOW_ASPHALT_RECESS`）雪の板を張り出させると隠れる。行き止まりの端の壁の側も同じなので、寄せるのは壁の厚み（`_beyond_prisms` の `ww`）の側。切る位置を変えると、まだら（`noisy_material`。物の大きさで決まる座標）の粒の並びも変わる
- 高速道路の橋の桁（2026-11-19、AMI で確認）: 基盤とその下の桁を青くし、壁の外の面まで出す（躯体のように内へ下げない）と、壁の下に約 4px の帯で見える。iss の `iss_br_0120_bridge1` の帯も 4px
- 高速道路のトンネル: 手本の iss の都市高速の坑口は、線路の坑口と同じタイルいっぱいの箱に、口の上の名板を付けたもの。穴は両側の壁の内側まで広げる
- 線路の汚れ（色だけの薄い帯。2026-11-15、`blender-poc` で確認）: レールの周りの汚れは走行面（レールと同じ基準面）に乗せる。新描画位置では走行面が路盤より約 2px 手前にずれるので、
  路盤に乗せると汚れがレールとずれる。そのずれのため、行き止まりでは帯の端を少し詰めないと道床の外へはみ出す。
  雪の絵では汚れを消さず、雪の上の汚れ（灰色）にした（道床が雪に埋もれるので、汚れも雪の上に出す）
- 重ねて使う物の汚し（2026-12-18、#804。盛土を地面の 2 段ずつ持ち上げた輪を内側へ 1 タイルずつ縮めて 3 段に重ねて撮った。`ingame/embankment_stack_sample.nut`）: 絵は接地の段（地面の高さ）を知らず、同じ絵がどの段にも使われるので、高さで決まる汚し（地際ほど暗い・苔）は各段の下端ごとに繰り返し、1 本の高い法面が縞の帯に見える。高さに頼らない汚し（面の向きで決まる雨だれ、升ごとの明暗、しみ）は、段の継ぎ目で縞にならなかった（升の明暗は続いて見え、筋は同じ位置の列に並ぶ。濃さは継ぎ目で変わりうる）。同じ絵が 1 タイルごとに並ぶので、しみの模様は並びに出る。重ねる物の汚しは高さに頼らず作る（[AMI の盛土の文書](../../addons/ami/docs/objects/roadside.md)）
- 地面を段に持ち上げる（2026-12-18、#804。OTRPv64、`flat_1024_left_3`。温暖は原点 (20,60)、降雪は台地 x=532 の上。`ingame/embankment_stack_sample.nut`。単独のタイルの試しは scratchpad の使い捨て nut で、コミットしていない）: `command_x.set_slope(pl, c(x, y, j), slope.all_up_slope)` は平らなタイル 1 枚だけを 1 段持ち上げ、隣は変わらない崖になる（単独の 1 タイルを `j = 0, 1, 2` と 3 回呼ぶと、タイルの z が 1・2・3、slope は 0。隣のタイルは 0 のまま）。段の差が 2 の崖を作るために、外側から順に 1 タイルずつ必要な回数だけ続けて呼ぶと、一部の呼び出しが「Maximum tile height difference reached.」で断られ（一辺 11 の輪の 3 段で 28 回ほど）、段が揃わなかった。高さ `j` ごとに全タイルを回す順（`j = 0` の分を全タイル、次に `j = 1` の分を全タイル）にすると断られず、撮った後に各タイルの `get_ground_tile().z` を読み返して期待どおり（段 i のタイルは 2i、内側は 2 × 段数）になった。持ち上げた地面の上の盛土は、`coord3d` の z にその地面の高さ（`2i` + `gz`）を渡して敷く。`checks/check_embankment.py` の雪の閾値（赤 110）は #804 で 120 から下げた物で、#818 などでこの検査を触るときは戻さない（汚しで影の側の坂の雪の赤が 120 になった）
- 汚し（ウェザリング。2026-11-22、#154）: コンクリートの材質 `sheetlib` の `tiled_concrete_material` に、`tint`（色の倍率）・`streak`（縦の面に縦の筋の雨だれ）・`grime`（`grime_z` の高さの範囲で下ほど暗くする地際の汚れ）がある。既定では掛からない。模様はタイルの 1 辺を周期にするので、タイルの辺でつながる。同じ灰色の物どうしは、色味（`tint`）の差がいちばん等倍で見分けやすかった。雨だれは等倍では細かいざらつきに見えた。AMI のモノレールは、暖かい灰と地際の汚れで第 1 弾の高架・橋脚と見分ける（橋脚は #659 で一度そろえ、#1220 で打ち放しのコンクリートに替えた）（ユーザーの決定。[記録](../records/2026-11-22_ami-monorail-weathering.md)）
- 部品の位置は、部品ごとに足し引きせず、乗る基準面（路盤・走行面）に持たせる
  （レールと道床を別々のやり方で動かして、急坂でまくらぎが道床に埋もれた）

## 7. 継ぎ目の自動判定の限界（2026-11-13、道路の絵をわざと 2px 下げて確かめた）

- 2px のずれは、こちらが手前の継ぎ目に出る草の線（23〜43px）で不合格になった
- 模様のずれは、2px 下げても 1.0〜1.5px にしか出なかった（帯を斜めに横切って測るので小さく出る）。模様だけで不合格になるのは、それより大きなずれ
- 中心のずれは、両側の縁が測れて幅がそろう（差 3px 以下）ときだけ当てになる。坂と平地の継ぎ目は参考（坂の帯は手本でも 6px 広く測れる）。
  歩道付きの道路・全面の道床（縁がタイルの角まで届く）、曲がり（片側の縁しか測れない）、幅の違う相手でも参考値。
  幅の違う相手（Rail_100 は道床が広い）では、中心の差は段ではなく作りの違い
- 草の色は、緑が赤・青より 12 以上、青より 40 以上大きい画素とした。歩道の緑がかった敷石は草にしない。地面の違うマップでは確かめ直す
- 一つの継ぎ目には「相手が奥・こちらが手前」と「こちらが奥・相手が手前」の 2 種類がある。はみ出しの決まりが違う相手だと、片方だけに草の線が出る
- 坂の十字の、坂の斜め隣の角のタイルは、予想図が「坂は地面を後から描く」ことを再現していないので、差が出てもゲームの画面が正しいことがある

## 8. 道具の癖（Blender・ゲーム・シェル）

[render-tools-quirks.md](render-tools-quirks.md) に分けた。

## 9. 分岐（switch）の絵（OTRP 専用）

[way-switch-images.md](way-switch-images.md) に分けた。

## 10. way-object（壁などを way に重ねる物）

| こと | 決まり | 確かめた場所 |
|---|---|---|
| 絵のキー | `backimage`・`frontimage`（16 方向）、`backimageup`・`frontimageup`（`[3]` `[6]` `[9]` `[12]`）、`backimageup2`・`frontimageup2`、`backdiagonal`・`frontdiagonal` | `descriptor/writer/way_obj_writer.cc` |
| 雪の絵 | キーが無い（way の `[1]` に当たるものが無い） | 同上 |
| 分岐の絵・ex 画像 | way-object が 16 番の絵を持ち（`has_switch_image`）、下の way の向きの全部に沿う T字・十字のタイルでは、下の way が出している分岐・ex の番号（16〜35）と同じ番号の絵を使う（自動・予約・固定のどれでも）。その番号が空か、way が分岐の絵を出していなければ、通常の T字・十字の絵。空かどうかは奥と手前で別に決まるので、分岐の番号で片方（たとえば奥）に何も描かない組は、そちらが通常の絵に戻る（AMI の跨座式の電化は、分岐の番号の奥が空で通常の T字・十字の奥にはレールがある `[new2]`・`[nsw2]`・`[nsew2]` で、奥の絵も手前のセルを指す。#1150、2026-12-23 にゲームで確かめた）。隣の way-object の有無は条件にしない。斜め・近い斜め・2 本の way のタイル・坂では使わない。makeobj（60.12）は手前・奥とも 26 枚の並びを書き（キーの無い絵は空）、ex は way と同じく pak への継ぎ足しで入る（9.1）。分岐の絵を持たない way-object は ex を足しても使われないので、16〜25 番に通常の T字・十字の絵を入れて道を開く | `obj/wayobj.h` の `get_image`・`get_front_image`、`obj/wayobj.cc` の `get_junction_image`、`descriptor/way_obj_desc.h` の `get_switch_image_id_by_nr`、`boden/wege/weg.cc` の `set_images`（`f20199816`、2026-12-22）。AMI の架線つきの壁で、Y字・三方分岐に ex の線が出ることを画面で見た（`OTRPv64_3.exe`、2026-11-21） |
| 近い斜めの絵 | 本体は読む（`get_back_close_diagonal_image_id` など。絵があるときだけ、十字のタイルと、同じ waytype の way が 2 本のタイルで使う。`f20199816`、2026-12-22）。makeobj（60.12）の書く側のキーの表（`ribi_codes`、`-`〜`nsew2` の 26 個）に close が無く、書けない | `descriptor/way_obj_desc.h`・`descriptor/reader/way_obj_reader.cc`・`obj/wayobj.cc`・`descriptor/writer/way_obj_writer.cc`（OTRP、2026-11-15） |
| 絵の向き | way-object の絵（直線・T字・十字など）は、way-object 自身の向き（下の way の向きで切り詰める）で決まる。敷くと、隣に way-object があれば way に沿って自動でつながる（`obj/wayobj.cc` の `calc_image`・`extend_wayobj`、`f20199816`、2026-12-22）。並べた線の間の渡り線で、本線にだけ壁を敷いたタイルと、渡り線の経路にも壁を敷いたタイルは、画面が画素まで同じだった | AMI の `ingame/crossover_wall.nut` の敷き方 main と all を撮って比べた（AMI の壁・架線つきの壁・iss の架線、`OTRPv64_3.exe`、2026-11-21） |
| T字・十字の架線（手本） | iss の架線（`catenary_new.dat` の `iss_ot_new_position_catenary_{back,center,front}`）は、T字・十字（`nse`〜`nsew`）に `single` の絵（両側の柱と梁）を使う。渡り線では柱が線路の間に立つ。AMI は T字・十字に、通り抜ける直線と同じ柱（版の壁の側だけ）と梁を立てる（`tools/blender/sheetlib` の `_track_sheet`、#101） | `../refs/iss/src/way-object/rail/catenary_new.dat`（2026-11-21） |
| 1 タイルに置ける数 | waytype ごとに 1 つ。tram は track と同じに数える。同じ waytype の別の way-object を置くと、前のものを置き換える（遅い物を速い物で置き換える設定のときは、速さで決まる）。架線も `waytype=track` の way-object なので、線路の壁と架線は同じタイルに両方は置けない。`own_waytype` を変えても同じ（waytype だけで見る）。架線つきの壁を速い別の way-object で置き換えると、電化が消える | `boden/grund.cc` の `grund_t::get_wayobj`、`obj/wayobj.cc` の `wayobj_t::extend_wayobj`。`own_waytype=water` の試しの way-object でも置き換わった（#382、2026-12-01） |
| `waytype=tram_track` の way-object | 本体は読み込むときに `track` に読み替える。道具は線路の way-object の一覧（`menuconf.tab` の `wayobjs(2)`）に並び、路面軌道の一覧（`wayobjs(7)`）には出ない。線路の way-object になるので、1 タイルの way-object は線路の壁・架線と 1 つを分け合う（線路に張れることはコードの読みで、ゲームでは路面軌道にしか張っていない） | `descriptor/reader/way_obj_reader.cc`（`wtyp==tram_wt`）・`obj/wayobj.cc` の `fill_menu`。AMI の `ami_tram_catenary` が鉄道ツールの窓にだけ並ぶのを見た（OTRP v64、pak128、2026-11-27。#376） |
| 重ねたときの置き換え | 前のものより速い（`topspeed` が大きい）別の way-object を置くと置き換わり、向きは前のものとの和になる。同じ速さ以下なら前のものが残り、向きだけ足される。スクリプトの `command_x.build_wayobj` はこの「速い物だけ置き換える」動き。1 タイルだけ（始点と終点が同じ）で敷くと、向きは前のものと同じ | `obj/wayobj.cc` の `wayobj_t::extend_wayobj`（OTRP、2026-11-17） |
| 置き換えで消えるつながり | 置き換えで前のものを消すとき、隣のタイルの way-object の向きから、このタイルの側を外す。新しい方は向きを引き継ぐので、隣へつなぎ直さない。隣の絵が行き止まりになるので、置き換えた後に隣からの区間をもう一度敷く | `obj/wayobj.cc` の `~wayobj_t` と `extend_wayobj`（OTRP、2026-11-17。AMI の見本の近い斜めで確かめた） |
| 近い斜めの分け合うタイル | 同じ waytype の way が 2 本あるタイル（OTRP）では、way-object 1 つが両方の線にかかり、線ごとに斜めの絵（`backdiagonal[<線の向き>]` など）で描く（`two_legs`）。斜めの絵が無ければ曲がりの絵 | `obj/wayobj.cc` の `calc_image`・`display`（OTRP、2026-11-17） |
| 近い斜めの絵を持つ way の分け合うタイル | way が 1 本（向きが十字の 15）のタイルでは、way-object も十字として描かれる（way-object の近い斜めの絵が無いとき）。way が 1 本になる敷き方（5 章の近い斜め）では、分け合うタイルの壁が十字の絵になり、2 本の線の間に壁の切れ端が立つ。壁を重ねる way には近い斜めの絵を持たせず（6 章）、直線で敷く | `obj/wayobj.cc` の `calc_image`（542〜548 行付近、OTRP、2026-11-19）。AMI の道路の通常の版に `ami_wall_road_back`・`front` を重ねて見た（`addons/ami/docs/road_wall_close_plain_zoom.png`）。本文の一部は `f20199816` で読み直した、2026-12-22 |
| 分け合うタイル用の絵は別の way-object に持たせる | way-object には近い斜めのキー（close）が無いので、分け合うタイルの線も、普通の斜めのタイルと同じ `backdiagonal`・`frontdiagonal` の絵で描かれる。分け合うタイルで絵を変えたいとき（架線の梁の長さなど。分け合うタイルでは隣の線が TILE/√2、隣のタイルに並べた斜めでは TILE·√2 離れる）は、斜めのキーだけを持つ別の way-object を作り、分け合うタイルに 1 タイルずつ重ねる。速さを 1 大きくすると、通常の版を敷き直しても置き換わらない（`extend_wayobj`） | AMI の `ami_wall_rail_twin`・`ami_wall_rail_twin_catenary` で確かめた（OTRP、2026-11-18） |
| way-object の道具の並び | 道具の一覧は waytype → 速さ（`topspeed`）→ 名前の順に並ぶ | `obj/wayobj.cc` の `compare_wayobj_desc`（OTRP、2026-11-18） |
| 速さの値 | 列車の速さを縛るのは架線（電化）の way-object だけ。`own_waytype` が `track` なら電化ではない | `obj/wayobj.cc` の `update_electrification`・`electrify_way` |
| 電化の way-object と壁 | 電化（`own_waytype=electrified_track`）の way-object を置くと、下の way が電化される（スクリプトの `way_x.is_electrified()` で読める）。近い斜めの分け合うタイル（way 2 本）に置いた電化の way-object でも、`get_way` で読める 1 本目は電化された。2 本目はスクリプトで読めないので見ていない。壁だけの線の一部を電化の版で置き換えると、境の外側の壁だけのタイルが行き止まりの絵になる（上の「置き換えで消えるつながり」）。壁だけの版を境のタイルまで敷き直すと戻る | AMI の `ingame/sample.nut` の区画 WE と、`flat_512.sve` で 8 タイルの back の線の中ほど 4 タイルを架線つきにして見た（OTRP の `OTRPv64_3.exe`、2026-11-18） |
| 架線の手本の寸法 | iss の新描画位置の架線（`catenary_new_*`）: 柱は線路の両側でタイルの角に立ち、上端が地面から約 41px。梁は柱の上端の高さでタイルを横切る。線は 1px の 2 本で、縦に 2px 離れ、タイルの中心で地面から約 21px と 23px（絵の位置は `-64,-28` なので、地面の中心はセルの y=124）。柱は奥の絵（`*_rear`）、梁・線と手前の柱は手前の絵（`*_surface`）。`back`・`front` は壁の側だけに柱が立ち、梁は反対側のタイルの端まで延びる。`center` は梁と線だけ | `../refs/iss/src/way-object/rail/single_rear.png`・`single_surface.png`・`back_surface.png`・`center_surface.png` を Blender で読み、不透明な画素の範囲を測った（2026-11-18） |
| 架線の線（pak128） | pak128 の架線（`../refs/pak128/infrastructure/catenary_all/classicalcatenary.dat` の `classic_catenary`）の線は上下 2 本: 上がちょう架線、下がトロリ線で、間にハンガー（1px の縦線。直線では画面の横 16px ごと、1 タイルに 4 本）。線はどちらも 1px（直線は 1 行に 2px ずつの階段）。タイルの中心で地面から下が約 24px、上が約 28px（縦に 4px 離れる）。画面で縦向きの斜め（`frontdiagonal[sw]`・`[ne]`）では 2 本が重なり、幅 1px の縦線 1 本に見える | `elec_classiccatenary.png` の `ns`（0.0）と `elec_classiccatenary_diago.png` のセルを Blender で読み、列ごとの不透明な画素を測った（セルは 128px、地面の中心は y=96。2026-11-18） |
| 橋の上の手前の絵 | 橋のタイルでも、way-object の手前の絵（`frontimage`）は車両の後に描かれる（地上と同じ）。橋に欄干・壁を描かず、壁を way-object で重ねても、手前の壁・柱は車両より手前に出る | `boden/grund.cc` の描く順。iss の `iss_bt_0120_center` に AMI の架線つきの壁を重ね、編成を置いて撮った（`OTRPv64_3.exe`、2026-11-18） |
| トンネルの坑口と way-object | 坑口のタイルの way-object は、平らなタイルの絵で描かれ、坑口の覆いに隠れる（覆いから突き出さない）。坑口のタイルに way-object が無いと、隣のタイルの壁は行き止まりの絵になるので、壁・架線は坑口とトンネルの中を通して敷く。トンネルの中の way も電化の way-object で電化される | `boden/tunnelboden.cc`（`get_weg_hang` が平らを返す）、`obj/tunnel.cc`。AMI の見本の T1〜T3 と、iss のトンネルに iss の架線を重ねて見た（`OTRPv64_3.exe`、2026-11-18） |
| リニア（`maglev_track`）の way-object と電化 | `own_waytype=electrified_track` の way-object（AMI のガイド）を重ねたリニアの way は電化され、`waytype`・`own_waytype` とも `maglev_track` の way-object（AMI のチューブ）を重ねた way は電化されない。way-object は waytype ごとに 1 タイルに 1 つなので、両方は同じタイルに重ねられない | AMI の `ingame/maglev.nut` の `[check]` の行（`elec` の有無）で見た（OTRP v64、`flat_512.sve`、2026-11-27。#371） |
| 手本 | iss の線路の壁は、架線の way-object に入っている（`../refs/iss/src/way-object/rail/catenary_new.dat` の `iss_ot_new_position_catenary_{single,back,center,front}`。`own_waytype=electrified_track`）。道路の壁と中央分離帯も、1 つにまとめた way-object がある（`way-object/road/wall_with_center_divider.dat`）。道路の側壁は way-object（`../refs/iss/src/way-object/road/wall_1.dat`。`waytype=road`・`own_waytype=road`・`topspeed=65535`）。橋脚（`util/pier/ground`、`waytype=tram_track`）と歩道（`util/sidewalk`、`waytype=water`）は、別の waytype の way を隣や下のタイルに敷く | `../refs/iss/src/`（2026-11-15） |
| 運河（`water`）の way の高架と way-object | `waytype=water` の way も `system_type=1` で高架になり、高架の道路の隣のタイルに並べて敷け、地上の道路の上を横切って敷ける（下の道路のタイルは道路の way 1 本のまま）。`waytype`・`own_waytype` とも `water` の way-object は、地上の water の way にも高架の water の way にも重ねられ、高架では高架の床の高さで描かれる。斜めのキー（`backdiagonal` など）を持たない way-object は、L字の角のタイルでカーブのセル（`backimage[sw]` など）の絵になる | AMI の `ami_sidewalk_elev` と `ami_wall_sidewalk_*` を `ingame/sidewalk_struct.nut` で敷き、`[check]` の行（高さ 2 のタイルの way と way-object、地上の `has_two_ways()`）と画面で見た（`OTRPv64_3.exe`、`flat_512.sve`、2026-11-21。`addons/ami/docs/sidewalk119_*.png`） |

## 11. くどさの物差し（描き込みの量の目安。2026-11-20、同日に合わせ直し）

[way-detail-measures.md](way-detail-measures.md) に分けた。

## 12. 線路の部品の画面での大きさ（2026-11-20）

[way-detail-measures.md](way-detail-measures.md) に分けた。

## 13. 道路の信号機（roadsign の自動で切り替わる信号。#824）

[traffic-light.md](traffic-light.md) に分けた。

## 14. 線の太さと寸法の決め方（pak の大きさとの関係。#1048）

[way-detail-measures.md](way-detail-measures.md) に分けた。
