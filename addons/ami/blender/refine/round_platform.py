"""精細化のラウンド（#1066）の、旅客ホームの描き分け。blender/refine/round.py が AMI_FAMILY=platform のときに読む。

対象（round.py の FAMILIES の platform）: 低い旅客ホーム ami_rail_platform（#691。112 配置 × 夏・雪の 1 枚のシート）。
土台は今の本番（render.py の SHEETS と tools/blender/sheetlib/rail_platform.py）。
ROUND_SETTINGS: ラウンドの鍵 → 設定。apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ sheetlib.rail_platform.DETAIL に cfg を書く
（空なら本番の絵。DETAIL の鍵は rail_platform.py の冒頭）。

ラウンド 1 の観点（ユーザーが 2026-12-21 に選んだ 6 つ。笠石と汚れは外した）:
  paving 上面の舗装の肌、line 黄色の線、face 縁の面、ramp スロープの面、joint 継ぎ目・割れ、snow 雪の絵
"""
import sys

ROUND = "1"

_GRAY = (0.66, 0.66, 0.63)     # 今の上面の舗装の色（rail_platform.py の _M_DECK）
_YELLOW = (0.86, 0.72, 0.12)   # 今の黄色の線の色（_M_LINE）

LEAVES = {
    "paving": {
        "label": "上面の舗装の肌",
        "cells": {"temperate": tuple(("ami_rail_platform", r, c) for r, c in ((0, 0), (0, 8), (0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6)))},
        "recommend": "2", "why": "ブロックの目地は歩道と同じ作りで、等倍でも舗装と読める。まだらは雪の無い夏に床が汚れて見え、大きい平板は 2 マスで繰り返しが目立つ",
        "cases": {
            "1": ("無地に細かいまだら（±5% の 2 色。世界座標）", {"deck_mat": ("noisy", (0.62, 0.62, 0.59), (0.70, 0.70, 0.67), 60.0)}),
            "2": ("ブロック目地（歩道と同じ Brick、Scale 0.6。目地を暗く）", {"deck_mat": ("brick", (0.66, 0.66, 0.63), (0.44, 0.44, 0.42), 0.6)}),
            "3": ("大きい平板の目地（Brick、Scale 0.25）", {"deck_mat": ("brick", (0.66, 0.66, 0.63), (0.46, 0.46, 0.44), 0.25)}),
        },
    },
    "line": {
        "label": "黄色の線",
        "cells": {"temperate": tuple(("ami_rail_platform", r, c) for r, c in ((0, 0), (0, 8), (0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6))),
                  "snow": tuple(("ami_rail_platform", r + 7, c) for r, c in ((0, 0), (0, 8), (0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6)))},
        "recommend": "2", "why": "点の列は点字ブロックらしく、等倍でも線路の側が分かる。太くした線は読みやすいが、ベタで道路の白線に見える",
        "cases": {
            "1": ("太くする（幅 0.28 → 0.42）", {"line_u": (1.30, 1.72)}),
            "2": ("点字ブロックの点列（長さ 0.45・間隔 0.55）", {"line_dash": (0.45, 0.55)}),
            "3": ("2 本線（幅 0.2 の線を 0.3 あけて 2 本。線路に近い側が 1.1〜1.3）", {"line_u": (1.60, 1.80), "line2": (1.10, 1.30)}),
        },
    },
    "face": {
        "label": "縁の面",
        "cells": {"temperate": tuple(("ami_rail_platform", r, c) for r, c in ((0, 0), (0, 8), (0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6))),
                  "snow": tuple(("ami_rail_platform", r + 7, c) for r, c in ((0, 0), (0, 8), (0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6)))},
        "recommend": "1", "why": "下に暗い帯を入れると高さ 5px の縁が地面から立ち上がって見え、ホームの厚みが読める",
        "cases": {
            "1": ("下に暗い影帯（高さ 2px・色 0.38）", {"slab_foot": (0.255, (0.38, 0.38, 0.37))}),
            "2": ("縦の継ぎ目（2.5 おき・幅 0.2・暗い）", {"face_joints": (2.5, 0.2, (0.30, 0.30, 0.29))}),
            "3": ("面の色を暗くする（0.55 → 0.42）", {"slab_rgb": (0.42, 0.42, 0.40)}),
        },
    },
    "ramp": {
        "label": "スロープの面",
        "cells": {"temperate": tuple(("ami_rail_platform", r, c) for r, c in ((0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6))),
                  "snow": tuple(("ami_rail_platform", r + 7, c) for r, c in ((0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6)))},
        "recommend": "1", "why": "筋は 11px の斜面を横切る数本の線で、スロープと読める。色や帯の案は面が小さく差が出にくい",
        "cases": {
            "1": ("滑り止めの筋（幅 0.18・暗い。夏だけ）", {"ramp_ribs": (0.4, 0.18, (0.42, 0.42, 0.40))}),
            "2": ("上面より明るい色（0.66 → 0.76。夏だけ）", {"ramp_rgb": (0.76, 0.76, 0.73)}),
            "3": ("真ん中に黄色の注意帯（幅 0.45）", {"ramp_band": (0.45,)}),
        },
    },
    "joint": {
        "label": "継ぎ目・割れ",
        "cells": {"temperate": tuple(("ami_rail_platform", r, c) for r, c in ((0, 0), (0, 8), (0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6)))},
        "recommend": "1", "why": "横断の継ぎ目はタイルの辺と中心に置くので、続けて並べても模様がそろい、ホームが板の連なりに見える",
        "cases": {
            "1": ("横断の暗い継ぎ目（5 おき・幅 0.15。夏だけ）", {"joints": (5.0, 0.15, (0.40, 0.40, 0.38))}),
            "2": ("ひび 2 本（階段状の暗い線。夏だけ）", {"cracks": (0.42, 0.42, 0.40)}),
            "3": ("補修跡 1 か所（暗い長方形。夏だけ）", {"patch": (0.56, 0.56, 0.54)}),
        },
    },
    "snow": {
        "label": "雪の絵",
        "cells": {"snow": tuple(("ami_rail_platform", r + 7, c) for r, c in ((0, 0), (0, 8), (0, 6), (0, 14), (1, 6), (2, 6), (3, 6), (5, 6)))},
        "recommend": "1", "why": "歩道の雪（#874）と同じ質感にすると、地面の雪の上の灰色の板に見えない。盛り上がりは線路の側の縁が分かるが 1px 前後",
        "cases": {
            "1": ("歩道の雪と同じ質感（±10% のまだら・発光 0.15）", {"snow_mat": ("snow", (0.81, 0.80, 0.87), (0.99, 0.98, 1.0), 60.0)}),
            "2": ("線路の側の縁に雪の盛り上がり（幅 0.35・高さ 0.12）", {"snow_berm": (0.35, 0.12)}),
            "3": ("黄色の線を点の列にして雪に埋める（長さ 0.45・間隔 0.55）", {"snow_line_dash": (0.45, 0.55)}),
        },
    },
}

ROUND_SETTINGS = {}


def apply(cfg, n, R, render):
    """描く前に、このプロセスの中でだけ DETAIL に cfg を書く。モジュールは sys.modules["sheetlib.rail_platform"] から引く
    （import sheetlib.rail_platform は、sheetlib/__init__.py が名前を写して出すので、モジュールでなく同じ名前の物を返すことがある）"""
    mod = sys.modules["sheetlib.rail_platform"]
    mod.DETAIL.clear()
    for key in ("deck_mat", "snow_mat", "slab_rgb", "slab_foot", "face_joints", "line_u", "line_dash", "line2", "snow_line_dash",
                "ramp_rgb", "ramp_ribs", "ramp_band", "joints", "cracks", "patch", "snow_berm"):
        if key in cfg:
            mod.DETAIL[key] = cfg[key]
