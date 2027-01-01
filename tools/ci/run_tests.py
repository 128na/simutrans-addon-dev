"""単体テストを、ファイルごとの別のプロセスで並べて流す（#1278）。

    python tools/ci/run_tests.py [--jobs N] <テストのフォルダ>

フォルダ直下の test_*.py を 1 本ずつ `python -m unittest discover -s <フォルダ> -p <ファイル名>` で流す。
どれか 1 本が落ちたら終了コード 1。落ちた物だけ、出力を全部出す。
件数の行が出ない（途中で抜けた）・1 件も流れないファイルも失敗にする。下の階層のテストは流さないので、あれば始める前に止める。
閉じ忘れの警告（ResourceWarning。検査の失敗ではない）は出さない（#1062）。
git が追跡しているファイルに書いたテストがあっても失敗にする（#2036）。書き直している一瞬はファイルが空になり、並んで流れる別のテストが
それを読んで落ちる（同じ中身に戻るので git の差分には出ない）。流す前後の更新時刻で比べるので、どのテストが書いたかは出ない
（--jobs 1 でも分からないときは、そのファイルを開くテストを 1 本ずつ流して時刻を見る）。流している間に手で直しても失敗になる。
"""

import argparse
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def child_env():
    """起こすテスト・検査に渡す環境。呼んだ側の環境は変えない。

    PYTHONDONTWRITEBYTECODE は外す。Claude のデスクトップアプリがセッションに付けていて、残すと Python を起こすたびに
    道具を翻訳し直す（手元のテストの CPU 秒の 2〜3 割。#2144）。できる __pycache__/ は .gitignore で管理外。
    """
    return {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}


def run(folder, name):
    start = time.time()
    done = subprocess.run(
        [sys.executable, "-X", "utf8", "-W", "default", "-W", "ignore::ResourceWarning",
         "-m", "unittest", "discover", "-s", str(folder), "-p", name],
        env=child_env(), capture_output=True, check=False,
    )
    out = (done.stdout + done.stderr).decode("utf-8", errors="replace")
    ran = re.findall(r"^Ran (\d+) tests? in ", out, re.M)
    count = int(ran[-1]) if ran else 0
    skipped = re.findall(r"^(?:OK|FAILED) \(.*?skipped=(\d+)", out, re.M)
    return done.returncode == 0 and count > 0, count, int(skipped[-1]) if skipped else 0, time.time() - start, out


def tracked_stamps(folder):
    """folder のある git の木で追跡しているファイルの、パスと更新時刻。git の木でなければ空。"""
    top = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, check=False)
    if top.returncode:
        return {}
    root = Path(top.stdout.decode("utf-8").strip())
    names = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True).stdout
    stamps = {}
    for name in filter(None, names.decode("utf-8").split("\0")):
        try:
            stamps[name] = os.stat(root / name).st_mtime_ns
        except OSError:  # 取っていないファイル（CI の sparse-checkout）と、消されたファイル
            stamps[name] = None
    return stamps


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1, help="並べる本数")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    names = sorted(p.name for p in args.folder.glob("test_*.py"))
    nested = sorted(str(p) for p in args.folder.glob("*/**/test_*.py"))
    if not names or nested:
        print(f"テストが無いか、下の階層にある（流れない）: {args.folder} {nested}")
        return 1
    start = time.time()
    total = skipped = 0
    failed = []
    before = tracked_stamps(args.folder)
    with ThreadPoolExecutor(max(1, args.jobs)) as pool:
        for name, (ok, count, skip, took, out) in zip(names, pool.map(lambda n: run(args.folder, n), names)):
            total += count
            skipped += skip
            print(f"  {'ok' if ok else 'FAILED'} {name}: {count} 件 {took:.1f} 秒", flush=True)
            if not ok:
                failed.append(name)
                print(out, flush=True)
    after = tracked_stamps(args.folder)
    written = sorted(name for name, stamp in before.items() if after.get(name) != stamp)
    if written:
        print(f"追跡しているファイルに書いた（テストなら一時フォルダに書くか保存を偽物にする。流している間の手直し・描画でも出る）: {' '.join(written)}")
    print(f"書き込みを見張った追跡ファイル: {len(before)} 本" if before else "git の木でないので、書き込みは見張っていない")
    print(f"Ran {total} tests in {time.time() - start:.1f}s（{len(names)} ファイル、skipped={skipped}）")
    print(f"FAILED: {' '.join(failed)}" if failed else "FAILED: 追跡しているファイルへの書き込み" if written else "OK")
    return 1 if failed or written else 0


if __name__ == "__main__":
    sys.exit(main())
