"""2 編成の位置を追い、近づいたら撮る。使い方: python -X utf8 meet.py <port> <秒> <出力の頭>"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

port, secs, head = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
sock = mc.connect(["::1", "127.0.0.1"], port, 10)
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
    return json.loads(mc.content_text(call("run_squirrel", {"code": code, "player_nr": 0})))


POS = ('local s=""; foreach(c in world.get_convoy_list()) s+=c.get_pos().x+","+c.get_pos().y+","+c.get_pos().z+","+c.get_state()+","+c.get_speed()+";"; return s')
end = time.time() + secs
last = None
shots = 0
near_prev = False
while time.time() < end:
    r = sq(POS).get("result")
    if r != last:
        print(r, flush=True)
        last = r
    p = [list(map(int, s.split(","))) for s in r.split(";") if s]
    near = len(p) >= 2 and abs(p[0][0] - p[1][0]) + abs(p[0][1] - p[1][1]) <= 4
    if near and shots < 6:
        x, y = p[0][0], p[0][1]
        out = os.path.abspath(f"{head}_{shots}.png")
        sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1;")
        time.sleep(0.25)
        mc.save_capture(call("capture_screen", {}), Path(out))
        print("shot", out, x, y, flush=True)
        shots += 1
    time.sleep(0.4)
