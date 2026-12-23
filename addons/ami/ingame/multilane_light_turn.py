"""4・6 車線向けの信号機（#1144）の見本 multilane_light_turn.nut で、車が交差点の 4 マスの中で止まった回数を、A（手前のマスだけに信号）と
B（交差点のマスにも柱の無い物）で数える。

使い方（アドオンのディレクトリで。ゲームは NUT=ingame/multilane_light_turn.nut bash ingame/game.sh で起動して敷いてある）:
  python -X utf8 ingame/multilane_light_turn.py --port 47300 --ids 1,2,3,4,5,6,7,8,9,10 --seconds 240
ids は nut の返り値の ids=。同じマスに 1024 ティック（青の長さの単位。約 1 秒）より長く、時速 4km 以下でいた回を 1 回と数える。
"""
import argparse
import re
import time

from catalog import load_client
from state_shot import Session

CROSS = {"A": (88, 188), "B": (112, 188)}
LIMIT = 1024


def count(rows, n):
    """rows = [(ticks, [(x, y, 速さ), …])] から {A・B: [入った回数, [止まった長さ, …]]}"""
    out = {k: [0, []] for k in CROSS}
    for i in range(n):
        where, wait = None, 0
        for (t0, _), (t1, now) in zip(rows, rows[1:]):
            x, y, speed = now[i]
            if (x, y) == where:
                wait += t1 - t0 if speed <= 4 else 0
                continue
            for k, (cx, cy) in CROSS.items():
                inside = [p is not None and cx <= p[0] < cx + 2 and cy <= p[1] < cy + 2 for p in (where, (x, y))]
                out[k][0] += inside == [False, True]
                if inside[0] and wait > LIMIT:
                    out[k][1].append(round(wait / LIMIT, 1))
            where, wait = (x, y), 0
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--seconds", type=float, default=240)
    a = ap.parse_args()
    ids = [int(i) for i in a.ids.split(",")]
    code = ('local o = "" + world.get_time().ticks; foreach (i in [%s]) { local c = convoy_x(i), p = c.get_pos();'
            ' o += " " + p.x + " " + p.y + " " + c.get_speed(); } return "row=" + o + ";";') % ",".join(map(str, ids))
    s, rows, end = Session(load_client(), a.port), [], time.monotonic() + a.seconds
    while time.monotonic() < end:
        text = s.squirrel(code)
        m = re.search(r"row=([^;]*);", text)
        if not m:
            raise SystemExit(f"[multilane_light_turn] 位置を読めない: {text}")
        v = [int(w) for w in m.group(1).split()]
        rows.append((v[0], list(zip(v[1::3], v[2::3], v[3::3]))))
        time.sleep(0.05)
    s.close()
    print(f"標本 {len(rows)} 回・{(rows[-1][0] - rows[0][0]) / LIMIT:.0f} 単位")
    for k, (n, waits) in count(rows, len(ids)).items():
        print(f"{k}: 交差点に入った {n} 回、中で止まった {len(waits)} 回 {waits}")


if __name__ == "__main__":
    main()
