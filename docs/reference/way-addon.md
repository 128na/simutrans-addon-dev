# way アドオンの知見（本体の描き方・dat の決まり・手本の作り）

線路・道路・側壁・高架・橋・トンネルなどの way 系アドオンを作って分かった「決まり」をまとめる。
本体（Simutrans）と手本（pak128 標準・SIS・iss）の作りを、ソース・画像・ゲームで確かめたもので、このリポジトリのコードを読んでも分からない。

- 作業の手順は書かない。手順はスキル（[way-addon-build](../../.claude/skills/way-addon-build/SKILL.md)・[way-calibration](../../.claude/skills/way-calibration/SKILL.md)・[refine-rounds](../../.claude/skills/refine-rounds/SKILL.md)）にある
- 調べた経緯は書かない。経緯は `docs/records/` と各アドオンの README にある
- 各項目に「どこで確かめたか」と、数値には測った日付を書く。新しい手本・新しい本体では測り直す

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
  地面の菱形は幅 128・高さ 64 で、`ami_canal_scenic` を `(x,y)=(0,0)` から `(4,4)` へ `command_x.build_way` で敷くと（AMI の `ingame/canal_diag_probe.nut`（#680 で外した）、`OTRPv64`、`flat_512_left_v64`、2026-11-24。景観の運河は今は斜めの絵を持たないので、並びを見るときは pak128 の `canal_020` などに替える（AMI は運河を配らない。#680）。`get_dirs` の値は絵に関係しない）、通った 9 タイルの `get_dirs()` は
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

