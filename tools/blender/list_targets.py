"""入口の対象の名前を、描かずに出す（render_parallel.py --list が Blender で流す。#781）。

    blender -b --factory-startup --python-exit-code 1 --python tools/blender/list_targets.py -- <入口>

sheetlib の run_targets を「名前を出して終わる」に差し替えてから、入口を __main__ として読む。対象は入口が Blender の中で
組み立てるので Blender は要るが、描かない。`--` を付けずに読むので、入口が自分で `--` の後を足せば（AMI の 256）その対象だけを出し、
足さなければ登録した対象を全部出す。run_targets を呼ばない入口には使わない（読むだけで描いてしまう）。
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_checks  # noqa: E402
import sheetlib  # noqa: E402

MARK = "[target] "  # Blender と入口が出すほかの行と見分ける


def show(sheets, *_):  # run_targets の 2 つ目の引数（既定の対象）は使わない
    asked = run_checks.asked_targets(sys.argv)
    for name in sheets:
        if asked is None or name in asked:
            print(MARK + name, flush=True)
    raise SystemExit(0)


if __name__ == "__main__":
    entry = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
    sys.argv = sys.argv[:1]
    sheetlib.run_targets = show
    runpy.run_path(entry, run_name="__main__")
    raise SystemExit(f"[list_targets] 入口が run_targets を呼ばない: {entry}")
