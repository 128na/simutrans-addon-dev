"""精細化のラウンド（#1169）の、景観の運河の閘門（坂の堰）の描き分け。blender/refine/round.py が AMI_FAMILY=canal_lock のときに読む。

対象（round.py の FAMILIES の canal_lock）: ami_canal_scenic の坂のセル（行 1・5・9・13 の列 0〜3 が一段、5〜8 が二段）。平らなセルは変えない。
土台は今の本番（tools/blender/sheetlib/canal.py の _lock_gate・_lock_build）。

ラウンド 1（2026-12-23）で採った組（rust=a 扉の縦のさび垂れ、water=a 水際の濡れた帯、wall=a 直線の運河と同じ水際の染み、stone=c 明るい石積みと細く薄い目地、
frame=b 梁の下の影、hoist=a 車輪と上蓋、snow=a 梁と手すりの厚い雪）を本番に入れた（canal.py の _LOCK_STAIN・_M_LOCK_MASONRY・_lock_hoist・LOCK_SNOW_*）。
ラウンド 1 の LEAVES と apply の中身、描き分けの口（canal.py の LOCK_DETAIL）、採らなかった案の描き方は、本番に入れたときに外した（#351 と同じ）。
外す前のコードは、PR のブランチ（squash マージ後は main に無い）の 6594a8a7
"ami: add detail knobs and refine-round leaves for the scenic canal lock (#1169)" にある。
試した案と決めた値は docs/records/2026-12-23_ami-canal-lock-refine-round1.md、選んだ値は docs/reference/refine-picks.md。
次のラウンドは ROUND を上げ、LEAVES に観点 × 案を足し、canal.py に描き分けの口を足して apply で渡す（書き方は blender/refine/leaves.py の冒頭）。
"""
ROUND = "2"

LEAVES = {}

ROUND_SETTINGS = {}


def apply(cfg, n, R, render):
    """今は描き分けの鍵が無いので何もしない"""
