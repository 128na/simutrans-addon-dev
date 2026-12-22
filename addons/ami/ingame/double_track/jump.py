"""1 両の遅い車両を o=0・8・13 の区画に走らせ、カーブ（curve1）と斜めの入口（entry）を通る間を細かく撮る。
使い方: python -X utf8 jump.py <出力先> [秒]"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

OUT = Path(sys.argv[1])
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 300
(OUT / "shots").mkdir(parents=True, exist_ok=True)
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


BLOCKS = {0: 40, 8: 70, 13: 130}
for y in BLOCKS.values():
    print(sq('local pl=player_x(0); local m={}; foreach(v in vehicle_desc_x.get_available_vehicles(wt_rail)) m[v.get_name()]<-v; '
             f'local d=depot_x(20,{y},0); d.append_vehicle(pl,convoy_x(0),m["CPH_Motorcar"]); local l=d.get_convoy_list(); local c=l[l.len()-1]; '
             f'c.change_schedule(pl,schedule_x(wt_rail,[schedule_entry_x(coord3d(93,{y + 16},0),0,0),schedule_entry_x(coord3d(24,{y},0),0,0)])); '
             'd.start_convoy(pl,c); return c.get_vehicles().len()'))
WIN = {"curve1": (50, 8), "entry": (35, 1)}
POS = 'local s=""; foreach(c in world.get_convoy_list()) { local p=c.get_pos(); s+=p.x+","+p.y+";"; } return s'
log = open(OUT / "log.jsonl", "a", encoding="utf-8")
end, frame = time.time() + SECS, 0
while time.time() < end:
    sq("debug.set_game_speed(1); return 1")
    time.sleep(0.02)
    sq("debug.set_game_speed(0); return 1")
    for item in sq(POS).split(";"):
        if not item:
            continue
        x, y = map(int, item.split(","))
        o = next((o for o, by in BLOCKS.items() if by - 2 <= y <= by + 17), None)
        if o is None:
            continue
        for name, (cx, cy) in WIN.items():
            if abs(x - cx) <= 2 and abs(y - BLOCKS[o] - cy) <= 2:
                frame += 1
                sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({cx},{BLOCKS[o] + cy},0)); return 1")
                time.sleep(0.2)
                fn = f"o{o:02d}_{name}_{frame:05d}.png"
                mc.save_capture(call("capture_screen", {}), OUT / "shots" / fn)
                log.write(json.dumps({"file": fn, "o": o, "spot": name, "pos": [x, y - BLOCKS[o]]}) + "\n")
                log.flush()
    if frame > 1500:
        break
sq("debug.set_game_speed(1); return 1")
print(frame, "frames")
