"""6 車線の中央分離帯の植栽の見本（#1091）を敷いて、車が来た瞬間に撮る。見本だけの道具で、本番の手順には入れない。

使い方（addons/ami で。先に blender/refine/median6_trial.py で描き、work/1091/trial6.pak を組み、game.sh で EXTRA_PAKS に渡して起動しておく）:
    python -X utf8 ingame/median6_trial.py --port 47310 --lay            # 区画 7 つ × 温暖・降雪を敷く
    python -X utf8 ingame/median6_trial.py --port 47310 --shoot W N JW   # 場所ごとに撮る（work/1091/shots/<気候>_<案>_<場所>.png）
場所: W 西の腕の直線（東西）・N 北の腕の直線（南北）・JW 西の腕の交差点の手前・JN 北の腕の交差点の手前。
撮る条件: その場所の真ん中の列に、向きの違う車が --cars 通り居る（1 = どちらか、2 = 両方の向き。0 なら待たない）。居る間は速さを 1/16 に落とす。
"""
import argparse
import os
import pathlib
import re
import time

from catalog import load_client
from state_shot import Session, jump_code

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "work" / "1091" / os.environ.get("SHOTS", "shots")
PLOTS = ["old", "ax", "bx", "cx", "ay", "by", "cy"]
STRIDE, OY = 34, 24
CLIMATES = {"summer": 24, "snow": 540}
# 場所 → (見る中心, 車を探すタイル)
SPOTS = {"W": ((3, 9), [(x, 9) for x in range(2, 5)]), "N": ((9, 3), [(9, y) for y in range(2, 5)]),
         "E": ((15, 9), [(x, 9) for x in range(14, 17)]), "S": ((9, 15), [(9, y) for y in range(14, 17)]),
         "JW": ((6, 9), [(x, 9) for x in range(5, 8)]), "JN": ((9, 6), [(9, y) for y in range(5, 8)]),
         "JE": ((12, 9), [(x, 9) for x in range(11, 14)]), "JS": ((9, 12), [(9, y) for y in range(11, 14)])}


def script(idx, ox):
    text = (HERE / "median6_trial.nut").read_text(encoding="utf-8").replace("\r", "")
    text = re.sub(r"(?m)^local IDX = \d+;", f"local IDX = {idx};", text)
    text = re.sub(r"(?m)^local OX = \d+;", f"local OX = {ox};", text)
    text = re.sub(r"(?m)^local OY = \d+;", f"local OY = {OY};", text)
    return "\n".join(ln.strip() for ln in text.split("\n") if ln.strip() and not ln.strip().startswith("//"))


def positions(s):
    t = s.squirrel('local o = "p "; foreach (c in world.get_convoy_list()) { local q = c.get_pos(); o += q.x + ":" + q.y + ":" + c.get_speed() + " "; } return o;')
    return [tuple(map(int, m)) for m in re.findall(r"(\d+):(\d+):(\d+)", t)]


