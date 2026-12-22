"""#1103 の調べ用。敷いた 4 区画の列車が見せ場に来たコマと、対向の列車が近づいたコマを撮る。
ゲームは速さ 1 で短く進め、速さ 0 で止めて位置を読み、撮る（debug.set_game_speed）。
使い方: python -X utf8 capture.py <出力先> [秒数]。出力: <出力先>/shots/*.png と log.jsonl（コマごとの列車の位置）
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.environ["SIMUTRANS_DIR"] + "/.agents/skills/simutrans-mcp-gui-debug/scripts")
import mcp_client as mc  # noqa: E402

PORT = 47300
BLOCKS = {0: 40, 8: 70, 10: 100, 13: 130}
# 名前: (x, y のずれ)。撮る中心
SPOTS = {"stA": (24, 0), "diag": (38, 4), "stM": (45, 8), "curve1": (50, 8), "curve2": (50, 16),
         "slope1": (63, 16), "slope2": (69, 16), "portalW": (74, 16), "portalE": (78, 16), "bridge": (85, 16), "stB": (93, 16)}
MEET_ONLY = len(sys.argv) > 3
OUT = Path(sys.argv[1])
SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 420
(OUT / "shots").mkdir(parents=True, exist_ok=True)

sock = mc.connect(["::1", "127.0.0.1"], PORT, 10)
nid = 0


def call(name, args):
    global nid
    nid += 1
    mc.send(sock, {"jsonrpc": "2.0", "id": nid, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return mc.read_responses(sock, {nid}, 60)[nid]


def sq(code):
    return mc.content_text(call("run_squirrel", {"code": code, "player_nr": 0}))


def capture(path):
    mc.save_capture(call("capture_screen", {}), path)


mc.send(sock, {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
    "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "survey", "version": "1"}}})
mc.read_responses(sock, {0}, 10)

POS = ('local s=""; foreach(c in world.get_convoy_list()) { local p=c.get_pos(); local v=c.get_vehicles(); '
       'local t=v[0].get_name()=="Haru_HST"?"E":"W"; s+=t+","+p.x+","+p.y+","+p.z+","+c.get_state()+";"; } return s')

done, prev, frame, log = {}, {}, 0, open(OUT / "log.jsonl", "a", encoding="utf-8")
end = time.time() + SECS
while time.time() < end:
    sq("debug.set_game_speed(1); return 1")
    time.sleep(0.03 if MEET_ONLY else 0.12)
    sq("debug.set_game_speed(0); return 1")
    res = json.loads(sq(POS))["result"] if sq else ""
    trains = {}
    for item in res.split(";"):
        if not item:
            continue
        t, x, y, z, st = item.split(",")
        x, y, z = int(x), int(y), int(z)
        o = next((o for o, by in BLOCKS.items() if by - 2 <= y <= by + 17), None)
        if o is not None:
            trains.setdefault(o, {})[t] = (x, y - BLOCKS[o], z, int(st))
    for o, tr in trains.items():
        shots = []
        for t, (x, y, z, st) in tr.items():
            last = prev.get((o, t))
            head = prev.get((o, t, "head"), "?")
            if last and (x, y) != last[:2]:
                head = f"{x - last[0]:+d}{y - last[1]:+d}"
                prev[(o, t, "head")] = head
            prev[(o, t)] = (x, y)
            for name, (sx, sy) in ({} if MEET_ONLY else SPOTS).items():
                if abs(x - sx) <= 2 and abs(y - sy) <= 2:
                    key = (o, name, t)
                    if done.get(key, 0) < 4 and st not in (0,):
                        done[key] = done.get(key, 0) + 1
                        shots.append((name, t, (sx, sy), done[key]))
        if len(tr) == 2:
            (ax, ay, *_), (bx, by_, *_) = tr["W"], tr["E"]
            dist = abs(ax - bx) + abs(ay - by_)
            if dist <= (2 if MEET_ONLY else 5):
                key = (o, "meet", ax, ay, bx, by_)
                if done.get(key, 0) < (1 if MEET_ONLY else 3):
                    done[key] = done.get(key, 0) + 1
                    shots.append(("meet", "WE", ((ax + bx) // 2, (ay + by_) // 2), done[key]))
        for name, t, (cx, cy), k in shots:
            frame += 1
            by = BLOCKS[o]
            sq(f"gui.close_all_windows(); gui.set_zoom(3); local z=square_x({cx},{by + cy}).get_ground_tile().z; gui.jump(coord3d({cx},{by + cy},z)); return z")
            time.sleep(0.25)
            fn = f"o{o:02d}_{name}_{t}_{k}_{frame:04d}.png"
            capture(OUT / "shots" / fn)
            log.write(json.dumps({"file": fn, "o": o, "spot": name, "center": [cx, by + cy], "trains": tr}, ensure_ascii=False) + "\n")
            log.flush()
sq("debug.set_game_speed(1); return 1")
print(frame, "frames")
