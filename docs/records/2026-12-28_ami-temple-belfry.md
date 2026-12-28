# AMI 寺の鐘楼と、作らないと決めた狛犬（#1719）

2026-12-28。`ami_temple_belfry` をゲームで確かめた。撮影は `addon_check` の写し（`sim-WinGDI64-OTRPv64.exe`）。作りは [`addons/ami/docs/objects/temple.md`](../../addons/ami/docs/objects/temple.md)。

## 鐘楼

- 棟 8m と 9.5m を試し、9.5m にした。8m は鐘が軒に隠れて下半分しか見えなかった。
- 鐘と撞木が見えることをこの物の印にした。鐘を明るい緑青にし、手前の柱と重ならない向きへ寄せた（実物と位置を変えている）。
- 弱点: 等倍では基壇の段と目地がほとんど読めない。正面が南・東の向きは鐘が日陰側で暗い。夜は鐘が黒く沈む（灯は付けない）。

![昼](2026-12-28_ami-temple-belfry/day_hall.png)

![夜](2026-12-28_ami-temple-belfry/night_hall.png)

![雪](2026-12-28_ami-temple-belfry/snow_hall.png)

![4 向きの拡大](2026-12-28_ami-temple-belfry/belfry.png)

## 狛犬（作らない）

次の版にも回さない。

- 実寸の高さ 1.5m は、等倍で点にしか見えない。
- 約 5.5m にしても獣の像と読めず、これより大きくすると本堂・山門と釣り合わない。
- 道路の標識は雪の絵を持てない（本体 `origin/OTRP-KUTAv6` の `roadsign_desc.h`・`roadsign.cc` に季節の絵が無い）。
- 左右の対で描く標識は、直線と行き止まりの参道でしか成り立たない。白砂の境内のように四方につながる升では対が崩れる。
- 参道の灯籠と同じ升には置けた（試し）。

![狛犬の試し。石灯籠と同じ参道に置いた所](2026-12-28_ami-temple-belfry/komainu.png)
