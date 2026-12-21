"""精細化のラウンド（#1066）の、旅客ホームの描き分け。blender/refine/round.py が AMI_FAMILY=platform のときに読む。

対象（round.py の FAMILIES の platform）: 低い旅客ホーム ami_rail_platform（#691。112 配置 × 夏・雪の 1 枚のシート）。
土台は今の本番（render.py の SHEETS と tools/blender/sheetlib/rail_platform.py）。
ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ sheetlib.rail_platform.DETAIL を
PRODUCTION_DETAIL（本番の描き方）に cfg を重ねた物にする（DETAIL の鍵は rail_platform.py の冒頭）。

ラウンド 1（2026-12-21）で採った組（舗装 paving=2 ブロック目地、縁の面 face=2 縦の継ぎ目、スロープ ramp=1 滑り止めの筋、雪 snow=1 歩道の雪と同じ質感）を
本番に入れた（rail_platform.py の PRODUCTION_DETAIL）。黄色の線 line と継ぎ目・割れ joint は「変えない」に決めたので入れていない。
採らなかった案（舗装のまだら・大きい平板、線の太線・点列・2 本線、面の影帯・暗い色、スロープの明るい色・黄色の帯、継ぎ目・ひび・補修跡、
雪の盛り上がり・点列）のコードは DETAIL の鍵として rail_platform.py に残してある（次のラウンドで使える）。
ラウンド 1 の鍵と LEAVES は、今の本番に重ねると二重にかかるので外した（#351 と同じ）。外す前の LEAVES は、PR のブランチ（squash マージ後は main に無い）の件名
"ami: keep the platform silhouette identical when face joints or ramp ribs are on (#1066)" のコミットにある。
試した案と決めた値は docs/records/2026-12-21_ami-platform-refine-round1.md、選んだ値は docs/reference/refine-picks.md。
次のラウンドは ROUND を上げ、LEAVES に観点 × 案を足す（書き方は blender/refine/leaves.py の冒頭）。
"""
import sys

ROUND = "2"

LEAVES = {}

ROUND_SETTINGS = {}


def apply(cfg, n, R, render):
    """描く前に、このプロセスの中でだけ DETAIL を本番の描き方に cfg を重ねた物にする。モジュールは sys.modules["sheetlib.rail_platform"] から引く
    （import sheetlib.rail_platform は、sheetlib/__init__.py が名前を写して出すので、モジュールでなく同じ名前の物を返すことがある）"""
    mod = sys.modules["sheetlib.rail_platform"]
    mod.DETAIL.clear()
    mod.DETAIL.update(mod.PRODUCTION_DETAIL)
    for key in ("deck_mat", "snow_mat", "slab_rgb", "slab_foot", "face_joints", "line_u", "line_dash", "line2", "snow_line_dash",
                "ramp_rgb", "ramp_ribs", "ramp_band", "joints", "cracks", "patch", "snow_berm"):
        if key in cfg:
            mod.DETAIL[key] = cfg[key]
