"""s_joint.nut の区画（a は Y=180、b は Y=200）を撮る。車両が出る前と、走らせたときのコマ。"""
import os
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

OUT = Path("work/1103/s")
sock = mc.connect(["::1", "127.0.0.1"], 47300, 10)
mc.send(sock, {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
    "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "survey", "version": "1"}}})
mc.read_responses(sock, {0}, 10)
n = 0


def call(name, args):
    global n
    n += 1
    mc.send(sock, {"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return mc.read_responses(sock, {n}, 90)[n]


def sq(code):
    return json.loads(mc.content_text(call("run_squirrel", {"code": code, "player_nr": 0})))["result"]


def shot(x, y, name):
    sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({x},{y},0)); return 1")
    time.sleep(0.3)
    mc.save_capture(call("capture_screen", {}), OUT / name)


spots = {"joint": (32, 0), "wall1": (26, 6), "wall2": (37, 6), "base": (45, 6)}
for b, y0 in (("a", 180), ("b", 200)):
    for s, (x, y) in spots.items():
        shot(x, y0 + y, f"j_{b}_{s}_bg.png")
for i in range(25):
    sq("debug.set_game_speed(1); return 1")
    time.sleep(0.6)
    sq("debug.set_game_speed(0); return 1")
    for b, y0 in (("a", 180), ("b", 200)):
        for s, (x, y) in spots.items():
            if i % 3 == 0:
                shot(x, y0 + y, f"j_{b}_{s}_{i:02d}.png")
print("done")