| こと | 決まり | 確かめた場所 |
|---|---|---|
| way の手前の絵 | `frontimage`・`frontimageup`・`frontimageup2`・`frontdiagonal` | `descriptor/writer/way_writer.cc` |
| 雪の絵 | 同じキーの `[1]` | 同上 |
| way の坂の番号 | `imageup[12]` 北が高い・`[3]` 南・`[6]` 東・`[9]` 西 | ゲームで確認 |
| 橋の端 | 坂のタイルから始まる橋は `Start`（平らな絵）、平地から立ち上がる橋は `Ramp`（坂の絵）。2 段は `Start2`・`Ramp2` | `descriptor/bridge_desc.cc` |
| 橋の `Ramp[N]` | 北が高い坂の絵（本体の `slope_t::north` は南が高い坂で、そのとき `S` の絵を使う） | 同上 |
| 橋の `Start[N]` | 南が高い坂のタイルで使われる | 同上 |
| 橋の `ramp[n]` と way の坂の番号 | 橋の `ramp[n]`（北が高い）の坂の形は way の `imageup[12]`、`ramp[s]` は `imageup[3]` に当たる。way は数字、橋は文字で書く | 上の `Ramp[N]` の行と way の坂の番号の行（2026-12-03、#506） |
| 平地から立ち上がる橋の高さ | 2 段の坂の地形（pak128）で、橋が `Ramp2` の絵を持つと、平地の端の坂は 2 段（32px）上がり、`Ramp2` が使われる。手前（東・南）へ下る坂の縁は画面でちょうど 45 度、奥（西・北）へ上がる坂の縁は水平になる。`Ramp2` が無い橋（pak128 の `Rail_160_Bridge`）は 1 段の `Ramp` で、坂の縁は横 64px・縦 48px（約 37 度）。`ramp2` は dat に必須ではないが、無い橋は平らな地面から 1 段しか立ち上がれない | `descriptor/bridge_desc.cc` の `get_ramp`。AMI の橋と `Rail_160_Bridge` を `flat_512.sve` で並べて縁を測った（#90、2026-11-21）。`ramp2` の無い橋は `bauer/brueckenbauer.cc` の高さの範囲（`has_double_ramp`。コードの読み）と pak256 の規格 `site/spec/elevated.md`（2026-12-03、#506） |
| 橋脚の手前の絵 | 地図の橋脚は `frontpillar` を描かず、`backpillar` だけを使う（道具の窓の見本は別）。`pillar_asymmetric=1` の橋脚は、その `backpillar` の絵を手前の層（車両の後）に描く。1 つの橋脚を奥と手前の 2 枚に分けられない | `obj/pillar.cc` の `calc_image`（`get_background`）、`obj/pillar.h` の `get_image`・`get_front_image`。見本は `gui/way_edit.cc`（本体 `5505075fd`、コードの読み。2026-12-03、#506） |
| アイコンの無い道具 | `icon` の無い way・way-object は道具が作られない（way は、橋などに載せる way を選ぶ `weg_search` からも外れる）。橋・トンネルは道具は作られるが、ツールバーに出ない | `bauer/wegbauer.cc` の `register_desc`・`weg_search`、`obj/wayobj.cc` の `register_desc`、`bauer/brueckenbauer.cc`・`tunnelbauer.cc` の `register_desc`、`gui/tool_selector.cc` の `add_tool_selector`。pak256 の規格 `site/spec/gui.md`（本体 `5505075fd`、コードの読み。2026-12-03、#506） |
| way-object の坂の絵 | 坂のタイルは `frontimageup`・`backimageup`（2 段の坂は `…imageup2`）だけを使い、平らな絵に代えない。無ければ坂で何も描かれない（絵だけの話で、電化は絵と別に付く）。番号は way と同じ数字（`[3]`・`[6]`・`[9]`・`[12]`） | `obj/wayobj.h` の `get_image`、`obj/wayobj.cc` の `calc_image`・`finish_rd`、`descriptor/way_obj_desc.h`、`descriptor/writer/way_obj_writer.cc`（本体 `5505075fd`、コードの読み。2026-12-03、#506） |
| `imageup2` の一部だけを書く | way と way-object の writer は、2 段の坂のキーのうち書いてある物だけを順に詰める。先頭や途中を抜かすと後ろが詰まって向きがずれる。後ろを省くと、その向きは way では描かれず、way-object では 1 段の絵になる。4 つ全部書くか全部省く（全部省くと 1 段の絵を使う） | `descriptor/writer/way_writer.cc`・`way_obj_writer.cc`、`descriptor/way_desc.h` の `get_slope_image_id`、`way_obj_desc.h` の `get_front_slope_image_id`・`get_back_slope_image_id`（本体 `5505075fd`、コードの読み。2026-12-03、#506） |
| トンネルの `image[N]` | 北が高い坂のタイル | `descriptor/tunnel_desc.cc` |
| トンネルの坑口 | pak128 では 2 段の坂にしか置けない | `bauer/tunnelbauer.cc` |
| 地形の坂の番号 | 角の桁は sw=1・se=3・ne=9・nw=27。1 段の北が高い坂は 36、南 4、東 12、西 28（2 段は 2 倍） | blender-poc の `ingame/*.nut` で確認 |
| 高架 | dat は `system_type=1`（waytype が `air` の物は除く。空港の滑走路は `system_type=1` でも高架ではない）。平地に敷くと way は地面の 2 段上（`z+2`）のタイルに乗る（pak128）。スクリプトで高架のタイルに道具を使うときはその高さを渡す | blender-poc の `src/track_elev_*.dat`。`ingame/switch_all.nut` で `get_tile_at_height` を見た（2026-11-14）。`air` の例外は `ingame/beta_check.nut` の `st == 1 && wt != "air"`（#844） |
| 高架の既定の高さ | pak の `simuconf.tab` に `way_height_clearance` が無いと、`height_conversion_factor` と同じ段数になる（本体は pak の simuconf を読む前に 0 にし、0 のままなら factor を入れる）。pak128 は factor が 2 なので 2 段。高架の橋脚と持ち分は 2 段（32 行）下の地面まで描く。ユーザーの simuconf（pak の外）で変えるとその値になり、OTRP では道具ごとに高さを足せる（`height_offset`）。その高さでは橋脚が地面に届かないか、地面に埋まる | `simmain.cc`（`set_way_height_clearance`、2026-11-15）、アドオンを確かめるゲームの pak128 の `config/simuconf.tab`（`height_conversion_factor = 2`）。高さを足す処理は `bauer/wegbauer.cc`・`gui/overtaking_mode.cc` |
| 近い斜め（1 タイルずらして並べた斜め 2 本。間隔は TILE/√2） | way の `diagonal[close1]`（北西と南東の角の 2 片）・`diagonal[close2]`（北東と南西）。分け合うタイルは十字 1 本の way になり、絵があればこれを使う。絵が無い way では、分け合うタイルに 2 本の way（それぞれ普通の斜めの向き 6・9）が入り、それぞれの斜めの絵を描く。close 用の別の絵が自動で割り当てられることはない | 本家 r12021（`bc593e19b`）、OTRP の `weg_t::check_close_diagonal`（ribi が 4 方向で close の絵があるときだけ）。手元の `makeobj`（60.12）はキーを読む。2 本の way は blender-poc の `ingame/close_diag.nut` で敷いてタイルの中身を読んだ（2026-11-14） |
| `tram_track` の way は高架にできない | 本体は読むときに `waytype=tram_track` を `track` の `system_type=7` に置き換えるので、dat の `system_type=1` は消える。高架にする飾りは、ほかの waytype にする | `descriptor/reader/way_reader.cc` の `desc->wtyp==tram_wt` の枝。試しの way（`system_type=1`）が 7 になり地面に敷けた（#382、2026-12-01） |
| 高架の道路のタイルに `tram_track` の飾りは重ねられる | 道路の上の路面軌道は「交差が要らない」扱い（`needs_crossing` が偽）で、「高架に交差は作らない」の判定より前に通る。高架の道路（`monorailboden`）の高さ（地面 + 高架の段数）を渡して敷くと、道路と飾りが 1 タイルに並ぶ。地面から続く表示の way と同じ向きの決まり（つながる向きで絵が決まる）で動く | `bauer/wegbauer.cc` の `check_crossing`（`// special case: tram track on road`、`// no crossings on elevated ways`）。AMI の高架の分岐・合流の路面表示をスクリプトで敷いて、名前とつながる向きを読んだ（#664、2026-12-15。手で引く操作は未確認） |
| 閉じた斜め（道路 2 本が 1 タイルを分け合う所。[用語集](simutrans-terms.md#closed-diagonal閉じた斜め)）の道路には、路面軌道を重ねられない（地上も高架も） | タイルに way が 2 本あり、自分の waytype の way がまだ無いと、`check_crossing` が無条件で偽を返す（「no triple crossings」。路面軌道は高架でない desc で高架タイルの高さを指して敷くので、地上と高架で同じ判定を通る。他の waytype の高架の way は、先に `is_elevated_ground_usable` が止める）。路面軌道を道路に重ねても way の枠を 1 つ使うので、道路 2 本で枠が埋まったタイルには載らない。「allow closed diagonal」（設定の `always_allow_closed_diagonal`）の入り切りでは変わらない（許さない側では 2 本目の道路が 1 本目と合わさって十字になり、路面軌道は載る）。先に路面軌道を 1 本の道路に重ねてから 2 本目の道路を引く順は、地上・高架とも成功するが、道路が十字になって閉じた斜めではなくなる。地上と高架で差が出るのは、道路の無い斜めに路面軌道だけを敷く並び（地上は成功、高架は支える道路が無く失敗） | `bauer/wegbauer.cc` の `way_builder_t::check_crossing`（337〜339 行）、`boden/grund.h` の `has_way2`。AMI の `addons/ami/ingame/tram_closed_diag_probe.nut` を温暖・雪で流し、手の経路（`gui.click` で way builder の `ami_tram`）でも地上の道路 2 本が失敗するのを見た（#797、2026-12-17。[記録](../records/2026-12-17_ami-tram-closed-diagonal.md)） |
| 閉じた斜めの階段（斜めの階段 2 本が 1 タイルおきに分け合う並び）の端の曲がりは、「許さない側」では丸い曲線になる。許す側（allow closed diagonal を入れる）では端も斜め | 許さない側（`build_way` の `straight=false`）では、階段が通るタイルは十字 1 本（向き 15）になり、中の曲がりは close の絵・斜めの絵になるが、階段の端の曲がり（向き 12 など）は、片側が十字、もう片側が行き止まりなので `calc_diagonal` の斜めの条件（両側が rback か三方向）を満たさず、通常の直角カーブのセル（`image[sw]` など）が出て丸くなる。その曲線のセルは通常の直角カーブと同じなので、dat だけでは斜めに変えられない（変えると全部の直角カーブが変わる）。石畳・路面軌道・道路・線路で同じ。許す側（`straight=true`）は、タイルが way 2 本（向き 3 と 12）で、同じタイルに離れた 2 本の曲がりがあれば常に斜めなので、端も斜め。本体への要望は 128na/simutrans#33 | `boden/wege/weg.cc` の `weg_t::calc_diagonal`（985〜1008 行。1006 行のコメントは fourway だが、判定は `is_threeway` で向き 15 を含まない）、`set_images`（541〜581・641〜646 行）、`check_close_diagonal`（1016〜1060 行）。AMI の `addons/ami/ingame/tram_closed_g.nut`・`tram_closed_probe2.nut` を温暖で流し（2026-12-18、`sim-WinGDI64-OTRPv64.exe`、`flat_1024_left_3.sve`）、階段 2 本の向きの表（15 の斜め並び、端は 12）と画面を見た（#798。雪・坂と、手の GUI での入り切りは未確認） |
| 高架の道路の直線のタイルに、ほかの waytype の高架の way は重ねられない | 「高架に交差は作らない」で止まる（同じ waytype なら置き換わる）。既存の way が曲がりで、向きが重ならないときだけ、その前の枝（`wegbauer.cc:372-381`）で通る。飾りの way を高架にする案は、本線の高架の道路の上では使えない | `bauer/wegbauer.cc` の `check_crossing`（`// no crossings on elevated ways`）。track の高架を道路の高架の上に敷くと失敗した（#664、2026-12-15） |
| 高架の線路の床に、地面用の `track`・`tram_track` の飾りを敷いても絵が替わらない | 高架のタイルの way と同じ waytype で、敷く側が高架でない way は「変える物が無い」扱い（向きは足される）で、絵の定義（desc）が替わらない。床にした線路の高架が、重ねた路面表示の絵を飲み込む。表示の下の床は、waytype を `road` にした絵の無い高架（AMI の `ami_road_floor_elev` だった。#795 段 (3) で、足場の要らない 5 部品に替わって削除した）にする | `bauer/wegbauer.cc` の `build_track` 内の `change_desc = false` の条件（`gr->get_typ() == grund_t::monorailboden && !(bautyp & elevated_flag) && …get_waytype()==desc->get_wtyp()`）。track の高架の床に表示を重ねると、床の way のままで絵が出なかった（#664、2026-12-15） |
| 高架の way の坂の形 | 高架のタイル（`monorailboden`）は敷いたときの地面の坂を持ち続ける。地面を後で平らにしても坂の絵のまま。坂の絵（`imageup`・`imageup2`）で描き分ける飾りは、地形を凹凸にして敷いて戻す。道路のあるタイルの地面は坂にできない（`set_slope` は `Tile not empty.`） | `bauer/wegbauer.cc` の `build_elevated`。AMI の `ingame/stayed.nut`（OTRPv64、#382） |
| `draw_as_ding` と高架 | 高架の way では効かない。このキーは地面のタイルを物と一緒に描く印を立てるが、印を立てる処理（`calc_back_image`）は高架の床からは呼ばれない | `boden/grund.cc` の `calc_back_image`・`display_if_visible`。有無の違う同じ way を敷いた画面の画素の差が 0（#382、2026-12-01） |
| リニア（`maglev_track`）の高架の飾り | 隣の列に敷いても線路・道路の本線とつながらない（本線を引くと失敗する）。リニアの本線は端のタイルにつながる。速さ 1 の `maglev_track` の高架 way は、リニアの way の既定の物になる（`set_default` が遅い高架の way を選ぶ。コードの読み） | `bauer/wegbauer.cc` の `set_default`・`weg_search`。試しの pak（#382、2026-12-01） |
| 高架の way の雪の絵 | 気候を後から雪に塗っても、高架の way の絵は描き直されない（季節の変わり目まで夏の絵）。ただし、平らな所の盛土は、敷いた後に塗っても雪の絵になった（#617。`scenic_sample.nut`・`weathering_lineup.nut` の旧い順と新しい順で、降雪側の画素の差が 0。2026-12-09）。確かめたのは `scenic_sample.nut` の盛土と `weathering_lineup.nut` の高架が平らなタイルに載る場合で、坂のタイルで夏の絵になるのは #565 で確かめた（画素の差は、画面の上の道具欄と下の時刻を除いた範囲で比べた）。雪の見本は、気候を塗ってから敷く（`set_slope` は気候を戻すので、坂を作った後にもう一度塗る）。坂のある見本の順は「坂を作る → 降雪に塗る → way を敷く」。先に全部を塗ってから坂を作る順は使えない（坂を作ると温暖に戻り、あとから敷いた way が夏の絵になる。この順の再現は試しの nut で確かめただけで、コミットした見本には無い）。坂を作った直後の `get_climate()` は 4、塗り直した後は 7。夏の絵が出たら、まず坂のタイルの気候を読む。#565 の盛土では、この順にすると前後の降雪の坂の画素の差が 0 になった | AMI の `ingame/stayed.nut`（OTRPv64、#382、2026-12-01）、`ingame/embankment_sample.nut`（OTRPv64、#565、2026-12-09。敷いた後に塗る順と、全部を塗ってから坂を作る順は降雪の坂が夏の絵、坂→塗る→敷くは白） |
| タイルの外へはみ出す絵 | 高架の way の絵が隣のタイルへ約 0.25〜0.30 タイルはみ出しても、画面の端で欠けなかった（`gui.jump` の座標を (x+k, y+k)、k = -6〜6 と変えると画面が 64k px 縦にずれる。ずれを合わせて撮影どうしを比べ、重なる所の画素の差が 0） | AMI の斜張橋の線路用（OTRPv64、#382、2026-12-01） |
| `waytype=tram_track` の way（iss・AMI の橋脚） | 本体は `track` の `system_type=7` として読む。線路の網とつながり、線路の way-object も載る。道路のタイルには、平行でも直交でも重ねて敷け、踏切は作られない。地上の線路と同じタイルでは 1 本の way になる: 橋脚の後に線路を横切って敷くと、そのタイルは線路に置き換わり、橋脚とつながる十字になる。線路の後に橋脚を横切って敷くと、そのタイルは橋脚（速さ 1）の十字に置き換わり、線路が切れる。線路が横切るタイルを飛ばして橋脚を 2 本に分けて敷けば、線路はそのまま通り、橋脚ともつながらない。道路のタイルでは way 2 本になり、道路の十字の向きも残る（pak128 の `Road_050`・AMI の道路で確かめた） | `../simutrans` の `descriptor/reader/way_reader.cc`。AMI の `ami_pier_rail` を `flat_512.sve` で敷いてタイルの中身を読んだ（2026-11-18、`OTRPv64_3.exe`）。道路は `ami_pier_road` を `ingame/road_struct_sample.nut` の区画 P で（2026-11-19） |
| 1 タイルに置ける way の数 | 2 本まで（地面のタイルの `has_way2`）。違う waytype の way が交わるタイルには crossing が要る。要らないのは、路面軌道を道路に重ねるとき（`needs_crossing`）と、斜めのカーブ同士でタイルの中心を分け合わないときなど。トンネルの中・高架・モノレールの高架の地面（`monorailboden`）には crossing を作れない | `../simutrans` の `boden/grund.h`・`bauer/wegbauer.cc` の `check_crossing`（2026-11-21、#102） |
| 同じ waytype の別の way（運河と歩道。どちらも water） | 並べて敷くだけならつながらない（way は敷いた経路の向きにだけつながる）。片方を相手のタイルに突き当てる（横切らせる）と、そのタイルは後から敷いた方の way に置き換わり、3 方向につながる。つながると乗り物は相手の way も通る（船が速さ 1 の歩道を通り、遅れなかった）。way の `max_weight` は経路の判定に使われないので、dat では止められない。運河の斜め 2 本を 1 タイルずらして敷くと、分け合うタイルに water の way が 2 本入る（`has_two_ways`） | AMI の `ingame/canal_link.nut`・`ingame/canal.nut`（#680 で外した。`OTRPv64_3.exe`、2026-11-22、#114）。`max_weight` は `../simutrans` を検索して、読み込みの外で使われていないことを見た |
| 踏切の選ばれ方 | 本体は踏切（crossing）を、2 つの waytype の組と速さだけで選ぶ。way の名前は見ない。同じ組の踏切のうち、way の速さ以上でいちばん遅い速さの物を選ぶ（無ければいちばん速い物）。速さが同じ物どうしは、後に読んだ物になる（読み込みの順で変わる）。どの pak の踏切でも候補になるので、別のアドオンの way との組にも出る。踏切の `speed[0]`・`speed[1]` は、その踏切を通る way の速さの上限にもなる。`waytype[0]` は番号の小さい方（道路 1 < 線路 2 < 狭軌 8）にする: 速さ合わせがその順を前提にしていて、逆に書くと速さの違う踏切が選ばれる（AMI の狭軌 × 線路で、240 km/h 以上の線路が 160 km/h に下がった。2026-12-15、#663） | `../simutrans` の `dataobj/crossing_logic.cc` の `get_crossing`、`boden/grund.cc`（踏切を作るところ、2026-11-21、#111） |
| 踏切の絵 | 踏切のタイルでは、2 本の way の絵の上に、踏切の奥の絵（`openimage`・`closedimage`。乗り物より前）と手前の絵（`front_openimage`・`front_closedimage`。乗り物の後）を重ねる（踏切は物の並びで way の後: `PRI_CROSSING`）。pak128 は奥の絵にタイル全面の路面・レールを描き、iss は遮断機と警報機だけを描く。`[ns]`・`[ew]` は `waytype[0]` の way（道路 × 線路なら道路、線路 × 狭軌なら線路）の向き: 本体は `waytype[1]` が南北のとき `[ew]` の絵を使う。添字 `[0]`・`[1]` は OTRP では夏・雪の絵（`calc_image` が雪かどうかを絵の番号に渡す。雪の絵が無ければ夏の絵）。踏切の物の名前は script から読めない（`crossing_t::get_name` は固定の文字）。踏切になったかは way の `is_crossing` で読む | `obj/crossing.cc` の `calc_image`、`descriptor/crossing_desc.h`、`descriptor/writer/crossing_writer.cc`、`dataobj/objlist.cc`。AMI の踏切を `addons/ami/ingame/crossing_sample.nut` で敷いて、道路の向きと絵の向きが合うことを画面で見た（`OTRPv64_3.exe`、2026-11-21、#111） |
| 踏切の開閉と水路の踏切 | 踏切は `waytype[0]` の乗り物が通るときに開き（`openimage`）、`waytype[1]` の乗り物が来ると閉じる（`closedimage`）。運河の踏切（跳ね橋）は `waytype[1]=water` にすると、船が来たときに閉じた絵（桁を起こした絵）になり、`waytype[0]` の車・列車は桁が下りるまで隣のタイルで待つ。船も、渡っている車・列車が抜けるまで待つ。歩道（`water`）を道路・線路が横切るタイルでは、候補を「0 番目の最高速度、次に 1 番目の最高速度」の降順に並べ、各 way の速さ以上のうち最小の最高速度の踏切が選ばれる。歩道の速さは 1 なので、water 側は最小の物（pak128 の 25）に決まり、道路の速さだけで決まる（AMI の水路の踏切は、一般道路 120・高速道路 360 で選ばれ、生活道路 40 と `Road_050` 50 では pak128 の 100/25 が選ばれる。#1056 の実測） | `dataobj/crossing_logic.cc`（OTRP、2026-11-22、#117）。AMI の `ingame/canal_crossing.nut`（#680 で外し、#1056 で戻した）で、船・機関車・車を往復させ、踏切のタイルを通ったことと、閉じた絵を画面で見た |
| 線路の上の飾りの way（iss の転車台） | iss の転車台は `waytype=road`・`topspeed=65535`・`system_type=0` の way で、絵は向き（ribi）で選ばれる: 向きの無い 1 タイル（`image[-]`）が転車台、直線と行き止まりが遷車台、十字がピット。速さ 65535 の way は、橋・トンネル・街の道路に載る way を選ぶとき（速さ以下で一番速い way）に選ばれない。絵の無い向き（iss ではカーブ・T 字・坂）のタイルは、空の絵（`IMG_EMPTY`）になり、何も描かれない。線路をこの way のタイルに横切らせると、どちらを先に敷いても踏切になる（`is_crossing` が真）。道路を突き当てるとつながる | `descriptor/way_desc.h` の `get_image_id`、`bauer/wegbauer.cc` の `weg_search`（OTRP の fork、2026-11-26、#314）。iss の `iss_util_rail_misc.pak` と AMI の `ami_rail_turntable` を `flat_512_left_v64.sve` で敷いてタイルの中身を読んだ（`addons/ami/ingame/turntable_sample.nut`） |
| 橋の手前のキー | makeobj（60.12）は、橋の手前の絵のキー（`frontimage`・`frontstart`・`frontramp`・`frontpillar` と、その `2` の付くもの）が無いと、キーごとに警告する。奥のキー（`back*`）は無くても警告しない。手前の絵が要らない橋は、手前のキーを全部、空のセルに向ける | `descriptor/writer/bridge_writer.cc`。AMI の `ami_rail_ballast_bridge` のビルドで見た（2026-11-18） |
| 橋脚の段数 | 橋の高さ（橋の床と地面の差）の段数だけ、橋脚（`pillar`）の絵を 1 段ずつ上へずらして重ねる（`pillar_distance` のタイルごと）。橋脚の絵は 1 段の高さで描く | `bauer/brueckenbauer.cc` の `build_bridge`（OTRP、2026-11-18） |
| 橋の上の way | 橋のタイルの way は絵を描かない（橋の絵が描く）。橋の絵に道床・レールまで描く。スクリプトで読む way の名前は、橋を架けた時の way（`Rail_160_Tracks` など） | `boden/brueckenboden.cc`。AMI の見本で読んだ（2026-11-18） |
| 橋の上に載る way | 橋の道具を引いて架けると、橋の上の way は橋の速さ以下で一番速い平地の way（`weg_search`）。同じ速さの way が複数あるとハッシュの順で決まり、別のアドオンの道路が載ることがある（`addon_check` で、AMI の一般道路の橋に blender-poc の `bpoc_expressway_wall_back` が載った）。端のタイルを 1 回押して架けると（スクリプトの `build_bridge_at`）、端のタイルの way が載る。平地の端では、端のタイルの way の向きが 1 方向である必要がある。橋・トンネルのタイルの way は、後から別の way を敷いても置き換わらない | `simtool.cc` の `tool_build_bridge_t::do_work`、`bauer/brueckenbauer.cc` の `build`、`bauer/wegbauer.cc` の `weg_search` と 2787・2895 行付近（OTRP、2026-11-19）。AMI の `ingame/road_struct_sample.nut` の B1・B2・B4 で見た |
| 高架と橋のつなぎ目 | 2 段の坂から始まる橋（`Start2`）の床は高架（2 段）と同じ高さで、高架の端とつながる。高架を先に敷き、後から橋を架けるとつながる。橋を先に架けると、高架を橋の端へ敷けない（スクリプトの `build_way` が空の文字列を返す） | AMI の見本の B4（`flat_512.sve`、`OTRPv64_3.exe`、2026-11-18） |
| building（車庫・停留所）の費用・維持費 | dat に `cost`・`maintenance` を書かないと、pak の `simuconf.tab` から決まる。車庫の費用は waytype ごとの `cost_depot_<rail/road/ship/air>`（線路・路面軌道・モノレール・リニア・狭軌は `rail`）。停留所（`type=stop`）の費用は `cost_multiply_station` などの値 × level × 面積。維持費は `maintenance_building` × level。level は dat の `level`（無ければ 1）。writer は 1 を引くが、車庫・停留所・拡張・港・工場では 1 を戻す。なので `level` を書かない車庫・停留所は level 1 で、pak128 では車庫の維持費が 1800、停留所の費用が 600 cr × 面積・維持費が 1800。0 にするには `cost=0`・`maintenance=0` を書く。dat に書いた `cost`・`maintenance` は 1/100 cr のまま読む（way と同じ） | `descriptor/writer/building_writer.cc` の 108 行と 222 行付近・`descriptor/building_desc.cc` の `get_price`・`get_maintenance`・`simtool.cc` の停留所の費用（OTRP、2026-11-21、#110）。pak128 の値は `pak128.prototype/config/simuconf.tab` |
| 車庫の向き（layout） | `dims=1,1,4` の車庫は、道の出る向きで layout を選ぶ: 南 0・東 1・北 2・西 3。建てるタイルは平らな行き止まり（way の向きが 1 方向）で、way が 2 本のタイル（道路の上の路面軌道など）・停留所・車庫のタイルには建たない | `simtool.cc` の `tool_depot_aux`（6858 行・6906〜6917 行付近。OTRP、2026-11-21、#112）。AMI の `ingame/depot.nut` で 4 つの向きを建てて画面で見た |
| 荷を扱わない停留所（`type=stop`） | building の `type=stop` で `enables_pax`・`enables_post`・`enables_ware` を書かないと、建てたタイルは荷を何も扱わない駅（halt）になる。時刻表に入れた列車はそこへ行って止まり、折り返す。乗客の駅の隣に建てると、その駅の一部になる。駅の道具として、その waytype のメニューに並ぶ。斜めの線路（「No through station here!」）と、坂に向いた絵を持たない物の坂（「Stops on slope require a slope-capable descriptor!」）には建たない（これは 2・4・8・16 配置の物の話。48・80・112 配置の物は建つ。次の行）。高架の線路の上には建つ（`needs_ground` は地面の絵を消すかを決めるだけ） | `bauer/hausbauer.cc` の `fill_menu`（273 行付近）・`simtool.cc` の `tool_station_aux`（5460 行付近）・`obj/gebaeude.cc` の 324 行付近（OTRP の fork、`5505075fd`、2026-11-22、#115）。列車が行って止まり折り返すことは、試しの pak（2 つの停車地の間を走らせ、列車の位置を読んだ）で見た。AMI の `ingame/yard_sample.nut` で建て、駅が乗客・郵便を扱わないことと、乗客の駅とつながることを見た。止まった列車の絵は `addons/ami/docs/yard115_train_zoom.png` |
| 斜め・坂に建つ停留所（`dims=1,1,48`・`80`・`112`。OTRP のみ） | 駅の建物（`type=stop`）の `dims` の 3 つ目が 48 なら斜めの way（閉じた斜めを含む）に建ち、80 なら加えて一段の坂（二段の坂にも建ち、一段の絵で代用される）、112 なら二段の坂の専用の絵が選ばれる。OTRP だけの機能。本家 125.0.1 では駅のメニューに出ない（エラーの画面は出ず起動はする）。本家のソース（`eb7dafc31`。版の表記は 124.5.1）は駅の配置の数を 1・2・4・8・16 だけ認め、48・80・112 は 16 に切り詰めて（ログに `layouts (illegal) => set to 16`）。カーソルと道具の絵は `2 + 大きさ × 配置の数` 番目の子から引くので、切り詰めた後は別の子を読み、道具が作られないため。2・4・8・16 は、斜めに `No through station here!`、坂に `Stops on slope require a slope-capable descriptor!` で建たない。番号は 0〜15 が平地、16〜47 が斜め、48〜63・64〜79 が一段の坂（北・西向き・南・東向き）、80〜95・96〜111 が二段の坂。地図を回すと本体が番号を回すので、28 の基本の形を 4 つの向きで描けば 112 が埋まる。48・80・112 が許されるのは `generic_stop` だけ | `simtool.cc` の `tool_station_aux`（5582〜5844 行）、`bauer/hausbauer.cc` の `calc_diagonal_station_layout`・`build_station_on_slope_way`（1060〜1335 行）、`obj/gebaeude.cc` の `rotate_layout`（146 行）、`descriptor/reader/building_reader.cc`（193〜201 行）（OTRP の fork、`f20199816`、2026-12-19、#691）。本家の切り詰めは aburch/simutrans の `eb7dafc31` の `src/simutrans/descriptor/reader/building_reader.cc`（`building_reader_t::register_obj`）、道具を作る所は `src/simutrans/builder/hausbauer.cc`（`hausbauer_t::register_desc`）、子の番号は `src/simutrans/descriptor/building_desc.h` の `get_cursor`（125.0.1 のソースそのものは読んでいない）。メニューに出ないことは 125.0.1 でユーザーが起動して確かめた（2026-12-20、#908）。pak128 の駅（16 配置）・AMI の操車場（8 配置）・JP の 112 配置の駅（`../refs/pak128-jp-historical-addons`、CC0）を AMI の線路・道路の斜め・坂・閉じた斜めに建てて確かめた（記録 [2026-12-19_ami-platform-survey](../records/2026-12-19_ami-platform-survey.md)）。高架（壁・橋脚つき・坂の上を含む）と、斜めの階段の途中の坂のタイルにも建つ。坂のタイルに曲がりの way は載らない（`wegbauer.cc` の `check_slope`）ので「斜めの坂」は無い（#907。記録 [2026-12-19_ami-platform-diag-elev](../records/2026-12-19_ami-platform-diag-elev.md)） |
| 斜め・坂の停留所の絵の描かれ方（OTRP） | 平地の配置のビット 3 は「ホームの面」（0 = 奥、1 = 手前）で、線路に直角の隣に駅があるとその反対になる。斜めのビット 3 は、本体は隣の駅の値を引き継ぐ・つながらない隣の駅の反対にするだけで、どちらの側の絵かは描く側が決める（本体のコメントは「0 - front, 1 - back」）。閉じた斜め（1 タイルに way が 2 本）に建てると、1 つの建物が脚（way）ごとに 2 つの配置の絵を持ち（`tile`・`tile2`）、北西の脚（画面の横の斜めでビット 0 = 1）の台を先に、もう一方を後に描く。奥の絵どうし・手前の絵どうしでこの順で、奥の絵は全部が手前の絵より先（タイルごとに奥の絵 → 車両 → 手前の絵）。なので画面の横の閉じた斜めで、北西の脚の台を手前の絵にすると、その南東へ向く縁の面が、もう一方の台の上面の上に描かれる。閉じた斜めの片方の台が両端の切れた 1 タイルの台（ビット 1・2 が両方 1）で、もう片方が隣とつながっているときは、1 タイルの台を描かない（両方が 1 タイルなら両方描く。本体のコメントは「a single platform is hidden next to a connected one」）。閉じた斜めに 2 本分の台を出すには、片方の線路の階段に建てた後、もう片方の線路の分け合わないタイルにも建て、分け合うタイルのその線路の側の台を隣とつなぐ（つながらないと、上の決まりで 1 タイルの台が描かれない）。台の側（ビット 3）は、隣の駅から引き継ぐので、建てる順で決まる。建物の高さ（その上に高架を引けるか）は全部の配置の絵の最大 1 つで決まり、絵の上端から段 = (64 − 上端) / 16 の切り捨て（128）で出す | `simtool.cc` の `tool_station_aux`（5769 行のコメント）、`bauer/hausbauer.cc` の `calc_diagonal_station_layout`（1060〜1160 行）・`build_station_on_closed_diagonal`（1187 行）、`obj/gebaeude.cc` の `is_single_platform`・`is_platform_shown`（405〜419 行）・`is_back_leg_tile`（630 行）・`display`・`display_after`（695〜727 行）、`boden/grund.cc` の `display_obj_all`（1576 行）、`descriptor/building_desc.cc` の `get_drawn_height`（30 行）・`calc_height_clearance`（161 行）（コードの読み。OTRP の fork、`f20199816`、2026-12-19、#691）。閉じた斜めの建て方は、AMI の `ingame/platform_sample.nut` の区画 DC で、分け合わないタイルに建てる前と後を撮って見た（見本の撮影、2026-12-19、`sim-WinGDI64-OTRPv64.exe`、`flat_1024_left_3.sve`）。AMI の `ami_rail_platform` のシートを、この描く順で way の絵の上に重ねた合成で、島式の境の筋が出る・出ないを見た（[platform.md](../../addons/ami/docs/objects/platform.md)）。ゲームでの撮り直しはしていない |
| 停留所の配置（`dims=1,1,8`） | 通り抜けの停留所は、8 つの配置から本体が選ぶ。ビット 0 が線路の向き（0 = 南北、1 = 東西）、ビット 1（2）が南・東の隣に駅の建物が無いこと、ビット 2（4）が北・西の隣に駅の建物が無いこと。なので 0・1 = 中ほど、2・3 = 南・東の端、4・5 = 北・西の端、6・7 = 1 タイル。隣に建てると、隣の建物の配置も選び直す（建てる順は関係ない）。隣の駅の建物は、ほかの物（乗客の駅など）でもよい | `bauer/hausbauer.cc` の `build_station_extension_depot`（925〜1044 行付近。OTRP の fork、`5505075fd`、2026-11-22、#115）。配置ごとに本数の違う棒の絵を入れた試しの pak を建てて、画面で見た（記録 [2026-11-22_ami-rail-yard](../records/2026-11-22_ami-rail-yard.md)） |
| 名所の建物（`type=cur`）を乗客の行き先にしない | `passengers=0` なら行き先の重みが 0 になり、`chance=0` なら地図の作成などで自動に建たない。建物の道具で選んで建てる（`tool_build_house`。持ち主は公共）。名所の一覧には出る。8 layout の名所は地図の回転で向きが崩れる（8 layout の町の建物でない物は、停留所の表で回る）ので、向きのある物は 4 layout までにする（回すと `(layout + 3) % 4`） | `dataobj/koord.h` の `weight_by_distance`、`simcity.cc` の `add_target_attraction`、`bauer/hausbauer.cc` の `get_random_desc`、`obj/gebaeude.cc` の `rotate_layout`（コードの読み。OTRP、2026-11-27、#372）。建てて向きを画面で見た（AMI の `ingame/scenic_sample.nut` の区画 MB）。地図を回すことは確かめていない |
| 同じタイルの手前の絵の順（車庫と way） | タイルの物の手前の絵（`frontimage`）は、物の並びの上から下へ（`top-1` → 0）描く。way は並びの先頭（0）なので、way の手前の絵は、同じタイルの way-object と建物（車庫など）の手前の絵より後に描かれ、いちばん上に出る。way-object の手前の絵も建物の手前の絵より後。車庫に建物の絵で隠したい物は、way・way-object の奥の絵（`image`・`backimage`）に置く（AMI のリニアは行き止まりの手前の壁を奥の絵に移したが、#413 で取り消した。移すと次の行の重なりが出る。車庫への重なりは想定どおりとした） | `dataobj/objlist.cc` の `objlist_t::display_obj_fg`（「foreground (needs to be done backwards!)」。OTRP の fork、2026-11-27、#394）。AMI のリニアの車庫に、行き止まりの way の手前の側壁が重なり、奥の絵へ移すと隠れた。車庫は高架（z=2）の way の行き止まりにも建つ（`build_depot` が通る） |
| way の絵と隣のタイルの way-object | 平らな地上では、way の絵は物の段より先に地面と一緒に描く（`display_obj_all` は自分のタイルの way を物の段で描かない。隣のタイルの way を物の段で描くのは、`draw_other_ways`＝坂など `draw_as_obj` のタイルか、地表でないタイルのときだけ）。そのため、way の奥の絵は、同じタイルの way-object だけでなく、隣のタイルの way-object の絵（奥・手前の両方）より下になる。行き止まりの手前の壁を way の奥の絵に置くと、同じタイルと隣のタイルの way-object の手前の側がその壁の上に出て、隣の直線・T字・十字・坂の手前の壁の切り口も暗い縦の線で出る | `boden/grund.cc` の `display_obj_all`（OTRP の fork、2026-12-01、#413）。AMI のリニアのガイドを張ったときと張らないときを同じ区間で撮り比べた（平らな地上はコードの読みと画面で、高架は画面だけで確かめた。出ていた重なりの画像は、取り込まずに閉じた [PR #415](https://github.com/128na/simutrans-addon-dev/pull/415) の「直す前」） |
| building の絵のキー | `backimage[layout][y][x][高さ][段階][季節]`・`frontimage` も同じ並び。手前の絵は高さ 0 だけ。季節の 1 は雪の絵（絵が 2 つの建物は、雪のときに 1 を使う） | `descriptor/writer/building_writer.cc`、`obj/gebaeude.cc` の `effective_season`（485 行付近。OTRP、2026-11-21、#112） |
| building の高さと高架 | 本体は奥の絵（`backimage`）から建物の高さ（段）を出す: 段 = ((絵の行数 − 1) × セルの幅 + 高さ 0 の絵がセルの中ほどより上に出る px) ÷ 1 段の px（pak128 は 128px のセルで 16px）の切り捨て。全部の layout・タイルのいちばん高いものが建物の `height_clearance`。高架を引くとき、その高さが高架の高さ（pak128 は 2 段）より高い建物（車庫を含む）の上には引けない。なので 128px のセルの座標で奥の絵の上端が y32 なら 2 段で、高架を上に引ける | `descriptor/building_desc.cc` の `get_drawn_height`（30 行付近）と 176 行付近、`bauer/wegbauer.cc` の 636〜645 行付近（OTRP の fork、`d19f266f6`、2026-11-21、#112）。AMI の車庫（上端 y32）と pak128 の `TrainDepot` の上に、AMI の高架の線路を敷けた（`addons/ami/docs/depot_elevated.png`） |
| crossing の値 | 費用・維持費のキーが無い。値は 2 本の way の速さ（`speed[0]`・`speed[1]`）と登場年。この速さは、踏切のタイルの way の速さを縛る。踏切を作るときは、2 本の way の速さにいちばん合う crossing を本体が選ぶ | `descriptor/writer/crossing_writer.cc`・`boden/wege/weg.cc` の 483 行付近・`dataobj/crossing_logic.cc` の `get_crossing`（OTRP、2026-11-21、#110） |
| roadsign の値 | `cost` は cr 単位で、本体が 100 倍して持つ（way の `cost` は 1/100 cr）。維持費のキーは無い（pak128 の標識の dat にある `maintenance=` は読まれない）。速さの上限のキーも無く、あるのは `min_speed`（最低速度）だけ | `descriptor/writer/roadsign_writer.cc`（OTRP、2026-11-21、#110） |
| roadsign の絵の位置 | 絵は 4 枚（`image[0]`〜`[3]` が北・南・西・東へ進む車に向けた標識）。本体は右側通行で、北行きの絵を北東の角（画面の右）、南行きを南西（左）、西行きを北西（上）、東行きを南東（下）に描く絵として扱い、両方向の標識は 2 枚、一方通行は 1 枚を出す。左側通行の設定では本体が `offset_left`（既定 14px）だけずらし、奥と手前の描き分けも入れ替える（`obj/roadsign.cc` の `calc_image` の「signs for left side need other offsets and other front/back order」の枝）。雪の絵は無い | `obj/roadsign.cc` の `calc_image`、`descriptor/writer/roadsign_writer.cc`（OTRP、2026-11-21、#122）。pak128 の `Minimum80` を置いて画面で見た |
| roadsign の効き目（script） | `command_x.build_sign_at` で置く。一方通行の標識を同じタイルにもう一度置くと向きが逆になる。効き目は way の `get_dirs_masked()` で見える（南北の道路 5 が 4・1 に、東西 10 が 8・2 に）。`sign_desc_x` の `is_one_way()` は読めるが、最低速度は読めない（`get_topspeed()` は 0）。最低速度は情報の窓に「最低速度」で出る | AMI の `ingame/roadsign_sample.nut`（OTRP、2026-11-21、#122） |
| 線路の信号（roadsign の `is_signal=1`） | 画像は `image[n]`（番号）で `向き + 状態 * 4`（向きは道路標識と同じ 0〜3、状態 0 が停止・1 が進行。閉塞信号は 8 枚）。電化した線路の上では、画像が 16 枚以上（`get_count()/8 > 1`）のとき offset 8（前方注意・優先信号は 12）の組を使う。8 枚だけなら電化の組は使わず、同じ絵が出る（`obj/signal.cc` の `calc_image`）。左右は `signals_on_left`（既定は右）で、`offset_left` の単位は道路標識と同じ（タイルの幅の 1/64）。雪の絵は無い（roadsign は季節の絵を持たない）。1 マスに標識は 1 つで、線路 × 道路の踏切では信号と道路標識のどちらを先に置いても、後の 1 つは「Tool has no effects」で拒まれる。路面軌道（`tram_track`）の上には信号が置ける。状態は script の `sign_x(x, y, z).get_state()` で読める（列車が通る間 1、通り過ぎると 0） | `obj/signal.cc`・`descriptor/writer/roadsign_writer.cc`（OTRP）。#278 の PR で作った見本（2026-11-25。#292 で AMI から外した。PR 本文と ADR 0014 に経緯） |
| 名前の訳（アドオン） | アドオンの訳は `addons/<pak>/text/<言語>_<名前>.tab`（言語はファイル名の先頭 2 文字）。先頭の 2 バイトが `§`（UTF-8 の C2 A7）なら UTF-8 のファイル。後は「名前の行・訳の行」の繰り返しで、`#` で始まる行は読まない（読まないのは名前の行の位置だけ。空行を 1 つ置くと、そこから後の組が 1 行ずれる）。名前と訳が同じ組と、`%` の書式の指定が名前と合わない組は捨てる。script の `translate(名前)` で読める | `dataobj/translator.cc`（OTRP、2026-11-21、#122。AMI の道路と標識の名前で確かめた。組を捨てる条件は `load_language_file_body` の読み、2026-11-27、#396） |
| スクリプトからの `change_schedule` | OTRP の `script/` を持つゲームでは通る（車両は `addons/ami/ingame/*_train.nut` で走らせ、重なりは `vehicle_shot.py` で撮る）。2026-11-13 に通らなかった経緯は記録 | `addons/ami/ingame/crossing_train.nut` の列車が 2 駅の間を走る（ゲームで確認、2026-12-10、#428）。[records](../records/2026-11-13_otrp-script-change-schedule.md) |

見本のスクリプトで坂の向きを逆に指定すると、橋が架からない（絵の問題ではない）。

### トンネル専用の way（`system_type=64`。2026-12-03 に確かめた、#477）

- 本体（OTRP）の `systemtype_t` は 0・1・7・255 だけで、64 の特別扱いは無い（`simtypes.h`）。makeobj と読み込みは数字をそのまま保つ。
- 建設メニューは `system_type` が一致する way だけを並べる（`bauer/wegbauer.cc` の `fill_menu`）。menuconf に `ways(<waytype>,64)` が無いので、64 の way はメニューに出ない。
- トンネルは dat の `way=` の way を中と坑口に敷く（`bauer/tunnelbauer.cc`、`bauer/wegbauer.cc`）。坑口に地上の way が先にあれば、そちらが残る。
- スクリプトの `command_x.build_way` では 64 の way を地上にも敷ける（本体が禁じてはいない）。ゲームでの確認は、地上に敷くのでなくトンネルを掘って中の way を読む。
- アイコンの無い way は道具が作られない（上の表の「アイコンの無い道具」の行）。iss の中の way はアイコンが無い。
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
- 近い斜め: 壁の無い版（本体・旧・試作）と道路・高速道路は `diagonal[close1]`・`[close2]` を持つ。道路は斜めの 2 片を中心線で切って 1 枚に描く（片を中心線より広げると、2 片の歩道の面が重なる）。側壁・高架の版は持たせない。持たせると分け合うタイルが十字 1 本の way になり、奥と手前が同じ版になって 2 本の間に壁が立つ。持たせなければ本体が 2 本の way を置くので、奥の線を back、手前の線を front にできる
- 斜めの基盤の壁の無い側: 中心線から TILE/(2√2)（近い斜めの 2 本の真ん中）より外を削る。タイルの角まで塗ると、隣の線のレールを隠し、隣の線の壁の外へ三角に突き出した。切り口は下ほど中心線へ寄る斜めにする。縦に切ると、奥の線の切り口の側面（暗い）が手前の線の床の上に線で見えた（2026-11-14、ゲームで確認）
- 高架の back・center の斜めには橋脚を描かない。手前にいつも front の線があり、その橋脚で足りる。描くと、画面で横向きの斜めでは柱が手前の線の床に暗い点線で見えた
- 画面で横向きの斜め（`nw`・`se`）では、手前の壁・手すり（`frontdiagonal`）がその線のレールを隠す。壁から外へずれても画面では縦にしか動かず、壁の高さ（約 9px）がレールとの間（約 7px）より大きいため。1 本だけでも同じで、車両を走らせても絵の欠けや重なりは出なかったので、このままにした（2026-11-14、ユーザーが確認）
- 版を切り替えて敷く順（2026-11-15、`blender-poc` の `track_review.nut` で確認）: 敷いてあるタイルに別の版を敷くと、本体はそのタイルの way の版を新しい版に置き換える（スクリプトの `build_way` は Ctrl を押した扱いで、速さが同じでも置き換える。`simtool.cc` の `tool_build_way_t`、`bauer/wegbauer.cc` の `build_track`）。直角カーブで back の直線と front の直線をつなぐとき、つなぎ（角の手前と角の 2 タイル）を後から敷くと、角の手前のタイルまでつなぎの版になり、back と front が逆に見える。つなぎを先に敷き、直線で角の手前のタイルを上書きする。後から敷いても置き換わらないことがあったので（同じ見本で、降雪側の側壁だけ）、敷いた後に角と手前のタイルの版を確かめる
- 複線の直角のカーブの版（2026-11-21、在来線の基盤の版と壁・架線つきの壁、iss の `iss_wtg_0240_*` で確認。[記録](../records/2026-11-21_ami-double-curve-base.md)）: 基盤の版のカーブのセルは、画面で横向き（`nw`・`se`）なら back が経路の下・front が上を埋め、縦向き（`sw`・`ne`）なら back が経路の右・front が左を埋める。画面で右と左に曲がる角では、外の線と内の線の版が角の前後で入れ替わる（直線の絵は向きだけで選ばれるので、線の途中で版を替えることは避けられない）。角のタイルを南北の辺の版にすると 4 方向ともつながり、東西の辺の版にすると右・左の角に草の穴が開く。画面の道具では、way は Ctrl なしでも速さが同じなら置き換わり（`simtool.cc` の `tool_build_way_t` は Ctrl なしで「速い way を残す」。残すのは今の way の方が速いときだけ。`bauer/wegbauer.cc` の 2906〜2915 行付近）、壁（way-object）は Ctrl なしだと前の版のまま向きだけ足される（`simtool.cc` の 4723 行付近、`obj/wayobj.cc` の `extend_wayobj`。OTRP `d19f266f6`）。なので way は東西の辺を先に敷いて南北の辺で角を上書きし、壁は南北の辺を先に敷く。画面の道具では試していない
- 渡り線を敷くと経路のタイルの版が替わる（2026-11-21、AMI の `ingame/crossover_wall.nut` で確認。`OTRPv64_3.exe`）: 並べた線の間に渡り線を敷くと、渡り線の経路のタイル（両端の T字と、渡り線の端の直線のタイル）の way が、渡り線を敷いた way に置き換わる。線路の道具は Ctrl を押さなくても、既存の way が新しい way より速いときだけ残す（`simtool.cc` の `tool_build_way_t`、3301 行付近の `set_keep_existing_faster_ways(true)`。置き換えの判定は `bauer/wegbauer.cc` の 2905〜2915 行付近）ので、同じ速さの版どうしでも置き換わる。版の基盤が壁の側を壁で止める作り（AMI）では、置き換わったタイルに草の帯と、壁の外へはみ出す基盤が出る。iss の線路は基盤がどの版もタイル全体を塗る（壁は架線の way-object に入っている）ので、置き換わっても見えない（`../refs/iss/release/pak128/way/rail/standard_concrete_g_<版>.png` の直線と T字のセル）。渡り線の後に本線をそれぞれの版で敷き直すと戻る
- 高速道路の側壁（2026-11-14、`blender-poc` で確認）: 手本は iss の都市高速 `wrg_0120_*`（タイルの端に立つコンクリートの壁）。線路と同じ 4 つの版で、壁の選び方も同じ。複数車線は外側の車線に back・front、内側に center を敷く
- 高速道路の高架: 床（路面と基盤）がタイルいっぱいなので、線路と同じ中央の柱は床に隠れて見えない。柱を道の全幅（両側の壁の下）まで長くすると、床の縁の下に見える。基盤の上面を路面の板と同じ高さにすると重なって基盤の色が出るので、路面の板の厚みより下げる
- 高速道路の橋: 線路の橋と同じセルの並びと dat のキーで作れる。手本の iss の都市高速の橋は床の縁が青い桁だが、基盤の側面を青くしても壁の真下に隠れ、ゲームではほとんど見えない（桁を壁の外へ出す必要がある）
- 壁を way-object に分けた道路の行き止まり（2026-11-19、AMI の道路の高架で確認）: way の絵の白線をタイルの辺まで引くと、白線の端が、別に描いた端の壁の下の縁から 1px 出て明るい点に見える。壁を焼き込む版は壁の外側を削る型で消えるが、分けた版は way の絵に壁が無いので消えない。白線は端の壁の内側の面（経路の始点）で止める
- 道路の壁と基盤の版（2026-11-19、AMI で確認）: 地上の道路は路面がタイルいっぱいなので、直線・T字・十字・坂・1 本の斜めは、通常の版に壁の way-object を重ねるだけで合う。合わないのは 2 つ。複線の直角の曲がりでは、通常の版のカーブ（斜めの絵をタイルの半分で切ったもの。#259 で一般・生活道路の通常の版は円弧・L 字になり、出なくなった。高速道路は今も斜め）の間に草の三角が出る。近い斜めでは、通常の版が近い斜めの絵を持つので分け合うタイルが way 1 本になり、壁が十字の絵になる（10 章）。どちらも、近い斜めの絵を持たず、カーブを斜めの形の別のセルに描いて壁の無い側をタイルの端まで延ばした基盤の版（iss の `iss_wrg_0120_*` と同じ持ち方）で直る。高架の複線の直角の曲がりも、カーブを斜めのセルのままにすると三角の穴が開く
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
- 汚し（ウェザリング。2026-11-22、#154）: コンクリートの材質 `sheetlib` の `tiled_concrete_material` に、`tint`（色の倍率）・`streak`（縦の面に縦の筋の雨だれ）・`grime`（`grime_z` の高さの範囲で下ほど暗くする地際の汚れ）がある。既定では掛からない。模様はタイルの 1 辺を周期にするので、タイルの辺でつながる。同じ灰色の物どうしは、色味（`tint`）の差がいちばん等倍で見分けやすかった。雨だれは等倍では細かいざらつきに見えた。AMI のモノレールは、暖かい灰と地際の汚れで第 1 弾の高架・橋脚と見分ける（橋脚は #659 でモノレールの柱の材質にそろえた）（ユーザーの決定。[記録](../records/2026-11-22_ami-monorail-weathering.md)）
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

### 8.1 検証用の保存データ（2026-12-15 から）

AMI の動作検証は `flat_1024_left_3.sve`（検証用のフォルダ `addon_check` の `save/` にある、1024 四方・左側通行・年代設定なしの v64 の地図）を OTRP v64（`sim-WinGDI64-OTRPv64.exe`）で開いて行う。ほかのアドオンと AMI の一回きりの比べ（`iss_*.sh`・`calib_capture.sh` など）は、前の地図 `flat_512_left_v64.sve`（512 四方の平らな地図。x=0〜255 が温暖、x=256〜511 が塗った降雪）も使う。AMI の配る案内の画像を撮る `addons/ami/ingame/guide.sh` も、例外としてこの前の地図を使う（下の `flat_1024_left_3` は地面を上げると気候が変わる。#740）。

以下は `flat_1024_left_3` の値（2026-12-15 に実測。#696）。

- x=0〜507 は温暖で平ら（高さ 0、`get_climate()` が 4）。x=512〜1022・y=1〜1022 は高さ 8 の台地（`get_climate()` が 5）。x=508〜511 と台地の縁（y=0 など）は坂。同じ見本を x を 512 ずらし、高さに台地の高さを足して敷けば、夏と雪を 1 つの地図で見られる（残高が負でも坂・橋・トンネルを作れる）
- 台地が雪になるのは、気候を塗ったからではなく高さのため。本体は「高さ ≧ 雪線、または arctic の気候（7）」を雪にする（`boden/wege/weg.cc`）。夏の雪線は arctic の下限の高さで、この地図は 7（`flat_1024_left_2.sve` を写して、arctic の上の境を 13 から 7 にした。6 月の台地の雪は 13 では消え、7 では残る）。塗った気候（`climate_map`）は土地を上げ下げすると元に戻るが、高さの雪は残る。平地・1 段と 2 段の坂・高架・高架を敷いた後に上げた地面が、塗り直さずに雪になる
- 台地で座標を作るときは、z に台地の高さ（`square_x(514, 1).get_ground_tile().z`）を足す。z=0 のまま `build_way`・`set_slope` すると、何もできずに空の返り値になる。見本の nut は `function gz(x)` で持つ
- 雪線は月で夏の値と冬の値の間を動くが、この地図はどちらも 7 なので、月が進んでも台地は雪のまま（1930 年 6 月まで進めて確かめた）
- 読み取り専用のファイル。こちらからは保存しない（MCP からはもともと保存できない）。敷いた見本を残したいときは、ユーザーがゲームで保存する
- 開くたびに空のマップに戻るので、見本は毎回スクリプトで敷く。敷く場所が空いているかは先に確かめる
- それまでの `flat.sve`・`flat_snow.sve`・`flat2.sve` は、古い見本（座標がそのマップに合わせてあるもの）を見直すときだけ使う

### 8.2 気づいた癖

主題ごとに分けて書く。新しい癖は、合う小見出しの末尾に足す。

#### 8.2.1 Blender

- Blender: Boolean の適用に `bpy.ops.object.modifier_apply` を直接使うと遅い（シーン更新で約 2 倍）。`boolean()` を通す。`use_self` は、削る形が自分と重なるときだけ要る（帯を 1 本ずつ削れば外せる）。詳細は `tools/README.md` の「描画が遅いとき」（2026-11-17）
- Blender: 厚みが 0 になる形は、切り抜き（Boolean）で形ごと消える。地面に切り上げるときは上面を少し上で止める
- Blender: 断面が凹む桁（I 形・逆 U 字など）は、箱を並べて `merge` で 1 つにせず、**1 本の輪郭（反時計回りの点列）を `sweep` で押し出して 1 つの閉じた立体にする**。面で接した箱どうし（上の板とウェブなど）を 1 つのメッシュにすると、高さのある部品をタイルで切る処理（`clip_to_tile` の Boolean）で壊れ、側面が丸ごと消えた（上の板だけが残る。128 のシートの拡大で、今の形には桁の側面があり、箱を結合した案には無いことで確かめた）。凹んだ輪郭の端面（`sweep` の端の 1 枚の n 角形）はそのまま切れた（2026-12-09、AMI #568。懸垂式の I 形の桁 `monorail_parts.py` の `_susp_section`）
- Blender: 作った直後のカメラの `matrix_world` は更新されていない。向きは `rotation_euler.to_matrix()` から取る
- 特殊色（夜に光る色など）: `make_sheet` はセルの絵のパスから `_mask.png` を引く。絵を重ねて別のパスに書くときは、マスクも同じ順で重ねて書く（忘れると特殊色が落ちる。`render_layers` は `_save_mask`。AMI #726、2026-12-16。橋脚・坑口・踏切の合成はマスクを書かないので、そこに特殊色の部品を足すときは足す）。`roadsign3d._render_ss` で描く物（標識・信号機）は `_render_special_mask` が縮める前の大きさでマスクを描く（#891 より前はマスクが無く、`special=` を渡しても黙って落ちた）
- Blender: 奥の層と手前の層を分けて描くとき、相手の物を `hide_render` にすると、相手が落とす影も消える。相手の材質を holdout（`ShaderNodeHoldout`）に差し替えると、
  相手の画素は透明（アルファ 0）のまま影は残る（Blender 4.5.16、`BLENDER_EEVEE_NEXT`。板が地面に落とす太陽の影の画素の値が、そのまま描くと 0、
  holdout でも 0、`hide_render` では日なたと同じ 0.62。2026-12-03、#506）。holdout は手前にある物の後ろも抜くので、相手に隠れる画素は自分の層に残らない

#### 8.2.2 ゲーム（起動・画面・保存データ・敷き方）

- ゲーム: 検証用のフォルダの `script/` が本家（125.0.1）のままだと、`schedule_entry_x(pos, load, wait)` が座標を読めず、`change_schedule` が「項目が 2 未満」で失敗する。OTRP の `script/`（`script_base.nut` など）に揃える（2026-11-18、`docs/records/2026-11-18_script-schedule-entry-stale-script-dir.md`）
- ゲーム: 急坂のある所へ `gui.jump` すると、画面の縦の位置が見当から大きくずれる（急坂の十字で 64px）
- ゲーム: 坂の見本の斜め隣を崖のままにすると、崖の岩が草の色の判定に掛からず、道床の縁が測れない。角だけ上げた坂にする
- ゲーム: OTRP 本体を手元でビルドした `../simutrans/build/default/sim.exe` は MSYS2 の DLL を使う。MSYS2 の `mingw64/bin` を PATH に足して起動しないと、`libpng16-16.dll` が無いと言って起動しない
- ゲーム: MCP の `run_squirrel` で渡したスクリプトの中の日本語の文字列は、`選` が `u9078` のような形に崩れる。名札（`tool_set_marker`）など画面に出す文字は ASCII にする
- ゲーム: 古い検証用の `flat2` はフリープレイになっておらず、残高が大きく負のまま。しばらくすると破産し、MCP が応答しなくなったりゲームが終わったりする。フリープレイはスクリプトから切り替えられず、`player_x.book_cash` もシナリオ専用で使えない（2026-11-14）。見本は起動してすぐに敷いて撮る
- ゲーム: 平らなマップで土地を上げると、そのタイルは雪でなくなる（`flat_snow` で、上げた所の地面が岩の色になり、坂の道は雪なしの絵 `[0]` で描かれた。2026-11-14。`flat_512` の降雪側でも同じだった。2026-11-15）。上げたタイルの気候は温暖（`get_climate()` が 4）に変わっていた。敷いた後に `command_x(tool_set_climate).work(pl, 始点, 終点, "7")` で一帯を降雪に塗り直すと、坂の道も雪の絵になった（`flat_512`、2026-11-15）。ただしこの塗り直しで絵が替わるのは地面のタイルだけで、高架の way は敷いたときの絵のまま残る（`simworld.cc` の `recalc_transitions` は `get_kartenboden` だけを見る）。土地を上げたタイルの上に高架を敷くなら、土地を変えた直後、way を敷く前に塗り直す（`flat_512`、2026-11-19）。高さで雪になる台地（8.1 の `flat_1024_left_3`）では、塗り直しは要らない（2026-12-15、#696）
- ゲーム: 敷いた way は、起動したまま `command_x(tool_remove_way).work(pl, a, b, ""+wt_road)` で消せる（約 0.16 秒、すぐ反映。`OTRPv64_3`、`flat_512`、2026-11-22）。範囲の**両端のタイルは残り**、間だけが消える（255〜257 で 256 だけ。1 タイルだけ消すときは a と b に同じ座標を渡す）。範囲の途中が途切れていると "Ways not connected" になるので、つながった範囲ごとに消す。気候の境目（x=256）と `square_x(x,y).get_climate()` は 8.1 のとおり。確かめた経緯は [記録](../records/2026-11-22_ami-thumbnail-layout-proposal.md)
- ゲーム: `command_x.build_way` に始点と終点だけを渡して斜めに敷くと、経路探索で L 字になる。斜めの見本は 1 タイルずつ階段の形に敷く
- ゲーム: `flat2` は残高が足りず `set_slope` が失敗する（Insufficient funds。公共事業のプレイヤーでも同じ）。坂のある見本は `flat_512` で敷く
- ゲーム: `sample_check.sh` のようにゲームを裏で起動するスクリプトの出力を `| tail` に流すと、ゲームを閉じるまで返ってこなかった。出力をファイルに書くと、敷き終えたところで返った（2026-11-17）
- ゲーム: 同じフォルダで複数のゲームを同時に起動すると、`settings.xml` が消えることがある。起動のたびに `settings_old.xml` を消し、`settings.xml` をそこへ改名してテーマを読み、名前を戻す（OTRP の `simmain.cc`）ので、別の台の削除が退避中の設定に当たる。4 台同時で 26 回中 2 回消えた。並列で動かすときは台ごとに別のフォルダで起動する（`addons/ami/ingame/sample_parallel.sh`）。`settings.xml` を読み取り専用にすると削除は失敗して設定は残るが、ゲームの終了時に設定が保存されなくなる（2026-11-19）
- ゲーム: `pak256poc` の地面で `gui.set_zoom(3)`（pak128 での等倍）にすると、256 のタイルが約 133px（半分）に映った。`gui.set_zoom(0)` で約 256px（等倍）になった（OTRP v64、`flat_512_left_v64`、`-screensize 1408x1120`、2026-12-03、#495。理由は確かめていない。[記録](../records/2026-12-03_ami-v2-straight-tile.md)）。256 を等倍で撮るときは、撮った絵のタイルの幅を見てから拡大率を決める
- dat に `noconstruction=1` の無い車庫・操車場（building）は、建ててから**ゲームの時刻が 5000 tick を超えて進むまで**、本体が「工事中の穴」の絵を出す（建物の pak の絵ではなく、pakset の `construction_site` の絵。pak128 の車庫は出る）。`noconstruction=1` を書くと出ない。AMI の車庫（#466）と操車場には書いてあり、`check_depot.py` が見る（#486）。`check_depot.py` は、本物の 256 のシートでは半画素の許し無しで 96 枚とも通る。
  - 実時間の待ちはゲームの速さで変わる。通常の進み方では tick は実時間 1 ms × 時間の倍率 / 16 ずつ進むので、5000 tick は等速で約 5 秒、`debug.set_game_speed(0)`（倍率 1）で`frames_per_second = 25` では約 100 秒（端数の切り捨てが無ければ 80 秒。倍率 1 の進みは描画の間隔で変わる）。これは実測した tick の進み（等速で約 1000/s、倍率 1 で約 51/s。2026-12-10、#637。測り方は [`script-api.md`](script-api.md) の「車両を止めて撮る」の `ticks` の行）からの計算で、工事中の絵が終わるまでの秒数そのものは測っていない。一時停止中は時刻が進まず、終わらない。256 の撮影では、`SETTLE=5` で撮ると対照の pak128 の `TrainDepot` が完成していて、`SETTLE=0.5` で撮り直した（2026-12-03、#486 の本文）。以前書いていた「約 100 秒」（2026-11-25、#261 の D）の時のゲームの速さは記録が無く、分からない（今回の倍率 1 の値と同じ秒数だが、裏付けにはならない）。
  - 保存データを読み込んだ建物は工事中にならない（建てた時刻は保存するが、工事中の印は保存しない）。地図の回転や、駅の隣の建設・撤去などで絵が差し替わった建物は、その場で工事中が終わる。
  - 本体の根拠（2026-12-10、手元の `simutrans/` の `5505075fd` を読んだ）: `descriptor/writer/building_writer.cc:119`（`noconstruction` → `FLAG_NO_PIT`）、`obj/gebaeude.cc:295`（`set_tile` で工事中にする。差し替えは `:222`・`:378` から工事中なしで呼ぶ）・`:424-433`（`sync_step` が 5000 tick で終える）・`:1140`（`rdwr` は建てた時刻を保存する）、`simintr.cc:109`（tick の進み方）、`simworld.cc:7155-7156`（一時停止はタイマーを止める）・`:7257-7259`（倍率の下限 1）。
- ゲーム: GDI 版は窓を作った後に `ShowWindow(hwnd, SW_SHOW)` を呼び（`sys/simsys_w.cc` の `create_window`）、起動する側の `STARTUPINFO`（`STARTF_USESHOWWINDOW`）の `wShowWindow` がこれを置き換える。`7`（`SW_SHOWMINNOACTIVE`）は最小化して最前面を奪わない（起動の役は `addons/ami/ingame/launch_min.py`）。`4`（`SW_SHOWNOACTIVATE`）は奪わないが手前に重なる（小さい試し窓で確認）。指定なしは、Claude の Bash ツール（Git Bash）から流した Python の `subprocess.Popen` では、窓が出た直後に最前面を奪った。指定なしで奪うかは起動元で変わる（AMI でも、Claude の Bash ツールから `sample_parallel.sh` を流して `./exe &` で 4 台を画面に出した起動は、一度も最前面にならなかった。pak256 の作業では、裏の Git Bash からは奪わず、PowerShell からは奪った）ので、前後を比べる測定は起動元をそろえて書く（OTRP v64、Windows 11、2026-12-12、#654）
- ゲーム: 最小化で起動しても MCP と `capture_screen`（内部の画面バッファを読む。`display_snapshot_png`）は使え、ゲームの時間も等速で進む（10.26 秒で `ticks` が 10253 増えた）。`-screensize` を付けないときの大きさは起動のしかたに関係なく 704x560（`simmain.cc`）で、最小化した窓を `SW_SHOWNOACTIVATE` で戻してもこの大きさと撮影の大きさは変わらなかった（2026-12-12、#654）
- ゲーム: 敷くスクリプトが返った時点で駅（`noconstruction=1` の無い建物）はあるが、上の 5000 tick のあいだは撮影に敷地の穴の絵で写る（駅を建てた直後と約 3,300 tick 後は穴）。撮る側は `world.get_time().ticks` が敷いた後から 5000 を超えるまで待つ（`ingame/before_after.sh` の `wait_built`）。車両はさらに時間がかかる（最も遅い機関車は、約 18,400 tick で車庫から 6 タイルだった）。704x560 の撮影の下 21 行（539 行目から）は日付・時刻・所持金の帯で、撮るたびに変わるので、画素の差を数えるときは除く（2026-12-16、OTRP v64、#729）
- ゲーム: 最小化で起動すると、左上の道具の帯の吹き出しが撮影に写る（ゲーム内のマウスが初期の位置のままになるためと読んでいる。未確認）。本体はどのクリックでも吹き出しを消すので（`gui/simwin.cc` の `EVENT_CLICK`）、何も押さない画面の外への `gui.click(-10000000, -10000000)` で消える。`config/simuconf.tab` の `show_tooltips = 0` は、テーマ（`themes/*.tab`）の指定が後から上書きするので効かない（2026-12-12、#654）
- ゲーム: 最小化で起動していても、致命的エラーの通知の窓は約 1 秒最前面を奪う（pak256 の作業で確認した。128-bit-net/pak256#522。AMI では未確認、2026-12-12）
- ゲーム: 夜の撮影は、写しの `config/simuconf.tab` の `day_night_shift = 0`（昼夜の切り替えを止める）と `daynight_level = <0〜9>`（暗さ）で固定する（`ingame/game_lib.sh` の `DAYNIGHT_LEVEL`）。値 n の効き方（2026-12-16、OTRP v64、`flat_1024_left_3` に `ami_rail_ballast` の行き止まりを敷き、704×560・`set_zoom(3)` で 0〜9 を撮って比べた。#731）:
  - 地面や特殊色でない絵は、赤と緑が 0.75^n 倍、青が 0.83^n 倍（`display/simgraph16.cc` の `calc_base_pal_from_night_shift`）。掛けた後に RGB565 へ切り捨てるので、暗い色ほど式より暗くなる。上の道具の帯と下の日付の帯を除く 330880 画素で、「0 の画素 × 倍率を切り捨て」が 1〜9 のどれでも 330878 画素で一致した（4 と 9 で外れた画素の位置を見ると、灯の 2 画素だった）。画面の平均の赤の比は、1 で 0.71、4 で 0.27、9 で 0.006（式の値は 0.75・0.32・0.075）
  - 夜に光る色は、昼の色と夜の色を n/4 で混ぜ、**4 で点き切る**。5 以上は周りが暗くなるだけ（同じ関数の `min(night, 4)`）。車止めの灯（昼 `E3E3FF`、夜 `FFFFE3`）の撮影の画素は、0〜4 で `E0E0F8`・`E8E8F8`・`F0F0F0`・`F8F8E8`・`F8FCE0`、5〜9 は `F8FCE0` のまま
  - 会社の色にも、地面と同じ倍率が掛かる。夜に光る色のうち、昼と夜が同じ値の灰・黄・赤・緑などは暗くならない（同じ関数の `special_pal` と `display_day_lights`・`display_night_lights`。赤 `FF211D`・黄 `FFFF53`・緑 `01DD01` は、暗さ 4 の撮影で昼と同じ画素だった。#891、[記録](../records/2026-12-20_ami-traffic-light-ingame.md)）
  - 上の道具の帯（高さ 32 画素）は、0・4・9 で画素まで同じ
  - 指定が無いときの値は、写した `settings.xml` の値（検証用のフォルダの `settings.xml.v64` では 0。指定なしと 0 の撮影は、帯を除く範囲が画素まで同じ）。`simuconf.tab` の指定は `settings.xml` より後に読まれて勝つ（`simmain.cc`）
  - `simuconf.tab` に同じキーが 2 つあると、**先の行**が使われる（`dataobj/tabfile.cc` の `tabfileobj_t::put`）。`game_lib.sh` は `daynight_level` を先頭に足す。pak セットの `config/simuconf.tab` と `addons/<pak セット>/config/simuconf.tab` は後から別に読むので、そこに書いてあれば上書きする（検証用の pak128 にはどちらも無い）
  - ソースで読んだだけで撮っていないこと: `day_night_shift = 1` では、値は時刻ごとの暗さ（0〜4）に足される。地下の全表示では 0 として描く（`display/simview.cc`）。`simuconf.tab` の値は 0〜9 に丸める（`dataobj/settings.cc`）

#### 8.2.3 ゲームのスクリプト（Squirrel）

- ゲームのスクリプト（Squirrel）: **`get_current_cash()` は 32 ビットの浮動小数で返る（本体 `player/simplay.cc` 947 行が `get_account_balance()/100.0` を返し、`script/api/api_player.cc` 280 行が登録する。Squirrel の float は 32 ビット（`squirrel/sqconfig.h`））。残高の絶対値が大きいと、差を取っても建設費が測れない**。`flat_512` は残高が約 -6.55×10^8 cr で、5.4×10^8〜1.07×10^9 の範囲は 1 刻みが 64 cr。操車場（`cost=60000`、600 cr）の建設費は 640 cr・576 cr（64 の倍数）に見え、乗客の駅も同じく 640 cr、車庫（850000）は 8512 cr（= 133×64）に見えた。費用は `get_current_net_wealth()`（1/100 cr の整数）の差で測ると、60000（= 600 cr）で毎回同じだった（`OTRPv64_3.exe`、`flat_512`、2026-11-22、#160、`addons/ami/ingame/cost_probe.sh`）。建設費の確認は純資産の差で行う
- ゲームのスクリプト（Squirrel）: `base` は予約語で、`local base = ...` と書くと「Error compiling string buffer」でスクリプト全体が通らない（MCP の `run_squirrel`、`OTRPv64_3.exe`、2026-11-22、#154）
- ゲームのスクリプト（Squirrel）: `way_desc_x(名前)`・`wayobj_desc_x`・`building_desc_x` は、無い名前でも null を返さず、インスタンスを返す。有るかは `is_valid()` で確かめる（本体 `script/api/api_obj_desc.cc` の `export_is_valid`。2026-11-22、#154。`addons/ami/ingame/weathering_lineup.nut` の `ok`）
- 上の続き（2026-11-27、#404。v64 のゲームで確認。本体は `script/api/export_desc.cc` の `get_desc_pointer` が、見つからないときもポインタが空のインスタンスを作る。[スクリプトの API](script-api.md) も参照）: `bridge_desc_x`・`tunnel_desc_x`・`sign_desc_x`・`vehicle_desc_x` も同じ。`good_desc_x` だけは無い名前でも有効な「None」の貨物が返る。無い desc を `command_x.build_way`・`build_wayobj` に渡すと例外（`No way provided` など）になり、スクリプトが止まって、それまでの報告も返らない。desc を返す補助の関数は、無ければ報告して `null` を返し、敷く側で `null` を飛ばす
- ゲームのスクリプト（Squirrel）: `local a = d[1], b = d[2];` のように 1 つの `local` で 2 つ以上を宣言すると、2 つ目以降に違う値が入った（`b` が 2 になった。MCP の `run_squirrel`、`OTRPv64_3.exe`、2026-11-21）。`local` は 1 つずつ書く

#### 8.2.4 描画（シート・sheetlib・測る道具）

- blender-poc の坂の測り方（`slope_measure.py`）: このアドオンのレールは「赤 − 青」の大きい行で探す。赤みの強いさび色を道床に塗ると、さびをレールと取り違えて寄りが最大 1px ずれた。汚れの色の赤みは抑える（2026-11-15）
- 描画: セルごとの生の絵は `work/<シート>_<セル>.png` に書かれ、レイアウト検証用モード（`SHEET_LAYOUT=1`）でも同じ名前になる。同じシートの通常の描画と同時に動かすと、互いのセルを取り込んだシートができた（AMI の在来線、2026-11-17）。順に動かす
- 描画: 雪のような明るい青みの色は、まだらや発光で明るい粒が透明色（231,255,255）に近づき、`sheet_audit.py` の透明色に近い画素（near_key）の候補になる。雪の色は赤を緑より上にして透明色から離す（AMI の道路の雪は 0.88・0.86・0.97。0.86・0.86・0.97 では歩道のセルに候補が 3 つ出た。`docs/records/2026-11-20_ami-road-refine-round3.md`、2026-11-20）
- 描画（Python）: `sheetlib/__init__.py` は部品の関数を、モジュールと同じ名前で出す（`monorail_parts` など）。`import sheetlib.monorail_parts as MP` はモジュールでなく関数を返し、`MP._M_MONO_BEAM = ...` は黙って関数の属性になる。モジュールは `sys.modules["sheetlib.monorail_parts"]` から引く（2026-11-22、#154。[記録](../records/2026-11-22_ami-monorail-weathering.md)）
- 描画（Python）: モジュールを分けて関数や定数を移したとき（空港の大型の駐機場・格納庫を `airport.py` から `airport_large.py` へ移した #1079 など）、`sheetlib.airport` に旧名を読ませる `__getattr__` を残していても、移した名前の差し替え（ラウンドの `apply` が `sys.modules["sheetlib.airport"]` 越しに値や関数を書き換える、`mock.patch.object(airport, 名前)`）は効かない。`airport_large.py` のコードは自分のモジュールの名前を読み、エラーも出ない。差し替えるときは、その名前を今持つモジュール（`sys.modules["sheetlib.airport_large"]`）を引く（2026-12-21、#1079 の reviewer の指摘）
- 描画（精細化のラウンド）: `combine.py` は案ごとに 2 つの数字を出す（記録の下書きの表と、選ぶ画面の案の名前。#1077）。**外形の差**は、土台と不透明な画素の形が違うセルの数と画素の数（対象のシート全体）。形を変える案は差があって正しいので落とさず、意図した所だけが変わったかを見る（表面だけの案なのに差が出たら、部品が面から出ている。#1066 の旅客ホームは 81 セル・320 画素の、斜めの縁の 1px のでこぼこだった）。**雪/夏**は、観点の `cells` の並び順（向きごと）に「雪の絵で土台から変わった画素 / 夏の絵で変わった画素」。夏で変わるのに雪で 0 や極端に少ないなら、その細部は雪に埋もれている（#1057 の格納庫の天窓。向きによって端の点だけ残った）。`夏差なし` は夏で変わらず、`雪だけ N` は雪でだけ変わった。256 の回は出さない（128 の回の数字を `pick<ROUND>/stats.json` に残して記録に使う）。数字だけで落とさず、見本の絵と合わせて判断する（2026-12-21）
- 描画: `noisy_material`（まだらの材質）は、`material()` の自己発光（`emit`）を引き継がない。`material(...)` で作った一色の材質（例: AMI の白線 `MARKING_LINE` は発光 0.35）を、`noisy_material` のまだらに替えるときは、同じ `emit` を渡す。渡さないと、同じ色の範囲でも灰色に沈み、1px の線が薄く見える（`addons/ami/blender/render.py` の `MARKING_LINE_WORN` で、色を 0.62〜0.84 にしても、発光を付けるまで元より暗いままだった。ゲームで前後を撮って確かめた。2026-11-23、#197）
- 描画: `noisy_material` のまだら（ノイズの Vector をつながない）は、板ごとの座標で決まる。同じ Scale でも板の大きさで粒の大きさが変わり（AMI の路面表示の路面で、輪の大きな板は大きな斑、6 車線の小さな板は細かい粒）、矢印・縞のような小さな板に欠けの段を載せても粒に見えず、板全体がくすんだ。ノイズの Vector に Geometry の Position（世界座標）をつなぐと、粒の大きさが板によらずそろい、欠けも粒として出た（Scale は 1 単位あたりの値になる。2026-12-19、#873、シートのセルを 4 倍で比べた。`addons/ami/blender/refine/round_marking.py` の `_world`〔#1076 で外した。main の `ca112775` にある〕。[記録](../records/2026-12-19_ami-marking-refine-round1.md)）。板をまたいで同じ粒にしたい物（路面の肌・塗料の欠け）は、Scale や段の値だけで試さない
- 描画: 材質の模様を Object の z で決めると、坂では形ごと持ち上がるので、平らなタイルと違う所に出る（高さの帯が坂の壁で斜めの線になった。2026-12-02、AMI の #373。シートの坂のセルで確認）。高さで色を変える材質は `core.height_bands` を使う（`apply_slope` が持ち上げた高さを頂点の属性に書き、材質が引く）。平らなセルだけ見ると気付かないので、坂のセルも必ず見る
- 描画: 並列描画（`render_parallel.py`）で、対象ごとのアイコン・カーソルの後処理（`icons.py --own`）が同時に動く。`icons.py` の文字の一時ファイルが全プロセス共通の名前（`work/_icon_text.png`）だったため、取り合って札の字が欠けたり別の対象の絵が混ざったりして、並列に描いた回だけシートがコミット済みと違った（2026-11-24、Blender 4.5.16、#244。#229 の高架 3 枚も同じ原因の可能性が高い。未確認）。今の `icons.py` は文字の一時ファイルを書かず、一時の置き場はプロセスごとの `tempfile.mkdtemp(prefix="ami_icons_")`。新しく一時ファイルを書く道具は、対象や PID の入った名前にする（[記録](../records/2026-11-24_parallel-render-icon-text-race.md)）
- 描画: 壁の back のシート（`ami_wall_rail_back`・`ami_wall_rail_old_back`）の 0.4・1.4 は、ツインの壁（`ami_wall_rail_twin`・`ami_wall_rail_old_twin`）のアイコンとカーソルのセルで、タイルの絵ではない（ツインの壁は自分のシートを持たず、絵は front の版から作る）。壁のシートは基盤の対象（`ami_rail_ballast_base_back` など）が書くので、対象を描き直しただけだと `icons.py --own` がこれらを書かず、ツインのセルは空に、壁のシート自身のアイコン・カーソルは仮の絵（「W」）のままになり、約 1000 画素違って見える。道路の壁（`ami_wall_road_back`・`ami_wall_road_front_divider`）のツインのセルも同じ作り（未確認）。`icons.py`（全部）を流すと、コミット済みとバイトまで一致した（2026-11-25、#268。[記録](../records/2026-11-25_ami-wall-rail-back-icon-cells.md)）。比べるときは、後処理まで流してから比べる
- 描画: `sweep` は折れ線の角で断面を細める（角の前後の向きの平均で断面を向けるので、90° の角では横幅が 1/√2）。L 字のように角を直角に折りたい経路は、`core.MiterPath` で渡す（`sweep` が角で断面の幅を保つ。白線・路肩の雪の型が角で細らず、辺に届く。走行跡と油の帯だけは #682 から、角を半径 3.5 で丸めた経路で作る）。ふつうの経路は変わらない。AMI の生活道路のカーブ（L 字）が使う（2026-11-24、#259。[記録](../records/2026-11-24_ami-road-curve-arc-ell.md)）。円弧のセルは、タイルの角を中心に半径がタイルの半分（2 辺の中点をつなぐ）で、辺で直線・T字・十字と白線の位置がそろい、路面軌道の曲線と同じ中心・半径で重なる
- 描画: pak の大きさ（256 など。`SHEET_PAK_SIZE`。2026-11-25、#266。`tools/blender/sheet_settings.py`・[AMI の README](../../addons/ami/README.md) の「pak の大きさ」）。世界の単位で決めた形はそのままで、画素で書いた値だけ倍率を掛ける。倍率 1 の絵は全画素で変わらない（全シートを変更前のコードで描いた絵と比べて確かめた）。確かめた 256 は、生活道路の通常の版を pak128 を画素ごとに 2 倍にした地面（`pak256poc`）に敷いたもの。**持ち分マスクを大きさに合わせて菱形から引き直すと、坂のタイルと隣のタイルの継ぎ目に、草の画素が 4 画素おきに出た**（地面の縁の階段が 4×2 の段で、マスクの 2×1 の段とずれる）。pak128 の大きさで作ったマスクを最近傍で拡大すると、出なかった（ゲームで確認）。
  - **持ち分マスクは、地面の縁の段と同じ決まりで作る。** 地面が pak256 で描き直した 2×1 の段の物（pak256 の `objects/ground`）になると、拡大したマスクは道路の縁が 4×2 の階段に見えた（2026-11-26、pak256#111）。今は、pak256 の地面と同じ決まり（列 x ごとに、列の中心で上の辺と下の辺を引き、その間の行 y を `上 <= y < 下` で塗る）で、その大きさで直接作る（`cells._ground_mask_direct`、#321）。平らと坂の 65 形すべてで、地面の形と画素で一致する。四隅の凸多角形の内外（画素の中心）で引くと、3 つの角が上がった坂など凸でない 15 形で欠ける。縦の位置は、マスクの角を `GROUND_CY − 1` の行の上の縁に置く（地面のマスを道のセルの (128, 61) に置いた形。pak128 のマスクが地面の約 1.5 行上なのを 2 倍にした位置）。1 行下げると坂の継ぎ目に 1 画素の草、2 行下げると平らな道路のタイルの継ぎ目に草の線が出た（OTRP v64、pak256 の地面。[記録](../records/2026-11-26_ami-ground-mask-256.md)）
  - **マスクを広げるときは、ずらした形の和を 1 行刻みで足す。** 列ごとの判定では、角の近くの列の縦の幅が 2 画素より薄い。pak128 の刻み（道路の坂の地面の位置と道路の位置の差 1 行、橋の端の坂を 32 に刻む）のまま 2 倍にすると間の 1 行が抜けて、マスクに穴ができる。1 段の台の上の十字の奥の角に、横 4・縦 1 画素の草の線が出た（2026-11-26、#333。OTRP v64、pak256 の地面。[記録](../records/2026-11-26_ami-ground-mask-256-holes.md)）
  - **256 では、道路の位置（`ROAD_CY`）で描く物は平らでも地面の位置まで塗る。** pak128 の決まり（平らは奥の 2 辺を 1 行空け、奥のタイルのはみ出しが埋める。坂は本体が地面を後から描いてはみ出しを消すので、地面の位置まで塗る）を 2 倍にすると、坂と平らの境で奥の縁が 2 行跳び、出っ張りに見えた（pak128 でも 1 行跳ぶ）。pak256 には pak128 標準の道路が無いので空けず、奥の縁を地面の菱形の縁にそろえた。並べた 2 本の坂の道路の継ぎ目にも、草の線は出なかった（2026-11-26、#333。pak256 の判断）
  - **ただし、道路（`exits` を渡す物。路面軌道は次の項のとおり塗る）の平らなタイルの、つながる奥の辺（北・西）の上は空ける。** 絵全体を道路の位置へ下げたので、その帯は自分のタイルの外の絵（奥の隣のタイルの手前の端にあたる所）で、つながる辺の先の同じ way のタイルが自分の本当の絵で埋める。手前のタイルは後から描かれるので、塗ると奥の絵を自分の絵の延長で覆い、白線が向きを変える所（2 段の坂・橋の面と端の坂・斜め・高架の曲がり）で線の端が欠け、延長した線が飛び出した。つながらない辺（先は草）は上のとおり地面の位置まで塗るので、坂と平らの境の跳びは戻らない（2026-11-26、#354。pak256 の 256 のゲームで確かめた）
  - **路面軌道はつながる辺の上も塗る**（`track_sheet` の `prof["fill_back_band"]`。持ち分に `exits` を空で渡す）。路面軌道は道路と同じタイルに重なり、道路がその辺でつながらないと（道路は手前で終わる）、道路は帯を塗って道路の端の暗い縁を奥のタイルに描く。軌道も空けると、それをレールで覆う物が無く、土の上の軌道と道路の上の軌道の境・軌道の車庫の前で、レールを横切る暗い線になった。軌道の曲がり・T 字では、塗っても延長の食い違いは見えない（2026-11-26、#365。pak256 の 256 のゲームで確かめた）
- 描画: 踏切のシート（`ami_crossing_road_*`）は道路のシートのセルを写して描く。水路の踏切のシート（`ami_crossing_canal_*`）は運河のシート `ami_canal` と道路・線路のシートを描き終えてから描く。道路のシートと同じ `render_parallel.py` の呼び出しに入れれば、`blender/render_after.py` の順でそれらを描き終えてから踏切が始まる（#539。それより前は同時に始まり、シートがあれば古いまま写し、無ければ落ちた）。下の way だけを描き直して踏切を渡し忘れると、踏切は古い道路のままになる（`python -X utf8 checks/check_crossing.py` が「セルが、踏切を描いたときと違う」と指摘する。2026-11-25、#256 で幹線道路の踏切が古いまま残り、`check.sh` が止めた）。描くときに別の対象のシートを読む物を足したら、`render_after.py` に足す（足し忘れは、`render_parallel.py` が描いた後に印の控えの読み書きから拾って警告する。#611）
- 描画（#933、2026-12-19〜20）:
  - **タイルごとに橋全体を動かして描く物（斜張橋 `sheetlib/stayed.py`）で、位置で決まる模様の材質（`tiled_concrete_material` など Object の座標で決まる物）を使うときは、部品の原点を橋の基準に置き直す**（`_reorigin`）。しないと、同じ橋でもタイルごとに模様がずれ、タイルの境で切れる。
  - 細い物（桁・ケーブル）は、縁を削って測る `half_measure.py` で値が nan になる。くどさは目で見て判断する。
  - 経路の形で内壁の部品を絞る（直線だけに入れるなど）ときは、`tunnel_walls.py` の `_far`・`_bent` より前（経路そのもの）で見る。内側で見ると、斜めのセルで部品が半分消える。

#### 8.2.5 dat

- dat: pak の大きさを変えるとき、dat の数値に倍率を掛ける前に、**本体のコードでその値の単位を確かめる**（画素か、タイルの幅に対する比か）。画素だと決めつけて倍にして外した例が `roadsign` の `offset_left`: 単位はタイルの幅の 1/64（`simconst.h` の `tile_raster_scale_x(v, rw) = v*rw>>6`。描くときに現在のタイルの幅に直す）なので、pak256 でも 14 のまま（28 にすると標識が約 1 タイル外の草地へずれた。2026-11-25、#261 の B）。`offset_left` が効くのは左側通行（`traffic_left`）のときだけ（`obj/roadsign.cc` の `calc_image`。確かめた経緯は [記録](../records/2026-11-25_ami-pak-size-256-ways.md)）。画像の位置合わせ（`icon`・`cursor`・`backimage` などの `,x,y`）は画素で、倍率を掛ける。`cursor` には、同じ dat の絵と同じ offset を付ける（カーソルのセルは `blender/icons.py` が絵のセルをそのまま写して作り、位置の補正はしないので、付けないと置く前の絵がタイルから右下へずれる。車庫・操車場・道路の停留所・道路標識で外れていた。2026-11-25、#282。`check_icons.py` の検査 5 が守る。#287）。見分けにくい値（`offset_left` と同じ `obj/*.cc` の `calc_image` 系）は、本体の描く関数まで読んでから決める。

#### 8.2.6 シェル

- シェル: 標準入力で Python に日本語を流すと cp932 で壊れる。heredoc で `\\n` を含む文字列を書くと改行が壊れることがある

### 8.3 画像を読んで判定するときの限界（2026-11-19）

直線の線路の合成画像で、Sonnet・Opus・Fable を比べた結果（[記録](../records/2026-11-19_image-check-model-comparison.md)）。問題数が少なく、分岐・高架などは試していない。

- 3 倍（最近傍）に拡大すると、2 × 2px の欠け、幅 6px・高さ 2px のはみ出し、1px のずれを 3 モデルとも全問見つけた
- 等倍では 2 × 2px の欠けをどのモデルも見つけられなかった。Sonnet は 1px のずれを、はみ出しと取り違えた
- 1 タイルだけ 6% 明るい違いは、3 倍でもどのモデルも見つけられなかった。20% の違いは 3 倍なら全問見つけた
- 欠陥の無い画像を、欠陥ありと誤って答えたものは無かった

## 9. 分岐（switch）の絵（OTRP 専用）

T字・十字の way に、通常の絵のほかに「分岐の向きを示す絵」を持たせる仕組み。標準の Simutrans には無く、OTRP（KU-TA 由来のソース）の本体だけが読む。
本体のソースで確かめたもの: `descriptor/writer/way_writer.cc`・`descriptor/reader/way_reader.cc`・`descriptor/way_desc.h`・`boden/wege/weg.cc`・`boden/wege/schiene.cc`。
詳しい経緯は OTRP 本体の PR（`128na/simutrans` の `feature/switch-image-override`、フォーク元 `teamhimeh/simutrans#810`）にある。

### 9.1 dat のキーと絵の番号

| dat のキー | 絵の番号 | 本体の呼び方 |
|---|---|---|
| `image[nse1]` `image[new1]` `image[nsw1]` `image[sew1]` `image[nsew1]` | 16–20 | switch 画像（`nw` = false） |
| `image[nse2]` `image[new2]` `image[nsw2]` `image[sew2]` `image[nsew2]` | 21–25 | switch 画像（`nw` = true） |
| （makeobj にキーが無い。pak への継ぎ足しで入る） | 26–30 / 31–35 | ex 画像（`nw` = false / true） |

- 方角の並びは `nse`・`new`・`nsw`・`sew`（T字 4 種）と `nsew`（十字）。手前の絵（`frontimage[...]`）と雪（`[1]`）も同じ並び。
- `image[new2]` が dat にあると makeobj は 26 枚（通常 16 + 分岐 10）を書き、無いと 16 枚で分岐の絵なしになる。**1 と 2 の 10 枚をそろえる**（片方だけ書くと、もう片方は空の絵になる）。
- 本体の判定は枚数だけ。16 枚を超えると switch 画像あり、26 枚を超えると ex 画像あり（`way_reader.cc`）。waytype は問わない。
- ex 画像（26–35）は本体が読むが、`way_writer.cc` のキーは `nsew2` までなので、makeobj の dat からは書けない。
  本体の動作確認には、キーを `nse3`〜`nsew4`（検証用の仮の名前）まで足した makeobj を別に作って使った。本物のキー名は決まっていない。
- 専用の makeobj が無くても、標準の makeobj で作った pak に画像ノードを継ぎ足せば ex 画像を入れられる（OTRP の分岐画像を選べるビルドで確認。2026-11-19、[記録](../records/2026-11-19_way-ex-image-pak-graft.md)）。
  - 提供用の way を makeobj で作り、`image[nse1]`〜`image[nsew2]`（16–25 番）に ex 画像を割り当てる。その 10 ノードを、対象の way の同じ種類の画像リストの末尾へ写す。写す順がそのまま 26–35 番になる。
  - 直すのは画像リストごとに 2 か所: ノードの見出しの子の数と、ノードのデータ先頭の `count`（どちらも uint16）を 36 にする。親のノードには長さの欄が無いので、ほかは変えない。
  - 写す画像リストは way の子ノードの番号で、雪なしは 2（奥）・6（手前）、雪ありは 2（奥）・6（奥の雪）・9（手前）・12（手前の雪）。雪の有無は way ノードの `number_of_seasons` で分かる（位置はノードの版 6・7・8 で 27・35・36 バイト目。makeobj 60.12 の Windows 版は版 8 を書いた）。
  - pak にキー名は入らず、本体は番号だけを見る。36 番以降も足せて読み込めるが、どの処理からも引かれない。タイルの詳細の選択肢は標準・分岐 1・2・ex 3・4 と自動で固定なので、増えない。
- ex 画像を書ける makeobj は公開されていない（2026-11-14 に確かめた）。
  - `teamhimeh/simutrans` のリリース（v63_3 まで）の添付はゲーム本体だけで、makeobj は無い。
  - OTRP のソースの makeobj は本家 Simutrans 125 の makeobj 60.12 と同じで、キーは `nsew2` まで。
  - KUTA 版の配布物（v6、2021-12-12）もゲーム本体と ja の tab だけで、makeobj は無い。README の分岐の説明は `NSE1`〜`SEW2` の 8 枚だけで、ex には触れない。
- ex 画像の由来: 読む処理と自動で選ぶ条件（9.4）は、`KU-TANS/simutrans` の `53ca75e21`（2021-12-12、KU-TA-Server「KUTA_v6 source」）で初めて現れる。
  KUTA v1〜v6 の改造を OTRP（`37dfb76a8`、2021-03-31）の上に 1 コミットでまとめたもので、それより細かい履歴は公開されていない（KU-TANS の他のブランチ・リポジトリにも無い）。
  本家の Simutrans には無い。同じコミットの makeobj も 26 枚までで、書く側は作られていない。
- 本体が見るのは絵の並び（26 番から `26 + ribi_to_extra + nw * 5`）だけで、キー名は makeobj の中で決まる。
  書く手段が無かったので、既存の pak で使われたキー名がある見込みは低い。それでもキー名を決める前に、OTRP の開発者に一言確かめる。

### 9.2 本体での使われ方

| 場面 | 内容 |
|---|---|
| 自動選択 | switch 画像を持つ way の T字（ex 画像を持つ way は十字も）。waytype は問わない。隣のタイルの形から選ぶ（`select_switch_image`。下の「自動選択の版」） |
| 列車の予約 | 線路は、曲がる経路を取る列車が予約すると、その向きの switch 画像に切り替わる（`schiene_t::reserve`）。固定した分岐は切り替わらない |
| 固定（OTRP の機能） | タイルの詳細ダイアログで、switch 画像を持つ分岐の画像を選べる。選択は保存され、形が変わる・分岐が解消すると自動に戻る。画像が無い選択肢は出ない |

自動選択の版:

- `128na/simutrans` の `OTRP-KUTAv6`（`bbfbfad17`、2026-12-04 に読んだ）の `weg_t::calc_image` は、斜め・近い斜めでなく、switch 画像を持つ way なら、waytype を問わず `select_switch_image` を呼ぶ（`COLOUR_DEPTH` が 0 でないビルドだけ）。T字は、枝の隣がカーブのとき（と、向かい合う T字の渡り線の形のとき）に分岐の絵になる。
- 版によっては、`track_wt`（`select_switch_image`）と `road_wt`（`select_switch_road_image`）だけを呼び分け、ほかの waytype は選ばない（9.3 の「呼び分け」。手元の `feature/script-save` もこの形）。
- モノレール: `sim-WinGDI64-OTRPv64.exe`（`flat_512_left_v64.sve`）で `monorail_track` の T字を敷くと、読んだ T字のタイルはどれも分岐の絵 1・2 になった（`get_image_id()`。2026-12-04、AMI の跨座式、#535）。この exe がどのコミットから作られたかは確かめていない。

ダイアログの名前と絵の対応。名前の向きは、タイルの中に描かれるカーブが主線のどちらの端につながるか（枝が主線のどちら寄りに出るか）。
ゲームに方角の表示は無いが、画面は地図ごと回るので、方角は画面の向きに固定される（北 = 右上・東 = 右下・南 = 左下・西 = 左上）。ダイアログの名前には画面の向きを添える（例: 「東（右下）へ分岐」）。
自動選択（`select_switch_image`）が `nw` の真偽を選ぶ条件は「隣のタイルがどちらへ曲がるか」で、タイル内のカーブはその手前側（S 字の前半）を描く。
隣の向きで名前を付けると、画面のカーブと逆になる:

| ダイアログの名前 | 絵 |
|---|---|
| 標準 | 通常の絵（`image[nse]` など） |
| 南（左下）へ分岐／北（右上）へ分岐（NSE） | `image[nse2]`（南–東のカーブ）／`image[nse1]`（北–東） |
| 西（左上）へ分岐／東（右下）へ分岐（NEW） | `image[new2]`（西–北）／`image[new1]`（東–北） |
| 北（右上）へ分岐／南（左下）へ分岐（NSW） | `image[nsw2]`（北–西）／`image[nsw1]`（南–西） |
| 東（右下）へ分岐／西（左上）へ分岐（SEW） | `image[sew2]`（東–南）／`image[sew1]`（西–南） |
| 十字（左右が直進）／十字（上下が直進）（十字） | `image[nsew2]`／`image[nsew1]`（2 系は画面の左の角から右の角への線が直進、1 系は上の角から下の角への線が直進。`way_writer.cc` のコメントの「北西–南東が直進」は 1 系） |
| Y字分岐・三方分岐・複線渡り線 A／B（ex） | ex 画像（dat からは作れない。pak への継ぎ足しは 9.1。選ばれる形は 9.4） |

T字のカーブの向きは、blender-poc の見本（`ingame/switch_auto.nut`）でゲームの自動選択を 8 通りとも確かめた（2026-11-14）。十字の 2 つは、blender-poc の絵をゲームのダイアログで見て確かめた（2026-11-14）。ずれていたらこの表と本体のラベル（`gui/ground_info.cc`）を直す。

確認の状況（単色の簡易画像で、標準 = 灰・状態 1 = 青・状態 2 = 赤を割り当てて、ゲームで確かめた）:

| waytype | 結果 |
|---|---|
| rail | 実際のアドオンで確認（選択・保存・ロード・形の変化で自動に戻る） |
| tram・monorail・maglev | 実際のアドオンで確認（OTRP 本体の作者による） |
| road・water（運河）・air | 本体のツールで T字・十字とも選択でき、選択ごとに別の絵になることと、詳細ダイアログの表示を確認。air は誘導路（`system_type=0`）と滑走路（`1`）の両方 |
| ex 画像（road・rail） | 検証用 makeobj で 36 枚の way を作り、選択肢 3・4 が別の絵になることと、詳細ダイアログの表示を確認。dat の `3` 系は選択肢 4、`4` 系は選択肢 3 |
| air の滑走路（`system_type=1`） | 本体の建設が T字を許さない（`bauer/wegbauer.cc`: 滑走路は直線と十字の交差だけ）。分岐の絵は十字にだけ使われる |
| 電力（power） | 対象外。電線は `leitung_t`（`obj_t` 派生）で `weg_t` ではないため、この機能の対象にならない |

### 9.3 絵の作りと確かめ方

- 1 と 2 は左右反転ではなく、T字なら枝の曲がる側の違い。持ち分は通常の絵と同じ（2 章）。
- 線路の T字の 1・2 で、タイルの中に描くカーブの向きは 9.2 の表のとおり（枝が隣のタイルでどちらへ曲がるかで選ばれ、タイルの中はその手前側のカーブ）。
- 線路の十字の 1・2 は自動では選ばれない（`select_switch_image` は T字 4 種だけを見る）。タイルの詳細で固定したときだけ出る
- 変えるのは走行面（まくらぎ・レール）と道床だけにし、側壁・基盤は通常の T字・十字と同じにする。道床は走行面と同じ経路（直線 + 斜め）の肩の幅だけに敷き、線路の無い向きの面と、経路どうしの間のすき間は埋めない（AMI #676、2026-12-15、ユーザーの決定「この方向で進める」。pak128 標準の分岐の絵は T字・十字の全面に道床が残る手本なので、AMI 独自の変更）。高架（`elev_body` のある物のうち、道床の層がある物）の分岐の絵 1・2 と ex 画像だけは、道床を消した所に出る基盤の上面が道床より明るく浮くので、その所に道床と同じ色の薄い平らな板（`sheetlib` の `FLAT_FILL_H`）を敷く（ユーザーの決定「床も合わせる」→ 案 B の見本を承認、2026-12-15。#676）。
  片側のカーブだけで全部を組むと、カーブの内側に丸い壁が立ち、隣のタイルとつながらない（blender-poc の側壁の版で確認、2026-11-14）
- 道路の自動選択は「隣に T字がある」条件で switch 画像（`nw` = false）を使う（`select_switch_road_image`）。線路と意味が違うので、道路用の絵を作るときは `boden/wege/weg.cc` の条件を読んで合わせる。
  - **OTRP v64 では `select_switch_road_image`（KUTA 流の決まり）は無くなった**（teamhimeh/simutrans#816）。上の説明は v63 以前の本体の話。v64 の自動選択は線路と同じ決まり: 十字は標準の十字の絵（多車線の十字もふさがらない）、T字は枝の隣がカーブのときに分岐 1・2。固定の道具では、T字に 1・2、十字に `nsew1`・`nsew2` を選べる。AMI の道路で確かめた（左側通行の `flat_512_left_v64.sve`、`sim-WinGDI64-OTRPv64.exe`、`ingame/road_sample.nut` の区画 H・I・L・M、2026-11-23、#46。右側通行は未確認）
  - v63 以前の呼び分け（v64 では上の項のとおり呼び分けない。9.2 の「自動選択の版」）は `weg_t::calc_image`（`boden/wege/weg.cc` 732〜739 行）。斜め・近い斜めでなく、dat が switch 画像を持つ way だけで、`track_wt` なら `select_switch_image`、`road_wt` なら `select_switch_road_image`（988 行〜）。この部分は `MULTI_THREAD` と `COLOUR_DEPTH` が 0 でないビルドでだけ働く（`#if`）。
  - 道路の T字（たとえば `nse`）は、枝の隣（東）が三方分岐で、本線の両隣（北・南）が三方分岐でないときに `image[nse1]`（`nw` = false）になる。2 本の道路を隣り合わせに並べて渡り口でつないだ形が当たる。本線の隣が三方分岐のときは、ex 画像があればそちら、無ければ通常の T字。三方分岐の判定（`ribi_t::is_threeway`）は十字も含む。
  - 道路の十字は、ex 画像が無い way では、隣のどれかが T字か十字のとき、その隣の向きの T字の switch 画像の `nw` = true（東なら `image[nse2]`、西なら `image[nsw2]`、北なら `image[new2]`、南なら `image[sew2]`。この順に見る）を十字のタイルに出す。つまり道路の T字の「2」は、自動では十字のタイルにだけ出る。T字の形に描くと、十字の 4 本目の腕の側が閉じて見える（AMI の道路の見本の区画 L、2026-11-19）。隣を見る順が東 → 西 → 北 → 南で、最初に見つけた向きだけで決まるので、道路を 3 本以上並べた交差点や、南北・東西とも並べた交差点では、どの十字もほぼ `nse2`・`nsw2` になり、東西に並べた向きは使われない（AMI の `ingame/road_junction_sample.nut` で 2×4〜6×6 の 8 通りを敷いて読んだ。2×4 だけ `sew2`・`new2`、2×6 は `sew2`・`new2`・`new2`、6×6 はどの行も `nse2 nse2 nsw2`。`OTRPv64_3.exe`、2026-11-19）。「2」に向きのある絵（停止線など）を描くと、2 本の組を 1 本が横切る形でしか合わない（AMI の見本で停止線を描いて確かめた。2026-11-19）。「2」を十字の絵にすると、T字のタイルを固定の道具で「2」にしたときもその十字の絵が出る（1 枚の絵を、自動の十字と固定の T字の両方に使うため。AMI の `road_sample.nut` の区画 I、2026-11-19）。「2」を T字の形にすると、多車線の十字で横切る道路の側に路側線が出る（同じ見本の区画 L）。1 枚の絵で両方は満たせない。ex 画像がある way では、十字の 1・2 や ex 画像を選ぶ別の条件になる（下の「ex 画像を足したとき」）
  - 道路の 1・2 の使われ方のまとめ（`boden/wege/weg.cc` の `select_switch_road_image`、988〜1165 行。`128na/simutrans` の `feature/script-save` で読んだ。2026-11-20）: 自動では、「1」は T字のタイルで、枝の先の隣が三方分岐（T字か十字）のときだけ出る（989〜1093 行）。4 車線（道路 2 本）に 2 車線の道路が T字でつながると、奥の T字のタイルに出る。「2」は T字のタイルには自動では一度も出ず、十字のタイルにだけ出る（ex 画像が無い way は 1145〜1160 行）。名前の向き（`nse2` なら東）の隣が交差点の続きになっている十字、という意味になる。つまり道路の 1・2 は T字の分岐の向き（線路の分岐器の意味）ではなく、KUTA 版から引き継いだ多車線の交差点のための絵で、固定の道具の名前（線路の分岐の意味）とは合わない。斜め・近い斜めの道は分岐の絵を選ぶ処理に入らない（732 行）
  - ex 画像を足したとき（`weg.cc` 1106〜1142 行）: ex 画像がある道路の十字は、隣の十字が 2 方位（東と南、東と北、西と北、西と南のどれか 1 組）なら十字の 1・2 か ex の十字を出す。それ以外（隣の分岐が 1 方位だけ、または向かい合う 2 方位を含む）は、ex が無いときと同じく T字の「2」を出す。十字が 2×2 に並ぶ 4×4 の交差点は直るが、1×2 に並ぶ 4×2 と、3×3 に並ぶ 6×6 の中の列・行はふさがったまま（v63 以前の本体のコードを読んだ結果。v64 では十字は標準の絵になり、4×2・6×6 もふさがらない。上の v64 の項と、9.4 の道路の項）。ex 画像があると、多車線の T字路の T字のタイルにも ex の絵が出る（1002〜1011 行など）
  - dat に switch の絵が無い道路: way の画像の並びは 16 枚になり（`makeobj dump`）、`has_switch_image` が偽になって、本体は分岐の絵を選ばず、固定の道具で 1・2 を選んでも通常の絵のまま（`way_x.get_image_id()` が同じ）。十字はどれも通常の十字、T字は通常の T字になる（AMI の道路で確かめた。`road_junction_sample.nut` の 4×2〜6×6 と、4 車線に 2 車線が T字でつながる `T4x2`・`T4x4`、`road_sample.nut` の区画 I・L。`OTRPv64_3.exe`、2026-11-20）。どの道路を分岐の絵なしにしたかは、各アドオンの README に書く
  - 道路の T字を固定するときの選択肢の名前（`feature/switch-image-override` の `gui/ground_info.cc` の `switch_choice_label`）は、選択 1（dat の「2」）が sew は東、nse は南、new は西、nsw は北で、選択 2（「1」）はその反対。線路の絵は名前の側の本線の端と枝をつなぐカーブ（9.2 の表）。名前の向きへ走ってきた車が枝へ曲がる跡として道路の絵を描くと、カーブは枝と名前の反対側の端をつなぎ、線路と向きが逆になる（AMI の道路の轍で描いて、ゲームで固定して確かめた。2026-11-19）。**この向きは 2026-11-23 に改めた**: OTRP v64 の自動選択（枝の隣がカーブの T字）で出る「1」の轍が、枝から入った車が来た向きへ折り返す 180 度ターンの向きになり、ユーザーが指摘した。道路の轍も線路と同じく、名前の側の本線の端と枝をつなぐ向きに描き直した（#46、[記録](../records/2026-11-23_ami-road-switch-ruts-direction.md)）
  - 道路の十字を固定するときの選択肢（`feature/switch-image-override` の `gui/ground_info.cc`）は、値 1「十字（左右が直進）」が `image[nsew2]`、値 2「十字（上下が直進）」が `image[nsew1]`。言葉は線路の絵（タイルの角を結ぶ直線。9.2 の表）に合わせたもので、道路の南北・東西の軸（画面ではどちらも斜め）とは対応しない
  - AMI の道路（`addons/ami`）で確かめた: 区画 H の渡り口で、自動選択の絵が固定の `image[…1]` と同じで、通常の T字と違う（`way_x.get_image_id()`）。固定の道具 `tool_set_switch_image` は `"" + wt_road + ",1"` で `image[…2]`、`",2"` で `image[…1]` になる（2026-11-19、`OTRPv64_3.exe`。道具は本体の `feature/switch-image-override` の版にだけある）。
- 線路の渡り線（隣り合う平行の 2 本を、向かい合う T字どうしで 1 タイルつなぐ形）: 信号の無いときの自動選択は、両方の T字とも通常の T字の絵になる。列車が渡る経路を予約すると、2 タイルとも分岐の絵に変わり、通った後もその絵のまま残る（約 1 秒おきに 100 回読んだ間）。iss（`iss_wtg_0240_back`・`front`）と AMI（在来線の通常の版・基盤の版）で同じだった（`OTRPv64_3.exe`、2026-11-21、[記録](../records/2026-11-21_ami-curve-switch-variants-study.md)）
- スクリプトでの癖: 固定の道具の効き目は、同じ `run_squirrel` の呼び出しの中では `get_image_id()` に出ず、次の呼び出し（約 2 秒後）で出た（呼び出しを分けたことか、時間が経ったことかは分けていない）。渡り線を `build_way` で敷くと両端のタイルがその way に置き換わるので、線をそれぞれの way で敷き直す（つながりは残る。同じ記録）
- 確かめ方: ゲームで T字を作り、タイルを開いて選択肢を順に選ぶ。スクリプトなら `command_x(tool_set_switch_image).work(pl, pos, "" + wt_rail + ",1")` で選び、`way_x(...).get_image_id()` で絵が変わることを見る（OTRP 本体の自動テスト `test_switch_image_override.nut`）。

### 9.4 ex 画像が自動で選ばれる線路の形

本体の条件は `boden/wege/weg.cc` の `select_switch_image` と `boden/grund.cc` の `is_use_track_wt_ex_image`（どちらも 9.1 の KUTA_v6 のコミットのまま、2026-11-14 に `git blame` で確かめた）。
ex 画像を持つ way だけが対象。形は blender-poc の見本（`ingame/switch_ex_shapes.nut`）で敷いて確かめた（2026-11-14、絵は通常のまま）。

| 形 | 線路の引き方 | 使われる絵 |
|---|---|---|
| Y字分岐 | T字の両側の隣（例: `nse` なら北と南）が、そろって枝と反対の側へ曲がるカーブ。1 本が左右対称に 2 本へ開く。枝の隣は `nw`・`sw`・`nsw` 以外 | ex（その T字の向き、`nw` = false。`nse` なら 26 番） |
| 三方分岐 | 十字の両側の隣（北と南、または東と西）が、そろって同じ側へ曲がるカーブ。1 本が 3 本へ開く | ex（1 本側の向きの T字の枠、`nw` = true。北と南が西へ曲がるなら `nse` の 31 番） |
| 渡り線 | 十字の東隣が西–北のカーブで、向きの制限（信号など）で西だけになっている。北隣は北へ、西隣の南隣は南か西へつながる | 十字に ex（`sew`、`nw` = false）、西隣に switch 画像（`nw` = false） |

- 十字の ex の枠（30・35 番）は、線路の自動選択では使われない。三方分岐も渡り線も T字の枠を使う。十字の枠を使うのは道路だけ（`select_switch_road_image`）。
- 渡り線は東隣が西–北のときだけで、左右反対の形はコメントアウトされている。
  西隣に switch 画像を付けるので、西隣は T字を想定していると読める（カーブだと絵の番号が範囲の外になる）。
  `nse` の `nw` = false の絵は 9.2 の表では北–東のカーブで、渡る経路（南–東）と合わない。作者の意図は確かめられていない。
- 列車の予約で switch 画像に切り替わる処理は、ex 画像のタイルでは働かない（`schiene_t::reserve` の `!get_is_ex_image()`）。
- ダイアログの選択肢 3・4 の名前（`gui/ground_info.cc` の「Y-junction」「Double crossover」）は、`128na/simutrans` の改修（2026-11-14）で付けた仮のもの。線路の十字の 3・4 は自動では使われないので、名前は見直す余地がある。
- 敷くときの癖: スクリプトの `build_way` で、カーブになったタイルから 3 本目を足すと、タイルの向きが崩れた（つながらない絵になる）。両側を先に 1 本で通してから枝を足すと正しく敷ける（`OTRPv64_3.exe`、2026-11-14）。
- 実際の絵で確かめた（AMI の `addons/ami/ingame/ex_sample.nut` で敷いた 8 組: 在来線・弾性まくらぎ直結軌道・高速線の通常の版、路面軌道、在来線の基盤 4 版に架線つきの壁を重ねたもの。`OTRPv64_3.exe`、2026-11-21）: Y字分岐・三方分岐とも根元の 4 向きで、自動で選ばれた絵が固定の道具（`tool_set_switch_image` の値 4 = 26〜30、値 3 = 31〜35）の T字の枠の絵と同じになった。温暖・降雪とも。三方分岐の絵は十字のタイル（向き 15）に出るので、十字の道床・壁の上に描く
- 在来線とラダー軌道の高架の版は、地上の版と同じ結果だった（#82）:
  - 敷いた組: 在来線（`ami_rail_ballast`）とフローティング・ラダー軌道（`ami_rail_ladder`）の、高架の各 4 版（`_elev_<版>`）。way-object は重ねていない。
  - 確かめた場所: AMI の `addons/ami/ingame/ex_sample.nut`。高架の way は 2 段上のタイルに乗るので、`square_x(x, y).get_tile_at_height(2)` から絵の番号を読み、固定の道具も同じ高さの座標で使う。
  - 結果: Y字分岐・三方分岐とも、根元の 4 向きで、自動で選ばれた絵の番号が固定の道具の T字の枠の絵と同じだった（温暖・降雪とも。地上の版と同じ）。画面で見たのは温暖側の single だけ。`OTRPv64_3.exe`、`flat_512.sve`、2026-11-21。
  - これからの種類: 高架の版の way の ex の選ばれ方は、同じ線路の地上の版で確かめれば省いてよい（2026-11-21、ユーザーの決定）。架線つきの壁（way-object）を高架に重ねたときの見た目はこの対象に入らない（way-object の絵の番号はスクリプトで読めないので、画面で見る）
- 高架の 4 版に架線つきの壁を重ねた分岐は、地上の版に重ねたときと同じ絵だった（#85）:
  - 敷いた組: 在来線の基盤の 4 版（`ami_rail_ballast_base_<版>`）と高架の 4 版（`_elev_<版>`）に、同じ版の架線つきの壁（`ami_wall_rail_<版>_catenary`）を重ねた 8 組。way-object は way の乗る高さ（高架は 2 段上）の座標で敷く。
  - 確かめ方: 高架の組と、同じ版の地上の組を、Y字分岐・三方分岐の根元の 4 向きで同じ場所へ飛んで撮り（温暖・降雪、等倍）、高架の画面を 32px（2 段）ずらして背景を引いた物の画素を比べた（`tools/blender/shift_diff.py`）。差は高架の床の側面の厚み、雪の模様の点、画面の端の別の物だけで、分岐のタイルの架線・壁・レールには無かった。way の ex の番号も地上と同じだった。
  - 地上の版の架線は way と同じ経路に張られている（#67、[記録](../records/2026-11-21_ami-rail-switch-ex.md)）ので、高架の架線も下の way と同じ経路に張られる。`OTRPv64_3.exe`、`flat_512.sve`、2026-11-21。[記録](../records/2026-11-21_ami-elev-catenary-ex.md)
  - 確かめていない: ラダー軌道・道路の高架、架線の無い壁を重ねた組（way-object の絵の選び方は way の種類によらないので、同じ結果になる見込み）
- 公開版の OTRP は `v63_4`（2026-11-21 から。それまでは `teamhimeh/simutrans` の `v63_3`）。`v63_3` は 9.1 の KUTA_v6 のコミットを含む。`v63_3` と、`128na/simutrans` の `feature/script-save`（`1cc2e78b9`）・`v63_4`（2026-11-21）の間で、選ぶ処理と読む処理のファイル（`boden/wege/weg.cc`・`boden/grund.cc`・`obj/wayobj.cc`・`obj/wayobj.h`・`descriptor/way_desc.h`・`descriptor/way_obj_desc.h`・`descriptor/reader/way_reader.cc`・`way_obj_reader.cc`）の差は、`v63_4` の `weg.cc` の情報表示の 1 行（車両のずれの表示）だけ（`git diff`、2026-11-21）。v63.3・v63.4 でも同じ絵が選ばれると読める（ゲームでは確かめていない）

- 道路の ex 画像（AMI の道路 4 種の通常・基盤・高架の版。#210。`sim-WinGDI64-OTRPv64.exe`・`flat_512_left_v64.sve`、2026-11-25、[記録](../records/2026-11-25_ami-road-switch-ex.md)）:
  - v64 の `select_switch_image`（`weg.cc`）は way の種類を問わず同じ決めなので、ex 画像を持つ道路も、線路と同じ形（9.4 の表。道路を T字・十字に敷く）で ex 画像が自動で選ばれる（9.3 の v63 の道路の決まりは無い）。AMI の道路（4 種の通常の版と、基盤・高架の版の一部。確かめた組は [AMI の道路の作り](../../addons/ami/docs/objects/road.md) の「道路の ex 画像」）で、Y字分岐・三方分岐の根元 4 向きずつが、温暖・降雪とも固定の道具（`tool_set_switch_image` の `wt_road`、値 4 = 26〜30、値 3 = 31〜35）の T字の枠の絵と同じになった（`ingame/ex_sample.nut`）。
  - 道路の分岐の絵が無い way では、Y字は通常の T字、三方分岐の形の十字は通常の十字のまま（ex の絵を足す前に、AMI の道路 4 種で同じ形を敷いて確かめた）。多車線の交差点 4×2〜6×6・T4x2・T4x4（`ingame/road_junction_sample.nut`）は、ex 画像の有無にかかわらず十字がどれも通常の十字で、ふさがらない（v64 の本体が直す）。ex 画像は、この交差点の絵を変えない。
  - 絵の作り（AMI）: 経路・路面・壁・基盤は元の T字・十字のまま、白線と轍だけを替える。腕（T字の本線の両端への 2 本）の形は道路のカーブに合わせる（一般道路は円弧、幹線道路・高速道路は斜めの直線。生活道路の L 字は 2 本重ねると T字・十字の形そのものになるので、T字・十字の白線のまま轍だけ替える）。腕の外側の線は、ほかの腕・通り抜ける道の帯の中に入る所を落とす。
  - 道路の way-object の壁は、分岐の絵を持たなくてよい（壁は通常の T字・十字と同じ）。16 番以降を持たない way-object は ex の絵を選ばず、way の ex 画像の上でも通常の T字・十字の壁が出る。
  - モノレールの ex 画像は、iss（`iss_monorail_way.pak`・`iss_maglev_way.pak` の way は 26 枚）にも AMI（跨座式・懸垂式とも 26 枚）にも無い。v64 の `calc_image` は way の種類を問わないので、足せば選ばれるはず（ゲームでは確かめていない）。

### 9.5 本家での読み込み

- 分岐の絵（26 枚の way）と近い斜め（`diagonal[close1]`・`[close2]`）を持つ blender-poc の `bpoc.pak` は、本家 125.0.1 で動いた（ユーザーが確かめた。2026-11-15）。本家では分岐の絵が使われないだけ
- ex 画像を継ぎ足した 36 枚・40 枚の way も、本家 125.0.1 は pak を読んで起動した（同じ pak を二重に置くと way ごとに上書きの警告が出ることで、読んだことを確かめた。2026-11-19）。敷くと T字・十字とも標準の絵で表示され、雪の絵も出た（ユーザーが確かめた。2026-11-19）

## 10. way-object（壁などを way に重ねる物）

| こと | 決まり | 確かめた場所 |
|---|---|---|
| 絵のキー | `backimage`・`frontimage`（16 方向）、`backimageup`・`frontimageup`（`[3]` `[6]` `[9]` `[12]`）、`backimageup2`・`frontimageup2`、`backdiagonal`・`frontdiagonal` | `descriptor/writer/way_obj_writer.cc` |
| 雪の絵 | キーが無い（way の `[1]` に当たるものが無い） | 同上 |
| 分岐の絵・ex 画像 | way-object も分岐の絵（16〜25 番）と ex 画像（26〜35 番）を読む。T字・十字のタイルで分岐の絵を探すのは、16 番が空でないとき（`has_switch_image`）だけ。ex 画像を選ぶのは、絵の数が 26 を超え 26 番が空でなく（`has_switch_ex_image`）、隣のタイルにも way-object があって way が ex の形のとき（`grund_t::is_use_wayobj_ex_image`）。makeobj（60.12）は手前・奥とも 26 枚の並びを書き（キーの無い絵は空）、ex は way と同じく pak への継ぎ足しで入る（9.1）。分岐の絵を持たない way-object は ex を足しても使われないので、16〜25 番に通常の T字・十字の絵を入れて道を開く | `obj/wayobj.h` の `get_front_image`・`get_image`、`obj/wayobj.cc` の `is_need_crossing_image`（754 行〜）、`descriptor/way_obj_desc.h` の `has_switch_image`・`has_switch_ex_image`、`boden/grund.cc`（2519 行）。AMI の架線つきの壁で、Y字・三方分岐に ex の線が出ることを画面で見た（`OTRPv64_3.exe`、2026-11-21） |
| 近い斜めの絵 | 本体は読む（`get_back_close_diagonal_image_id` など。絵があるときだけ、十字のタイルで使う）。makeobj（60.12）の書く側のキーの表（`ribi_codes`、`-`〜`nsew2` の 26 個）に close が無く、書けない | `descriptor/way_obj_desc.h`・`descriptor/reader/way_obj_reader.cc`・`obj/wayobj.cc`・`descriptor/writer/way_obj_writer.cc`（OTRP、2026-11-15） |
| 絵の向き | way-object の絵（直線・T字・十字など）は、タイルの way の向きで決まる。並べた線の間の渡り線で、本線にだけ壁を敷いたタイルと、渡り線の経路にも壁を敷いたタイルは、画面が画素まで同じだった | AMI の `ingame/crossover_wall.nut` の敷き方 main と all を撮って比べた（AMI の壁・架線つきの壁・iss の架線、`OTRPv64_3.exe`、2026-11-21） |
| T字・十字の架線（手本） | iss の架線（`catenary_new.dat` の `iss_ot_new_position_catenary_{back,center,front}`）は、T字・十字（`nse`〜`nsew`）に `single` の絵（両側の柱と梁）を使う。渡り線では柱が線路の間に立つ。AMI は T字・十字に、通り抜ける直線と同じ柱（版の壁の側だけ）と梁を立てる（`tools/blender/sheetlib` の `_track_sheet`、#101） | `../refs/iss/src/way-object/rail/catenary_new.dat`（2026-11-21） |
| 1 タイルに置ける数 | waytype ごとに 1 つ。tram は track と同じに数える。同じ waytype の別の way-object を置くと、前のものを置き換える（遅い物を速い物で置き換える設定のときは、速さで決まる）。架線も `waytype=track` の way-object なので、線路の壁と架線は同じタイルに両方は置けない。`own_waytype` を変えても同じ（waytype だけで見る）。架線つきの壁を速い別の way-object で置き換えると、電化が消える | `boden/grund.cc` の `grund_t::get_wayobj`、`obj/wayobj.cc` の `wayobj_t::extend_wayobj`。`own_waytype=water` の試しの way-object でも置き換わった（#382、2026-12-01） |
| `waytype=tram_track` の way-object | 本体は読み込むときに `track` に読み替える。道具は線路の way-object の一覧（`menuconf.tab` の `wayobjs(2)`）に並び、路面軌道の一覧（`wayobjs(7)`）には出ない。線路の way-object になるので、1 タイルの way-object は線路の壁・架線と 1 つを分け合う（線路に張れることはコードの読みで、ゲームでは路面軌道にしか張っていない） | `descriptor/reader/way_obj_reader.cc`（`wtyp==tram_wt`）・`obj/wayobj.cc` の `fill_menu`。AMI の `ami_tram_catenary` が鉄道ツールの窓にだけ並ぶのを見た（OTRP v64、pak128、2026-11-27。#376） |
| 重ねたときの置き換え | 前のものより速い（`topspeed` が大きい）別の way-object を置くと置き換わり、向きは前のものとの和になる。同じ速さ以下なら前のものが残り、向きだけ足される。スクリプトの `command_x.build_wayobj` はこの「速い物だけ置き換える」動き。1 タイルだけ（始点と終点が同じ）で敷くと、向きは前のものと同じ | `obj/wayobj.cc` の `wayobj_t::extend_wayobj`（OTRP、2026-11-17） |
| 置き換えで消えるつながり | 置き換えで前のものを消すとき、隣のタイルの way-object の向きから、このタイルの側を外す。新しい方は向きを引き継ぐので、隣へつなぎ直さない。隣の絵が行き止まりになるので、置き換えた後に隣からの区間をもう一度敷く | `obj/wayobj.cc` の `~wayobj_t` と `extend_wayobj`（OTRP、2026-11-17。AMI の見本の近い斜めで確かめた） |
| 近い斜めの分け合うタイル | 同じ waytype の way が 2 本あるタイル（OTRP）では、way-object 1 つが両方の線にかかり、線ごとに斜めの絵（`backdiagonal[<線の向き>]` など）で描く（`two_legs`）。斜めの絵が無ければ曲がりの絵 | `obj/wayobj.cc` の `calc_image`・`display`（OTRP、2026-11-17） |
| 近い斜めの絵を持つ way の分け合うタイル | way が 1 本（向きが十字の 15）のタイルでは、way-object も十字として描かれる（way-object の近い斜めの絵が無いとき）。道路のように way が近い斜めの絵を持つと、分け合うタイルの壁は十字の絵になり、2 本の線の間に壁の切れ端が立つ。壁を重ねる way には近い斜めの絵を持たせない（6 章） | `obj/wayobj.cc` の `calc_image`（542〜548 行付近、OTRP、2026-11-19）。AMI の道路の通常の版に `ami_wall_road_back`・`front` を重ねて見た（`addons/ami/docs/road_wall_close_plain_zoom.png`） |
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

AMI の精細化のラウンド（#56）で、描き込みが足りないか多すぎるかを AI が判定するための目安。測るのは `tools/blender/busy_measure.py`（way を敷く前と後を同じ場所・等倍で撮り、差の画素から縁の 1px を削った所だけを測る）。判定には、構造の線（レールの明暗・まくらぎの縁のように 5 画素以上まっすぐ続く線。1 つおきの点線も含む）の画素を除いて測った値（出力の「線を除く」の列）を使う。

| 判定 | 細かさ（等倍、線を除く） | 孤立点（way の画素 1000 あたり、線を除く） |
|---|---|---|
| 物足りない | 0.058 未満 | 5.9 未満 |
| 許容 | 0.058〜0.078 | 5.9〜32 |
| くどい | 0.078 を超える | 32 を超える |

- くどいは、両方が上の境を超えたとき。物足りないは、両方が下の境を下回ったとき
- 決め方: 在来線を描き込みの度合いで 5 段に分けた試作（`addons/ami/blender/refine/calib.py`）を、ユーザーが見て決めた。段 3 がちょうどよく、段 2 も許容、段 4 はくどい（2026-11-20、ユーザーの判断）。境は、隣り合う段の値の中間にした。ラウンド 3〜7 の見た目もユーザーが良しとした（ラウンド 3 は「シャープになった」、4〜6 は「よさそう」）。この判断が全部再現されることを確かめた（記録 `docs/records/2026-11-20_ami-busyness-recalibration.md`）
- 線を除く理由: 最初の物差し（線を除かない値で、境は細かさ 0.059〜0.079・孤立点 6.1〜34、どちらか 1 つが上の境を超えたらくどい）は、構造の線の明暗も数えた。ユーザーが良しとしたラウンド 4〜7（細かさ 0.085〜0.087）が、段 4（0.081）より「くどい」に出た。雪の絵では、孤立点の大半が、手前のレールの暗い側面（1 行に 1px の点線）だった
- 両方で判定する理由: 線を除いても、ラウンド 3 は細かさだけが上の境を超える（0.080。孤立点は 25）。どちらか 1 つで判定すると、ユーザーが良しとしたラウンド 3 が「くどい」になる
- 確かめた範囲: 境を合わせたのは、温暖の地面の在来線（通常の版）を `flat_512.sve` と `OTRPv64_3.exe` で撮った値だけ。当てはめてよい範囲は次のとおり
  - 在来線の通常の版の温暖の絵（ユーザーの判断で合わせた）。弾性まくらぎ直結軌道・スラブの通常の版は、測った値が「許容」に出た（#62・#72 の記録）だけで、ユーザーが見て決めた例は無い
  - 線路の基盤・高架の版（#72、2026-11-21）は、通常の版の範囲に限って測った値（`busy_measure.py` に `BUSY_REF=<通常の版の画像の名前>` を渡した表）で判定する。見本は `ingame/calib_struct.nut`
    - 範囲に限った値は、線路 3 種の基盤・高架の 8 版とも通常の版と同じになった（差は温暖で細かさ 0.0003・孤立点 0.35 以内、降雪で 0.0004・0.6 以内）。軌道の部分は通常の版と同じ絵である
    - way の画素全体の値は、基盤・躯体の平らな面のぶん下がる。面が広い版ほど下がり、center では細かさ 0.021〜0.035（#78 の面の描き込みの後。前は 0.019〜0.029）。この値は境で判定しない
  - 基盤・躯体の面（線路の基盤・高架の版と橋の、基盤の板と躯体）の描き込みの量は、ユーザーが段を見比べて決めた（#78、2026-11-21）。この表の境では測らない
    - 決めた量: 打ち放しのコンクリートで、元の色を中心に ±12% のまだら（粒は約 4px）と、約 30px の大きなしみで最大 15% 暗くする（段 2）。継ぎ目の線は描かない。見比べたのは、一色（段 0）・まだらだけ（段 1）・段 2・まだら ±20% としみ 25%（段 3）・段 2 に継ぎ目の線
    - 測った値（在来線の center の way の画素全体、温暖、線を除く）: 基盤の細かさは段 0〜3 で 0.0285・0.0345・0.0346・0.0389、継ぎ目の線を足して 0.0366。孤立点は全段で 7.81。まだらは細かさを上げるが、しみ（大きすぎる）と継ぎ目の線（線を除く決まり）はほとんど数に出ない。面の量の境は、この値では決めない
    - 上の量は pak128 で決めた値。256 の線路のコンクリート（`TRACK_SURFACE` を使う物。線路のほか、モノレール・リニア・狭軌の坑口、リニアのガイドウェイとチューブ、転車台の輪も入る）は、粒を画素で 128 の半分の大きさ（`grain` 5.0。pak の倍率が掛かる前の値。タイルに対しては 1/4）にし、しみの濃さを最大 7% にする（しみの大きさはタイルに対して同じ）。ほかのまだらの「256 は画素で 128 と同じ大きさの粒」（#298・#355）は、線路のコンクリートでは使わない。128 と同じ粒としみでは道路のコンクリートよりまだらが目立ったため（ユーザーの決定、2026-11-27、判断 82。[記録](../records/2026-11-27_ami-256-concrete-mottle.md)）
    - 段 3 を「くどい」とした判断は無い（段 2 を選んだだけ）。面の量を変えるときは、段 2 と並べて見て決める
    - 面の色に色みを足さない（`slope_measure.py` がレールを「赤 − 青」、地面を緑の強さで見分ける）
    - 線路の壁（way-object。架線つきの版を含む）・橋脚（単柱・門型）・橋の柱・坑口の躯体も、同じ段 2 にそろえた（#83、2026-11-21、ユーザーの決定）。今の絵（一色）と段 2 を並べて見て決めた。道路の壁は道路一式のコンクリート（まだら ±12%、しみなし）のままで、道路の基盤・躯体とそろっている（記録 `docs/records/2026-11-21_ami-wall-pier-surface.md`）。橋脚（単柱・門型・道路用）と線路の橋の柱は、#659（2026-12-12、ユーザーの決定）でモノレールの高架の柱と同じ暖かい暗い灰に替えた。橋脚の way の地際の汚れは `grime_flat=True`（坂を当てる前の高さで掛ける。坂で持ち上がる側の脚が薄くならない）
  - 道路（通常・基盤・高架の版）は物差しの外（在来線で合わせた値のため）。基盤・高架の版の値は通常の版とほぼ同じ（温暖で細かさ ±0.003・孤立点 ±1.6 以内）なので、道路の物差しが決まれば通常の版と同じ扱いでよい
  - 値は記録 `docs/records/2026-11-21_ami-busyness-variants.md`
  - ズームを変えた画面（#79、2026-11-21）: 境は等倍の画面だけに当てる
    - 拡大の画面（2 倍・1.5 倍）は、等倍の判定に従う。2 倍は本体が等倍の画素を引き延ばすだけで、どの線路も細かさ 0.035〜0.041・孤立点 0.3 未満と差が出ない。1.5 倍は整数倍でない引き延ばしで値がばらつく（孤立点 2.25〜21.63）が、等倍の境を超える例は無かった
    - 縮めた画面（3/4・1/2・1/4）は、値が拡大率に沿ってそろって動かず、等倍の値の順も保たれない。1/2 では AMI の線路の孤立点（37〜68）が pak128・SIS（17）の 2〜4 倍になる（等倍では pak128 の方が多い）。ユーザーが見て決めた例が無いので境を当てず、手本と同じ拡大率で比べる材料にだけ使う
    - 測り方: `busy_measure.py` に `BUSY_BYZOOM=1` を渡す。縮めた画面は広く写るので、1 本ずつ敷いて撮る（隣の区画が入らないように）
    - 1/2 の画面の孤立点は、#89 で手本の水準まで下げた（線を除く値で、AMI の線路 4 種で 6.6〜20.5。手本は 17。在来線は線を含むと 56 → 72 に増える）。下げ方と、縮小の決まりは 12 章
    - ゲームを使わずにシートから 1/2 の値を出すには `tools/blender/half_measure.py`（2 枚のシートのセルごとの前後）。規則正しい模様は 1/2 で点線になって線として除かれるので、線を含む値も見る
  - 橋（#79、2026-11-21）: 線路の橋は、通常の版の範囲の値（`BUSY_REF`）で判定する。範囲の値は通常の版より少し低い（細かさ 0.0005〜0.0045・孤立点 1.4〜3.0。床の縁が範囲に入るためと読んだ）。全体の値は床と躯体の面で下がるので判定しない。見本は `ingame/calib_bt.nut`
  - トンネル（#79、2026-11-21）: 画面に出るのは坑口だけで、坑口は構造物の面なので、この表の境では判定しない（基盤・躯体の面と同じ）。地形を作る見本は、`calib_capture.sh` に `PRE=1` を渡して、地面を撮る前に地形を作る
  - 壁・橋脚を重ねた見た目（#79、2026-11-21。壁・橋脚の面は #83 の段 2 の後）: 軌道の描き込みの量は、重ねない版で測る。手前に壁が立つ版（single・front）は、壁が軌道の一部を隠し、通常の版の範囲の細かさが 0.072 → 0.061 に下がる（在来線、温暖。#83 の前は 0.059）。この値は描き込みの量を表さない。壁・橋脚の面の量は、基盤・躯体の面と同じく、この表の境では測らない。見本は `ingame/calib_wall.nut`、重ねる前と比べるのは `busy_measure.py` の `BUSY_PAIR`
  - 値は記録 `docs/records/2026-11-21_ami-busyness-ranges.md`（#83 の後の壁・橋脚・橋の柱・坑口は `docs/records/2026-11-21_ami-busyness-after-surface.md`。坑口の細かさは 0.008〜0.009 → 0.014〜0.015）
- 雪の絵: 「くどい」の例をユーザーが決めていないので、境は使わない。前のラウンドとの比べにだけ使う。積もったばかりの雪の絵（ラウンド 6〜8。ユーザーが良しとした）は、細かさ 0.023・孤立点 5 前後で、温暖の境では「物足りない」の側に出る。雪の上は無地に近いのが意図なので、欠点として扱わない
- 手本: iss の `iss_wtg_0240_single`（線を除いて細かさ 0.080・孤立点 74）は「くどい」に出る。pak128 の `Rail_160_Tracks`（0.061・58）は孤立点だけが上の境を超え、「許容」に出る。手で描いた砕石の点描が孤立点として数えられる
  - iss の線路は検証用のフォルダ（`addon_check`）に入っていないので、`addons/ami/ingame/calib_capture.sh` の既定の比べる相手は、pak128 の `Rail_160_Tracks` と SIS の新幹線の線路（地上・バラスト）`SIS_ST_TGbl_E01-999S`（`way.SIS_ShinkansenTrack_Ballast_E01_ds.pak`。同じ pak の `-999B`・`F`・`C` と並ぶ版で、両側の版と読んで選んだ）にした（#68）。新幹線の線路で、この物差し（在来線の絵で合わせた値）ではまだ測っていない。iss と比べるときは、iss の pak を `PAKS` に足し、`WAYS_NUT` に `iss_wtg_0240_single` を入れる
- 使えなかった数値: 「つぶれ」（ゲームが 1/2 に縮めた画面の細かさ ÷ 等倍を 2x2 で平均した絵の細かさ）は、どれも 0.91〜1.02 で差が出なかった。ゲームの縮小が平均に近いため。「車両比」（pak128 の機関車 5 両の細かさとの比）は、手本も含めて全部の線路が車両より細かく、区別に使えなかった
- AI の盲検（別のエージェント 3 体に、伏せて並べ替えた画像の順位を付けさせる）は、iss を一番くどいとそろって選んだが、段 0〜4 の順位はばらばらだった。この程度の差は見分けられない
- way の画素の選び方の癖: 敷く前と後の色の差で選ぶので、way の色が地面に近づくと、選ばれる画素が減る（雪の道床を地面の雪に近づけたラウンド 7 で 54310 → 51385）。線を除いた値で、雪の孤立点が最大 0.7 ほど上がる（ラウンド 8 の雪: 自分の範囲で 5.37、段 1 の範囲で 4.72）。雪の版どうしを比べるときは、同じ範囲（段 1 の範囲）で測り直して確かめる（ラウンド 6 → 7 の雪は、同じ範囲では 4.64 → 4.62 で、上がって見えたのは範囲が減ったため。記録 `2026-11-20_ami-busyness-recalibration.md`）

## 12. 線路の部品の画面での大きさ（2026-11-20）

pak128 の縮尺では、本物の線路の部品のほとんどが 1px より小さい。部品を描くか、誇張するか、省くかは、この表で画面の大きさを見てから決める。

縮尺は `tools/blender/sheetlib/core.py` から求めた: タイル 1 辺 = 10 単位、セルの画素 = 1 単位あたり 9.05px（`PX_PER_UNIT`）。画面では、直線の向きの長さは 1 単位 ≈ 7.2px、高さは 1 単位 ≈ 7.8px。AMI の在来線の軌間（レールの中心の間 0.93 単位）を 1067mm とみると、1 単位 ≈ 1.15m で、タイル 1 辺 ≈ 11.5m。

| 部品 | 本物（未確認。記憶の値） | AMI の寸法（単位。精細化（#56）の前の値） | 画面（等倍） | 見え方 |
|---|---|---|---|---|
| レールの頭の幅 | 約 65mm | 0.10 | 約 0.7px | 実寸で頭頂面に明るい帯を描いても、側面と混ざって見えない（下の試し） |
| レールの高さ | 約 150mm | 0.11 | 約 0.9px | 頭と側面を 2 色に分けるには、幅 0.18・高さ 0.21 ほどに誇張して約 1.3px と 1.6px にする |
| まくらぎの幅・間隔 | 約 0.25m・0.6m | 0.24・0.54〜0.62 | 約 1.7px・3.9〜4.4px | 1 本ずつ見える |
| まくらぎの長さ | 約 2.0m（狭軌） | 2.0 | 約 14px | 見える |
| 継目板・遊間 | 長さ約 0.5〜0.8m・遊間数 mm | — | 長さ約 4px・厚み 1px 未満 | 暗い板を誇張なしで置くと、直線のセルで 10px 前後しか変わらず、見えない |
| 締結装置 | まくらぎ 1 本に 4 か所、数 cm 角 | — | 1px 未満 | 暗い箱を誇張なしで置くと、点がまくらぎの影と混ざる |
| 定尺レールの長さ | 25m | — | 約 2.2 タイル | 継目はタイルごとの絵では 2.2 タイルおきに置けない。1 タイルに 1 つ置くと、タイルの格子が見える |

- 手本の描き方: pak128 の `Rail_160_Tracks` と iss の `iss_wtg_0240_single` は、どちらもレールを「明るい頭 + 暗い影」の 2 色の線で描き、まくらぎは控えめ（`../refs/pak128/infrastructure/rail_tracks/rail_160_tracks.png`・`../refs/iss/release/pak128/way/rail/standard_concrete_g_single.png` の直線のセルを 5 倍で見た。2026-11-20）。画面で最初に読めるのはレールで、次がまくらぎ
- 試した値と画像は記録 `docs/records/2026-11-20_ami-refine-round2.md`
- **縮めた画面の作り**（本体 `display/simgraph16.cc` の `rezoom_img`。2026-11-21、#89）
  - 1/2 の画面の絵は、等倍の絵の 2×2 の単純平均で作る。透明な画素は平均に入れない
  - 区切りは、絵の基準位置（dat の位置合わせを足した原点）から偶数の座標にそろう。セル（AMI は 256px で位置合わせ -64,-32、pak128 は 128px で 0,0）の原点から 2×2 で平均すれば、ゲームの絵になる
  - 区切りを 1px ずらすと、孤立点がシートの直線のセルで 2〜125 と大きく変わる
- **繰り返す模様の間隔は、直線の画面で 4px おき（タイル 1 辺に 16 個）にそろえ、タイルの辺の上に置く**（#89、2026-11-21、ユーザーの決定）
  - 3.56px おき（18 本）のまくらぎは、1/2 の格子とずれてうなり、むらのある粒になった（AMI の在来線で 1/2 の孤立点 49。pak128 は 17）
  - 4px おきにすると、どのまくらぎも同じ形に描かれ、1/2 では規則正しい点の並びになる
  - 位置でも値が変わる。辺の上は南北・東西とも良く、辺から半ピッチだと南北が悪い。辺の上なら、向きを逆にした経路でも同じ位置になる
  - スラブの締結装置も、直線だけ同じ置き方にした（`slab_parts.py` の `FASTENER_ACROSS_STRAIGHT`）
  - AMI のまくらぎは、行き止まりと斜めもタイルの辺から数える（#658。[rail.md の「行き止まりと斜めのまくらぎ」](../../addons/ami/docs/objects/rail.md)。斜めは 11 本で直線より約 3% 広い）。カーブ・坂に合わせた置き方と、締結装置の行き止まり・斜めの置き方は作っていない。ゲームの見本の斜めのセルでは 1/2 の粒が出なかった（#658 の前の置き方での確認）。まくらぎの間隔は斜め・坂にも効き、シートの値では坂・斜め・1 タイルだけの絵で 1/2 の孤立点が増えた（ゲームの 1/2 では確かめていない。#132）
- **1/2 で約 1.65px 幅になる帯は、縁が 1 画素ごとに明暗に割れる**。ラダーの梁の間の暗い帯を、等倍で約 4.3px（1/2 でほぼ 2px）に広げて抑えた（#89）
- 値と試した案は記録 `docs/records/2026-11-21_ami-half-zoom-grain.md`

## 13. 道路の信号機（roadsign の自動で切り替わる信号。#824）

線路の閉塞信号（5 章）とは別の物。道路の `obj=roadsign`・`waytype=road` で、絵が 4 枚を超えると本体が自動で信号機として扱う。dat のキー（`is_traffic_light` など）は無い。確かめた場所は本体 `obj/roadsign.cc`（OTRP）と、番号を描いた試験の pak（`ami824_tl_test`。32 枚の各セルに「状態の組 g・番号」と、タイルの中心と菱形を描いた物）を `addon_check` の v64 の exe と `flat_1024_left_3`（左側通行）に敷いたゲームと、同じ十字に置いた pak128 の `traffic_light`（2026-12-19、#824）。測り方と生の材料は[記録](../records/2026-12-19_ami-traffic-light-engine.md)。

### 13.1 信号になる条件と絵の枚数

- 道路の roadsign は、絵（dat の `image[…]`）が **5 枚以上**だと信号機（`automatic`）になる。条件は `desc->get_count()>4 && 道路`（`roadsign.cc` の 62・113 行）。`is_traffic_light()` も同じ（`roadsign_desc.h`）。
- 絵の書き方は 2 通り（`roadsign_writer.cc`）。番号 `image[0]`〜（4 の倍数で、最大 32）か、`image[向き][状態]`（向きは `n s e w ne sw se nw` の 8 つ。`image[ne][0]` があると信号とみなす）。番号は「状態の組 × 8 + 向きの番号」で、向きの番号は `n=0 s=1 e=2 w=3 ne=4 sw=5 se=6 nw=7` の順（名前で書いても同じ並びになる）。pak128 の信号（`p128_sign_road_trafficlights.dat`）は名前で書く。
- 状態の組の数は **絵の枚数で決まる**（`roadsign.cc` の 547 行）:
  - 16 枚以下: 2 組。組 0 = 東西が青、組 1 = 南北が青。黄色の間も、その向きが青のときと同じ組が出る（黄色の絵は別にできない）。
  - 17 枚以上（32 枚）: 4 組。組 0 = 東西が青（南北は赤）、組 1 = 南北が青（東西は赤）、組 2 = 東西が黄（南北は赤）、組 3 = 南北が黄（東西は赤）。
- 4 組のどれも表示されることを、状態を読んだ直後に撮って確かめた（状態 0 → 組 1、1 → 組 0、2 → 組 3、3 → 組 2。pak128 の `traffic_light` も同じ組で、状態 0 は南北の頭が青・東西が赤）。
- 向きの番号の並び `n s e w ne sw se nw` は `roadsign_writer.cc` の `traffic_light_directions` を読んだだけで、名前で書いた dat は試していない（番号 `image[i]` で書いた物は試験の pak で確かめた）。
- 1 つの標識の組は、その信号のすべての絵で共通に切り替わる（向きの番号ごとに別の組にはならない）。どの向きの頭が青・赤・黄になるかは、絵を描く側が組ごとに描き分ける。

### 13.2 切り替えの長さ

- 状態は 0（南北が青）→ 2（南北が黄）→ 1（東西が青）→ 3（東西が黄）→ 0 …の順で、既定は **青 16・黄 2**（`ticks_ns`・`ticks_ow` が 16、`ticks_yellow_*` が 2。`roadsign.cc` の 85〜87 行）。単位は `get_ticks()>>10`（1024 ゲームティック）。周期は 36 単位 = 36864 ティック（`sync_step`。650 行）。
- ゲームで測った: 3 秒おきに 24 回、`world.get_time().ticks` と `sign_x.get_state()` を読んだ。状態 0・2・1・3 が (ティック÷1024) を 36 で割った余り 0〜15・16〜17・18〜33・34〜35 のどれかに当たり、状態の並びも上の順だった（例: ティック 128269 → 125 余り 17 → 状態 2。219726 → 214 余り 34 → 状態 3）。実時間とゲームのティックは、10.5 秒で約 10600 ティック（`T=1.00`）なので、**青は約 16.4 秒・黄は約 2.0 秒・1 周は約 36.9 秒**。
- 数値は、置いた信号の窓（`trafficlight_info_t`。信号をクリックして開く）で変えられる。dat には書けない。信号どうしの位相は `ticks_offset` で、置いた回数による既定は 0（同じ位相）。
- 90 度回すと東西と南北を入れ替える（`rotate90`。ゲームでは確かめていない）。

### 13.3 絵の選ばれ方（左側通行）

`calc_image`（`roadsign.cc` の 543〜618 行）は、**信号を置いたタイルの道路の向き（`weg_dir`）**で絵の番号を決める。標識の向き（`dir`）は使わない。左側通行の地図（`drive_left`）で `offset_left` が 0 でないと（既定は 14）、次の表になる。右側通行は別の番号になる（下の注）。

| 道路の形 | 前（車両より後に描く。車両の上）の番号 | 奥（車両より先に描く。車両の下）の番号 |
|---|---|---|
| 北と東がある | 6（ずらし 0） | — |
| 北だけ（東が無い） | 1（横 +2×offset_left・縦 +offset_left） | — |
| 東だけ（北が無い） | 2（横 −2×offset_left・縦 +offset_left） | — |
| 西と南がある | — | 7（ずらし 0） |
| 西だけ（南が無い） | — | 3（横 +2×offset_left・縦 −offset_left） |
| 南だけ（西が無い） | — | 0（横 −2×offset_left・縦 −offset_left） |

- 前と奥は 1 つずつ（上の表の行から前と奥それぞれ 1 つ）出る。例: 南北の直線は前が 1、奥が 0。東西の直線は前が 2、奥が 3。十字は前が 6、奥が 7（ずらしが 0 なので同じ位置に重なる）。北東の角（北と東）は前の 6 だけ。
- 十字・T字の絵（6・7）はずらしが 0 で、**1 枚の絵に 2 つの腕の頭をまとめて描く**（6 は北と東の腕、7 は南と西の腕向け）。直線の絵（0〜3）は 1 本の腕向けで、`offset_left` のずらしで道路の脇に寄る。
- ずらしの大きさは、pak128 の画面（タイルの幅 128px）で横 56px・縦 28px（14×2、14。`tile_raster_scale_x`。[cityscape.md](cityscape.md) の 6.1 も参照）。ゲームで、番号入りの絵が南北の直線で 1 は右下・0 は左上に ±(56,28)px だけずれて出た。1 は東側（南向きの車の側）、0 は西側（北向きの車の側）。東西の直線は 2 が左下（南側）、3 が右上（北側）。
- 絵の中の柱の置き方（pak128 の `traffic_light` の絵のシートの柱の位置と、直線・角・十字のゲームの画面から読んだ。シートの列 k の絵が番号 k の絵。2026-12-19）: 柱は、受け持つ腕から進入してくる車の側の角に立ち、頭の面は進入してくる車に向く。右側通行の位置は、0 = 南の腕（南東の角）、1 = 北の腕（北西の角）、2 = 東の腕（北東の角）、3 = 西の腕（南西の角）の 1 本ずつ。4 は 0 と 2 の柱（南東・北東）、5 は 1 と 3 の柱（北西・南西）。左側通行では、0〜3 は上のずらしで左の角へ動く（0 → 南西、1 → 北東、2 → 南東、3 → 北西。ゲームで 4 つとも確かめた）。6 は東の腕・北の腕の柱（南東・北東の角）、7 は南の腕・西の腕の柱（南西・北西の角）で、ずれない。頭の面が見えるかは腕の向きで決まる: 南向き・東向きの面（南の腕・東の腕）は画面の手前に向いて見え、北向き・西向きの面（北の腕・西の腕）は裏が見える。左側通行の位置では、手前の角（南西・南東）の柱が南・東の腕、奥の角（北西・北東）が北・西の腕なので、手前の柱の灯が見える（ゲームで確かめた）。右側通行の位置は 2026-12-20 にゲームで確かめた（下の注）。
- 右側通行（`drive_left` が無い）の番号（コードから読み、2026-12-20 にゲームで確かめた）: 前は、南があれば 0（東もあれば 4）、南が無く東があれば 2。奥は、西があれば 3（北もあれば 5）、西が無く北があれば 1。ずらしは無い（`roadsign.cc` の 576〜617 行）。
- 2026-12-20 に、右側通行の地図で直線・十字・T 字・角の 11 の形を撮り、右側通行の位置の柱（番号 0〜5）が上のとおりに出るのを確かめた（[記録](../records/2026-12-20_ami-traffic-light-rhd.md)。#890）。AMI は右側通行用を別の物 `ami_sign_traffic_light_rhd` にしている（信号の分岐は `image_left` を読まない）。
- 位置合わせは AMI のほかの標識と同じ: セル 256px の中心（128,128）がタイルの中心で、dat のずらしは `-64,-32`（菱形が道路のタイルにぴったり重なることを、十字路で確かめた）。
- 絵が無い番号（空のセル）は何も描かれない。絵の枚数は 1 つの信号で必ず 8 の倍数にそろえる（番号の書き方で 4 の倍数、組 × 8 を使うため）。
- 注: 本体の `image[0]` から `image[31]` の途中に欠けがあると、`image count is …` で makeobj が止まる（`roadsign_writer.cc` の `parse_images_numbered`）。

### 13.4 車の止まり方と、坂・橋の上（#891）

- 車は、進む向きが青でない信号のタイルへ入らず、1 つ手前のタイルで待つ（`vehicle/simroadtraffic.cc`・`simvehicle.cc` の `rs->get_dir()&direction90`）。黄の 2 状態は向きが無いので、どの向きも止まる。今いるタイルにも信号があるときは進む。ゲームでは十字路で 11 回待って青で発進し、青でないあいだに入った例は無かった。待っているあいだの `get_speed()` は、編成で 1km/h。
- 坂のタイル（橋の端の坂を含む）では、2 本の柱の一方が坂の段ぶん浮き、もう一方が沈む（1 段で 16px、2 段で 32px。128px のタイル）。`calc_image` が段の高さを前か奥の片方の絵に足すため。pak128 の `traffic_light` も同じで、絵の側では直せない。橋の中ほどは問題ない。測り方と画像は[記録](../records/2026-12-20_ami-traffic-light-ingame.md)。

## 14. 線の太さと寸法の決め方（pak の大きさとの関係。#1048）

2026-12-21、ユーザー「AMIの256対応でサイズ（太さ）を約0.5倍しているケースがあるのでpakサイズに寄らず固定と捉えてると調整が楽かも。（例えば軌条は公式のpak64,128どちらも1px相当）」。範囲は「これから調整する線だけ」（同日の決定）。今の絵は変えない。

- **細い線（電線・レール・架線・目地・縁線）は、pak の大きさによらず画面の px で太さを決める。** 128 でも 256 でも同じ px にする。256 のために世界の寸法を 0.5 倍して太さを合わせる、という作り方は、これから調整する線では採らない。
  - 根拠: 公式の pak では、レールの太さが pak の大きさによらず約 1px。pak128 本家のレール 1 本は、頭 1px＋暗い側面 1px（2026-12-21 に測った。pak64 は測っていない）。AMI のレールの頭と架線も 256 で約 1px（[記録 2026-11-25](../records/2026-11-25_ami-pak-size-256-rail.md)）
  - 世界の寸法のまま描くと 256 は px が約 2 倍になる（1 単位あたりの px が 2 倍。`sheetlib/core.py` の `PX_PER_UNIT`）ので、128 と同じ px にするには世界の幅を絞る必要がある。その逆算をせず、px で決める（レールの頭と架線の線は、世界の幅のままで 256 でも約 1px に出た。2 倍にならない理由は記録に「未確認」とある）
- **面・立体の寸法（幅・高さ・厚み・間隔）は、今までどおり世界の寸法で決める。** 256 は 128 の 2 倍のセルに同じ世界を描くので、寸法を変えずに px が 2 倍になる。
  - pak256 は縮尺（1 単位＝1.65m）と車両の長さを実物に比例させて決めるので、共通の部品（`tools/blender/sheetlib/` など）の寸法を変えるときは、pak256 への影響を見る
- **今ある例外**（細くしていて、今の絵のまま。方針に合わせて直すことはしない）:
  - 電柱の電線: 256 は世界の太さを 0.55 倍にして約 2px、128 は 2px に描いて後処理（`sidewalk_thin_wires`）で 1px に削る（`tools/blender/sheetlib/sidewalk.py` の `POLE_WIRE`。2026-12-20、ユーザー「B: 約 2px」。[refine-picks の歩道の電柱](refine-picks.md#歩道の電柱)、#895・#1020）。128 は 1px。画面で縦に走る線（道路の電柱の sw・ne の斜め）は幅を変えない（`POLE_WIRE_UPRIGHT`）
  - 線路のコンクリートの粒（`addons/ami/blender/render.py` の `TRACK_SURFACE`。256 は粒を 2 倍細かく・汚れを約半分）: 線ではなく模様なので、この方針の対象外
  - 架線の吊り金具・ハンガー: 256 は 2px、128 は 1px（`tools/blender/sheetlib/catenary_parts.py` の `CAT_HANGER_PX = 1.0 * SCALE`）。細くする側ではなく太くする側の例外。架線の線（`cat_wire`・`cat_messenger`）は 256 で約 1px と実測した（上の記録）が、コードのコメントは斜めの線を 256 で 2px としており食い違う（記録に「未確認」とある）
  - 経緯は #261・#895。今の絵は変えない
- 今後これらの線を調整するときは、まず px で何本・何 px にするかを決め、256 の値は世界の寸法から逆算せずに px から出す。
- 縮小表示（1/2 など）で 1px の線が消えないかは、まだ見ていない（縮めた画面は 2×2 の単純平均で作られる。上の 12 の「縮めた画面の作り」。#1048）
