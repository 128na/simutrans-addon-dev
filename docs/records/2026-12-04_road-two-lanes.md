# 作業ログ: pak256 の規格の片側 2 車線の道路の形（#525）

## 目的 / 発端

pak256 の道路の規格（片側 2 車線・車線の境の破線・中央の実線 2 本・縁石・舗装の端をタイルの内側に）は、寸法の設定（#496）の値を替えるだけでは描けなかった。描き分けのキーを足し、pak256 の道具（`tools/ami_way_blender.py`）と同じ呼び方で 256 の試しの道路を描いて、ゲームで撮った。

## 分かったこと（事実）

2026-12-04、OTRP v64、`flat_512_left_v64`（左側通行）。pakset は `pak256poc`（pak128 の 2 倍の拡大）の写しに試しの道路 2 種を足した物。車は pak128 の街の車の 2 倍で、pak256 の車両ではない。

- キーと寸法は `tools/README.md` の「片側 2 車線の道路の形」。
- 試しの指定（街の道路）: 手本 `ami_road_trunk`、`center="double"`・`lane_line`・`paved_edge`・`road_curb`・`switch_diag=false`・`ex_switches=false`。寸法は `road.edge_line` 6.75、`road.line_w` 0.15、`road.paved_half` 9.0、`road.wear_in` 4.1、`road.wear_out` 5.8、`road.oil` 4.95。街どうしの道路は `road_curb` 無し・`road.paved_half` 8.8。
- 中央の実線 2 本は、規格の値（±0.15m・幅 0.15m）では 1 本の太い線に見える。
- 舗装の端を内側にすると、歩道の付いた道路では舗装の外に本体の歩道の地面が出る。
- 雪の絵は、路面の板を舗装の端で切ると手前の縁に暗い 1 画素の線が出た。雪の絵だけ路面の板を内で切って直した。

画像（等倍。`_x4` は最近傍の 4 倍）:

| 場面 | 画像 |
|---|---|
| 温帯・街の道路・車と T 字と十字 | [temp_city_cars](2026-12-04_road-two-lanes-screens/temp_city_cars.png) |
| 温帯・街どうしの道路・十字 | [temp_inter_cross](2026-12-04_road-two-lanes-screens/temp_inter_cross.png) |
| 温帯・街の道路・斜め | [temp_city_diag](2026-12-04_road-two-lanes-screens/temp_city_diag.png) |
| 降雪・街の道路・十字 | [snow_city_cross](2026-12-04_road-two-lanes-screens/snow_city_cross.png) |
| 降雪・街どうしの道路・T 字 | [snow_inter_tee](2026-12-04_road-two-lanes-screens/snow_inter_tee.png) |
| 4 倍: 車線の線と車 | [zoom_lines_cars](2026-12-04_road-two-lanes-screens/zoom_lines_cars_x4.png) |
| 4 倍: 交差点 | [zoom_crossing](2026-12-04_road-two-lanes-screens/zoom_crossing_x4.png) |
| 4 倍: 直線と斜めの継ぎ目 | [zoom_diag_join](2026-12-04_road-two-lanes-screens/zoom_diag_join_x4.png) |
| 4 倍: 雪の端 | [zoom_snow_edge](2026-12-04_road-two-lanes-screens/zoom_snow_edge_x4.png) |

坂（温帯・街の道路。東西にまっすぐ高台を越える）。1 段・2 段とも線がつながって見える。

| 段 | 画像 |
|---|---|
| 1 段 | [temp_city_slope1](2026-12-04_road-two-lanes-screens/temp_city_slope1.png) |
| 2 段 | [temp_city_slope2](2026-12-04_road-two-lanes-screens/temp_city_slope2.png) |

## 推測・未確認事項

- 雪の坂の絵と南北の坂は、ゲームでは撮っていない（降雪側に作った高台は地面が草になった）。
- 曲がり・分かれ道の形は pak256 の規格で未定。分かれ道は今の白線の作り（角の円弧・開いた十字）に車線の境の破線を足した形になる。
- トンネル・橋・高架・路面軌道・架線・踏切はこの変更の対象外。

## 結果どうしたか

#525 の PR。見た目の判断はユーザー（`check:user`）。
