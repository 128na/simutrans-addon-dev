"""精細化のラウンド（#934・#1216）の、空港の描き分け。blender/refine/round.py が AMI_FAMILY=airport のときに読む。

対象（round.py の FAMILIES の airport）: 誘導路・滑走路・エプロンと路肩の way と、滑走路の端の建物 2 種。土台は今の本番（tools/blender/sheetlib/airport.py）。

ラウンド 1（#934）の鍵は、本番に入れて外した（docs/records/2026-12-19_ami-airport-refine-round1.md）。
ラウンド 2（#1216、2026-12-24）は物全体の見本を 3 案（a 帯の舗装・除雪、b コンクリートの版・吹きだまり、c 使い込み・雪の土手）描き、
a を、誘導路の中心の灯りだけ b の暖色にして本番に入れた（airport.py の PAVE・SNOW・_pavement・_snow・_lamps）。選んだ理由は #1216 のコメント。
本番に入れた描き方と、採らなかった b・c の描き方は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。
次のラウンドは ROUND を上げ、LEAVES に観点 × 案を足して、apply で airport.py の値か関数をこのプロセスの中でだけ差し替える（書き方は blender/refine/leaves.py の冒頭）。
"""
ROUND = "3"

LEAVES = {}

ROUND_SETTINGS = {}


def apply(cfg, n, R, render):
    """今は描き分けの鍵が無いので何もしない"""
