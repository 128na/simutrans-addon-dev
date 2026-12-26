"""render_parallel.py の描く順（#539）。ほかの対象が書いたシートを読む対象は、その対象が描き終わってから始める。

アドオンは、入口（--entry）の隣の render_after.py に `AFTER = {対象: (先に描く対象, ...)}` を置く。無ければ順を決めない。
先に描く物は、同じ回の対象に入っているときだけ待つ（入っていなければ、今あるシートを読む）。Blender は使わない。
"""
import importlib.util
import os
import sys


def load_after(entry):
    """入口のファイル entry の隣の render_after.py の AFTER。ファイルが無ければ空"""
    folder = os.path.dirname(os.path.abspath(entry))
    path = os.path.join(folder, "render_after.py")
    if not os.path.isfile(path):
        return {}
    sys.path.insert(0, folder)  # render_after.py は隣の catalog などを読む
    try:
        spec = importlib.util.spec_from_file_location("render_after", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(folder)
    return module.AFTER


def split_queue(queue, running, failed, after):
    """待ちの対象 queue を (今始められる物, 始めずに失敗にする物) に分ける。どちらも queue の順。残りは先の対象が終わるのを待つ。

    running は動いている対象、failed は失敗した対象。先に描く物が失敗した対象は、始めると古いシートを写すので失敗にする。
    """
    pending = set(queue) | set(running)
    ready, doomed = [], []
    for t in queue:
        before = after.get(t, ())
        if any(b in failed for b in before):
            doomed.append(t)
        elif not any(b in pending for b in before):
            ready.append(t)
    return ready, doomed


def uncovered(cross, after):
    """描く順（after）で先に描くと決めていないのに、読んだシートの持ち主がある対象。cross は render_done.cross_reads の値。
    [(対象, 持ち主, [シート])] を対象・持ち主の順で返す。after の連なり（A の先に B、B の先に C なら A の先に C）で足りる物は数えない（#611）"""
    def reach(t, seen):
        for b in after.get(t, ()):
            if b not in seen:
                seen.add(b)
                reach(b, seen)
        return seen

    out = []
    for target in sorted(cross):
        before = reach(target, set())
        out.extend((target, owner, sorted(sheets)) for owner, sheets in sorted(cross[target].items()) if owner not in before)
    return out


def stale_markers(folder, targets, names):
    """targets のうち、前の回の印（folder の <対象>.json か <対象>.files）があるのに、今の対象の一覧（names）に無い物。
    名前の変わった・無くなった対象の印が残ったもので、描けない。印の無い知らない名前（打ち間違い）は入れない（描いて失敗させる）"""
    return [t for t in targets if t not in names
            and any(os.path.isfile(os.path.join(folder, t + ext)) for ext in (".json", ".files"))]


def drop_stale(findings, names):
    """uncovered の結果から、今の対象の一覧（names）に無い名前（古い印）が出る物を除く。(残り, 除いた名前の昇順)"""
    kept = [f for f in findings if f[0] in names and f[1] in names]
    return kept, sorted({t for f in findings for t in f[:2] if t not in names})


def shard_targets(targets, after, i, n):
    """targets を n 組に分けた i 番目（1 から）。(組の対象, 先に描く対象が後の組にある対象の一覧)。
    先に描く対象（after）を持つ物を後ろに回してから、連続で n 個に割る。先に描く対象は同じ組か前の組になる（前の組から順に流す）"""
    plain = [t for t in targets if not after.get(t)]
    ordered = plain + [t for t in targets if after.get(t)]
    size = len(ordered)
    parts = [ordered[k * size // n:(k + 1) * size // n] for k in range(n)]
    where = {t: k for k, part in enumerate(parts) for t in part}
    mine = parts[i - 1]
    late = [t for t in mine if any(where.get(b, -1) > i - 1 for b in after.get(t, ()))]
    return mine, late
