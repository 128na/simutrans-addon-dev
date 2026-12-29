# v1.0 で敷いた AMI の盛土は、今の版で崩れて見える

## 目的 / 発端

[#1839](https://github.com/128na/simutrans-addon-dev/issues/1839)。v1.2 で盛土 `ami_embankment_back`・`ami_embankment_front` の道の種類を、名前を変えずに替えた。v1.0 で敷いた盛土が今の版でどう見えるかを、前の地図で見た記録が無かった。この記録では何も直していない。

## 分かったこと（事実）

### 種類の違い

| 版 | `waytype` | `system_type` | 絵の位置（`image[...]` のオフセット） |
|---|---|---|---|
| v1.0 | `tram_track` | 0（地上） | `-64,-32` |
| v1.2 以降 | `monorail_track` | 1（高架） | `-64,0` |

v1.0 から `origin/main`（2026-12-29）まで、配った版のタグ（25 個）と main の `addons/ami/src/*.dat` を名前で突き合わせた。同じ名前のまま `obj`・`waytype`・`system_type`・`own_waytype`・`type` が変わった物は、この 2 物だけ（歩道橋の `ami_sidewalk_bridge_*` は、同じ名前の橋と道が両方ある）。

### 前の地図を今の版で開いた結果

v1.0 のタグから組んだ pak で敷いて保存し、今の main の pak と `compat.tab` で開いた（OTRP v64_3、pak128、`flat_512_left_v64`、左側通行。温暖側と降雪側）。

- 盛土は消えず、同じ名前で読める。型は `monorail_track` になるが、地面のタイルに残る（今の版で新しく敷くと、地面の 2 段上の高架に載る）。
- 高架用の絵の位置で地面に描かれるので、約 32px 下がり、1 マスごとに切れて三角の隙間が出る。直線・曲がり・坂・輪・斜め・橋脚との交わりの全部で崩れる。
- 色と材質（草の緑からコンクリートの格子）の違いは版の絵の違いで、崩れではない。
- 撤去できる。撤去して今の盛土を敷き直すと正しく出る。撤去せずに上から敷くと、古い盛土が地面に残ったまま、高架の段に新しい盛土が増える。

画面（夏と雪は、左が v1.0 の pak で敷いた直後、右が今の版で開いた所。3 枚目は、左が今の版で新しく敷いた盛土、右が敷き直し。右下は敷き直していない分）:

![夏](2026-12-29_ami-v10-embankment/summer.png)

![雪](2026-12-29_ami-v10-embankment/snow.png)

![新しく敷いた盛土と、敷き直し](2026-12-29_ami-v10-embankment/relay.png)

### 読み替えで直せないこと

`compat.tab` は古い名前を別の名前に読み替える物で（[way-addon.md の「compat.tab」](../reference/way-addon.md#compattab古い名前を別の物に読み替える2026-12-291804)）、同じ名前の v1.0 の物と v1.2 以降の物は分けられない。名前を戻して地上の路面軌道にすると、v1.2 以降で敷いた盛土が逆に崩れる（試していない）。

## 推測・未確認事項

- 保存データを開いた後の費用・維持費の違いは見ていない。
- 右側通行の地図では見ていない。
- v1.0 の盛土を道路や線路と同じマスに敷いた地図は試していない（見たのは脇に敷いた地図だけ）。
- v1.2 以降の版で保存した地図を今の版で開く所は、この記録の範囲外。

## 確かめに使ったコマンド

- v1.0 の pak: `git archive ami-v1.0 addons/ami tools` を別の場所に展開し、その `addons/ami` で `python -X utf8 build.py`。
- 敷く: `GAME_DIR=<検証用のフォルダ> PORT=<ポート> SAVE=flat_512_left_v64 PAK=<v1.0 の dist/ami.pak> NUT=<v1.0 の ingame/embankment_sample.nut> bash ingame/game.sh`。地面の道路と線路の脇は、別の台本で同じ版の盛土を並べて敷いた。
- 開き直す: `world.save_game` で保存した `.sve` を `SAVE_FILE=` で渡し、`PAK=dist/ami.pak EXTRA_PAKS="dist/compat.tab=compat.tab"` で起動する。
- タグの突き合わせ: タグごとの `addons/ami/src/*.dat` を `git cat-file --batch` で読み、物の名前ごとに上の値を比べる。

## 結果どうしたか

[#1839](https://github.com/128na/simutrans-addon-dev/issues/1839) で、物は直さず説明に書くだけにすると決めた（盛土は景観の物で、撤去して敷き直せば直る）。zip の `ami_readme.txt`（`addons/ami/release/readme.txt` の「前の版からの入れ替え」）と、v1.21 のリリースの説明の下書きに書いた。ベータ版（`ami-beta.2`〜`ami-beta.7`）の盛土は、dat の `waytype`・`system_type`・絵の位置が v1.0 と同じなので同じ扱いにした（ベータ版の pak で敷いて開くことは試していない）。
