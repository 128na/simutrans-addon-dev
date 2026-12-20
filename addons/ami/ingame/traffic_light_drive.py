"""信号機の十字路の車の位置と信号の状態を時刻（ticks）つきで記録して、赤・黄で止まり青で動くかを数える（#891）。

使い方（アドオンのディレクトリで。ゲームは NUT=ingame/traffic_light_drive.nut bash ingame/game.sh で起動して敷いてある）:
  python -X utf8 ingame/traffic_light_drive.py --port 47300 --cross 70,50 --ns <南北の編成の番号> --ew <東西の編成の番号> --seconds 180 --out <記録の .tsv>
記録の行: ticks、信号の状態（0 南北が青・2 南北が黄・1 東西が青・3 東西が黄）、車ごとの x y 速さ(km/h)。
数えるのは、車が交差点の 1 つ手前のタイルから交差点のタイルへ進んだ回数（進む前後の信号の状態ごと）と、手前（進入する側）のタイルで速さ 4km/h 以下まで落ちて待っていた回数。
終了コード: 0 = どの車も、青でない状態のあいだに交差点へ進んだ例が無く、待ちと発進が 1 回以上ある。1 = そうでないか、読み取りの間に 2 タイル以上進んだ所がある
（交差点へ入る所を数え落としうるので、合格にしない）。
"""
import argparse
import sys
import time

from catalog import load_client
from state_shot import Session

GREEN = {"NS": 0, "EW": 1}


def probe_code(cx, cy, ns, ew):
    return (
        f'local t = world.get_time(); local g = square_x({cx}, {cy}).get_ground_tile().find_object(mo_roadsign);'
        f' local out = "" + t.ticks + " " + g.get_state();'
        f' foreach (i in [{ns}, {ew}]) {{ local c = convoy_x(i); local p = c.get_pos(); out += " " + p.x + " " + p.y + " " + c.get_speed(); }}'
        f' return "row=" + out + ";";'
    )


def read_rows(s, code, seconds):
    rows, end = [], time.monotonic() + seconds
    while time.monotonic() < end:
        text = s.squirrel(code)
        if "row=" not in text:
            raise SystemExit(f"[traffic_light_drive] 状態を読めない: {text}")
        v = [int(x) for x in text.split("row=", 1)[1].split(";", 1)[0].split()]
        if not rows or v[0] != rows[-1][0]:
            rows.append(v)
        time.sleep(0.05)
    return rows


def analyze(rows, name, col, cx, cy):
    """col: その車の x の列。交差点の 1 つ手前から交差点へ進んだ所と、手前で待った所を数える"""
    green = GREEN[name]
    passed, bad, waits = [], [], []
    wait_from = None
    came_from = None
    for prev, cur in zip(rows, rows[1:]):
        px, py = prev[col], prev[col + 1]
        x, y = cur[col], cur[col + 1]
        # 進入する側の隣: 1 つ前に読んだ別のタイルより交差点に近い（出口側の隣は、直前が交差点なので含めない）
        if (px, py) != (x, y):
            came_from = (px, py)
        near = abs(px - cx) + abs(py - cy) == 1
        before = near and came_from != (cx, cy)
        # 本体は信号の前で待つ編成に 1km/h の値を残す（0 にはならない）
        if before and cur[col + 2] <= 4 and prev[1] != green:
            wait_from = wait_from or cur
        if before and (x, y) == (cx, cy):
            passed.append((prev, cur))
            if prev[1] != green and cur[1] != green:
                bad.append((prev, cur))
            if wait_from:
                waits.append((wait_from, cur))
            wait_from = None
    return passed, bad, waits


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--cross", required=True)
    ap.add_argument("--ns", type=int, required=True)
    ap.add_argument("--ew", type=int, required=True)
    ap.add_argument("--seconds", type=float, default=180)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cx, cy = (int(v) for v in a.cross.split(","))
    s = Session(load_client(), a.port)
    try:
        rows = read_rows(s, probe_code(cx, cy, a.ns, a.ew), a.seconds)
    finally:
        s.close()
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("ticks\tstate\tns_x\tns_y\tns_kmh\tew_x\tew_y\tew_kmh\n")
        f.writelines("\t".join(map(str, r)) + "\n" for r in rows)
    ok = True
    print(f"samples={len(rows)} ticks={rows[0][0]}..{rows[-1][0]}")
    for name, col in (("NS", 2), ("EW", 5)):
        jumps = sum(abs(c[col] - p[col]) + abs(c[col + 1] - p[col + 1]) > 1 for p, c in zip(rows, rows[1:]))
        if jumps:
            print(f"{name}: 読み取りの間に 2 タイル以上進んだ所が {jumps} か所ある")
            ok = False
        passed, bad, waits = analyze(rows, name, col, cx, cy)
        states = sorted((p[1], c[1]) for p, c in passed)
        print(f"{name}: 交差点へ進んだ {len(passed)} 回（直前, 直後の状態 {states}）、青でないあいだに進んだ {len(bad)} 回、止まって待ってから進んだ {len(waits)} 回")
        for w, c in waits:
            print(f"  待ち: ticks {w[0]} 状態 {w[1]} で ({w[col]},{w[col+1]}) に速さ {w[col+2]}km/h → ticks {c[0]} 状態 {c[1]} で交差点へ（{(c[0]-w[0])/1024:.1f} 単位）")
        ok = ok and not bad and bool(waits)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
