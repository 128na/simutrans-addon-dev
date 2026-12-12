# AMI のリニアの作り

リニア（`maglev_track`）の 3 種（超電導・常電導・チューブ式）と、超電導のガイド・チューブ式のチューブの作り。全体の案内は [AMI の README](../../README.md)。文中の `ingame/…`・`blender/…`・`docs/…` などのパスは `addons/ami/` から数える。

## リニアの作り（#371）

- 範囲: 第 6 弾。[ADR 0017](../../../../docs/adr/0017-ami-scope-narrow-gauge-and-linear.md)（狭軌とリニアを範囲に入れる）による。pak128 にリニアの車両は無く、車両は別のアドオンに任せる。AMI には車両を入れない
- 手本: 超電導・常電導は iss のリニア（`../refs/iss/src/way/maglev/`・`../refs/iss/src/way-object/maglev/linear_guide.dat`・`../refs/iss/src/tunnel/maglev/`。合成済みの絵の切り抜きは `docs/maglev371_iss_reference.png`）。チューブ式は marine_express（`../refs/marine_express_1.1/marine_express/`。ユーザーのアドオン、WTFPL）。名前・版・値・断面は、案をユーザーが決めた（2026-11-26、判断 75「おすすめの案で描く」。[#371](https://github.com/128na/simutrans-addon-dev/issues/371) のコメント）。チューブ式は、その後のユーザーの指示（2026-11-27「チューブ式リニアのアドオンはこれを参考に」）で、iss の溝の桁から marine_express の作りに替えた
- 名前: 形で付けた。iss の「transrapid」は商品名、「marine」は作品名なので使わない

| 種類 | 地上 | 高架（`system_type=1`） | そのほか |
|---|---|---|---|
| 超電導 | `ami_maglev_guideway_<版>`（`single`・`back`・`center`・`front`） | `ami_maglev_guideway_elev_<版>`（同じ 4 版） | ガイド `ami_maglev_guide`、トンネル `ami_maglev_guideway_tunnel`（中の way は `center` の版） |
| 常電導 | `ami_maglev_beam` | `ami_maglev_beam_elev_<版>`（`front`・`center`・`back`） | トンネル `ami_maglev_beam_tunnel`（中の way は地上の way） |
| チューブ式 | `ami_maglev_tube_<版>`（`single`・`back`・`center`・`front`） | `ami_maglev_tube_elev_<版>`（同じ 4 版） | チューブ `ami_maglev_tube_cover`、トンネル `ami_maglev_tube_tunnel`（中の way は `center` の版） |

- 車庫 `ami_maglev_depot`（[「車庫の作り」](depot.md)。入口は線路と同じ幅）。橋と留置線は作らない（iss にも橋は無い。高架で渡る）。marine_express の開削トンネルとトンネル専用の way も作らない
- 値: 1200 km/h（iss と同じ）。費用・維持費は地上 60000・1200（高速線の 1.5 倍）、高架はその 2 倍、トンネルは 4 倍。ガイドは 4000・100（架線と同じ）で、`topspeed` 1300（電化した編成の速さを縛るので way より大きい）。チューブは 240000・4800（marine_express のチューブと軌道の費用の比（約 4 倍）に合わせて、維持費も地上の way の 4 倍）で、`topspeed` 1300。車庫は 850000・1800（モノレールと同じ）。登場 1900。値は `blender/ami_dat.py` の `MAGLEV_VALUES`・`MAGLEV_GUIDE_VALUES`・`MAGLEV_TUBE_COVER_VALUES`
- pak は `ami_maglev.pak`（`build.py` の `KINDS`。ガイド・チューブと車庫も入る）
- 部品: `tools/blender/sheetlib/maglev_parts.py`。寸法は iss の配布物の東西のセルを縦に走査し、上面と側面の色の境目で測った。常電導の桁の幅とチューブの径は、測った値ではゲームで細すぎたので、AMI のシートを手本の絵と同じ倍率で並べて合わせ直した（タイルの 1 辺は 10 単位）
- アイコン: 背景は紅（`blender/icons.py` の `WAY_BG` の `maglev`。色相 349）。版のある物は右下に版の字、高架は左下に高架の記号
- 行き止まりの側壁が車庫などの建物に重なるのは想定通り（2026-12-01、ユーザーの決定。#413）。重ねたくないときは、`center` など壁の無い版を使う（`center` も行き止まりの端の壁は持つ）

### 精細化（#373）

ラウンドの結果から、ユーザーが入れる物を選んだ（2026-12-02、判断 128〜134。[記録](../../../../docs/records/2026-12-02_ami-wave6-refine-production.md)）。材質と値は `blender/render.py` の `MAG_*`・`BEAM_*`・`TUBE_*`、形の口は `maglev_parts.py` の引数（必ず渡す。値は `render.py` が持つ。前の絵の既定は無い）。笠木の帯の高さは `render.py` の `MAG_WALL_BANDS`（壁の高さ `MAG_WALL_H` を超えないことを assert で見る）。

- **超電導の防音壁と常電導の桁の上面には、継ぎ目の線を描く**（判断 132）。線路の壁（[#83](https://github.com/128na/simutrans-addon-dev/issues/83)）と基盤の面（[#78](https://github.com/128na/simutrans-addon-dev/issues/78)）の「継ぎ目なし」を、リニアのこの 2 つの面についてだけ変えた。線路の壁・基盤・高架の躯体・橋脚・チューブ式の側壁は、継ぎ目なしのまま
- 壁の笠木（上の明るい帯と、その下の暗い線）は、高さで色を変える材質（`sheetlib` の `height_bands`）で描く。坂では持ち上げた高さを引く（引かないと、坂の壁に斜めの線が出る）
- 桁の上面の鋼の帯は、雪の絵では淡くする（暗い 2 本線にしない）
- コイルは 4px おきの板（判断 129。iss と同じ）。縁の帯・笠木・継ぎ目は、128 の画面で約 1px になる線

### 超電導

- 床: 線路の基盤の版と同じ基準面・基盤・版（`single` は両側、`back`・`front` は片側、`center` は壁なし）。基盤の上に床の板と、車両の走る溝の暗い帯と、溝の両脇の明るい桁の帯を置く（床は暗く、桁の帯は明るい 2 色。#373）
- 防音壁: iss と同じく way の絵に描く（線路のように壁の way-object に分けない）。way-object は waytype ごとに 1 タイルに 1 つで、ガイドと重ねられないため。壁の位置は線路の側壁と同じで、高さだけ iss に合わせて 1.9（線路の側壁は 1.2）。手前の側の壁は手前の絵（`frontimage`）に描く
- ガイド `ami_maglev_guide`: U 字の側壁（厚さ 0.3、床からの高さ 0.4、壁の中心の間 1.56）と、内側の面のコイルの板。側壁は明るいコンクリート（#373）。`own_waytype=electrified_track` で電化を兼ねる（iss の `linear_guide` と同じ）。並びはモノレールの電化と同じ（奥の絵 4 行 → 手前の絵 4 行。雪の絵は無い）。手前の側の側壁は手前の絵、奥の側は奥の絵。画面で手前と奥の決まらない向きは、両側とも奥の絵
- 高架: 基盤の版と同じ絵の下に、線路の高架と同じ躯体を足す。下の地面には線路の橋脚の way（`ami_pier_rail`）を敷く
- カーブ: ガイドと同じく、カーブのセルを斜めの直線の形で描く（超電導・チューブ式。`diag_curve_cells`。T字・十字の中のカーブは弧のまま。2026-12-01 のユーザーの決定「リニアのカーブは直線でok」、#418。それまでは弧の壁で、角の内側に切り口の面の縦の筋が出た）。画面で縦向きの斜め・カーブの側壁は裏面を描かず、`sw` のカーブは西の隣の直線の壁の端を覆うために壁を少し延ばす（`curve_end_stubs`）。直線・行き止まりから画面で縦向きの斜めの並びへの継ぎ目の細い筋は、直線のセルの絵なので残す（直線の絵を変えないことを優先した。2026-12-01 のユーザーの決定、#418）。近い斜めの絵・分岐の追加画像は無い
- 雪の絵: 床と溝を雪にする（防音壁と高架の躯体は夏と同じ）。ガイドに雪の絵は無い

### 常電導

- 並び: 跨座式モノレールと同じ（地上 1 つ・高架の 3 版・トンネル。カーブは斜めの絵。近い斜めの絵は無い）。高架の柱と腕は跨座式と同じ並びで、`monorail_parts.monorail_pier_fills` に桁の下面の高さを渡して作る
- 桁: T 字（上の板の幅 1.2、上面は way の高さから 0.4）。高架の版は腹を下へ深くする（上面から 1.6。跨座式と同じ深さ）。上面にしみと 5 おきの継ぎ目、両縁に青灰の鋼の帯を置く（#373）
- 雪の絵: 桁の上面を白くし、両縁の帯を淡い灰にする

### チューブ式

- 軌道: marine_express と同じく、広い床と中央の溝 1 本。溝の両脇に低い桁（高さ 0.2 弱）を立てる（#373）。骨組みの材質は、照り返しのない鋼（金属のままだと、輪の白飛びが点の列に並ぶ。#373）。版・基盤・高架の躯体と真下の橋脚の way は超電導と同じで、側壁は線路の側壁と同じ高さ（1.2）で way の絵に描く（手前の側は手前の絵）
- チューブ `ami_maglev_tube_cover`: marine_express の `marine_express_tube` と同じく、軌道に重ねる way-object（`waytype`・`own_waytype` とも `maglev_track`。電化しない。marine_express の車両は水素で走る）。地上・高架のどちらにも重ねられる。way-object は waytype ごとに 1 タイルに 1 つなので、ガイドと同じタイルには重ねられず、チューブのタイルは電化されない（電化の要る車両はチューブ式を走れない）。径 6.4（中心は床の上面から 1.2。側壁を包む。床の上面より上だけを描く）。絵は、**半透明のガラスの殻**と**不透明の輪**を重ねた RGBA のシート（#443。手本は iss の marine の `marine_rear.png`・`marine_surface.png`。ガラスはアルファ 51（約 20%）の淡い空色で縦のグラデーションと光の筋があり、輪は縁の白〜銀で不透明。ユーザーの判断 149〜155）。AMI のシートは RGB だけ（透過はカラーキー #E7FFFF）なので、このカバーのシートだけが RGBA で、`render.py` の `tube_cover_sheet` がガラス・輪・輪（斜め無し）の 3 版を描き、`blender/tube_glass.py` が重ねる（作りは `tube_glass.py` の冒頭）。輪は**タイルの辺（腕の端）に 1 本**（隣のタイルと半分ずつで 1 本に見える。斜めのタイルは辺の中点）で、面は経路の向きに直角（`_ring_half`）。行き止まりのガラスは閉じた側の辺まで通し（`end_from_edge` = 0）、口は開けたままでふたは付けない（手本の iss の marine と marine_express と同じ。[#655](https://github.com/128na/simutrans-addon-dev/issues/655)、ユーザーの判断 366）。覆いが線路の途中で終わる所も同じセルになる。軌道と平行な縦の枠（横の線と頂点の線）は無い（判断 149）。T字・十字は、ガラスを腕ごとの殻の重なりでなく縦のグラデーションだけで塗った一体の殻にし、輪は通る直線の端と枝の端だけにする（斜めの枝の輪と中央の輪は無い）。縦向きの斜め（sw・ne）はガラスが薄く見えるので、アルファと光の筋を強めた。色は pak のアルファの決まり（[pak-image-color.md](../../../../docs/reference/pak-image-color.md) の 5 章。RGB343）に合わせ、赤・青を 32、緑を 16 の倍数にそろえた。RGBA のシートを読む検査の道具（`check_lib.read_rows`・`check_cells.py`・`blender/icons.py`）はアルファを捨てて RGB で見る（透明な画素は #E7FFFF・アルファ 0 で書くので、空のセルは今までと同じに見分けられる）。並びはガイドと同じで、手前の側の半分は手前の絵
- 雪の絵: 床と溝を雪にする（側壁とチューブは夏と同じ）

### 見本と確かめたこと

- 見本は `ingame/maglev.sh`（`ingame/maglev.nut`）。ゲームの写し（`work/maglev_game/<PORT>/`）を起動し、3 種の地上（車庫と輪・十字・斜め・行き止まり。超電導はガイド、チューブ式はチューブを重ねる）、複線（超電導の地上と高架、チューブ式の地上）と center の版の直線、トンネル 3 本、高架（超電導・チューブ式の 4 版は真下に橋脚の way、常電導の 3 版）を敷き、車両を輪で走らせる。J・JU 区画（超電導・チューブ式の single。#428）には、斜め 4 通りの並びの継ぎ目と、カーブの隣の行き止まり・T字・坂を敷く（撮る名前は `j_*`・`tube_j_*`）。AMI には車両が無いので、別のアドオンの車両の pak を `EXTRA_PAKS` で写しの中にだけ入れる。`SNOW=1` で降雪側、`CAPTURE=1` で撮る。使い方はスクリプトの冒頭
- カタログ（`ingame/catalog.py`）でも同じ見本を流す（y=520・x=110。約 152×88 マスなので 2 区画ぶん。y=480 の列は踏切の見本と重なる。#392）。カタログでは車両が無いので、`[v]` の行で知らせるだけにする
- 2026-11-27 に OTRP（v64）で確かめた: 全部の物が敷けた。ガイドを重ねたタイルは電化され（`[check]` の行の `elec`）、チューブを重ねたタイルは電化されない。marine_express の 3 両編成（`MarineExpress_Msc1`・`Ms1`・`Msc2`。電化は要らない）が、常電導とチューブ式の輪を温暖・降雪の両方で回り、チューブの中に見えた（手前の輪が車両の上に出る）。超電導の輪は、電化の要る試しの車両（色の箱の絵の dat を makeobj した pak）で回した。どちらの pak もコミットせず、写しの中にだけ入れ、検証の後に写しと一緒に消した
- カタログの地図（`flat_1024_left.sve`）でも、温暖側と降雪側の maglev の区画が失敗なく敷けた（2026-11-27）
- 確認画像は `docs/maglev371_*.png`（`iss_reference` は手本の切り抜き）。`guideway`（超電導の地上の輪と十字。ガイドつき）・`guideway_run`（電化の要る試しの車両が走るところ）・`guideway_pair`・`guideway_pair_elev`（複線の地上と高架）・`guideway_elev`（高架の single の東西）・`beam_run`（常電導の地上と車両）・`beam_elev`・`tube`（チューブ式の地上の輪と十字。チューブつき）・`tube_run`（marine_express の車両がチューブの中を走るところ）・`tube_elev`（高架の single）・`tube_elev_curve`（高架のカーブ）・`tunnel`（3 種のトンネル）・`snow_guideway`・`snow_tube`（降雪側）
- チューブの輪とガラス（#443。2026-12-02〜03）: 輪の間隔は 2.5 → 5.0（判断 145）→ 辺に 1 本（判断 153。ガラスに合わせて）。前のラウンドの記録（`docs/records/2026-12-02_ami-wave6-refine-round1.md`）は 5 を「疎でチューブに見えず」と採らなかったが、ユーザーが選んだ（2.5・3.33・5.0・10 の画像は `docs/maglev443_pitch_*.png`）。ガラスの手本の読み（iss の marine の層・色・透明度）は `docs/maglev443_iss_reference.png`。128・256 の前後（直線・斜め・カーブ・T字・十字・坂・トンネルの口・車庫・高架、温暖・降雪）は `docs/maglev443_final_*.png`（`zoom_*` は 4 倍の切り出し）。128 は marine_express の車両つき、256 は車両なし
- `monorail_parts.monorail_pier_fills` に引数を足した前後で、跨座式の高架 3 版のシートが 128（コミット済みの絵）・256（変更前に描いた控え）ともバイトで同じ
- 256 は全部の物を描き、`SHEET_PAK_SIZE=256` のアイコン・空のセルの検査と 256 の pak の組み立てを通した（256 の PNG はコミットしない）
