# AMI v1.0 を配る準備

> 由来: [#480](https://github.com/128na/simutrans-addon-dev/issues/480)（v1 の管理）・[前の版の記録](2026-12-02_ami-beta7-release.md)

## 目的 / 発端

v1（一旦の完成）を、プレリリースでない正式版として配る（タグ `ami-v1.0`。2026-12-03、ユーザーの決定「この形で準備する」）。公開の前に、ユーザーが下書きを確かめる。配るのは pak128 の zip だけで、256 の zip は出さない。旧描画位置の zip は beta.7 と同じく別に出す。

## 分かったこと（事実）

### beta.7 からの変更

洗い出しは、タグ `ami-beta.7` と main（0297219a）の `addons/ami/src/` の dat・PNG の差分（`ex_donors.dat` を除く）と、2026-12-02 以降にマージした PR の一覧で行った。

- 物の数（dat の `obj`・`name` の組）は 291 → 310。名前が消えた物・変わった物は無い
- 増えた物 19:
  - 木まくらぎの線路 11（`ami_rail_wood`、基盤 4 版、高架 4 版、橋、トンネル。#490）
  - FFU の線路とトンネル 2（`ami_rail_ffu`・`ami_rail_ffu_tunnel`。#488）
  - 地下の道路とトンネル 4（`ami_road_general_under`・`ami_road_expressway_under` と `_tunnel`。#493）
  - 石畳の路面軌道 1（`ami_tram_stone`。#489）
  - 中央分離帯つきの壁 1（`ami_wall_road_back_divider`。#509）
- 値の変更:
  - `ami_tram` の最高速度 60 → 80（#489）
  - 費用と維持費の引き下げ 15（#516。費用／維持費、1/100 cr）。#516 は 16 物を変えたが、`ami_rail_wood_bridge` は beta.7 に無い

| 物 | beta.7 | v1.0 | zip |
|---|---|---|---|
| `ami_rail_ballast_bridge` | 60000／1200 | 30000／600 | 本体 |
| `ami_rail_concrete_bridge` | 120000／2400 | 60000／1200 | 本体 |
| `ami_rail_ladder_bridge` | 140000／2800 | 70000／1400 | 本体 |
| `ami_rail_slab_bridge` | 160000／3200 | 80000／1600 | 本体 |
| 上の 4 つの `_old_bridge` | 同上 | 同上 | 旧描画位置 |
| `ami_road_local_bridge` | 20000／400 | 10000／200 | 本体 |
| `ami_road_general_bridge` | 32000／800 | 16000／400 | 本体 |
| `ami_road_trunk_bridge` | 56000／1400 | 28000／700 | 本体 |
| `ami_road_expressway_bridge` | 80000／2000 | 40000／1000 | 本体 |
| `ami_narrow_wood` | 10000／200 | 8000／160 | 本体 |
| `ami_narrow_ballast` | 15000／300 | 10000／200 | 本体 |
| `ami_narrow_ballast_tunnel` | 60000／1200 | 40000／800 | 本体 |

- 値以外のふるまい: 車庫 7 種は建てた直後の工事中の絵が出ない（`noconstruction=1`。#481）
- 絵の変更（今ある物）: チューブ式リニアのチューブを半透明に（#449）、ラウンドアバウトの腕の形と降雪の縁（#452・#457）、踏切の停止線（#471）、車庫の戸口の床（#504）、道路の車庫の手前の下の縁（#511）。`ami_tram.png` はアイコン・カーソルの速度の数字（#489）
- 敷き方の変更: 壁のある 4 車線の輪の北東の角に `ami_wall_road_back_divider` を使う（#509。配る readme には載っていない）

### 保存データへの影響（本体のソースの読み。ゲームでは未確認）

OTRP の fork（`128na/simutrans`）を読んだ。本家 125.0.1 のソースは読んでいない。

- 名前の削除・変更は無い
- beta.7 で敷いた `ami_tram` は、保存データに入っている最高速度（60 km/h）のまま読まれる（`weg_t::rdwr` が速度を読み、`schiene_t::rdwr` が戻す。`boden/wege/weg.cc`・`schiene.cc`）。80 km/h にするには敷き直す
- 値下げした物の維持費は、読み込むと新しい値で数え直される（way は `weg_t::finish_rd`、橋は `bruecke_t::finish_rd`）。トンネルは確かめていない

### 配る readme の直し

- `release/readme.txt`: 「まだベータ版です。」を消し、[v1 の既知の見た目と制限](../../addons/ami/docs/v1-known-limitations.md) への案内を足した
- `release/readme_old.txt`: 「まだベータ版です。」を消した

pak の中身（dat・画像）は変えていない。

### 組み立てと読み込み（マージ前の確かめ）

このブランチ（main の 0297219a と pak の中身が同じ）で `build.py` の後に次を流した。

- `release.py --version v1.0 --paks ami_rail ami_road ami_tram ami_extra ami_monorail ami_canal ami_scenery ami_maglev ami_narrow --extract`
- `release.py --version v1.0-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail --extract`

展開した pak を `ingame/beta_check.sh` に渡した（2026-12-03、`addon_check` の写し、`sim-WinGDI64-OTRPv64.exe`、`flat_512_left_v64.sve` を `-load`）。

- 本体の 9 本（MCP ポート 47340。zip の訳 2 つも入れた）: `ok 254 items`、AMI の物の警告・エラーなし
- 旧描画位置（ポート 47341）: `ok 56 items`、警告・エラーなし

## 推測・未確認事項

- beta.7 の保存データを v1.0 で開いた確認はしていない。名前の削除・変更が無いので、読める見込み
- 本家 125.0.1 は、#516 の値の確定の後にユーザーが「動作OK」と確かめた（[ACCEPTANCE.md](../../addons/ami/ACCEPTANCE.md) の 6-4）。旧描画位置の pak はこの確認の手順に入れていない（`readme_old.txt` の「動作確認」の 125.0.1 の行は、ベータの版から変えていない）
- readme の「OTRP v63.3 以降」は変えていない。今回読み込んだのは v64 だけ
- [ADR 0009](../adr/0009-ami-beta-renames-without-readme-notice.md) は、正式版で `compat.tab` にまとめるとしているが、v1.0 には入れていない（入れるかは未決。ユーザーに確かめる）
- サムネイル（`docs/thumbnail/thumbnail.png`）は 2026-11-21 の絵のまま

## 結果どうしたか

- 配る readme と、README の先頭の注記・「配る形」を v1 に直した
- zip を作り直す・Release の下書きを作るのは、この変更のマージの後。公開はユーザーが下書きを確かめてから
