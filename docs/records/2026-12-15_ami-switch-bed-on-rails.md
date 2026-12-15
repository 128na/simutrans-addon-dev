# 調査/作業ログ: T字・十字で、線路の無い向きの分岐の道床を無くす（AMI #676）

## 目的 / 発端

ユーザー（2026-12-15）:「T字、十字で線路のない向きの分岐の道床をなくす」。対象は `addons/ami` の線路系の way の、分岐の絵 1・2（OTRP の switch 画像。`image[nse1]`〜`image[nsew2]`）と、Y字分岐・三方分岐の ex 画像（26〜35）。pak256 の判断 395「消す。AMI で直して取り込む」（[128-bit-net/pak256#558](https://github.com/128-bit-net/pak256/issues/558) が版上げの受け皿）。

## 分かったこと（事実）

- 原因: `tools/blender/sheetlib/sheetlib.py` の `track_sheet` は、分岐の絵のセルを「走行面（`rail` の基準面）だけ分岐の経路で、道床・側壁・基盤は元の T字・十字の全経路で」作っていた。道床は T字・十字の全面に残り、線路の無い向きにも見えた。
- 手本: pak128 標準の `rail_100_tracks`（`../refs/pak128/infrastructure/rail_tracks/rail_100_tracks.dat` の `NSE1`〜`NSEW2`）も、分岐の絵は T字・十字の全面に道床が残る。手本には無い、AMI 独自の変更。
- 試作 1（道床を走行面の経路の凸包にする）は、ユーザーが「道床が残ったままに見える」として却下した（判断 441）。経路の間の三角形の面が残るため。
- 試作 2（道床を走行面の経路（直線 + 斜め）の肩の幅だけに敷く。経路の間のすき間も埋めない）を、ユーザーが「この方向で進める」と承認した（判断 443）。nsw の絵 2 の端の縦の壁面（道床の端面）と、十字の絵 1 の中心の細い菱形は許容。架線の線は全部の経路に残す（草の上に線が張る所ができる。ユーザーの決定）。
- 直し方: 分岐の絵のセル（`rails` を持つジョブ）で、`bed_fills` に名前のある `body` の部品（在来線・コンクリート・ラダー・木・FFU・narrow は `ballast`、スラブは `slab_bed`）を、全経路でなく走行面の経路で作り、`bed_fills` の凸包の埋めも止める（`build(..., fill=False)`）。側壁・基盤・架線は今のまま。
- 変わるシート（128 の全対象 291 枚を描き直して、`origin/main` のコミット済みの PNG と画素で比べた）: 線路系 82 枚の列 10〜14（分岐の絵 1・2 の行 2・3・6・7 と ex の行 0・1・4・5。各 36 セル）と narrow（`ami_narrow_ballast`・`ami_narrow_wood`。ex は無く各 20 セル）。その列以外のセルの差は 0。tram・モノレール・リニア・道路・pier・運河・踏切・景観のシートは変わらない（道床の部品が `bed_fills` に無いか、分岐の絵が別の作り）。
- 壁のシート `ami_wall_rail_*` の 8 枚は、この変更と関係なく、`origin/main` のコードで描いても同じ差（3009 画素）が出る（コミット済みの PNG が古い。[#324](https://github.com/128na/simutrans-addon-dev/issues/324) と同じ種類）。この変更には入れていない。
- ゲームでの確認（OTRP v64、`flat_1024_left_3.sve`、`ingame/switch_bed_sample.nut`・`ex_sample.nut`、等倍 zoom 3 の同じ位置の切り抜きを 2 倍に拡大。固定の道具の値 1・2 で絵を固定）: 下の画像。上段が前（`origin/main` の pak）、下段が後。

| 対象 | 温暖 | 降雪 |
|---|---|---|
| 在来線 分岐の絵 | [画像](2026-12-15_ami-switch-bed-on-rails/sw-ballast-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/sw-ballast-snow.png) |
| スラブ | [画像](2026-12-15_ami-switch-bed-on-rails/sw-slab-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/sw-slab-snow.png) |
| ラダー | [画像](2026-12-15_ami-switch-bed-on-rails/sw-ladder-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/sw-ladder-snow.png) |
| narrow | [画像](2026-12-15_ami-switch-bed-on-rails/sw-narrow-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/sw-narrow-snow.png) |
| 基盤 + 架線つきの壁 | [画像](2026-12-15_ami-switch-bed-on-rails/sw-base-wall-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/sw-base-wall-snow.png) |
| 高架 | [画像](2026-12-15_ami-switch-bed-on-rails/sw-elev-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/sw-elev-snow.png) |
| 高架 + 架線つきの壁 | [画像](2026-12-15_ami-switch-bed-on-rails/sw-elev-wall-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/sw-elev-wall-snow.png) |
| ex（在来線） | [画像](2026-12-15_ami-switch-bed-on-rails/ex-ballast-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/ex-ballast-snow.png) |
| ex（スラブ） | [画像](2026-12-15_ami-switch-bed-on-rails/ex-slab-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/ex-slab-snow.png) |
| ex（基盤 + 壁） | [画像](2026-12-15_ami-switch-bed-on-rails/ex-base-wall-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/ex-base-wall-snow.png) |
| ex（高架） | [画像](2026-12-15_ami-switch-bed-on-rails/ex-elev-temperate.png) | [画像](2026-12-15_ami-switch-bed-on-rails/ex-elev-snow.png) |

- pak256 への影響: pak256 は `tools/ami_way.py` が `infra/ami.env` の `AMI_COMMIT` を clone して、`ami_way_blender.py` が `R.TRACK_PROFILES[base]` で `R.track_sheet` を呼ぶ。`way.json` の `base` のうち、`pak256_rail`（`ami_rail_ballast`）と `pak256_rail_elev`（`ami_rail_ballast_elev_single`）の分岐の絵 1・2 が変わる（pak256 は `ex_switches=False` なので ex は無い）。`ami_rail_ballast_bridge`・`_tunnel`・`ami_tram`・`ami_monorail_straddle*`・`ami_road_trunk` はシートが変わらず影響なし。pak256 の `ami_way_trim.py`（曲がり・T字・十字の角の道床のはみ出しを消す）が分岐の絵のセルにも掛かるかは未確認（pak256 の版上げのときに確かめる）。

## 推測・未確認事項

- 画像のラベル `val1`・`val2` は、固定の道具（`tool_set_switch_image`）に渡した値 1・2。値と `image[..1]`・`image[..2]` の対応は、十字では値 1 が `nsew2`（way-addon.md の 9.2）。T字は逆になる可能性があり、確かめていない（前後の比べには影響しない）。
- blender-poc（`addons/blender-poc/blender/render.py`）は同じ `track_sheet` を使うが、この変更では描き直していない。次に描き直すと、分岐の絵の道床が同じように変わる（README の記述も、そのとき直す）。

- 路面軌道・モノレール・リニアに「線路の無い向きの道床」があるかは、AMI の絵では変わらなかったので見ていない（ユーザーの決定で対象外）。
- 256 は AMI の PR では比べない（判断 333）。

## 結果どうしたか

`tools/blender/sheetlib/sheetlib.py` の直しと、描き直した線路系のシート、`docs/reference/way-addon.md`（9.3）・`addons/ami/docs/objects/rail.md` の更新、見本の道具（`ingame/switch_bed_sample.nut`・`switch_bed_capture.sh`）を入れた。PR は AMI #676 の PR。
