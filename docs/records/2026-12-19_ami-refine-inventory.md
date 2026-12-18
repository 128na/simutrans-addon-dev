# 調査: 高精細化のフローを通していない AMI の物の洗い出し（#860）

（2026-12-19）

## 目的 / 発端

ユーザーの依頼（2026-12-19）「高精細化のフローを通していないアドオンの品質改善（対象の洗い出しと対象の随時対応）」のうち、洗い出し。#860。調査だけで、絵・コードは変えていない。直す作業は、この表を見てユーザーが決めた物ごとに、`check:user` の issue を分けて起票する。

## 「通した」の基準

基準は、スキル `.claude/skills/way-refine-rounds` の手順と、進捗管理の手順書 `pm-stage.md` の「段ごとの開発の流れ」の 2（ウェザリング・高精細化と親和性の確認）から決めた。

- **通した**: 次の 3 つがそろう。
  1. 精細化のラウンド（`_round<n>` の版を前のラウンドと並べる。物の意味の木の葉ごとの構造の試し）を回した記録が `docs/records/` にある。
  2. 評価（欠陥・写実・くどさ・そろい）と、採る・採らないの判断がある。
  3. 採った分を本番の絵に入れた記録がある（採らなかった場合は、採らないと決めた記録）。
- **一部**: 汚し（ウェザリング）だけ、面の描き込みだけなど、ラウンドを回していない直しが入っている物。ラウンドの記録は無い。
- **回したが採らず**: ラウンドは回したが、ユーザーの判断で本番に入れなかった物。やり直しの必要はユーザーが決める。
- **省いた（判断の記録あり）**: ラウンドの意味の木に入れたが、「既存の部品の延長」「1px の線で見えない」などの理由で試さないと記録に書いた物。やり直す必要があるかはユーザーが決める。
- **根拠なし**: 上のどれにも当たる記録・PR・issue が見つからない物。**推測で「通した」にしていない。** 同じ部品を使うので描き方が引き継がれているかもしれないが、確かめていない物も、ここに入れた。
- **対象外**: 物ではない dat（分岐の追加画像の提供用）。

## 調べ方

1. 物の一覧は `addons/ami/src/*.dat`（386 個。`render_parallel.py --list` のシートは 351 枚）。dat の名前で物ごとにまとめ、最初に追加したコミットの日付を `git log --diff-filter=A` で取った。
2. ラウンドの対象は `addons/ami/blender/refine/round.py` の `FAMILIES`（rail_ballast・rail_slab・tram・road・road4・wave3・wave5・wave6）の対象の名前と、記録 `docs/records/*refine*`（ラウンド・本番に入れた記録）で確かめた。dat が、ラウンドの記録より後に追加されたものは、そのラウンドの対象に入っていない。
3. 「通した」の各行について、追加日がラウンドの本番に入れた日（在来線・スラブ・路面軌道・道路・歩道・壁・橋脚は 2026-11-20、路面表示の第 3 弾は 11-23、色の舗装・転車台は 11-26、第 6 弾の物は 12-02）より後の dat が無いかを `git log --diff-filter=A` の日付で確かめた（0 件。`ami_wall_rail_twin` は `--diff-filter=A` の一覧に出なかったが、`git log` で 2026-11-18（#32）の追加を確かめた）。
4. 段の issue（#56・#154・#197・#256・#331・#373・#78・#804）の本文とコメントで、ユーザーの判断（何を入れた・入れなかった）を確かめた。
5. 追加日が、その物のラウンドの記録より前なら、ラウンドの本番に入れた対象のパターンに当たるかを `FAMILIES` と記録の対象の一覧で確かめた。後なら「根拠なし」にした。

## 集計（dat 数。全 386）

| 状態 | dat 数 |
|---|---|
| 通した | 118 |
| 一部 | 26 |
| 回したが採らず | 13 |
| 省いた（判断の記録あり） | 6 |
| 根拠なし | 222 |
| 対象外 | 1 |

## 物ごとの表

dat の名前は、付録（末尾）に全部書く。「根拠」は記録（`docs/records/`）・issue の番号。

