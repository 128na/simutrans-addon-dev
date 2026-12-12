# AMI v2 の試し: 全部を地面の高さに置き、斜めの軌間を 1/√2 にする（#517、2026-12-04）

## 背景

[斜めの記録](2026-12-03_ami-v2-diagonal.md)の作り（道床とまくらぎは 1/√2、レールは実寸、高さは pak256 の `rail.md`）では、直線と斜めの境に楔が残り、レールが約 1.7px 食い違いました。利用者の判断で次のように決まりました。

| 判断 | 中身 |
|---|---|
| 227 | 斜めの道床とまくらぎの幅は 1/√2、レールは実寸（237 でレールの部分を取り消し） |
| 234 | 楔の直し方は、路面軌道（tram）と平滑につながることを優先する |
| 235 | 直線は「全部を地面の高さに置く案（案 C）」でよい。斜めとのつなぎ目は道床やレールがうまくつながっていないので調整する |
| 236 | レールを寄せる・帯にする 5 案は採らない。iss のドットで描いたレールに合わせられないか |
| 237 | レールの位置がドットで描いた物（D）に合っていれば、Blender で描いてよい |

## 調べたこと

### iss の作り

`refs/iss/src/way/rail/` と `definitions.json` を読みました。

- `standard_fix.png` は 1 色の 1px の線（レールの頭の光）です。胴とまくらぎは下の `standard_wood.png` にあり、地の色・ノイズ・切り抜きと 1 枚に合成してから dat が引きます。
- 斜めの軌間が直線の 1/√2 です（画素の間隔で読みました）。そのため、直線のレールがタイルの辺を横切る点を、斜めのレールも通ります。

### 試した案（どれも画像の上の合成）

| 案 | 結果 | 見本 |
|---|---|---|
| 高さを変える（A 全体を +0.6m、B レールを +0.2m、C 全部を地面） | A・B は路面軌道との継ぎ目に段（計算で約 3.6px・約 1.2px）。C は段が無く楔が消える | [継ぎ目](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/tram_joint.png?raw=true)・[境](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/wedge_options_c.png?raw=true) |
| 斜めのレールを端だけ寄せる | 斜めの絵は向きごとに 1 枚で、境の側だけを替えられないので、斜めの並びがタイルごとに波打つ | [境](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/joint_fix_bounds.png?raw=true)・[斜め](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/joint_fix_diagonal.png?raw=true) |
| 後処理でドットのレールを重ねる（D は斜め 1/√2、E は実寸） | D は 8 通りで 2 本が続く。E は段が残る | [境](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/joint_dot_bounds.png?raw=true)・[斜め](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/joint_dot_diagonal.png?raw=true)・[曲がり](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/joint_dot_curve_x4.png?raw=true) |

路面軌道の v2 の絵はまだ無いので、継ぎ目の見本は `road.md` の寸法で作った仮の絵です。これらの試しのスクリプトはリポジトリに入れていません。

## 決まった作り

- 道床・まくらぎ・レールを地面の高さに薄く置きます（値は `addons/ami/v2lab/common.py`）。
- 斜めは道床・まくらぎ・軌間を 1/√2 にします（軌間は約 1.06m）。
- レールは Blender の平らな帯です。経路の中心線からの線（頭）と、画面で 1px 下（縦寄りの線は右。側面）の 2 本で、帯の幅は画面で 1px です（`shape.py` の `rails`・`common.py` の `rail_pixel_shift`）。
- レールは細い部品の層だけで描きます。全部の層にも描くと、覆いが半分に満たない隣の画素へ色がにじむためです（`render_tile.py`）。

## 確かめたこと

- レールの画素（`post.py` の `check_rails`。中心線の通る画素とその 1px 下か右を「決めた位置」にする）:
  - 直線 2 つと斜め 4 つは、決めた位置が全部出て、外に出た画素は 0 です。
  - 曲がりは、出なかった画素が 1 セルで 2〜4、外に出た画素が 0〜8 で、どれも 1px 以内です。
  - 行き止まりは車止めが同じ層なので、比べていません。
