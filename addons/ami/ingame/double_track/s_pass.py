"""角で対向の列車がすれ違うところを追って撮る。使い方: python -X utf8 s_pass.py <W を先に出してから E を出すまでの歩数（10 で角に並ぶ）>"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

OUT = Path("work/1103/s")
BLOCKS = {"a": (0, 40), "b": (0, 110), "as": (512, 40), "bs": (512, 110)}
# 名前: (撮る中心, 先に出す側, 後の側を出すまでに先の側が進むマス数)
SPOTS = {"straight": ((31, 0), "E", 48), "hdiag": ((38, 38), "both", 0), "corner": ((50, 12), "E", 7), "slope1": ((63, 16), "W", 41), "slope2": ((69, 16), "W", 41)}
spot = "corner"
(cx, cy), first, lead = SPOTS[spot]
lead = int(sys.argv[1])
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
    text = mc.content_text(call("run_squirrel", {"code": code, "player_nr": 0}))
    return json.loads(text)["result"]


def make(which):
    """車庫に列車を作る（出さない）。作り方は s_trains.nut と同じ。"""
    loco = "RVg_R-100_(front_engine)" if which == "W" else "Haru_HST"
    cars = ["RVg_R-100_(carriage)", "RVg_R-100_(rear_engine)"] if which == "W" else ["Haru_HST_mid", "Haru_HST_rear"]
    code = "local pl=player_x(0); local m={}; foreach(v in vehicle_desc_x.get_available_vehicles(wt_rail)) m[v.get_name()]<-v; "
    for xb, yb in BLOCKS.values():
        dx, dy, tx, ty, fx, fy = (20, 0, 91, 16, 24, 0) if which == "W" else (93, 16, 24, 0, 91, 16)
        zb = 8 if xb else 0
        code += (f'{{ local d=depot_x({xb + dx},{yb + dy},{zb}); d.append_vehicle(pl,convoy_x(0),m["{loco}"]); '
                 'local l=d.get_convoy_list(); local c=l[l.len()-1]; '
                 + "".join(f'd.append_vehicle(pl,c,m["{v}"]); ' for v in cars)
                 + f'c.change_schedule(pl,schedule_x(wt_rail,[schedule_entry_x(coord3d({xb + tx},{yb + ty},{zb}),0,0),'
                 f'schedule_entry_x(coord3d({xb + fx},{yb + fy},{zb}),0,0)])); }} ')
    sq(code + "return 1")


def start(which):
    dx, dy = (20, 0) if which == "W" else (93, 16)
    code = "local pl=player_x(0); "
    for xb, yb in BLOCKS.values():
        code += f"{{ local d=depot_x({xb + dx},{yb + dy},{8 if xb else 0}); foreach(c in d.get_convoy_list()) d.start_convoy(pl,c); }} "
    sq(code + "return 1")


def convoys():
    res = sq('local s=""; foreach(c in world.get_convoy_list()) { local p=c.get_pos(); '
             's+=c.get_vehicles()[0].get_name()+","+p.x+","+p.y+","+c.get_state()+";"; } return s')
    out = []
    for item in res.split(";"):
        if item:
            name, x, y, st = item.split(",")
            out.append(("E" if name == "Haru_HST" else "W", int(x), int(y), int(st)))
    return out


def travelled(side, x, y):
    """block a の座標系（y は区画の行）で、車庫から進んだマス数。"""
    if side == "E":
        return 93 - x
    if y == 0:
        return x - 20
    if y < 8:
        return 14 + (x - 34) + y
    if y == 8 and x < 50:
        return 30 + x - 42
    if y < 16:
        return 38 + y - 8
    return 46 + x - 50


def step(sec):
    sq("debug.set_game_speed(1); return 1")
    time.sleep(sec)
    sq("debug.set_game_speed(0); return 1")



sq("debug.set_game_speed(0); foreach(c in world.get_convoy_list()) c.destroy(player_x(c.get_owner().nr)); return 1")
make("W")
make("E")
start("W")
for _ in range(lead):
    step(0.1)
start("E")
log = open(OUT / "pass.jsonl", "a", encoding="utf-8")
k = 0
for i in range(500):
    step(0.1)
    cv = convoys()
    a = {s: (x, y - 40, st) for s, x, y, st in cv if x < 512 and y < 90}
    log.write(json.dumps({"lead": lead, "i": i, "a": a}) + "\n")
    w, e = a.get("W"), a.get("E")
    if w and e and abs(w[0] - 50) <= 4 and abs(w[1] - 9) <= 4 and abs(e[0] - 50) <= 4 and abs(e[1] - 9) <= 4 and k < 30:
        k += 1
        for b, (xb, yb) in BLOCKS.items():
            sq(f"gui.close_all_windows(); gui.set_zoom(3); gui.jump(coord3d({xb + 50},{yb + 9},0)); return 1")
            time.sleep(0.2)
            mc.save_capture(call("capture_screen", {}), OUT / f"p_{b}_corner_{lead}_{k:02d}.png")
    if e and e[0] < 40 and w and w[1] > 10:
        break
print(lead, k, a)
