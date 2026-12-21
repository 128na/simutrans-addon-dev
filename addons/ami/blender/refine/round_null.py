"""精細化のラウンドの、描き分けの鍵を持たない系統が共有する描き分け（#1076）。blender/refine/round.py の FAMILIES で module が
"round_null" の系統（AMI_FAMILY）のときに読む。

鍵は何も持たない。足場の確かめの鍵 "0null"（何も変えない。今の src/ と同じ絵になるか）は leaves.py が自動で作るので、
どの系統でも AMI_ROUND=0null で描ける（スキル refine-rounds の「新しい系統を足したとき: 足場を確かめる」）。

前は系統ごとに round_<系統>.py があり、ラウンドを本番に入れて鍵と apply の中身を外した後は、ROUND_SETTINGS = {"0null": {}} と
assert だけの apply が残っていた（17 本）。選ばれなかった案の口だけが残っていた 4 本（rail_slab・road4・wave3・marking）も、
案の枝を外してここにまとめた。各ファイルの冒頭の注記（本番に入れた物、記録、外す前のコミット、葉を足すときの注意）は
docs/records/2026-12-21_ami-dead-round-leaves.md に写した。外す前のファイルは main の ca112775 にある。

系統の次のラウンドを回すときは、今の本番を土台にした round_<系統>.py（ROUND・LEAVES・apply。形は leaves.py の冒頭）を足し、
FAMILIES のその系統の module を書き換える。
"""

ROUND_SETTINGS = {}


def apply(cfg, n, R, render):
    assert not cfg, f"この系統（round_null）の apply が受ける鍵は無い（round_null.py の冒頭）: {sorted(cfg)}"
