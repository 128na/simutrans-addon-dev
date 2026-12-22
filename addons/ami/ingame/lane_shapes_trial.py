"""1 レーン道路（ami_road_expressway_lane_front・_back）を走る向きで敷き分けて、バスの走る所を重ね撮りする（#1088）。

敷き分け（左側通行）: 直線は南・西へ走るなら front、北・東へ走るなら back。カーブの角は南北の脚と同じ道路。縦の階段は南へ進むなら front、
北へ進むなら back で、両端の直線は直線の決まりのまま。--mode one は比べ用で、1 本の道路（南北の脚の道路）で全部を敷く。
--mode relay は、全部を 1 本の道路で敷いてから、東西の直線だけを角の 1 つ手前まで反対の道路で敷き直す（遊ぶ人向けの手順。カーブと階段だけ）。
使い方（アドオンのディレクトリで。ゲームは NUT 無しの ingame/game.sh で起動しておく）:
  python -X utf8 ingame/lane_shapes_trial.py --port 47401 --mode split --out <出力のフォルダ> [--only curve_,stair_] [--ox 532] [--no-drive]
場面ごとに 16 x 16 タイルの区画へ敷き、車のいない絵（<場面>_bg.png）と、行きの車をタイルが変わるごとに撮って重ねた絵（<場面>.png）を書く。
敷いた道路の名前（角・階段のタイル）が思ったとおりかも見る。終了コード: 0 = 全部走って名前も合う、1 = そうでない。
"""
import argparse
import os
import re
import sys
import time

import numpy as np
from PIL import Image

from catalog import load_client
from state_shot import Session, jump_code

DIR = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}
OPP = {"n": "s", "s": "n", "e": "w", "w": "e"}
ARM = 5  # 腕の長さ（端は車庫、1 つ内は停留所）
STEP = 16


def road(move):
    """move（n・e・s・w）へ走る直線の道路"""
    return "front" if move in "sw" else "back"


def at(d, n, o=(0, 0)):
    return o[0] + DIR[d][0] * n, o[1] + DIR[d][1] * n


def curve(a, b, wrong=False):
    """腕 a から入って腕 b へ出るカーブ。wrong は東西の脚を後に敷いた物（角が東西の脚の道路になる）"""
    legs = [(at(a, ARM), (0, 0), road(OPP[a]), "line"), ((0, 0), at(b, ARM), road(b), "line")]
    legs.sort(key=lambda g: (g[0][1] != g[1][1]) != wrong)  # 東西が先、南北が後（wrong は逆）
    return dict(legs=legs, depot=at(a, ARM), stops=[at(a, ARM - 1), at(b, ARM - 1)], one=road(OPP[a] if a in "ns" else b), check=[((0, 0), legs[-1][2])])


def tee(move, arm, merge):
    """move へ走る本線と、腕 arm への分かれ（merge は腕 arm からの合流）。枝を先、本線を後に敷く"""
    a, b = (arm, move) if merge else (OPP[move], arm)
    legs = [(at(arm, ARM), (0, 0), road(OPP[arm] if merge else arm), "line"), (at(OPP[move], ARM), at(move, ARM), road(move), "line")]
    return dict(legs=legs, depot=at(a, ARM), stops=[at(a, ARM - 1), at(b, ARM - 1)], one=road(move), check=[((0, 0), road(move))])


def cross(ns, ew, a, b):
    """ns へ走る道と ew へ走る道の十字を、腕 a から腕 b へ走る。東西を先、南北を後に敷く"""
    legs = [(at(OPP[m], ARM), at(m, ARM), road(m), "line") for m in (ew, ns)]
    return dict(legs=legs, depot=at(a, ARM), stops=[at(a, ARM - 1), at(b, ARM - 1)], one=road(ns), check=[((0, 0), road(ns))])


