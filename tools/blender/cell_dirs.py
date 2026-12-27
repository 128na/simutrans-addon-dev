"""途中のセル・マスクの置き場（#1631）。Blender を使わない（render_parallel.py とテストからも読む）。

セルの名前は対象をまたいで同じ物がある（行灯の灯 wa_lamp_andon など）。同じ work/ に書くと、並べて描くときに、
片方がマスクを消して描き直す間にもう片方が読んで失敗する。render_parallel.py は子の SHEET_CELL_SUB に対象名を渡し、
置き場を work/c/<対象>/ に分ける（直に render.py を流すときは空で、work/ のまま）。
"""
import os

ENV = "SHEET_CELL_SUB"


def cell_dir(base):
    """途中の物の置き場 base の下の、この対象の分。一時の置き場を替える入口（AMI の round.py など）もこれを通す"""
    sub = os.environ.get(ENV, "")
    return os.path.join(base, "c", sub) if sub else base  # フォルダ名が短いのは、Windows のパスの長さの上限に余裕を残すため


def shared_dir(cells):
    """cell_dir の逆。出力の置き場（work/layout・work/only）は対象ごとに分けない"""
    return os.path.dirname(os.path.dirname(cells)) if os.environ.get(ENV) else cells
