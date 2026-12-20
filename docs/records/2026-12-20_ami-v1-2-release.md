# AMI v1.2 を配る準備と、v1.0 の保存データの開き直し

> 由来: [#1015](https://github.com/128na/simutrans-addon-dev/issues/1015)・[前の版の記録](2026-12-03_ami-v1-release.md)

## 目的 / 発端

v1.0 の後の直しと新しい物を v1.2 として配る（タグ `ami-v1.2`。2026-12-20、ユーザー「先に出してOK」）。v1.1 は単独では出していない。配るのは pak128 の zip と旧描画位置の zip で、256 の zip は出さない。

## 分かったこと（事実）

### v1.0 との dat の差

タグ `ami-v1.0` と main（47f711fc）の `addons/ami/src/` の dat（`ex_donors.dat` を除く）を `name=` で比べた。

- 主の zip の物は 254 → 331（増えた 99・無くなった 22）。旧描画位置は 56 → 61（増えた 5）
- 無くなった 22: 運河 3（`ami_canal`・`ami_canal_scenic`・`ami_canal_depot`）、運河の踏切 7、色の説明用の way 8（`ami_describe_*`）、高速道路の分岐・合流の路面表示 4（`ami_mark_diverge_*`・`ami_mark_merge_*`）
- 値の変更は 2 物だけ: `ami_embankment_back`・`ami_embankment_front` が路面軌道からモノレールの高架（`waytype=monorail_track`・`system_type=1`）になった

### v1.0 の保存データを v1.2 の pak で開くと

v64（`sim-WinGDI64-OTRPv64.exe`）で、v1.0 のリリースの pak を全部入れて物を敷き（v1.0 の `ingame/beta_check.nut` の 310 物。道路に重ねた色の way・分岐の路面表示・盛土と、航行中の船を足した）、保存してから、main の pak で開いた。起動でき、ダイアログは出なかった。

| v1.0 の物 | 開いた後 | 本体のログ |
|---|---|---|
| 運河（通常・景観） | 歩道（`ami_sidewalk`）の水路になる。航行中の船は、そのまま走り続ける | `Unknown canal '…' replaced by 'ami_sidewalk'` |
| 船の車庫 | pak128 の建物 `RES_05_01` の絵に置き換わって残る。撤去の道具で消せる | `description ami_canal_depot … not found (will be removed)` |
| 運河と線路の踏切 | 歩道と線路の跳ね橋になる。道路と線路の踏切は変わらない | `crossing_t::finish_rd: way/ground missing … => ignore`（運河の踏切の区画の行） |
| 色の way（`ami_describe_*`）・分岐と合流の路面表示 | pak128 の線路（`Rail_080B_Tracks`）になる。道路に重ねていた所は、全部のマスが踏切になる。撤去の道具を 1 回使うと線路だけが消え、道路は残る | — |
| 盛土（地面に敷いた物、道路に重ねた物） | 残る。way は `wt_monorail` として読める | — |

同じ区画の物の数は、上の表の物のほかは変わらなかった。

### 配る物の直し

- `release/readme.txt`: 公開した版に一度も入っていない「景観ごとのツール」が無くなったという文を消した
- `docs/v1-known-limitations.md`: 運河の 3 行と踏切の「狭軌と運河」を今の中身に合わせ、電線が直線という行をたるみのある今の見え方に直した
- サムネイル（`docs/thumbnail/thumbnail.png`、2026-11-21）は撮り直していない。後の版で足した物は写っていない

## 推測・未確認事項

- 本家 125.0.1 と OTRP v63.3 では、この版を読み込んでいない
- 船の車庫が置き換わった建物の窓を開いたときの動きは見ていない
- この記録の時点で、main の pak での `ingame/beta_check.sh` は流していない
- 既知の限界の文書のうち、上で直した行のほかは、今の絵と見比べていない

## 確かめに使ったコマンド

アドオンのディレクトリで:

```bash
python -X utf8 pack/build.py
python -X utf8 pack/release.py --check
python -X utf8 pack/release.py --self-test
python -X utf8 checks/check_texts.py
```

dat の差は、次の形の使い捨てのスクリプトで出した（`ex_donors.dat` を除く全部の dat を版ごとに読み、`name=` を `_old` の有無で分けて、`obj`・`waytype`・`system_type`・`cost`・`maintenance`・`topspeed`・`intro_year` などを比べる）。

```bash
git ls-tree -r --name-only ami-v1.0 addons/ami/src   # 版ごとの dat の一覧
git show ami-v1.0:addons/ami/src/<名前>.dat          # 中身。47f711fc でも同じ
```

保存データは、`ingame/game_lib.sh` の `game_copy` で作った写しに `gh release download ami-v1.0` の pak を入れて作り、`world.save_game` で保存した。開く側は同じ写しの作り方で、`-log 1 -debug 3` のログを読んだ。

## 結果どうしたか

上の「配る物の直し」を反映した。配布の残りは [#1015](https://github.com/128na/simutrans-addon-dev/issues/1015)。
