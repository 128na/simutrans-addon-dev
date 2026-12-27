# 20・30 km/h の道のざらつき（#1599）

舗装の里道と土の道の路面に、土と砂利の粒を足した。地面の座標のむらは 1px に満たない所がならされるので、画面の画素の格子に粒と小石を足す。決まりは [`addons/ami/docs/objects/road.md`](../../addons/ami/docs/objects/road.md)。

## 案と選択

弱め・中・強めの 3 案を描いた（左上が今の版）。舗装の里道は中、土の道は中と強めの間を選んだ。

![土の道の案](2026-12-27_ami-narrow-road-grain/options_dirt_2x.png)
![舗装の里道の案](2026-12-27_ami-narrow-road-grain/options_paved_2x.png)

舗装の里道は、長い直線でマスごとに並んで見えた大きなむら（暗い染み）を半分に弱めた。

## 変わる絵

変えたのは `tools/blender/sheetlib/narrow_road.py` だけで、描き直したのは道 2 枚と踏切 4 枚。雪の段は画素まで同じ。256 の道のシートは無い。

## ゲームでの前後（左が main、右がこの変更）

![直線・曲がり・T字・十字・斜め](2026-12-27_ami-narrow-road-grain/a_summer.png)
![車が通る（2 倍）](2026-12-27_ami-narrow-road-grain/e_car_x2.png)
![坂（2 倍）](2026-12-27_ami-narrow-road-grain/b_slope_x2.png)
![40 km/h の道との境（2 倍）](2026-12-27_ami-narrow-road-grain/c_boundary_x2.png)
![踏切](2026-12-27_ami-narrow-road-grain/d_crossing.png)
![雪](2026-12-27_ami-narrow-road-grain/a_snow.png)
![夜](2026-12-27_ami-narrow-road-grain/a_night.png)

## 気づいた点

- 土の道の長い直線では、手前の縁の明るい斑がタイルごとに並ぶ（この変更の前からある）。
- 40 km/h の道との境で、里道の路肩がタイルの辺でまっすぐ切れる（この変更の前から同じ）。