def stair(d1, d2, n=6):
    """d1 へ直線、d2・d1 と交互に n 歩の階段、直線。両端の直線を先に敷き、階段を後に 1 タイルずつ敷く（端から端までを
    1 回で敷くと、本体の経路の探し方で、曲がりの続かない道になることがある）"""
    p = (-(DIR[d1][0] + DIR[d2][0]) * (n // 4), -(DIR[d1][1] + DIR[d2][1]) * (n // 4))
    ts = [p]
    for k in range(n):
        ts.append(at((d2, d1)[k % 2], 1, ts[-1]))
    last = d1 if n % 2 else d2
    r = road(d1 if d1 in "ns" else d2)
    start, end = at(OPP[d1], ARM, ts[0]), at(last, ARM, ts[-1])
    legs = [(start, ts[0], road(d1), "line"), (ts[-1], end, road(last), "line"), (ts, None, r, "stair")]
    return dict(legs=legs, depot=start, stops=[at(OPP[d1], ARM - 1, ts[0]), at(last, ARM - 1, ts[-1])], one=r, check=[(t, r) for t in ts])


def courses():
    out = {}
    for c in ("ne", "sw", "nw", "se"):
        for a, b in (c, c[::-1]):
            out[f"curve_{a}{b}"] = curve(a, b)
            if c in ("ne", "sw"):
                out[f"wrong_{a}{b}"] = curve(a, b, True)
    for d in ("es", "se", "wn", "nw", "ws", "sw", "en", "ne"):
        out[f"stair_{d}"] = stair(*d)
    for m in "snwe":
        for arm in ("ew" if m in "ns" else "ns"):
            for g in (False, True):
                out[f"tee_{m}_{'from' if g else 'to'}_{arm}"] = tee(m, arm, g)
    for ns, ew, a, b in (("s", "e", "n", "s"), ("s", "e", "w", "e"), ("s", "e", "n", "e"), ("s", "e", "w", "s"), ("s", "w", "n", "w"), ("s", "w", "e", "s")):
        out[f"cross_{ns}{ew}_{a}{b}"] = cross(ns, ew, a, b)
    return out


def lay_code(c, mode, ox, oy):
    """1 区画を敷く nut。返り値は「err=…;way=<名前>,…;cnv=<番号>」"""
    p = lambda t: f"g({ox + t[0]},{oy + t[1]})"
    way = lambda r: "ami_road_expressway_lane_" + (c["one"] if mode == "one" else r)
    s = ['local pl = player_x(0); local err = ""; local ways = "";',
         "local g = function(x, y) { local t = square_x(x, y).get_ground_tile(); return coord3d(x, y, t.z); };",
         'local chk = function(w, v) { if (v != null) err += w + "=[" + v + "] "; };']
    legs = c["legs"]
    if mode == "relay":  # まず全部を角・階段の道路で敷き、東西の直線だけを、角の 1 つ手前まで反対の道路で敷き直す
        legs = [(a, b, c["one"], k) for a, b, r, k in legs]
        for a, b, r, k in c["legs"]:
            if k == "line" and r != c["one"]:
                (far, near) = (a, b) if b in [t for t, _ in c["check"]] else (b, a)
                legs.append((far, (near[0] + (far[0] > near[0]) - (far[0] < near[0]), near[1]), r, "line"))
    for a, b, r, kind in legs:
        if kind == "stair":
            s += [f'chk("stair", command_x.build_way(pl, {p(t)}, {p(u)}, way_desc_x("{way(r)}"), true));' for t, u in zip(a, a[1:])]
        else:
            s.append(f'chk("line", command_x.build_way(pl, {p(a)}, {p(b)}, way_desc_x("{way(r)}"), true));')
    for t, _ in c["check"]:
        s.append(f'{{ local q = {p(t)}; local w = tile_x(q.x, q.y, q.z).find_object(mo_way); ways += (w == null ? "none" : w.get_desc().get_name()) + ","; }}')
    s.append("""local dd = null, sd = null, car = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { dd = d; break; }
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { sd = d; break; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_freight().get_name() == "Passagiere" && v.get_topspeed() >= 50
&& (car == null || v.get_topspeed() < car.get_topspeed())) car = v;""")
    s.append(f'local dp = {p(c["depot"])}; chk("depot", command_x.build_depot(pl, dp, dd));')
    s += [f'chk("stop", command_x.build_station(pl, {p(t)}, sd));' for t in c["stops"]]
    s.append('return "err=" + err + ";way=" + ways + ";";')
    return "\n".join(s), [way(r) for _, r in c["check"]]


def start_code(c, ox, oy):
    p = lambda t: f"g({ox + t[0]},{oy + t[1]})"
    return f"""local pl = player_x(0); local car = null;
local g = function(x, y) {{ local t = square_x(x, y).get_ground_tile(); return coord3d(x, y, t.z); }};
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_freight().get_name() == "Passagiere" && v.get_topspeed() >= 50
&& (car == null || v.get_topspeed() < car.get_topspeed())) car = v;
local dp = {p(c["depot"])}; local dep = depot_x(dp.x, dp.y, dp.z);
dep.append_vehicle(pl, convoy_x(0), car);
local l = dep.get_convoy_list(); local cnv = l[l.len() - 1];
cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x({p(c["stops"][0])}, 0, 0), schedule_entry_x({p(c["stops"][1])}, 0, 0)]));
dep.start_convoy(pl, cnv);
return "cnv=" + cnv.id + ";";"""


def drive(s, c, ox, oy, bg, tmp, seconds=60):
    """1 台走らせ、最初の停留所を出てから次の停留所に着くまで、タイルが変わるごとに撮って bg に重ねる。通ったタイルの一覧も返す"""
    text = s.squirrel(start_code(c, ox, oy))
    m = re.search(r"cnv=(\d+)", text)
    if not m:
        return None, [], text
    n = m[1]
    a, b = [(ox + t[0], oy + t[1]) for t in c["stops"]]
    base = np.asarray(Image.open(bg).convert("RGB")).astype(int)
    out, last, seen, tiles = base.copy(), None, False, []
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        m = re.search(r"pos=(\d+),(\d+)", s.squirrel(f'local p = convoy_x({n}).get_pos(); return "pos=" + p.x + "," + p.y;'))
        pos = (int(m[1]), int(m[2])) if m else None
        if pos == a:
            seen = True
        if seen and pos == b:
            break
        if seen and pos and pos != last and pos != a:
            s.capture(tmp)
            im = np.asarray(Image.open(tmp).convert("RGB")).astype(int)
            d = np.abs(im - base).max(axis=2) > 0
            out[d] = im[d]
            tiles.append((pos[0] - ox, pos[1] - oy))
        last = pos
        time.sleep(0.02)
    else:
        tiles.append("時間切れ")
    s.squirrel(f"convoy_x({n}).destroy(player_x(0)); return 1;")
    return Image.fromarray(out.astype("uint8")), tiles, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--mode", choices=("split", "one", "relay"), required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="", help="場面の名前の先頭（, 区切り）")
    ap.add_argument("--ox", type=int, default=20)
    ap.add_argument("--oy", type=int, default=20)
    ap.add_argument("--no-drive", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    only = tuple(x for x in a.only.split(",") if x)
    s, ok = Session(load_client(), a.port), True
    try:
        for i, (name, c) in enumerate(courses().items()):
            if only and not name.startswith(only):
                continue
            ox, oy = a.ox + 8 + STEP * (i % 8), a.oy + 8 + STEP * (i // 8)
            code, want = lay_code(c, a.mode, ox, oy)
            text = s.squirrel(code)
            m = re.search(r"err=(.*?);way=(.*?),;", text, re.S)
            good = bool(m) and not m[1] and m[2].split(",") == want
            note = "" if good else " " + text
            s.squirrel(jump_code(ox, oy, 3))
            time.sleep(0.6)
            bg = os.path.join(a.out, name + "_bg.png")
            s.capture(bg)
            if not a.no_drive:
                im, tiles, err = drive(s, c, ox, oy, bg, os.path.join(a.out, "_tmp.png"))
                good = good and im is not None and "時間切れ" not in tiles
                note += f" {tiles} {err}"
                if im is not None:
                    im.save(os.path.join(a.out, name + ".png"))
            ok = ok and good
            print(f"{'ok' if good else 'NG'} {name} at={ox},{oy}{note}", flush=True)
    finally:
        s.close()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
