"""列車を全部消してから、区画・場所ごとに同じ画角の背景を撮る。使い方: python -X utf8 bg.py <出力先>"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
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
    return mc.content_text(call("run_squirrel", {"code": code, "player_nr": 0}))


print(sq('local k=0; foreach(c in world.get_convoy_list()) { c.destroy(player_x(0)); k++; } return k'))
sq("debug.set_game_speed(1); return 1")
time.sleep(3)
SPOTS = {"stA": (24, 0), "diag": (38, 4), "stM": (45, 8), "curve1": (50, 8), "curve2": (50, 16),
         "slope1": (63, 16), "slope2": (69, 16), "portalW": (74, 16), "portalE": (78, 16), "bridge": (85, 16), "stB": (93, 16)}
for o, by in {0: 40, 8: 70, 10: 100, 13: 130}.items():
    for name, (x, y) in SPOTS.items():
        sq(f"gui.close_all_windows(); gui.set_zoom(3); local z=square_x({x},{by + y}).get_ground_tile().z; gui.jump(coord3d({x},{by + y},z)); return z")
        time.sleep(0.4)
        mc.save_capture(call("capture_screen", {}), OUT / f"o{o:02d}_{name}.png")
print("ok")
