"""lane_shapes_check.nut で敷いた道をバスが通るかを、編成の座標で確かめる（#1088）。

使い方（アドオンのディレクトリで。ゲームは NUT=ingame/lane_shapes_check.nut bash ingame/game.sh で起動して敷いてある。返り値をファイルに取っておく）:
  python -X utf8 ingame/lane_shapes_drive.py --port 47300 --courses <返り値のファイル> --seconds 180
編成の座標を繰り返し読み、停留所のタイルに着いた順と、着く前に形の中心のタイルを通ったかを見る。
合格は、その形の停留所の組（カーブ・斜めは 2 つを往復、T 字は 3 組、十字は 6 組）を、どれも中心を通って走ったこと。
終了コード: 0 = 全部の道が合格、1 = そうでない。
"""
import argparse
import itertools
import re
import sys
import time

from catalog import load_client
from state_shot import Session


def read_courses(path):
    text = open(path, encoding="utf-8").read().replace("\\n", "\n")
    out = []
    for m in re.finditer(r"^course=(\w+):(\w+):(\d+):([\d,]+):(\S+)$", text, re.M):
        pos = [tuple(map(int, p.split(","))) for p in [m[4], *m[5].split(":")]]
        out.append(dict(side=m[1], shape=m[2], id=int(m[3]), mid=pos[0], stops=pos[1:], legs=set(), last=None, mid_seen=False, bad=0))
    return out


def feed(c, pos):
    """1 回分の座標を入れる。別の停留所に着いたら、間に中心を通ったかを見て、区間（向きつき）を足す"""
    if pos == c["mid"]:
        c["mid_seen"] = True
    if pos in c["stops"] and pos != c["last"]:
        if c["last"] is not None:
            if c["mid_seen"]:
                c["legs"].add((c["last"], pos))
            else:
                c["bad"] += 1
        c["last"], c["mid_seen"] = pos, False


def missing(c):
    if len(c["stops"]) == 2:
        want = set(itertools.permutations(c["stops"], 2))
        return want - c["legs"]
    return {p for p in itertools.combinations(c["stops"], 2) if p not in c["legs"] and p[::-1] not in c["legs"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--courses", required=True)
    ap.add_argument("--seconds", type=float, default=180)
    a = ap.parse_args()
    courses = read_courses(a.courses)
    if not courses:
        raise SystemExit("[lane_shapes_drive] course= の行が無い")
    code = (f'local out = "row="; foreach (i in [{", ".join(str(c["id"]) for c in courses)}]) '
            '{ local p = convoy_x(i).get_pos(); out += p.x + "," + p.y + " "; } return out + ";";')
    s = Session(load_client(), a.port)
    n, end = 0, time.monotonic() + a.seconds
    try:
        while time.monotonic() < end and any(missing(c) for c in courses):
            text = s.squirrel(code)
            if "row=" not in text:
                raise SystemExit(f"[lane_shapes_drive] 座標を読めない: {text}")
            for c, p in zip(courses, text.split("row=", 1)[1].split(";", 1)[0].split()):
                feed(c, tuple(map(int, p.split(","))))
            n += 1
            time.sleep(0.05)
    finally:
        s.close()
    ok = True
    print(f"samples={n}")
    for c in courses:
        left = missing(c)
        good = not left and not c["bad"]
        ok = ok and good
        print(f"{'ok' if good else 'NG'} {c['side']} {c['shape']}: 通った区間 {len(c['legs'])}、残り {sorted(left)}、中心を通らずに着いた {c['bad']} 回")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