def measure(s, plot, spot, frames, zoom):
    """真ん中の列を走る車が、画面で分離帯の中心から何単位（タイル 1 辺 10）の所に描かれるかを測る。背景は全部の回の画素の中央値。
    東西は s = Y - X / 2、南北は s = Y + X / 2 が道に沿って一定で、横位置 1 単位は 6.4px（等倍）。車体の塊ごとに、手前の縁（s の最大）と奥の縁（s の最小。
    屋根の高さを含む）を出す。奥・手前の車線で分ける。中心 s0 は、路側線（±3.37）の 2 本の中ほど"""
    import numpy as np
    from PIL import Image
    ox = CLIMATES["summer"] + STRIDE * PLOTS.index(plot)
    (cx, cy), _ = SPOTS[spot]
    s.squirrel(jump_code(ox + cx, OY + cy, zoom))
    ims = []
    tmp = OUT / "measure.png"
    for _ in range(frames):
        time.sleep(0.5)
        s.capture(str(tmp))
        ims.append(np.asarray(Image.open(tmp).convert("RGB")).astype(np.int16)[380:620, 640:960])
    a = np.stack(ims)
    bg = np.median(a, axis=0)
    yy, xx = np.indices(bg.shape[:2])
    ss = (yy - xx / 2) if spot in "WE" else (yy + xx / 2)
    lum = bg.mean(axis=2)
    prof = {k: lum[(ss >= k) & (ss < k + 1)].mean() for k in range(int(ss.min()) + 40, int(ss.max()) - 40)}
    print("明るい帯（s: 平均の明るさ）", [(k, round(v)) for k, v in prof.items() if v > 75])
    rows = []
    for f in a:
        m = np.abs(f - bg).max(axis=2) > 40
        seen = np.zeros_like(m)
        for y, x in zip(*np.nonzero(m)):
            if seen[y, x]:
                continue
            st, pts = [(y, x)], []
            seen[y, x] = True
            while st:
                v, u = st.pop()
                pts.append((v, u))
                for dv in (-2, -1, 0, 1, 2):
                    for du in (-2, -1, 0, 1, 2):
                        q = (v + dv, u + du)
                        if 0 <= q[0] < m.shape[0] and 0 <= q[1] < m.shape[1] and m[q] and not seen[q]:
                            seen[q] = True
                            st.append(q)
            if len(pts) < 150 or any(v in (0, m.shape[0] - 1) or u in (0, m.shape[1] - 1) for v, u in pts):
                continue
            val = [ss[p] for p in pts]
            rows.append((round(float(np.percentile(val, 1)), 1), round(float(np.percentile(val, 99)), 1), len(pts)))
    print(plot, spot, "車体の塊 (s の最小, s の最大, 画素数):", sorted(set(rows)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--lay", action="store_true")
    ap.add_argument("--shoot", nargs="*", default=[])
    ap.add_argument("--plots", nargs="*", default=PLOTS)
    ap.add_argument("--climates", nargs="*", default=list(CLIMATES))
    ap.add_argument("--cars", type=int, default=2)
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--wait", type=float, default=40)
    ap.add_argument("--tag", default="")
    ap.add_argument("--measure", nargs="*", default=[], help="案:場所（例 ax:W）。車の横位置を測る")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    s = Session(load_client(), a.port)
    if a.lay:
        for cl in a.climates:
            for p in a.plots:
                i = PLOTS.index(p)
                r = s.call(None, "tools/call", {"name": "run_squirrel", "arguments": {"code": script(i, CLIMATES[cl] + STRIDE * i), "player_nr": 0}}, 200.0)
                print(cl, p, s.m.content_text(r)[:600], flush=True)
    for m in a.measure:
        measure(s, *m.split(":"), 60, a.zoom)
    for cl in a.climates if a.shoot else []:
        for p in a.plots:
            ox = CLIMATES[cl] + STRIDE * PLOTS.index(p)
            for k in a.shoot:
                (cx, cy), tiles = SPOTS[k]
                tiles = {(ox + x, OY + y) for x, y in tiles}
                s.squirrel("debug.set_game_speed(1); return 1;")
                s.squirrel(jump_code(ox + cx, OY + cy, a.zoom))
                last, head = {}, {}
                end, best = time.monotonic() + a.wait, 0
                path = OUT / f"{cl}_{p}_{k}{a.tag}.png"
                while time.monotonic() < end:
                    now = positions(s)
                    for i, (x, y, _) in enumerate(now):  # 進む向き（タイルが変わったときに分かる）
                        if i in last and last[i] != (x, y):
                            head[i] = (x + y) > sum(last[i])
                        last[i] = (x, y)
                    n = len({head.get(i) for i, (x, y, _) in enumerate(now) if (x, y) in tiles} - {None})
                    if n > best or (a.cars == 0):
                        s.squirrel("debug.set_game_speed(0); return 1;")
                        time.sleep(0.25)
                        s.capture(str(path))
                        best = n
                        s.squirrel("debug.set_game_speed(1); return 1;")
                    if best >= a.cars:
                        break
                    time.sleep(0.05)
                if best == 0 and a.cars:  # 時間内に来なければ、車なしで撮る（前の回の絵を残さない）
                    s.capture(str(path))
                print(path.name, "cars", best, flush=True)
    s.squirrel("debug.set_game_speed(1); return 1;")
    s.close()


if __name__ == "__main__":
    os.chdir(HERE.parent)
    main()
