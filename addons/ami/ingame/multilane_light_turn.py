"""4・6 車線向けの信号機（#1144）の置き方で、車が詰まらず、交差点の中で止まらないかを測る。見本は multilane_light_turn.nut（置き方と形もそこ）。

使い方（アドオンのディレクトリで）:
  PORT=47300 NUT=ingame/multilane_light_turn.nut bash ingame/game.sh > work/turn.log   … 起動して敷く
  python -X utf8 ingame/multilane_light_turn.py --port 47300 --log work/turn.log --seconds 600
数えるもの（時間の単位は 1024 ティック。約 1 秒）:
  入     交差点のマスへ入った回数
  赤で   信号の無いマスから、進む向きが青でない間に、信号のマスか交差点のマスへ進んだ回数（信号のマスにいる車は赤でも進むのが本体の決まりなので、入れない）
  中で   交差点を通る間に、時速 4km 以下で同じマスに 1 単位より長くいた回数（記録の終わりにまだ中で止まっている車も数える）
  不動   記録の終わりに、180 単位より長く同じマスにいる編成の数（詰まり）
終了コード: 0 = --plan の名前で始まる行（既定は配る説明の置き方 fill）がどれも、20 回以上入り、赤で・中で・不動が 0。1 = そうでない。
交差点の中の柱なしを省いた形は --plan open で判定すると 1 になる（柱なしが要ることの確かめ）。
"""
import argparse
import pathlib
import re
import sys
import time

from catalog import load_client
from state_shot import Session

UNIT = 1024
JAM = 180
MIN_ENTRIES = 20


def green(ticks):
    """青の向き。既定の周期（南北の青 16・黄 2・東西の青 16・黄 2）"""
    p = (ticks >> 10) % 36
    return "NS" if p < 16 else "EW" if 18 <= p < 34 else None


def count(rows, cars, box, lit):
    """rows = [(ticks, [(x, y, 速さ), …])]、cars = 列の番号、box = (x, y, 南北の道の数, 東西の道の数)、lit = 信号のマス → (入, 赤で, 中で, 不動)"""
    x, y, nx, ny = box
    inside = lambda p: x <= p[0] < x + nx and y <= p[1] < y + ny
    entered = red = stopped = jammed = 0
    for k in cars:
        prev, since, slow, waited = rows[0][1][k][:2], rows[0][0], 0, False
        for (t0, _), (t1, now) in zip(rows, rows[1:]):
            p = now[k][:2]
            if p == prev:
                slow += t1 - t0 if now[k][2] <= 4 else 0
                continue
            waited = waited or (inside(prev) and slow > UNIT)
            if inside(p) and not inside(prev):
                entered += 1
            if (inside(p) or p in lit) and not inside(prev) and prev not in lit:
                red += ("NS" if x <= prev[0] < x + nx else "EW") not in (green(t0), green(t1))
            if inside(prev) and not inside(p):
                stopped += waited
                waited = False
            prev, since, slow = p, t1, 0
        stopped += inside(prev) and (waited or slow > UNIT)
        jammed += rows[-1][0] - since > JAM * UNIT
    return entered, red, stopped, jammed


def record(port, ids, seconds):
    code = ('local o = "" + world.get_time().ticks; foreach (i in [%s]) { local c = convoy_x(i), p = c.get_pos();'
            ' o += " " + p.x + " " + p.y + " " + c.get_speed(); } return "row=" + o + ";";') % ",".join(map(str, ids))
    s, rows, end = Session(load_client(), port), [], time.monotonic() + seconds
    while time.monotonic() < end:
        text = s.squirrel(code)
        m = re.search(r"row=([^;]*);", text)
        if not m:
            raise SystemExit(f"[multilane_light_turn] 位置を読めない: {text}")
        v = [int(w) for w in m.group(1).split()]
        rows.append((v[0], list(zip(v[1::3], v[2::3], v[3::3]))))
        time.sleep(0.03)
    s.close()
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--log", required=True, help="nut の返り値を書いたファイル")
    ap.add_argument("--seconds", type=float, default=600)
    ap.add_argument("--plan", default="fill", help="判定する行の名前の始まり（fill・fill_ow・fill_tw・open）")
    a = ap.parse_args()
    if a.seconds <= JAM:
        ap.error(f"--seconds は {JAM} より長くする（詰まりを見分けられない）")
    text = pathlib.Path(a.log).read_text(encoding="utf-8")
    groups = re.findall(r"group=(\w+) (\d+) (\d+) (\d+) (\d+) ([\d:,]+) ([\d,]+)", text)
    if not re.search(r'"ok\b', text) or not any(g[0].startswith(a.plan) for g in groups):
        raise SystemExit(f"[multilane_light_turn] 見本が敷けていないか、{a.plan} の行が無い: {a.log}")
    ids = [int(i) for g in groups for i in g[6].split(",") if i]
    rows = record(a.port, ids, a.seconds)
    span = (rows[-1][0] - rows[0][0]) / UNIT
    print(f"標本 {len(rows)} 回・{span:.0f} 単位")
    if span <= JAM:  # ゲームが遅いと、実時間が足りてもゲーム内の時間が足りない
        raise SystemExit(f"[multilane_light_turn] 記録が {JAM} 単位以下で、詰まりを見分けられない。--seconds を長くする")
    bad, base = [], 0
    for name, *box, lit, cars in groups:
        n = cars.count(",")
        lit = {tuple(map(int, p.split(":"))) for p in lit.split(",") if p}
        entered, red, stopped, jammed = count(rows, range(base, base + n), tuple(map(int, box)), lit)
        base += n
        ok = entered >= MIN_ENTRIES and not (red or stopped or jammed)
        print(f"{name}: 台数 {n}・入 {entered}・赤で {red}・中で {stopped}・不動 {jammed} {'ok' if ok else 'NG'}")
        if name.startswith(a.plan) and not ok:
            bad.append(name)
    print(f"{a.plan}: " + ("NG " + " ".join(bad) if bad else "ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
