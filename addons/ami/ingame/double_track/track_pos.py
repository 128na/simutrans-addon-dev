"""列車の先頭の位置と状態を 0.3 秒ごとに記録する。使い方: python -X utf8 track_pos.py <秒数> <区画の Y>"""
import json
import os
import sys
import time

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

sock = mc.connect(["::1", "127.0.0.1"], 47300, 10)
mc.send(sock, {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
    "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "survey", "version": "1"}}})
mc.read_responses(sock, {0}, 10)
n = 0


def sq(code):
    global n
    n += 1
    mc.send(sock, {"jsonrpc": "2.0", "id": n, "method": "tools/call",
                   "params": {"name": "run_squirrel", "arguments": {"code": code, "player_nr": 0}}})
    return mc.content_text(mc.read_responses(sock, {n}, 30)[n])


Y = int(sys.argv[2])
CODE = ('local s=""; foreach(c in world.get_convoy_list()) { local p=c.get_pos(); if(p.y<%d||p.y>%d) continue; '
        's+=(c.get_vehicles()[0].get_name()=="Haru_HST"?"E":"W")+" "+p.x+","+(p.y-%d)+" st"+c.get_state()+" v"+c.get_speed()+" | "; } return s') % (Y - 2, Y + 17, Y)
sq("debug.set_game_speed(1); return 1")
end = time.time() + float(sys.argv[1])
last = None
while time.time() < end:
    r = json.loads(sq(CODE))["result"]
    if r != last:
        print(r, flush=True)
        last = r
    time.sleep(0.3)
