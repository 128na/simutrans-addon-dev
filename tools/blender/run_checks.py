"""描く対象と比べる物が無いのに、黙って正常に終わらないための確かめ（#573）。Blender は使わない。

どれも SystemExit で止める（Blender の中でも、--python-exit-code の有無によらず終了コードが 0 以外になる。
ほかの例外は、`--python` より前に `--python-exit-code 1` が無いと終了コード 0 になる）。
"""
import os


def asked_targets(argv):
    """`--` の後の対象の名前。`--` が無ければ None。後が空か、名前でない引数があれば止める"""
    if "--" not in argv:
        return None
    asked = argv[argv.index("--") + 1:]
    if not asked:
        raise SystemExit("[render] 描く対象が無い（`--` の後が空）。既定の対象を描くなら `--` を付けない")
    options = [a for a in asked if a.startswith("-") or "=" in a]
    if options:
        raise SystemExit(f"[render] `--` の後に置けるのは対象の名前だけ（指定は環境変数で渡す。例 SHEET_ONLY=ns）: {' '.join(options)}")
    return asked


def render_targets(argv, sheets, default_targets):
    """描く対象の名前の一覧。知らない名前と、0 件は止める"""
    asked = asked_targets(argv)
    targets = list(default_targets) if asked is None else asked
    unknown = [t for t in targets if t not in sheets]
    if unknown:
        raise SystemExit(f"[render] unknown target: {' '.join(unknown)}")
    if not targets:
        raise SystemExit("[render] 描く対象が 0 件")
    return targets


def require_files(paths):
    """比べる画像が全部ある（空でない）ことを確かめる"""
    missing = [p for p in paths if not os.path.isfile(p) or not os.path.getsize(p)]
    if missing:
        raise SystemExit(f"[diff] 比べる物が無い（比べていない）: {' '.join(missing)}")


def require_compared(count, what):
    """比べた数が 0 なら止める。what は数えた物"""
    if not count:
        raise SystemExit(f"[diff] 比べた{what}が 0（比べていない）")