| 状態 | 物 | dat 数 | 根拠 | 備考 |
|---|---|---|---|---|
| 通した | モノレール（跨座式・懸垂式）の通常・高架・トンネル | 9 | ウェザリング #154（記録 2026-11-22_ami-monorail-weathering）＋記録 2026-12-02_ami-wave6-refine-production（#373） |  |
| 通した | ラウンドアバウトの路面表示 | 1 | 記録 2026-12-02_ami-wave6-refine-production（#373。雪・島） |  |
| 通した | リニア（ガイドウェイ・桁・チューブ） | 25 | 記録 2026-12-02_ami-wave6-refine-round1・production（#373） |  |
| 通した | 在来線（バラスト）の通常・基盤・高架・橋・トンネル | 11 | 記録 2026-11-20_ami-refine-round1〜8、#56、本番に入れ済み（#351 で鍵を外した） |  |
| 通した | 歩道 | 1 | 記録 2026-11-20_ami-road-refine-production の対象に明記 |  |
| 通した | 狭軌（木まくらぎの 30） | 1 | 記録 2026-12-02_ami-wave6-refine-round1・production（#373） |  |
| 通した | 盛土の建物 | 2 | 記録 2026-12-02_ami-wave6-refine-production（#373） |  |
| 通した | 線路の壁・架線つきの壁（新描画位置） | 10 | ラウンドの対象（round.py ROUND_DATS の ami_wall_rail_*）、#56 |  |
| 通した | 線路の橋脚・橋脚の門 | 2 | round.py ROUND_DATS、#56 |  |
| 通した | 路面の色（赤・青・緑・赤の縞） | 4 | 記録 2026-11-26_ami-wave5-refine-round1（#331）、本番に入れ済み |  |
| 通した | 路面表示（第 3 弾までの 2〜6 車線・交差点・分岐） | 12 | 記録 2026-11-23_ami-wave3-refine-round1・2（#197）。雪の縁 2slush6 を本番に入れた（#197 の判断 91） | 代表のセルで試した。本番の雪の縁は路面表示全般にかかる |
| 通した | 路面軌道 | 1 | 記録 2026-11-20_ami-tram-refine-round1〜4・production（#56） |  |
| 通した | 転車台・遷車台 | 1 | 記録 2026-11-26_ami-wave5-refine-round1（#331）、本番に入れ済み |  |
| 通した | 道路 3 種の通常・基盤・高架・橋・トンネル | 21 | 記録 2026-11-20_ami-road-refine-round1〜4・production（#56。ラウンド 3 を本番に入れた） |  |
| 通した | 道路の壁 | 5 | 記録 2026-11-20_ami-road-refine-production の対象に明記（ami_wall_road_*） |  |
| 通した | 道路の橋脚 | 1 | 記録 2026-11-20_ami-road-refine-production の対象に明記 |  |
| 通した | 高速線（スラブ軌道）の通常・基盤・高架・橋・トンネル | 11 | 記録 2026-11-20_ami-slab-refine-round1〜4（#56） | ラウンド 0（本番のまま）を採用。ラウンドは回した |
| 一部 | 弾性まくらぎ直結軌道・ラダーの基盤・高架・橋 | 18 | #78（記録 2026-11-21_ami-surface-detail）の面の描き込み（段 2）だけ。ラウンドは未実施 |  |
| 一部 | 盛土（法面） | 6 | ウェザリングだけ（#804・PR #817、2026-12-18）。ラウンドは未実施。#154 でも盛土は範囲に挙がったが対象外になった |  |
| 一部 | 跨座式モノレールの地上・トンネル | 2 | ウェザリングだけ（#154、記録 2026-11-22_ami-monorail-weathering）。第 6 弾のラウンドの葉は跨座式の高架と懸垂式で、地上・トンネルの跨座式は変わらず（記録 2026-12-02_ami-wave6-refine-production） |  |
| 回したが採らず | 円弧・L 字の道路（壁・single） | 2 | 同上（#256） |  |
| 回したが採らず | 幹線道路 | 11 | 記録 2026-11-25_ami-wave4-refine-round1（#256）。ラウンドは回し、ユーザーが 1sh4 を不採用（「見ただけでは意匠が分からなかったのでなしにする」）。#256 は『既存パーツの延長で調整不要』で閉じた |  |
| 省いた（判断の記録あり） | 交差点の中心の印（4 車線の十字） | 1 | 同上（#331。marking.md「junction4_c は変えていない」） |  |
| 省いた（判断の記録あり） | 狭軌 60・狭軌のトンネル | 2 | 記録 2026-12-02_ami-wave6-refine-round1 の「省いた物」（在来線の描き分けの延長。#373 の本文『既存の部品の延長だけの物は省いてよい』）。本番でも変わらず |  |
| 省いた（判断の記録あり） | 車庫（リニア・狭軌） | 2 | 記録 2026-12-02_ami-wave6-refine-round1 の「省いた物」（車庫・坑口は既存の部品の延長） |  |
| 省いた（判断の記録あり） | 黄色の中央線 | 1 | 記録 2026-11-26_ami-wave5-refine-round1（意味の木に入れ、『1px の線の中の濃淡は見えないので試さない』と決めた）・marking.md「黄線は変えていない」 | ラウンドの葉としては試していない |
| 根拠なし | FFU（トンネル内だけの線路） | 2 | 2026-12-03（#488）に足した。ラウンドの記録に無い |  |
| 根拠なし | モノレールの電化 | 2 | ラウンドの記録に無い（懸垂式の電線は第 6 弾の対象に含まれるが『変わらない』とあるだけ） |  |
| 根拠なし | 弾性まくらぎ直結軌道・ラダーの旧描画位置 | 22 | ラウンドの対象外（round.py の 50〜55 行） |  |
| 根拠なし | 弾性まくらぎ直結軌道・ラダーの通常・トンネル | 4 | ラウンドの記録に無い（#62・#81 は作った記録。まくらぎ色は在来線のラウンド 4 を共有） |  |
| 根拠なし | 操車場 | 1 | ラウンドの記録に無い（#154 の範囲に挙がったが、ユーザー判断で跨座・懸垂だけになった） |  |
| 根拠なし | 料金所 | 4 | 2026-12-18（#690）に足した。ラウンドの記録に無い |  |
| 根拠なし | 斜張橋の飾り | 4 | 2026-12-01（#382）に足した。ラウンドの記録に無い |  |
| 根拠なし | 旧描画位置の橋脚 | 3 | ラウンドの対象外（round.py の 50〜55 行） |  |
| 根拠なし | 旧描画位置の線路の壁・架線つきの壁 | 10 | ラウンドの対象外（round.py の 50〜55 行） |  |
| 根拠なし | 旧描画位置の線路（在来線・スラブ） | 22 | ラウンドの対象外（round.py の 50〜55 行。旧描画位置〔SIS 互換、#26〕は対象にしない） | 新描画位置と同じ部品を共有。継承の程度は確かめていない |
| 根拠なし | 木まくらぎの線路 | 11 | 2026-12-03（#476）に足した。ラウンドの記録に無い |  |
| 根拠なし | 歩道の壁（柵・電柱の柱） | 5 | 2026-11-21（#119）に足した。ラウンドの記録に無い |  |
| 根拠なし | 歩道の生け垣・電柱・街路樹 | 16 | 2026-11-22〜12-19 に足した。ラウンドの記録に無い |  |
| 根拠なし | 歩道の種類・高架の歩道 | 4 | 2026-11-21（#119）に足した。ラウンドの記録に無い |  |
| 根拠なし | 空港（エプロン・滑走路・誘導路） | 14 | 2026-12-18（#689・#829・#830）に足した。ラウンドの記録に無い |  |
| 根拠なし | 線路の橋脚（高架用） | 1 | round.py の対象に無い（ROUND_DATS は ami_pier_rail と _gate だけ） |  |
| 根拠なし | 路面表示（その後に足した T 字・高速の分岐合流・腕の分割・中心の真ん中など） | 19 | 2026-12-15〜18 に足した。ラウンドの記録に無い |  |
| 根拠なし | 路面軌道の架線・石畳の路面軌道 | 2 | 2026-11-27・12-03 に足した。ラウンドの記録に無い |  |
| 根拠なし | 踏切（線路×道路・狭軌） | 32 | 2026-11-21〜12-15 に足した。#256 のラウンド（1sh4）の試しに道路の踏切 7 枚が入ったが、不採用で取り消した。ほかにラウンドの記録に無い（iss との比べ 記録 2026-12-03_iss-compare-g2-bridge-tunnel-crossing はラウンドではない） |  |
| 根拠なし | 車庫（線路・道路・路面軌道・モノレール） | 4 | ラウンドの記録に無い（#154 は跨座・懸垂のモノレールだけにした） |  |
| 根拠なし | 道路の under・lane | 6 | ラウンドの記録に無い（後から足した） |  |
| 根拠なし | 道路の中央分離帯・植栽帯の壁 | 8 | 2026-11-21（#118）・12-18（#693）に足した。ラウンドの記録に無い |  |
| 根拠なし | 道路の壁（clear） | 1 | 2026-12-16（#706）に足した。ラウンドの記録に無い |  |
| 根拠なし | 道路の橋脚（高架用） | 1 | 2026-12-15（#661）に足した。ラウンドの記録に無い |  |
| 根拠なし | 道路の電柱と電線 | 2 | 2026-12-15（#662）に足した。ラウンドの記録に無い |  |
| 根拠なし | 道路標識 | 8 | 2026-11-22・23（#122・#162）に足した。ラウンドの記録に無い |  |
| 根拠なし | 開削・シールドトンネルの内壁 | 14 | 2026-12-16（#688）に足した。ラウンドの記録に無い |  |
| 対象外 | （物ではない）分岐の追加画像の提供用（ゲームに入れない） | 1 | build.py が ex_graft.py で写す提供用の dat |  |

