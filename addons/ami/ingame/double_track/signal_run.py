"""信号の区画（47301）で、東からの列車を出し、位置と状態を記録する。使い方: python -X utf8 signal_run.py <two_ways 0|1> <秒>"""
import json
import os
import sys
import time

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

sock = mc.connect(["::1", "127.0.0.1"], 47301, 10)
mc.send(sock, {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
    "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "survey", "version": "1"}}})
mc.read_responses(sock, {0}, 10)
n = 0


def sq(code):
    global n
    n += 1
    mc.send(sock, {"jsonrpc": "2.0", "id": n, "method": "tools/call",
                   "params": {"name": "run_squirrel", "arguments": {"code": code, "player_nr": 0}}})
    return mc.content_text(mc.read_responses(sock, {n}, 60)[n])


two = int(sys.argv[1])
print(sq(f'local s=""; foreach(x in [35,55]) {{ s+=command_x.set_two_ways(player_x(0), coord3d(x,40,0), {two}) + ";"; '
         's+=x+" two="+tile_x(x,40,0).find_object(mo_signal).get_two_ways()+" "; } return s'))
MK = ('local pl=player_x(0); local m={}; foreach(v in vehicle_desc_x.get_available_vehicles(wt_rail)) m[v.get_name()]<-v; '
      'local d=depot_x(70,40,0); d.append_vehicle(pl,convoy_x(0),m["Haru_HST"]); local l=d.get_convoy_list(); local c=l[l.len()-1]; '
      'd.append_vehicle(pl,c,m["Haru_HST_rear"]); c.change_schedule(pl,schedule_x(wt_rail,[schedule_entry_x(coord3d(23,40,0),0,0),'
      'schedule_entry_x(coord3d(66,40,0),0,0)])); d.start_convoy(pl,c); return world.get_convoy_list().get_count()')
if len(sys.argv) > 3:
    print(sq(MK))
POS = ('local s=""; foreach(c in world.get_convoy_list()) s+=c.get_pos().x+" st"+c.get_state()+" v"+c.get_speed()+" | "; return s')
end = time.time() + float(sys.argv[2])
last = None
while time.time() < end:
    r = json.loads(sq(POS))["result"]
    if r != last:
        print(r, flush=True)
        last = r
    time.sleep(0.5)
