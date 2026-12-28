# 歩行者の吊り橋の作り（#1514）

木の主塔の歩行者の吊り橋。`obj=bridge`、waytype は歩道と同じ船（`water`）。名前は `ami_sidewalk_bridge_suspension`。費用は 1 マス 40 cr（維持費 0.80）、登場は 1900 年。長さは両端を含めて 7 マスまで（`max_length=6`）。値は `blender/ami_dat.py` の `SUSPENSION_BRIDGE_VALUES`。案の経緯は[温泉街の橋の案の記録](../../../../docs/records/2026-12-26_ami-onsen-bridges-ideas.md)、本番の確かめは[吊り橋の記録](../../../../docs/records/2026-12-27_ami-suspension-bridge.md)。

## 架かる所

- 南北か東西に、まっすぐ
- 両端が坂のマス（1 段・2 段）か、床より低い平地のとき主塔が付く。平らな土地では両端が上りになる
- 垂直の崖どうしは、普通に架けると主塔の無い板の橋になる（中間の絵が地面の高さに出る）。Ctrl で床を 2 段上げると主塔が付く。片側だけの崖は、その側に主塔が付かない
- 8 マス以上・斜め・深さ 1 段の谷で下に道路や線路や水路がある所には架からない

## 本体の扱い

- 水の橋は、道の自動敷設や公共事業の道具で勝手に選ばれない。橋を自動で選ぶ処理（`bridge_builder_t::find_bridge`）を道の敷設で呼ぶのは道路と線路だけで（ほかは保存データの橋の pak が無いときの代わり探し）、水の道の自動敷設の橋は本体で無効（`bauer/wegbauer.cc` の `AUTOMATIC_BRIDGES`。OTRP-KUTAv6 を 2026-12-27 に確かめた）
- 歩行者は道路の waytype の道だけを歩くので、この橋の上には出ない（`vehicle/pedestrian.cc`）

## 絵の作り

- 形・色は `blender/suspension_bridge.py`。dat は `blender/ami_dat.py` の `suspension_bridge_dat_text`
- 木と橋台の笠石の違いは `wa_materials.coat` で付ける（#1750）
- シートは 4 行（夏の奥・夏の手前・雪の奥・雪の手前）。列 0・1 の行 0 がアイコンとカーソル。中間の奥の絵のキーは 2 つ（`image`・`image2`。#1729 からは同じ絵）
- 北・西の端の絵は、手前の中間の影が後から重なる分を先に薄くする（`onsen_bridge.py` の `unshade`。#1729。しないと橋と坂の境が濃くなる）
- 影は地面へ落とさず、桁のすぐ下に沿って薄れる帯にする（`onsen_bridge.py` の `shade`・`shade_end`。#1729）。濃さは反り橋の帯の 7 割（`SHADE_K`。高い所の橋なので、同じ濃さだと地面に置いた橋に見えた）。谷の深さによらず桁に沿って一続きになる
- 索と吊り材は画面の画素で 1px の線として描く（[way アドオンの決まり](../../../../docs/reference/way-addon.md)）
- dat の向き n・w・s・e は、岸が南・東・北・西にある端（ゲームで確かめた。定数 `DIRS`）
- 主塔の柱は建てない（`pillar_distance=0`）。makeobj が求める手前の橋脚のキーは、空きのセルを指す
- 長さ 6・7 マスは、中ほどの索が手すりと並んで長く続く。木の吊り橋らしいと見て上限はそのままにした
- ゲーム内の見本は `ingame/suspension_bridge_sample.nut`

## 残っている粗

- 雪の東西の橋は、床のマスの境にごく薄い灰の点が 3 個残る