## 種類ごとのまとめと直す順の案

根拠なしの 222 個のうち、新しい意匠（部品・材質）が無く、既存の部品の延長（同じ部品の形違い・種類違い）だけの物は、`pm-stage.md` の決まり（段の中で新しい意匠が無ければ起票しない）にならえば、ラウンドは要らない。ただし、その判断は物ごとにユーザーが決めるので、ここでは「意匠が新しいか」の見立てを付けるだけにする。

順は、よく使う物・目立つ物から。

| 順 | 種類 | 物 | dat 数 | 見立て |
|---|---|---|---|---|
| 1 | 道路まわり（路面表示） | 路面表示の後続（T 字・高速の分岐合流・腕の分割・中心の真ん中） | 19 | 道路に必ず重なる。白線・矢印・縞の意匠は第 3 弾と同じ系統だが、高速の分岐合流の 5 枚の単一行の部品は新しい作り |
| 2 | 道路まわり（歩道・植栽） | 歩道の種類・高架の歩道・生け垣・街路樹・電柱・歩道の壁 | 25 | 街路樹 3 種・生け垣は新しい意匠（樹木・葉）で、ラウンドの対象にあたる。舗装の種類違いは既存の歩道の延長 |
| 3 | 道路まわり（壁・標識・電柱） | 道路の中央分離帯・植栽帯の壁、clear の壁、道路標識、道路の電柱、under・lane | 25 | 標識 8 種・電柱は新しい意匠。分離帯は #118（2026-11-21）で足したが、道路のラウンドの本番（11-20）に入っていない |
| 4 | 踏切 | 線路×道路・狭軌・運河の跳ね橋の踏切 | 32 | 道路・線路の描き方を引き継ぐ。踏切そのもの（遮断機・白黒の縞）は第 2 弾以降の新しい意匠。ラウンドの試しに道路の踏切が入ったが（#256、不採用）、踏切そのものを磨いたことは無い |
| 5 | 線路（別の種類） | 弾性まくらぎ直結軌道・ラダー・木まくらぎ・FFU（新描画位置。通常の版・トンネル。#78 だけの 18 は別） | 17 | 在来線のラウンド 4 で決めたまくらぎの色を共有。#78 の段 2 で基盤・高架・橋は描き込みを足した。通常の版・トンネルは未実施。ラウンドの葉（まくらぎ・砕石・レール）は同じ意味の木で、在来線の結果が当てはまるかを確かめる作業になる |
| 6 | 線路（旧描画位置） | 旧描画位置の線路・壁・橋脚（弾性まくらぎ直結軌道・ラダーの旧描画位置を含む） | 57 | 新描画位置と同じ部品を使うので、位置合わせの違いだけの可能性が高い。確かめていない。需要が少ない（SIS との組み合わせ用） |
| 7 | トンネル・橋 | 開削・シールドトンネルの内壁、斜張橋の飾り | 18 | どちらも 2026-12-01〜16 に足した新しい意匠。内壁は暗い所で見えにくい |
| 8 | 景観 | 盛土（法面） | 6 | ウェザリングだけ入れた（#804）。ラウンドの構造の試しは未実施。法枠・斜めの網目・四角錐の角は直近（#852・#853）に直したばかり |
| 9 | 空港・料金所 | エプロン・滑走路・誘導路・料金所 | 18 | 2026-12-18 に足したばかりの新しい意匠。ユーザーの目に触れる場面は限られる |
| 10 | 車庫・操車場・そのほか | 車庫（線路・道路・路面軌道・モノレール）4・操車場・路面軌道の架線と石畳・モノレールの電化 2・橋脚（高架用）2 | 11 | 既存の部品の延長が多い。車庫は箱積み駅舎の箱 1 段 |

