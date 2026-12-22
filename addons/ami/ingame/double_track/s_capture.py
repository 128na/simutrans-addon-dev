"""見本の 4 区画（a/b × 夏/雪）を撮る。列車が出る前に背景を撮り、そのあと列車が見せ場に来たコマを撮る。
使い方: python -X utf8 s_capture.py [秒]。出力: work/1103/s/{bg_*,*.png,log.jsonl}"""
import os
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

OUT = Path("work/1103/s")
OUT.mkdir(parents=True, exist_ok=True)
SECS = float(sys.argv[1]) if len(sys.argv) > 1 else 420
BLOCKS = {"a": (0, 40), "b": (0, 110), "as": (512, 40), "bs": (512, 110)}
SPOTS = {"straight": (31, 0), "diagV": (38, 4), "corner": (50, 9), "slope1": (63, 16), "slope2": (69, 16),
         "tee": (56, 18), "cross": (86, 16), "hdiag": (38, 38)}
sock = mc.connect(["::1", "127.0.0.1"], 47300, 10)
mc.send(sock, {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
    "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "survey", "version": "1"}}})
mc.read_responses(sock, {0}, 10)
n = 0


def call(name, args):
    global n
    n += 1
    mc.send(sock, {"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return mc.read_responses(sock, {n}, 60)[n]


def sq(code):
    return json.loads(mc.content_text(call("run_squirrel", {"code": code, "player_nr": 0})))["result"]


def shot(x, y, name):
    sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(0.25)
    mc.save_capture(call("capture_screen", {}), OUT / name)


POS = 'local s=""; foreach(c in world.get_convoy_list()) { local p=c.get_pos(); s+=p.x+","+p.y+","+c.get_state()+";"; } return s'
sq("debug.set_game_speed(0); return 1")
for b, (xb, yb) in BLOCKS.items():
    for s, (x, y) in SPOTS.items():
        shot(xb + x, yb + y, f"bg_{b}_{s}.png")
log = open(OUT / "log.jsonl", "a", encoding="utf-8")
end, frame, count = time.time() + SECS, 0, {}
while time.time() < end:
    sq("debug.set_game_speed(1); return 1")
    time.sleep(0.1)
    sq("debug.set_game_speed(0); return 1")
    pos = [tuple(map(int, s.split(","))) for s in sq(POS).split(";") if s]
    best = None
    for b, (xb, yb) in BLOCKS.items():
        for s, (x, y) in SPOTS.items():
            r = 5 if s == "hdiag" else 3
            near = [p for p in pos if abs(p[0] - (xb + x)) <= r and abs(p[1] - (yb + y)) <= r]
            if not near:
                continue
            key = (b, s, min(len(near), 2))
            if count.get(key, 0) >= (30 if key[2] == 2 or s == "hdiag" else 8):
                continue
            if best is None or count.get(key, 0) < count.get(best[0], 0):
                best = (key, xb + x, yb + y, near)
    if best:
        key, x, y, near = best
        count[key] = count.get(key, 0) + 1
        frame += 1
        fn = f"{key[0]}_{key[1]}_{key[2]}_{frame:04d}.png"
        shot(x, y, fn)
        log.write(json.dumps({"file": fn, "b": key[0], "spot": key[1], "n": key[2], "pos": near}) + "\n")
        log.flush()
sq("debug.set_game_speed(0); return 1")
print(frame, sorted((k, v) for k, v in count.items()))
print(pos)
