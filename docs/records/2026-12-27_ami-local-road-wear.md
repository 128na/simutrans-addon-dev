# 40 km/h の生活道路の走行跡（#1598）

それまで生活道路は、T字・Y字の分岐の絵の枝の曲がりにしか走行跡が無かった。一般道路と同じ位置・形で描き、明るくする量だけ一般道路の 6 割にした（車線の地を残りの 4 割明るくして、画面の平均は一般道路とそろえる）。決まりは [`addons/ami/docs/objects/road.md`](../../addons/ami/docs/objects/road.md)。

## 案と選択

4 割・6 割・8 割の 3 案を描いて、6 割を選んだ。

![案の比較](2026-12-27_ami-local-road-wear/options_1x.png)

## 変わる絵

128 の全 567 対象を描き直して main と比べ、変わったのは生活道路の 8 対象（道路・地上の基盤・高架・橋・トンネル・踏切 3 種）だった。細い田舎道は生活道路のシートの持ち分だけを使うので変わらない。256 の生活道路のシートも描き直した。

## ゲームでの前後（夏・雪・夜。左が main、右がこの変更）

![直線・曲がり・斜め・T字・十字](2026-12-27_ami-local-road-wear/a_summer.png)
![雪](2026-12-27_ami-local-road-wear/a_snow.png)
![夜](2026-12-27_ami-local-road-wear/a_night.png)

点線の無い T字（固定の道具で敷いた形）と直線の境。等倍でも明るさの段は見えない。

![T字の境（4 倍）](2026-12-27_ami-local-road-wear/t_junction_x4.png)

幹線道路・一般道路との境:

![幹線・一般道路との境](2026-12-27_ami-local-road-wear/e_trunk_general.png)

舗装の里道・土の道との境（跡の写り込みは無い）:

![里道との境（4 倍）](2026-12-27_ami-local-road-wear/narrow_paved_x4.png)
![土の道との境（4 倍）](2026-12-27_ami-local-road-wear/narrow_dirt_x4.png)

傷んだ路面の重ね絵・踏切・トンネルの口・高架:

![傷んだ路面（4 倍）](2026-12-27_ami-local-road-wear/worn_x4.png)
![踏切（4 倍）](2026-12-27_ami-local-road-wear/crossing_x4.png)
![坑口（4 倍）](2026-12-27_ami-local-road-wear/portal_x4.png)
![高架](2026-12-27_ami-local-road-wear/elevated.png)

## 気づいた点

- 直角の曲がりは、跡が丸く曲がり、白線は直角のままなので、外の角に跡の無い三角が残る（車が通らない所なのでそのまま）。
- 傷んだ路面の重ね絵は一般道路向けの絵なので、生活道路に重ねると灰色の中央線が出る（この変更の前から同じ）。
- 描き直しの途中で、架線の 5 枚（`ami_wall_rail_twin_catenary_*`・`old_twin_catenary_*`・`truss_catenary`）が main の描画コードで描いても、コミット済みの絵と違うことが分かった（この変更とは無関係。この変更には含めない）。
