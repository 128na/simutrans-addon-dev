"""単体テストを、ファイルごとの別のプロセスで並べて流す（#1278）。

    python tools/ci/run_tests.py [--jobs N] <テストのフォルダ>

フォルダ直下の test_*.py を 1 本ずつ `python -m unittest discover -s <フォルダ> -p <ファイル名>` で流す。
どれか 1 本が落ちたら終了コード 1。落ちた物だけ、出力を全部出す。
件数の行が出ない（途中で抜けた）・1 件も流れないファイルも失敗にする。下の階層のテストは流さないので、あれば始める前に止める。
閉じ忘れの警告（ResourceWarning。検査の失敗ではない）は出さない（#1062）。
"""

import argparse
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def run(folder, name):
    start = time.time()
    done = subprocess.run(
        [sys.executable, "-X", "utf8", "-W", "default", "-W", "ignore::ResourceWarning",
         "-m", "unittest", "discover", "-s", str(folder), "-p", name],
        capture_output=True, check=False,
    )
    out = (done.stdout + done.stderr).decode("utf-8", errors="replace")
    ran = re.findall(r"^Ran (\d+) tests? in ", out, re.M)
    count = int(ran[-1]) if ran else 0
    skipped = re.findall(r"^(?:OK|FAILED) \(.*?skipped=(\d+)", out, re.M)
    return done.returncode == 0 and count > 0, count, int(skipped[-1]) if skipped else 0, time.time() - start, out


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
    with ThreadPoolExecutor(max(1, args.jobs)) as pool:
        for name, (ok, count, skip, took, out) in zip(names, pool.map(lambda n: run(args.folder, n), names)):
            total += count
            skipped += skip
            print(f"  {'ok' if ok else 'FAILED'} {name}: {count} 件 {took:.1f} 秒", flush=True)
            if not ok:
                failed.append(name)
                print(out, flush=True)
    print(f"Ran {total} tests in {time.time() - start:.1f}s（{len(names)} ファイル、skipped={skipped}）")
    print(f"FAILED: {' '.join(failed)}" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
