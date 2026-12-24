# 作業: 中身の空になったラウンド 2 本を round_null にまとめた（#1277）

（2026-12-24）

## 目的 / 発端

v1.9 の公開の前のコードの見直しで、`addons/ami/blender/refine/round_platform.py`・`round_canal_lock.py` が、`LEAVES` も `ROUND_SETTINGS` も空のまま残っていた。ユーザーの決定で片付ける（#1277）。配る絵は変えない。

## したこと

- 2 本を外し、`round.py` の `FAMILIES` の `platform`・`canal_lock` の `module` を `round_null` にした（[#1076 の記録](2026-12-21_ami-dead-round-leaves.md)と同じ形）
- `round_platform.py` の `apply` は、`DETAIL` を `PRODUCTION_DETAIL` に戻してから案を重ねる物だった。`DETAIL` の初期値は `PRODUCTION_DETAIL` の写しなので、案の無いあいだは何も変えない
- 外す前のファイルは main の `08e68899` にある。各ファイルの冒頭の注記を下に写した

## 確かめに使ったコマンド

- 128 の全 420 対象を `tools/blender/render_parallel.py` で描き直し、`blender/icons.py` の後に `tools/blender/render_snapshot.py` で main の版と比べて、違いは 0
- `bash addons/ami/check.sh`

## 結果どうしたか

- #1277 の PR で入れる

## 旅客ホームで次のラウンドを回すときの apply

`sheetlib.rail_platform` は、`sys.modules` から引く（下の注記のとおり）。

```python
def apply(cfg, n, R, render):
    """描く前に、このプロセスの中でだけ DETAIL を本番の描き方に cfg を重ねた物にする。モジュールは sys.modules["sheetlib.rail_platform"] から引く
    （import sheetlib.rail_platform は、sheetlib/__init__.py が名前を写して出すので、モジュールでなく同じ名前の物を返すことがある）"""
    import sys
    mod = sys.modules["sheetlib.rail_platform"]
    mod.DETAIL.clear()
    mod.DETAIL.update(mod.PRODUCTION_DETAIL)
    for key in ("deck_mat", "snow_mat", "face_joints", "ramp_ribs"):
        if key in cfg:
            mod.DETAIL[key] = cfg[key]
```

## 外したファイルの冒頭の注記

### round_platform.py

精細化のラウンド（#1066）の、旅客ホームの描き分け。blender/refine/round.py が AMI_FAMILY=platform のときに読む。

対象（round.py の FAMILIES の platform）: 低い旅客ホーム ami_rail_platform（#691。112 配置 × 夏・雪の 1 枚のシート）。
土台は今の本番（render.py の SHEETS と tools/blender/sheetlib/rail_platform.py）。
ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ sheetlib.rail_platform.DETAIL を
PRODUCTION_DETAIL（本番の描き方）に cfg を重ねた物にする（DETAIL の鍵は rail_platform.py の冒頭）。

ラウンド 1（2026-12-21）で採った組（舗装 paving=2 ブロック目地、縁の面 face=2 縦の継ぎ目、スロープ ramp=1 滑り止めの筋、雪 snow=1 歩道の雪と同じ質感）を
本番に入れた（rail_platform.py の PRODUCTION_DETAIL）。黄色の線 line と継ぎ目・割れ joint は「変えない」に決めたので入れていない。
採らなかった案（舗装のまだら・大きい平板、線の太線・点列・2 本線、面の影帯・暗い色、スロープの明るい色・黄色の帯、継ぎ目・ひび・補修跡、
雪の盛り上がり・点列）の DETAIL の鍵とその描き方は、#1076 で rail_platform.py から外した（外す前のコードは main の ca112775 にある）。
ラウンド 1 の鍵と LEAVES は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。外す前の LEAVES は、PR のブランチ（squash マージ後は main に無い）の件名
"ami: keep the platform silhouette identical when face joints or ramp ribs are on (#1066)" のコミットにある。
試した案と決めた値は docs/records/2026-12-21_ami-platform-refine-round1.md、選んだ値は docs/reference/refine-picks.md。
次のラウンドは ROUND を上げ、LEAVES に観点 × 案を足す（書き方は blender/refine/leaves.py の冒頭）。

### round_canal_lock.py

精細化のラウンド（#1169）の、景観の運河の閘門（坂の堰）の描き分け。blender/refine/round.py が AMI_FAMILY=canal_lock のときに読む。

対象（round.py の FAMILIES の canal_lock）: ami_canal_scenic の坂のセル（行 1・5・9・13 の列 0〜3 が一段、5〜8 が二段）。平らなセルは変えない。
土台は今の本番（tools/blender/sheetlib/canal.py の _lock_gate・_lock_build）。

ラウンド 1（2026-12-23）で採った組（rust=a 扉の縦のさび垂れ、water=a 水際の濡れた帯、wall=a 直線の運河と同じ水際の染み、stone=c 明るい石積みと細く薄い目地、
frame=b 梁の下の影、hoist=a 車輪と上蓋、snow=a 梁と手すりの厚い雪）を本番に入れた（canal.py の _LOCK_STAIN・_M_LOCK_MASONRY・_lock_hoist・LOCK_SNOW_*）。
ラウンド 1 の LEAVES と apply の中身、描き分けの口（canal.py の LOCK_DETAIL）、採らなかった案の描き方は、本番に入れたときに外した（#351 と同じ）。
外す前のコードは、PR のブランチ（squash マージ後は main に無い）の 6594a8a7
"ami: add detail knobs and refine-round leaves for the scenic canal lock (#1169)" にある。
試した案と決めた値は docs/records/2026-12-23_ami-canal-lock-refine-round1.md、選んだ値は docs/reference/refine-picks.md。
次のラウンドは ROUND を上げ、LEAVES に観点 × 案を足し、canal.py に描き分けの口を足して apply で渡す（書き方は blender/refine/leaves.py の冒頭）。
