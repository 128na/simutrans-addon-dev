"""横向きの斜め（中央 (38,Y+8)）を、列車がいるコマとすれ違いのコマで撮る。使い方: python -X utf8 diag2.py [秒]"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

OUT = Path("work/1103/diag2")
OUT.mkdir(parents=True, exist_ok=True)
SECS = float(sys.argv[1]) if len(sys.argv) > 1 else 200
BLOCKS = {8: 200, 13: 240}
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


def shot(y, name, at=(38, None)):
    ty = at[1] if at[1] is not None else y + 8
    sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({at[0]},{ty},0)); return 1")
    time.sleep(0.2)
    mc.save_capture(call("capture_screen", {}), OUT / name)


POS = 'local s=""; foreach(c in world.get_convoy_list()) { local p=c.get_pos(); s+=p.x+","+p.y+","+c.get_state()+";"; } return s'
for o, y in BLOCKS.items():
    shot(y, f"bg_o{o:02d}.png")  # 敷いた直後は車両が車庫の中
end, frame, count, last = time.time() + SECS, 0, {}, {}
started = False
log = open(OUT / "log.jsonl", "a", encoding="utf-8")
while time.time() < end and (not started or sum(count.values()) < 440):
    sq("debug.set_game_speed(1); return 1")
    started = True
    time.sleep(0.05)
    sq("debug.set_game_speed(0); return 1")
    pos = [tuple(map(int, s.split(","))) for s in sq(POS).split(";") if s]
    print([p for p in pos], file=sys.stderr) if frame % 10 == 0 else None
    for o, y in BLOCKS.items():
        near = [p for p in pos if y <= p[1] <= y + 16 and 30 <= p[0] <= 46]
        if not near or count.get(o, 0) >= 220:
            continue
        kind = "meet" if len(near) >= 2 else "one"
        frame += 1
        count[o] = count.get(o, 0) + 1
        fn = f"o{o:02d}_{kind}_{frame:04d}.png"
        shot(y, fn, (near[0][0], near[0][1]) if len(near) < 2 else ((near[0][0] + near[1][0]) // 2, (near[0][1] + near[1][1]) // 2))
        log.write(json.dumps({"file": fn, "pos": near}) + "\n")
sq("debug.set_game_speed(1); return 1")
print(count, frame)
