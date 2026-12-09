"""踏切の見本の並びの値が、使う 3 か所でそろっているかを見る（#492。ゲームは要らない）。

踏切の見本は、ingame/crossing_sample.nut（敷く）・ingame/crossing_train.nut（列車を走らせる）・ingame/crossing_sample.sh（撮る）が
同じ並びの値（組の数 N・START・SP・VX・VY・ORIGINS）を別々に持つ。ずれると、列車が踏切の無い所を走る・撮る場所が外れる。
- crossing_sample.nut の N = TRACKS の数 × ROADS の数（1 行で書いた配列を数える）
- crossing_train.nut の `local N = <数>;`（crossing_sample.sh がこの行を書き換えて流す）が、その N と同じ
- START・SP・VX・VY・ORIGINS が、3 か所で同じ
- ingame/sample_spots.sh の踏切の撮影場所（CROSSING_SPOTS）の数が 2N

使い方（アドオンのディレクトリで）: python -X utf8 check_crossing_sample.py [--self-test]
"""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ING = os.path.join(HERE, "ingame")


def read(name):
    with open(os.path.join(ING, name), encoding="utf8") as f:
        return f.read()


def count_items(src, name):
    """`local <name> = [...]` の 1 行の配列の、文字列の数。行が無ければ None"""
    m = re.search(r"^local %s = (.*)$" % re.escape(name), src, re.M)
    return None if m is None else len(re.findall(r'"[^"]*"', m.group(1)))


def nut_int(src, name):
    """`local ..., <name> = <数>` の数（`local START = 10, SP = 6;` のような 1 行に複数ある形も読む）。無ければ None"""
    m = re.search(r"^local\b[^\n]*?\b%s = (\d+)" % re.escape(name), src, re.M)
    return None if m is None else int(m.group(1))


def nut_origins(src):
    m = re.search(r"^local ORIGINS = (\[\[.*?\]\]);", src, re.M)
    return None if m is None else re.sub(r"\s+", "", m.group(1))


def sh_int(src, name):
    m = re.search(r"\b%s=(\d+)" % re.escape(name), src)
    return None if m is None else int(m.group(1))


def sh_origins(src):
    m = re.search(r'^ORIGINS="([^"]*)"', src, re.M)
    if m is None:
        return None
    pairs = [p.split(":")[1:] for p in m.group(1).split()]
    return "[" + ",".join("[%s,%s]" % (x, y) for x, y in pairs) + "]"


def problems(sample, train, sh):
    out = []
    nt, nr = count_items(sample, "TRACKS"), count_items(sample, "ROADS")
    if not nt or not nr:
        return ["crossing_sample.nut の TRACKS・ROADS（1 行で書いた配列）が読めない"]
    n = nt * nr
    tn = nut_int(train, "N")
    if tn != n:
        out.append("crossing_train.nut の N=%s が、crossing_sample.nut の組の数（TRACKS %d × ROADS %d = %d）と違う" % (tn, nt, nr, n))
    for name in ("START", "SP", "VX", "VY"):
        vals = {"crossing_sample.nut": nut_int(sample, name), "crossing_train.nut": nut_int(train, name), "crossing_sample.sh": sh_int(sh, name)}
        if len(set(vals.values())) != 1 or None in vals.values():
            out.append("%s が 3 か所でそろっていない: %s" % (name, vals))
    ov = {"crossing_sample.nut": nut_origins(sample), "crossing_train.nut": nut_origins(train), "crossing_sample.sh": sh_origins(sh)}
    if len(set(ov.values())) != 1 or None in ov.values():
        out.append("ORIGINS が 3 か所でそろっていない: %s" % ov)
    return out


def spots_count():
    """sample_spots.sh を NUT=crossing_sample.nut で読んだときの SPOTS の数（bash が無ければ None）"""
    # 手元（Windows）の作業ツリーは CRLF で、bash は読めないので、CR を落として評価する（ingame/ で流す。nut は同じ場所の物を読む）
    cmd = "NUT=ingame/crossing_sample.nut; eval \"$(tr -d '\\r' < sample_spots.sh)\"; echo $SPOTS"
    try:
        bash = shutil.which("bash")   # Windows の PATH の先頭にある WSL の bash（System32）は使わない（Git の bash を探す）
        if bash is None:
            return None
        r = subprocess.run([bash, "-c", cmd], cwd=ING, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return len(r.stdout.split()) if r.returncode == 0 else None


def self_test():
    sample = 'local TRACKS = ["a", "b"];\nlocal ROADS = ["x", "y", "z"];\nlocal ORIGINS = [[20, 24], [276, 24]];\nlocal START = 10, SP = 6;\nlocal VX = 4, VY = 12;\n'
    train = 'local ORIGINS = [[20, 24], [276, 24]];\nlocal START = 10, SP = 6;\nlocal N = 6;  // 組の数\nlocal VX = 4, VY = 12;\n'
    sh = 'ORIGINS="temperate:20:24 snow:276:24"\nSTART=10; SP=6; VX=4; VY=12\n'
    assert problems(sample, train, sh) == [], problems(sample, train, sh)
    assert problems(sample, train.replace("N = 6", "N = 5"), sh), "N の違いを見逃した"
    assert problems(sample, train.replace("SP = 6", "SP = 7"), sh), "SP の違いを見逃した"
    assert problems(sample, train, sh.replace("VY=12", "VY=13")), "VY の違いを見逃した"
    assert problems(sample, train, sh.replace("snow:276:24", "snow:276:20")), "ORIGINS の違いを見逃した"
    assert problems(sample.replace('["x", "y", "z"]', '["x", "y"]'), train, sh), "ROADS の数の違いを見逃した"
    assert problems("", train, sh), "TRACKS・ROADS が無いのを見逃した"
    print("check_crossing_sample --self-test: ok")


def main():
    if "--self-test" in sys.argv:
        self_test()
        return 0
    sample, train, sh = read("crossing_sample.nut"), read("crossing_train.nut"), read("crossing_sample.sh")
    out = problems(sample, train, sh)
    n = (count_items(sample, "TRACKS") or 0) * (count_items(sample, "ROADS") or 0)
    sc = spots_count()
    if sc is not None and sc != 2 * n:
        out.append("sample_spots.sh の踏切の撮影場所が %d 個。2N = %d 個のはず" % (sc, 2 * n))
    for p in out:
        print("NG:", p, file=sys.stderr)
    if out:
        return 1
    print("check_crossing_sample: ok（N=%d、撮影場所 %s 個）" % (n, "?" if sc is None else sc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
