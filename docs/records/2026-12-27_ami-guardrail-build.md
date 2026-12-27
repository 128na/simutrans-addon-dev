# 山道のガードレールと落石防護柵の本番

## 目的 / 発端

[#1511](https://github.com/128na/simutrans-addon-dev/issues/1511)（v1.18 の管理は [#1548](https://github.com/128na/simutrans-addon-dev/issues/1548)）。見本は[山道のガードレールと落石よけの見本](2026-12-26_ami-guardrail-ideas.md)。道路の way-object 9 個を手元の本番の設定で描いた。

## 見本から変えた寸法

- 画面で横向きの斜めは、柵をマスの境の列で切り、隣のマスの支柱の影も描く（境の下の 1px の暗い点を消す）
- 縦向きの斜めの板は、切れない太さにした
- 円弧の外側の板を最大 0.10 厚くした
- 奥の横向きの板の後ろの支柱は、高さを 0.86 から 0.76 にした
- 行き止まりは道を塞がず、端の支柱で止める（道路の壁は塞ぐ）
- T 字の角の支柱は、奥の版と手前の版の両方に立てる
- 落石防護柵の手前の版は、基礎の裾を pak128 の 1px 下げる（線路の壁と同じ 1px で、道路の壁の 2px〔[#1287](https://github.com/128na/simutrans-addon-dev/issues/1287)〕より浅い。下げないと路面の縁が黒い線で出る）。`checks/check_wall_foot.py` はこの 9 個の裾も見る

## ゲームで確かめた物

OTRPv64 で `addons/ami/ingame/mountain_guard_sample.nut` を敷いて撮った（2026-12-27）。昼・雪・夜・雪の夜。車は 20 編成を走らせ、手前の柵が車体に重なり、奥の柵が車体の後ろに来ることを見た。道路の電柱は同じマスに置けなかった。

- [昼（直線・つづら折り・T 字・坂の上の十字）](2026-12-27_ami-guardrail-build/day.png)
- [雪と雪の夜](2026-12-27_ami-guardrail-build/snow-night.png)
- [車両](2026-12-27_ami-guardrail-build/vehicle.png)
- [石垣の段の縁と、盛土に挟まれた道路の高架（昼と雪）](2026-12-27_ami-guardrail-build/stone-wall-embankment.png)。浮きや隠れは無かった。雪の盛土の上では、落石防護柵のロープが薄く、支柱で柵と読める

雪の地面の 3/4・1/2 の縮小は `tools/zoom_preview.py` で下見した。ガードレールは白い線と橙の反射材で読める。落石防護柵は 1/2 でロープが市松状になるが、柵とは分かる。反射材は光る色ではないので、夜は暗くなる。