- 後処理のドットの見本 D と「決めた位置」の差は、直線と斜めと `c_se`・`c_nw` で 0、`c_sw` で 4、`c_ne` で 3 画素です。直線と斜めは Blender のレールも決めた位置と全部同じなので D と同じ画素で、曲がりは上の数だけずれます。D を作ったスクリプトはリポジトリに入れていません（[境](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/pr25_bounds_x4.png?raw=true)・[曲がり](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/pr25_curves_x4.png?raw=true)）。
- 画素の色は D と違い、2px ずつの階段の線では頭と側面の色が混ざります。
- 道床の上面で透ける画素は、並び 11 通りで 0 です。
- 寸法の測り（`loop.py --flat`）は、道床の上面の端 1.85m、底の端 2.42m、まくらぎの端 1.22m（−0.98px）です。まくらぎの端は[直線の記録](2026-12-03_ami-v2-straight-tile.md)では 1.44m でした。まくらぎの長さの定数は変えていないので、高さを変えて画素の位相がずれたためと推測していますが、確かめていません。
- ゲーム（`loop.py --game`、OTRP v64、`pak256poc`、温暖、等倍）で敷いて撮りました（[等倍](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/pr25_game.png?raw=true)・[境を 4 倍](https://github.com/128na/simutrans-addon-dev/blob/34189c815a548b84114c929b4c187e78d5a67062/addons/ami/v2lab/docs/pr25_game_x4.png?raw=true)）。`ami_rail_ballast missing` は、今の AMI の 256 の pak を作っていないためです。

## pak256 の `rail.md` との違い

| 所 | `rail.md` | v2lab |
|---|---|---|
| まくらぎの上面・道床の上面・道床の底の高さ | −0.2・−0.25・−0.6m | −0.006・−0.012・−0.02m（ほぼ地面） |
| レールの幅 | 0.1m（中心から 0.70〜0.80） | 帯 1 本が約 0.15〜0.29m（画面で 1px）を、頭と側面の 2 本 |
| レールの高さ方向 | 本文にあるのは頭の高さ 0（胴の作りは断面の図で、ここでは確かめていない） | 地面の高さの平らな帯 |
| 斜めの軌間と幅 | 1/√2 に縮めない | 道床・まくらぎ・軌間を 1/√2（軌間 約 1.06m） |

レールの頭の高さ（地面）と、直線の軌間 1.5 は同じです。

## 描画位置との照らし合わせ

利用者のメモ（描画位置。128 の PNG の画素の話）を受けて、既存の絵のレールの位置を読みました（値と絵は [way の作り](../reference/way-addon.md)）。

- pak128 のトラム軌道のレールの真ん中は、地面の中心線の上です。v2 のレール（高さ 0）の 2 本の真ん中も地面の中心線なので、高さは合います（v2 の画素は、中心線から −4〜−2 と +3〜+5 の行で、256 の 2px 幅の階段です）。
- 軌間は合いません。pak128 の絵はレールの間が 6px（256 に直すと約 12px、約 2.5m）で、v2 は `rail.md` の 1.5m（約 7px）です。pak256 の `road.md` の路面軌道（軌間 1.5）となら合う寸法です。
- ゲームで路面軌道と並べてはいません。

## 推測・未確認事項

- 車両は置いていません。斜めでは車輪がレールより片側約 0.22m 外に出る計算です。
- 降雪、坂、分岐と十字、踏切、路面軌道との継ぎ目は確かめていません。
- 今の材質の色では、等倍のレールは薄く見えます。材質は人が `look.blend` で触る所なので、変えていません。
- レールの幅を変える環境変数 `V2_RAIL_WIDEN` は、位置と幅が画素で決まるので無くしました。
- #495・#517 の前の記録の寸法の表と見本の画像は、変える前の形の物です。
