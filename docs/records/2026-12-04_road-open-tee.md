# 作業ログ: 十字と同じ見た目の道路の T 字（#525）

## 目的 / 発端

pak256 の道路は、T 字を十字と同じ見た目（どの方向にも行ける見た目）にする。pak256 の側は AMI の `_road_sheet` の本文を書き換えて作っていたので、描き分けのキーにした（[#525 のコメント](https://github.com/128na/simutrans-addon-dev/issues/525#issuecomment-7409116129)）。

## 分かったこと（事実）

2026-12-04、OTRP v64、`flat_512_left_v64`。pakset は `pak256poc`（pak128 の 2 倍の拡大）の写しに試しの道路を足した物。

- キーは `tools/README.md` の `open_tee`。白線の形は pak256 の書き換えと同じにした（枝の無い側の実線、2 つの角の路側線、3 本の腕の口までの中央線と車線の線）。
- 試しの指定: 手本 `ami_road_trunk` に `center="double"`・`lane_line`・`paved_edge`・`road_curb`・`switch_diag=false`・`ex_switches=false`・`open_tee`。寸法は[片側 2 車線の道路の記録](2026-12-04_road-two-lanes.md)の街の道路と同じ。

画像（等倍。`_x4` は最近傍の 4 倍）:

| 場面 | 画像 |
|---|---|
| 温帯・枝が南 | [temperate_teeS](2026-12-04_road-open-tee-screens/temperate_teeS.png) |
| 温帯・枝が北 | [temperate_teeN](2026-12-04_road-open-tee-screens/temperate_teeN.png) |
| 温帯・枝が東 | [temperate_teeE](2026-12-04_road-open-tee-screens/temperate_teeE.png) |
| 温帯・枝が西 | [temperate_teeW](2026-12-04_road-open-tee-screens/temperate_teeW.png) |
| 温帯・十字（比べる元） | [temperate_cross](2026-12-04_road-open-tee-screens/temperate_cross.png) |
| 降雪・T 字 | [snow_teeS](2026-12-04_road-open-tee-screens/snow_teeS.png) |
| 降雪・十字 | [snow_cross](2026-12-04_road-open-tee-screens/snow_cross.png) |
| 4 倍: T 字の交差点 | [zoom_tee](2026-12-04_road-open-tee-screens/zoom_tee_x4.png) |

## 推測・未確認事項

- キーの無い今の物の出力が変わらないことは、2026-12-06 に AMI の全対象（#538 を取り込んだ main と、その上にこの変更を足した物）を 128 と 256 で前後に描き比べて確かめた: `src`・`src256` はバイト（128 は 912 ファイル、256 は前 912 に試しの PNG 2 枚が後に増えただけ）、`work`・`work256` の PNG は画素（各 44769）で、違いは 0。blender-poc の 28 シートも差分なし（#538 を取り込む前）。その後に main へ入った #535（跨座式の桁の影。`_track_sheet` だけ）は道路を通らないので、比べ直していない。
- 車は走らせていない。坂の上の分かれ道、高架・橋・トンネル、壁のある版は見ていない。
- pak256 の道具（`tools/ami_way.py`）からの呼び出しは流していない。

## 結果どうしたか

#525 の PR。見た目の判断はユーザー（`check:user`）。
