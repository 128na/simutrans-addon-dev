# 交差点の轍を車の動線に合わせる（#1522）

## 目的 / 発端

[#1522](https://github.com/128na/simutrans-addon-dev/issues/1522)。交差点と景観交差点の轍が車の動線と合わず、色の舗装の汚れが強かった。案は 3 通りの引き方と 2 通りの舗装の汚れを描いて比べ、十字は直進を中心で薄めて右左折の曲線を重ねる形、T 字は本線を通して枝の曲がりを細い線にする形、車線の跡は分かれる所も同じ濃さ、舗装は弱い汚れに決めた。作りは[道路](../../addons/ami/docs/objects/road.md)と[路面表示](../../addons/ami/docs/objects/marking.md)。

## 指摘の 5 か所（ゲームの画面、OTRPv64、左が前・右が後）

![2 車線の右折レーン (114,327)](2026-12-27_ami-wear-follow-lanes/01_turn_lane_2lane_114_327.png)

![6 車線の右折レーン (14,309)](2026-12-27_ami-wear-follow-lanes/02_right_turn_lane_6lane_14_309.png)

![4 車線の右折レーン (116,308)](2026-12-27_ami-wear-follow-lanes/03_right_turn_lane_4lane_116_308.png)

![左折バイパス (361,400)](2026-12-27_ami-wear-follow-lanes/04_left_turn_bypass_361_400.png)

![6 車線の中央寄りの車線 (11,309)](2026-12-27_ami-wear-follow-lanes/05_inner_lanes_6lane_11_309.png)

## 道路の十字と T 字

![十字（昼）](2026-12-27_ami-wear-follow-lanes/06_road_crossing_day.png)

![T 字（昼）](2026-12-27_ami-wear-follow-lanes/07_road_tee_day.png)

![交差点（等倍）](2026-12-27_ami-wear-follow-lanes/08_road_junction_1x.png)

## 色の舗装、夜、雪

![色の舗装（昼）](2026-12-27_ami-wear-follow-lanes/09_paving_day.png)

![夜](2026-12-27_ami-wear-follow-lanes/10_night.png)

![雪](2026-12-27_ami-wear-follow-lanes/11_snow.png)

## 直さなかった所

- 幹線・高速道路の分岐の絵 1・2 は、前の作りのまま。枝が斜めの直線で、枝の外の車線の跡を延ばすと本線を横切る。
- 道路の十字は、中心が等倍で星の形に見える。高速道路がいちばん目立ち、中心が隣の腕より少し明るい。
- 直線に 1 マスだけ置いた色の舗装は、塗りが広がった分、白線の切れ目が長くなった（絵は十字と共通）。
- 色の舗装の T 字は、白線の脇に細い暗い縁が残る（白線を隠さないすき間）。

## 確かめていないこと

256 の絵は描いていない。右側通行、高架・橋・トンネル・基盤の版の画面、車両を走らせた状態、黄色の中央線を色の舗装の交差点につないだ形は見ていない。夜と雪は代表だけ。