回したが採らず（幹線道路 11・円弧と L 字の壁 2）は、ユーザーが「見ただけでは意匠が分からなかったのでなしにする」と決めている（#256）。やり直すかはユーザーが決める。順には入れていない。省いた（判断の記録あり）の黄色の中央線・4 車線の中心の印・狭軌 60 と狭軌のトンネル・リニアと狭軌の車庫も、順には入れていない（記録に省く理由がある）。

## 分かったこと（事実）

- 直接ラウンドを回して本番に入れた物は、在来線（#56。ラウンド 1〜8）・スラブ軌道（ラウンド 1〜4。ラウンド 0 を採用）・路面軌道（ラウンド 4）・道路 3 種と壁・橋脚・歩道（ラウンド 3）・路面表示の第 3 弾と第 5 弾（色の舗装）・転車台・狭軌の木まくらぎの 30・リニア・ラウンドアバウト・盛土の建物・モノレールの跨座式と懸垂式（第 6 弾）。
- 第 4 弾（#256。幹線道路・円弧と L 字）は、ラウンド 1 を回したが、ユーザーが 1sh4 を不採用にし、「既存パーツの延長線なので調整不要」で閉じた。
- 2026-12-02（第 6 弾の本番）より後に足した物（116 dat。`git log --diff-filter=A` の追加日が 2026-12-02 より後）は、1 件もラウンドを通していない。
- `pm-stage.md` の段ごとの流れの 2 は、第 6 弾までは回している（#197・#256・#331・#373）。v1.1（#652）の段では、管理 issue に「ウェザリング・高精細化の issue は起こさない（足す物は既存の部品の形違い・種類違いの見込み。新しい意匠が要ると分かったら起こす）」とあり、起こしていない。その後に足した街路樹・空港・料金所・開削トンネルの内壁などは、新しい意匠だが、起こした記録が無い。

## 推測・未確認事項

引いた: `.claude/skills/way-refine-rounds/SKILL.md`・`docs/records/*refine*`・`gh issue view`（#56・#154・#197・#256・#331・#373・#78・#804・#62）で探した。

- 「根拠なし」の物が、同じ部品の共有で実質的にラウンドの結果を引き継いでいるかは、描画のコード（`render.py` の設定の共有）を読んで確かめていない。例: 旧描画位置の線路、弾性まくらぎ直結軌道のまくらぎの色（`SLEEPER_RGB` は在来線のラウンド 4 を共有すると記録 `2026-11-21_ami-rail-concrete.md` にある）。
- 「通した」の物のうち、ラウンドの記録の対象の一覧が「ami_xxx_*」のパターンのもの（在来線・道路・スラブ）は、パターンに当たる dat と追加日で判定した。個々のシートが本番に入ったかは、記録の本文の確認までで、描画の画素は見ていない。
- 路面表示の第 3 弾は、試しで見たセルは代表の数枚（`lane4`・`junction4_in`・`lane6_m`）。本番に入れた雪の縁（2slush6）は路面表示全般にかかるので、2026-11-23 までに足した 12 個を「通した」にした。
- `#154`（汚し）は、ユーザーが範囲を跨座・懸垂のモノレールの桁と柱だけにしたので、車庫・歩道・電柱・標識・盛土・操車場・運河は汚しも入っていない。
- 判定は dat の追加日が基準なので、「通した」物が後から描き直された分（#259 のカーブ、#665 の路面の色、ラウンドアバウトの腕、#659 の高架脚、#569 の跨座式モノレールの桁と柱の色など）は拾っていない。v1.1（#652）の段の描き直しは見ていない。
- 「通した」「根拠なし」の見立て（意匠が新しいか）は、記録の文からの読みで、絵を見た判断ではない。
- 2026-12-19 に追加された dat（街路樹 3 種はこの表に入っている）と、この記録の作成時点で未マージの PR の物は入っていないかもしれない。

