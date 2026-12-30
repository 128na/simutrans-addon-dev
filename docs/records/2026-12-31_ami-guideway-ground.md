# 新交通の地上の軌道・橋・トンネル（#1954）の記録

2026-12-31。決めたことは [ADR 0068](../adr/0068-ami-guideway-ground-bridge-tunnel.md)、作りは [guideway.md](../../addons/ami/docs/objects/guideway.md)、画像は [scene.png](../../addons/ami/docs/1954_guideway/scene.png)。

## check_flat.py の値（夏 / 雪。夏が 0.30 を超えると落ちる）

| シート | 値 |
|---|---|
| `ami_guideway_ground` | 0.0003 / 0.0910 |
| `ami_guideway_bridge` | 0.0233 / 0.0942 |
| `ami_guideway_tunnel` | 0.0150 / 0.0169 |

精細化のラウンドは回していない（材質は今ある橋と坑口の物。進捗管理の指示）。

## ゲームで確かめたこと（OTRP v64、flat_1024_left_3）

- 配置は `addons/ami/ingame/guideway_ground_sample.nut`。高架と 2 段の台地の接続、曲がり、斜め、坂、行き止まり、川と道路の上の橋、南北の橋、坑口、雪、夜、車両が左の走行路を走ること
- 橋と坑口の車両オフセット量は、Ctrl で開く道具の窓（`gui.click` の Ctrl）で入れて架けると、橋の坂と始まり・両側の坑口の升にも入る
- 高架の坂の下の端で轍が途切れていたのは、走行路の長い面が轍より高くなっていたため。`blender/guideway.py` の坂の高さを直線 1 本にして直した

## 残っていること

- 高架の坂（特に 2 段の、南と東が上の向き）で、手前の手すりと案内軌条の間が 2 本目の通路のように見える。地上と橋の坂は手すりを下げて直したが、高架は変えていない（進捗管理に報告し、起票は任せた）
