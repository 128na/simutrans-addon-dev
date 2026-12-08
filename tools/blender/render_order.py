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
