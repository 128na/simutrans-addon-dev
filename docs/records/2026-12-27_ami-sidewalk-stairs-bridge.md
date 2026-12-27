# 歩道橋（階段）の本番の確かめ（#1596）

`ami_sidewalk_bridge_stairs` を `flat_1024_left_3.sve`（`ingame/sidewalk_stairs_bridge_sample.nut`。`addon_check` の写し）で確かめた。作りは[歩道橋の文書](../../addons/ami/docs/objects/sidewalk-stairs-bridge.md)。

## 建った形

- 地上 → 高架の歩道（東西・南北）。両端を地上へ下ろせる。下の道路は残る
- 両端とも地上の 1 本の歩道橋（下に道路と線路）
- 橋を高架の歩道の端につないだ後、横へ歩道を引いて 2 列のデッキにする
- 長さは両端を含めて 7 マスまで（8 マスは架からない）。`max_length=6`
- 架からない: 1 段の坂のマスから、高架の歩道の横から

## 見た目

| 夏（地上 → 高架の東西・南北、両端とも地上） | 雪と夜 |
|---|---|
| ![夏](2026-12-27_ami-sidewalk-stairs-bridge/summer.png) | ![雪と夜](2026-12-27_ami-sidewalk-stairs-bridge/snow_night.png) |

中間のマスは、高架の歩道に柵を重ねた絵と 1 画素も違わない（シートの比較）。`sheetlib/sidewalk.py` の床と柵を小さい関数に切り出した。歩道・柵の 12 シートを 128 と 256 で直す前後と比べ、差は 0 画素。

## 残っている粗

- 雪の日は、東西の手前の階段が南北より少し暗い
- 雪の床は地上の歩道より青く、岸の境で色が変わる（高架の歩道の雪の色に合わせた）