## 結果どうしたか

この記録を #860 の結果とし、issue にコメントで要点（表へのリンクと順の案）を書く。直す作業の起票はユーザーの決定の後（`check:user`）。

## 付録: 物ごとの dat の名前

- **モノレール（跨座式・懸垂式）の通常・高架・トンネル**（通した・9 個）: `ami_monorail_straddle_elev_back`・`ami_monorail_straddle_elev_center`・`ami_monorail_straddle_elev_front`・`ami_monorail_suspended_back`・`ami_monorail_suspended_center`・`ami_monorail_suspended_elev_back`・`ami_monorail_suspended_elev_center`・`ami_monorail_suspended_elev_front`・`ami_monorail_suspended_front`
- **ラウンドアバウトの路面表示**（通した・1 個）: `ami_mark_roundabout`
- **リニア（ガイドウェイ・桁・チューブ）**（通した・25 個）: `ami_maglev_beam`・`ami_maglev_beam_elev_back`・`ami_maglev_beam_elev_center`・`ami_maglev_beam_elev_front`・`ami_maglev_beam_tunnel`・`ami_maglev_guide`・`ami_maglev_guideway_back`・`ami_maglev_guideway_center`・`ami_maglev_guideway_elev_back`・`ami_maglev_guideway_elev_center`・`ami_maglev_guideway_elev_front`・`ami_maglev_guideway_elev_single`・`ami_maglev_guideway_front`・`ami_maglev_guideway_single`・`ami_maglev_guideway_tunnel`・`ami_maglev_tube_back`・`ami_maglev_tube_center`・`ami_maglev_tube_cover`・`ami_maglev_tube_elev_back`・`ami_maglev_tube_elev_center`・`ami_maglev_tube_elev_front`・`ami_maglev_tube_elev_single`・`ami_maglev_tube_front`・`ami_maglev_tube_single`・`ami_maglev_tube_tunnel`
- **在来線（バラスト）の通常・基盤・高架・橋・トンネル**（通した・11 個）: `ami_rail_ballast`・`ami_rail_ballast_base_back`・`ami_rail_ballast_base_center`・`ami_rail_ballast_base_front`・`ami_rail_ballast_base_single`・`ami_rail_ballast_bridge`・`ami_rail_ballast_elev_back`・`ami_rail_ballast_elev_center`・`ami_rail_ballast_elev_front`・`ami_rail_ballast_elev_single`・`ami_rail_ballast_tunnel`
- **歩道**（通した・1 個）: `ami_sidewalk`
- **狭軌（木まくらぎの 30）**（通した・1 個）: `ami_narrow_wood`
- **盛土の建物**（通した・2 個）: `ami_embankment_building`・`ami_embankment_building_corner`
- **線路の壁・架線つきの壁（新描画位置）**（通した・10 個）: `ami_wall_rail_back`・`ami_wall_rail_back_catenary`・`ami_wall_rail_center`・`ami_wall_rail_center_catenary`・`ami_wall_rail_front`・`ami_wall_rail_front_catenary`・`ami_wall_rail_single`・`ami_wall_rail_single_catenary`・`ami_wall_rail_twin`・`ami_wall_rail_twin_catenary`
- **線路の橋脚・橋脚の門**（通した・2 個）: `ami_pier_rail`・`ami_pier_rail_gate`
- **路面の色（赤・青・緑・赤の縞）**（通した・4 個）: `ami_mark_paving_blue`・`ami_mark_paving_green`・`ami_mark_paving_red`・`ami_mark_paving_red_striped`
- **路面表示（第 3 弾までの 2〜6 車線・交差点・分岐）**（通した・12 個）: `ami_mark_junction2`・`ami_mark_junction2_t`・`ami_mark_junction4_in`・`ami_mark_junction4_out`・`ami_mark_junction6_c`・`ami_mark_junction6_in`・`ami_mark_junction6_m`・`ami_mark_junction6_out`・`ami_mark_lane4`・`ami_mark_lane6_a`・`ami_mark_lane6_b`・`ami_mark_lane6_m`
- **路面軌道**（通した・1 個）: `ami_tram`
- **転車台・遷車台**（通した・1 個）: `ami_rail_turntable`
- **道路 3 種の通常・基盤・高架・橋・トンネル**（通した・21 個）: `ami_road_expressway`・`ami_road_expressway_base_back`・`ami_road_expressway_base_center`・`ami_road_expressway_base_front`・`ami_road_expressway_base_single`・`ami_road_expressway_bridge`・`ami_road_expressway_elev_back`・`ami_road_expressway_elev_center`・`ami_road_expressway_elev_front`・`ami_road_expressway_elev_single`・`ami_road_expressway_tunnel`・`ami_road_general`・`ami_road_general_base_single`・`ami_road_general_bridge`・`ami_road_general_elev_single`・`ami_road_general_tunnel`・`ami_road_local`・`ami_road_local_base_single`・`ami_road_local_bridge`・`ami_road_local_elev_single`・`ami_road_local_tunnel`
- **道路の壁**（通した・5 個）: `ami_wall_road_back`・`ami_wall_road_center`・`ami_wall_road_front`・`ami_wall_road_single`・`ami_wall_road_twin`
- **道路の橋脚**（通した・1 個）: `ami_pier_road`
- **高速線（スラブ軌道）の通常・基盤・高架・橋・トンネル**（通した・11 個）: `ami_rail_slab`・`ami_rail_slab_base_back`・`ami_rail_slab_base_center`・`ami_rail_slab_base_front`・`ami_rail_slab_base_single`・`ami_rail_slab_bridge`・`ami_rail_slab_elev_back`・`ami_rail_slab_elev_center`・`ami_rail_slab_elev_front`・`ami_rail_slab_elev_single`・`ami_rail_slab_tunnel`
- **弾性まくらぎ直結軌道・ラダーの基盤・高架・橋**（一部・18 個）: `ami_rail_concrete_base_back`・`ami_rail_concrete_base_center`・`ami_rail_concrete_base_front`・`ami_rail_concrete_base_single`・`ami_rail_concrete_bridge`・`ami_rail_concrete_elev_back`・`ami_rail_concrete_elev_center`・`ami_rail_concrete_elev_front`・`ami_rail_concrete_elev_single`・`ami_rail_ladder_base_back`・`ami_rail_ladder_base_center`・`ami_rail_ladder_base_front`・`ami_rail_ladder_base_single`・`ami_rail_ladder_bridge`・`ami_rail_ladder_elev_back`・`ami_rail_ladder_elev_center`・`ami_rail_ladder_elev_front`・`ami_rail_ladder_elev_single`
- **盛土（法面）**（一部・6 個）: `ami_embankment_back`・`ami_embankment_back_closed`・`ami_embankment_back_pyramid`・`ami_embankment_front`・`ami_embankment_front_closed`・`ami_embankment_front_pyramid`
- **跨座式モノレールの地上・トンネル**（一部・2 個）: `ami_monorail_straddle`・`ami_monorail_straddle_tunnel`
- **円弧・L 字の道路（壁・single）**（回したが採らず・2 個）: `ami_wall_road_single_arc`・`ami_wall_road_single_ell`
- **幹線道路**（回したが採らず・11 個）: `ami_road_trunk`・`ami_road_trunk_base_back`・`ami_road_trunk_base_center`・`ami_road_trunk_base_front`・`ami_road_trunk_base_single`・`ami_road_trunk_bridge`・`ami_road_trunk_elev_back`・`ami_road_trunk_elev_center`・`ami_road_trunk_elev_front`・`ami_road_trunk_elev_single`・`ami_road_trunk_tunnel`
- **交差点の中心の印（4 車線の十字）**（省いた（判断の記録あり）・1 個）: `ami_mark_junction4_c`
- **狭軌 60・狭軌のトンネル**（省いた（判断の記録あり）・2 個）: `ami_narrow_ballast`・`ami_narrow_ballast_tunnel`
- **車庫（リニア・狭軌）**（省いた（判断の記録あり）・2 個）: `ami_maglev_depot`・`ami_narrow_depot`
- **黄色の中央線**（省いた（判断の記録あり）・1 個）: `ami_mark_center_yellow`
- **FFU（トンネル内だけの線路）**（根拠なし・2 個）: `ami_rail_ffu`・`ami_rail_ffu_tunnel`
- **モノレールの電化**（根拠なし・2 個）: `ami_monorail_power`・`ami_monorail_suspended_power`
- **弾性まくらぎ直結軌道・ラダーの旧描画位置**（根拠なし・22 個）: `ami_rail_concrete_old`・`ami_rail_concrete_old_base_back`・`ami_rail_concrete_old_base_center`・`ami_rail_concrete_old_base_front`・`ami_rail_concrete_old_base_single`・`ami_rail_concrete_old_bridge`・`ami_rail_concrete_old_elev_back`・`ami_rail_concrete_old_elev_center`・`ami_rail_concrete_old_elev_front`・`ami_rail_concrete_old_elev_single`・`ami_rail_concrete_old_tunnel`・`ami_rail_ladder_old`・`ami_rail_ladder_old_base_back`・`ami_rail_ladder_old_base_center`・`ami_rail_ladder_old_base_front`・`ami_rail_ladder_old_base_single`・`ami_rail_ladder_old_bridge`・`ami_rail_ladder_old_elev_back`・`ami_rail_ladder_old_elev_center`・`ami_rail_ladder_old_elev_front`・`ami_rail_ladder_old_elev_single`・`ami_rail_ladder_old_tunnel`
- **弾性まくらぎ直結軌道・ラダーの通常・トンネル**（根拠なし・4 個）: `ami_rail_concrete`・`ami_rail_concrete_tunnel`・`ami_rail_ladder`・`ami_rail_ladder_tunnel`
- **操車場**（根拠なし・1 個）: `ami_rail_yard`
- **料金所**（根拠なし・4 個）: `ami_tollgate_etc_opposite`・`ami_tollgate_etc_same`・`ami_tollgate_staffed_opposite`・`ami_tollgate_staffed_same`
- **斜張橋の飾り**（根拠なし・4 個）: `ami_stayed_rail_back`・`ami_stayed_rail_front`・`ami_stayed_road_back`・`ami_stayed_road_front`
- **旧描画位置の橋脚**（根拠なし・3 個）: `ami_pier_rail_old`・`ami_pier_rail_old_elev`・`ami_pier_rail_old_gate`
- **旧描画位置の線路の壁・架線つきの壁**（根拠なし・10 個）: `ami_wall_rail_old_back`・`ami_wall_rail_old_back_catenary`・`ami_wall_rail_old_center`・`ami_wall_rail_old_center_catenary`・`ami_wall_rail_old_front`・`ami_wall_rail_old_front_catenary`・`ami_wall_rail_old_single`・`ami_wall_rail_old_single_catenary`・`ami_wall_rail_old_twin`・`ami_wall_rail_old_twin_catenary`
- **旧描画位置の線路（在来線・スラブ）**（根拠なし・22 個）: `ami_rail_ballast_old`・`ami_rail_ballast_old_base_back`・`ami_rail_ballast_old_base_center`・`ami_rail_ballast_old_base_front`・`ami_rail_ballast_old_base_single`・`ami_rail_ballast_old_bridge`・`ami_rail_ballast_old_elev_back`・`ami_rail_ballast_old_elev_center`・`ami_rail_ballast_old_elev_front`・`ami_rail_ballast_old_elev_single`・`ami_rail_ballast_old_tunnel`・`ami_rail_slab_old`・`ami_rail_slab_old_base_back`・`ami_rail_slab_old_base_center`・`ami_rail_slab_old_base_front`・`ami_rail_slab_old_base_single`・`ami_rail_slab_old_bridge`・`ami_rail_slab_old_elev_back`・`ami_rail_slab_old_elev_center`・`ami_rail_slab_old_elev_front`・`ami_rail_slab_old_elev_single`・`ami_rail_slab_old_tunnel`
- **木まくらぎの線路**（根拠なし・11 個）: `ami_rail_wood`・`ami_rail_wood_base_back`・`ami_rail_wood_base_center`・`ami_rail_wood_base_front`・`ami_rail_wood_base_single`・`ami_rail_wood_bridge`・`ami_rail_wood_elev_back`・`ami_rail_wood_elev_center`・`ami_rail_wood_elev_front`・`ami_rail_wood_elev_single`・`ami_rail_wood_tunnel`
- **歩道の壁（柵・電柱の柱）**（根拠なし・5 個）: `ami_wall_sidewalk_back`・`ami_wall_sidewalk_back_pole`・`ami_wall_sidewalk_front`・`ami_wall_sidewalk_front_pole`・`ami_wall_sidewalk_single`
- **歩道の生け垣・電柱・街路樹**（根拠なし・16 個）: `ami_sidewalk_hedge_back`・`ami_sidewalk_hedge_front`・`ami_sidewalk_pole_back`・`ami_sidewalk_pole_front`・`ami_sidewalk_tree_dogwood_back`・`ami_sidewalk_tree_dogwood_front`・`ami_sidewalk_tree_dogwood_hedge_back`・`ami_sidewalk_tree_dogwood_hedge_front`・`ami_sidewalk_tree_ginkgo_back`・`ami_sidewalk_tree_ginkgo_front`・`ami_sidewalk_tree_ginkgo_hedge_back`・`ami_sidewalk_tree_ginkgo_hedge_front`・`ami_sidewalk_tree_sweetgum_back`・`ami_sidewalk_tree_sweetgum_front`・`ami_sidewalk_tree_sweetgum_hedge_back`・`ami_sidewalk_tree_sweetgum_hedge_front`
- **歩道の種類・高架の歩道**（根拠なし・4 個）: `ami_sidewalk_asphalt`・`ami_sidewalk_brick`・`ami_sidewalk_elev`・`ami_sidewalk_tile`
- **空港（エプロン・滑走路・誘導路）**（根拠なし・14 個）: `ami_apron`・`ami_apron_line`・`ami_runway_approach_lights`・`ami_runway_large`・`ami_runway_overrun`・`ami_runway_shoulder_ew_n`・`ami_runway_shoulder_ew_s`・`ami_runway_shoulder_ns_e`・`ami_runway_shoulder_ns_w`・`ami_taxiway_large`・`ami_taxiway_shoulder_back`・`ami_taxiway_shoulder_front`・`ami_taxiway_shoulder_outer_back`・`ami_taxiway_shoulder_outer_front`
- **線路の橋脚（高架用）**（根拠なし・1 個）: `ami_pier_rail_elev`
- **路面表示（その後に足した T 字・高速の分岐合流・腕の分割・中心の真ん中など）**（根拠なし・19 個）: `ami_mark_expwy_a`・`ami_mark_expwy_b`・`ami_mark_expwy_c`・`ami_mark_expwy_ramp_diverge`・`ami_mark_expwy_ramp_merge`・`ami_mark_junction2_tb`・`ami_mark_junction2_ts`・`ami_mark_junction4_e`・`ami_mark_junction4_in_t`・`ami_mark_junction4_out_ts`・`ami_mark_junction6_cl_e`・`ami_mark_junction6_cl_n`・`ami_mark_junction6_cl_s`・`ami_mark_junction6_cl_w`・`ami_mark_junction6_e`・`ami_mark_junction6_in_t`・`ami_mark_junction6_in_tb`・`ami_mark_junction6_m_tb`・`ami_mark_roundabout_b`
- **路面軌道の架線・石畳の路面軌道**（根拠なし・2 個）: `ami_tram_catenary`・`ami_tram_stone`
- **踏切（線路×道路・狭軌）**（根拠なし・32 個）: `ami_crossing_narrow_ballast_rail_ballast`・`ami_crossing_narrow_ballast_rail_concrete`・`ami_crossing_narrow_ballast_rail_ladder`・`ami_crossing_narrow_ballast_rail_slab`・`ami_crossing_narrow_ballast_road_expressway`・`ami_crossing_narrow_ballast_road_general`・`ami_crossing_narrow_ballast_road_local`・`ami_crossing_narrow_ballast_road_trunk`・`ami_crossing_narrow_wood_rail_ballast`・`ami_crossing_narrow_wood_rail_concrete`・`ami_crossing_narrow_wood_rail_ladder`・`ami_crossing_narrow_wood_rail_slab`・`ami_crossing_narrow_wood_road_expressway`・`ami_crossing_narrow_wood_road_general`・`ami_crossing_narrow_wood_road_local`・`ami_crossing_narrow_wood_road_trunk`・`ami_crossing_rail_ballast_road_expressway`・`ami_crossing_rail_ballast_road_general`・`ami_crossing_rail_ballast_road_local`・`ami_crossing_rail_ballast_road_trunk`・`ami_crossing_rail_concrete_road_expressway`・`ami_crossing_rail_concrete_road_general`・`ami_crossing_rail_concrete_road_local`・`ami_crossing_rail_concrete_road_trunk`・`ami_crossing_rail_ladder_road_expressway`・`ami_crossing_rail_ladder_road_general`・`ami_crossing_rail_ladder_road_local`・`ami_crossing_rail_ladder_road_trunk`・`ami_crossing_rail_slab_road_expressway`・`ami_crossing_rail_slab_road_general`・`ami_crossing_rail_slab_road_local`・`ami_crossing_rail_slab_road_trunk`
- **車庫（線路・道路・路面軌道・モノレール）**（根拠なし・4 個）: `ami_monorail_depot`・`ami_rail_depot`・`ami_road_depot`・`ami_tram_depot`
- **道路の under・lane**（根拠なし・6 個）: `ami_road_expressway_lane_back`・`ami_road_expressway_lane_front`・`ami_road_expressway_under`・`ami_road_expressway_under_tunnel`・`ami_road_general_under`・`ami_road_general_under_tunnel`
- **道路の中央分離帯・植栽帯の壁**（根拠なし・8 個）: `ami_wall_road_back_divider`・`ami_wall_road_back_planter`・`ami_wall_road_center_divider`・`ami_wall_road_center_planter`・`ami_wall_road_front_divider`・`ami_wall_road_front_planter`・`ami_wall_road_twin_divider`・`ami_wall_road_twin_planter`
- **道路の壁（clear）**（根拠なし・1 個）: `ami_wall_road_clear`
- **道路の橋脚（高架用）**（根拠なし・1 個）: `ami_pier_road_elev`
- **道路の電柱と電線**（根拠なし・2 個）: `ami_road_pole_back`・`ami_road_pole_front`
- **道路標識**（根拠なし・8 個）: `ami_sign_crosswalk`・`ami_sign_crosswalk_one_way`・`ami_sign_min_50`・`ami_sign_one_way`・`ami_sign_speed_40`・`ami_sign_speed_60`・`ami_sign_speed_80`・`ami_sign_stop`
- **開削・シールドトンネルの内壁**（根拠なし・14 個）: `ami_tunnel_box_rail`・`ami_tunnel_box_rail_catenary`・`ami_tunnel_box_rail_old`・`ami_tunnel_box_rail_old_catenary`・`ami_tunnel_box_road`・`ami_tunnel_box_road_arc`・`ami_tunnel_box_road_ell`・`ami_tunnel_shield_rail`・`ami_tunnel_shield_rail_catenary`・`ami_tunnel_shield_rail_old`・`ami_tunnel_shield_rail_old_catenary`・`ami_tunnel_shield_road`・`ami_tunnel_shield_road_arc`・`ami_tunnel_shield_road_ell`
- **（物ではない）分岐の追加画像の提供用（ゲームに入れない）**（対象外・1 個）: `ex_donors`
