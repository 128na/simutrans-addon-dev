"""1 レーン道路（ami_road_expressway_lane_front・_back）に側壁を重ねて、場面ごとに撮る（#1089）。

道路の敷き分けと走行は ingame/lane_shapes_trial.py と同じ。右側通行の地図では --rhd を付ける（寄せの手前・奥を入れ替える）。壁の付け方（--walls）:
  none   壁なし
  now    今の道路の壁（手前側の道路に ami_wall_road_front、奥側の道路に ami_wall_road_back）
  lane   1 レーン道路用（ami_wall_road_lane_<front|back>。帯の両側）
元の高速道路の区間には、どの付け方でも ami_wall_road_single を重ねる（none は何も重ねない）。
使い方（アドオンのディレクトリで。ゲームは NUT 無しの ingame/game.sh で起動しておく）:
  python -X utf8 ingame/lane_walls_sample.py --port 47400 --walls lane --out <出力のフォルダ> [--only curve_,tee_] [--ox 532] [--no-drive]
車のいない絵（<場面>_bg.png）と、走行の重ね撮り（<場面>.png。走る場面だけ）を書く。降雪側は --ox 532。
終了コード: 0 = 全部敷けた（走る場面は走った）、1 = そうでない。
"""
import argparse
import os
import re
import sys
import time

import lane_shapes_trial as trial
from catalog import load_client
from state_shot import Session, jump_code

STEP = 16


def plain(legs, ground=()):
    """走らせない場面（端を開いたまま）"""
    return dict(legs=legs, depot=None, stops=[], check=[], one="front"), list(ground)


def scenes():
    out = {}
    base = trial.courses()
    for name in ("curve_ne", "curve_sw", "curve_nw", "curve_se", "stair_es", "stair_wn", "stair_ws", "stair_ne",
                 "tee_s_to_e", "tee_n_to_w", "tee_e_to_s", "tee_w_to_n", "cross_se_ns"):
        out[name] = (base[name], [])
    # 直線と行き止まり（4 本。端は 4 向き）
    out["end_front"] = plain([((-2, -3), (-2, 2), "front", "line"), ((0, 2), (5, 2), "front", "line")])
    out["end_back"] = plain([((-2, -3), (-2, 2), "back", "line"), ((0, 2), (5, 2), "back", "line")])
    # 帯が隣り合う並び（南北 2 本を隣のタイルに）
    out["pair_touch"] = plain([((0, -4), (0, 4), "front", "line"), ((1, -4), (1, 4), "back", "line")])
    out["pair_apart"] = plain([((0, -4), (0, 4), "back", "line"), ((1, -4), (1, 4), "front", "line")])
    # 元の高速道路（通常の壁）とのつなぎ目
    for r in ("front", "back"):
        out[f"join_{r}"] = plain([((-5, -1), (-2, -1), "MAIN", "line"), ((-2, -1), (2, -1), r, "line"), ((2, -1), (5, -1), "MAIN", "line"),
                                  ((-5, 2), (-2, 2), "MAIN", "line"), ((-2, 2), (2, 2), r, "line")])
    # 坂（南北と東西。値は lane_shapes_sample.nut と同じ。1 段・2 段）
    for r in ("front", "back"):
        for n, (up, ns, ew) in {1: ("all_up_slope", (4, 36), (12, 28)), 2: ("all_up_slope", (8, 72), (24, 56))}.items():
            hill = [((0, 0), up)] * n + [((0, -1), ns[0]), ((0, 1), ns[1])] + [((5, 1), up)] * n + [((4, 1), ew[0]), ((6, 1), ew[1])]
            out[f"slope{n}_{r}"] = plain([((0, -3), (0, 3), r, "line"), ((2, 1), (8, 1), r, "line")], hill)
    # T 字で、分かれるタイルの寄せが本線の両隣と反対になる並び（本線を先、枝を後に敷くと、分かれるタイルは枝の寄せになる）
    for main, arm in (("ns", (1, 0)), ("ns", (-1, 0)), ("ew", (0, 1)), ("ew", (0, -1))):
        a, b = ((0, -4), (0, 4)) if main == "ns" else ((-4, 0), (4, 0))
        for r, other in (("front", "back"), ("back", "front")):
            name = f"teeopp_{main}_{'p' if sum(arm) > 0 else 'm'}_{r}"
            out[name] = plain([(a, b, other, "line"), ((0, 0), (arm[0] * 4, arm[1] * 4), r, "line")])
    # 橋の上と高架の上（元の高速道路の橋・高架に壁を重ねる。帯の道路に橋と高架の版は無い）
    for r in ("front", "back"):
        out[f"bridge_{r}"] = (dict(deck="bridge", r=r, depot=None), [])
        out[f"elev_{r}"] = (dict(deck="elev", r=r, depot=None), [])
    return out


def deck_code(c, mode, ox, oy):
    """東西に、帯の道路 → 橋 → 帯の道路（bridge）か、高架の高速道路と橋脚（elev）を敷き、壁を重ねる"""
    p = lambda x, z=0: f"g({ox + x},{oy},{z})"
    s = ['local pl = player_x(0); local err = "";',
         "local g = function(x, y, dz) { local t = square_x(x, y).get_ground_tile(); return coord3d(x, y, t.z + dz); };",
         'local chk = function(v) { if (v != null) err += "[" + v + "] "; };']
    name = wall_name(mode, c["r"])
    z = 0
    if c["deck"] == "bridge":
        lane = f'way_desc_x("ami_road_expressway_lane_{c["r"]}")'
        s.append(f'chk(command_x.build_bridge(pl, {p(-3)}, {p(3)}, bridge_desc_x("ami_road_expressway_bridge")));')
        s += [f"chk(command_x.build_way(pl, {p(a)}, {p(b)}, {lane}, true));" for a, b in ((-6, -3), (3, 6))]
    else:
        z = 2
        s += [f'chk(command_x.build_way(pl, {p(-5)}, {p(5)}, way_desc_x("{w}"), true));'
              for w in ("ami_road_expressway_elev_single", "ami_pier_road")]
    if name is not None:
        x = 6 if c["deck"] == "bridge" else 5
        s.append(f'chk(command_x.build_wayobj(pl, {p(-x, z)}, {p(x, z)}, wayobj_desc_x("{name}")));')
    s.append('return "err=" + err + ";";')
    return "\n".join(s)


def ground_code(tiles, ox, oy):
    """地形を順に直す nut（値は slope の名前か番号。同じタイルは 1 段ずつ上がる）"""
    s = ['local pl = player_x(0); local err = "";']
    for (x, y), k in tiles:
        v = f"slope.{k}" if isinstance(k, str) else str(k)
        s.append(f'{{ local t = square_x({ox + x}, {oy + y}).get_ground_tile(); local e = command_x.set_slope(pl, coord3d({ox + x}, {oy + y}, t.z), {v}); if (e != null) err += "[" + e + "] "; }}')
    s.append('return "err=" + err + ";";')
    return "\n".join(s)


def wall_name(mode, r):
    if mode == "none":
        return None
    if r == "MAIN":
        return "ami_wall_road_single"
    if mode == "now":
        return "ami_wall_road_" + r
    return "ami_wall_road_lane_" + r


def wall_code(c, mode, ox, oy):
    """道路の後に壁を重ねる nut。分かれ目のタイルは道路が後の区間の物になるので、壁は後の区間から敷く（同じ速さは先の物が残る）"""
    p = lambda t: f"g({ox + t[0]},{oy + t[1]})"
    s = ['local pl = player_x(0); local err = "";',
         "local g = function(x, y) { local t = square_x(x, y).get_ground_tile(); return coord3d(x, y, t.z); };",
         'local chk = function(v) { if (v != null) err += "[" + v + "] "; };']
    for a, b, r, kind in reversed(c["legs"]):
        name = wall_name(mode, r)
        if name is None:
            continue
        desc = f'wayobj_desc_x("{name}")'
        s.append(f'if (!{desc}.is_valid()) err += "[missing {name}]";')
        pairs = zip(a, a[1:]) if kind == "stair" else [(a, b)]
        s += [f"chk(command_x.build_wayobj(pl, {p(t)}, {p(u)}, {desc}));" for t, u in pairs]
    s.append('return "err=" + err + ";";')
    return "\n".join(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--walls", choices=("none", "now", "lane"), required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="", help="場面の名前の先頭（, 区切り）")
    ap.add_argument("--ox", type=int, default=20)
    ap.add_argument("--oy", type=int, default=20)
    ap.add_argument("--no-drive", action="store_true")
    ap.add_argument("--rhd", action="store_true", help="右側通行の地図")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    only = tuple(x for x in a.only.split(",") if x)
    if a.rhd:
        trial.road = lambda move: "back" if move in "sw" else "front"  # lane_shapes_final.py --rhd と同じ
    s, ok = Session(load_client(), a.port), True
    try:
        for i, (name, (c, ground)) in enumerate(scenes().items()):
            if only and not name.startswith(only):
                continue
            ox, oy = a.ox + 8 + STEP * (i % 8), a.oy + 8 + STEP * (i // 8)
            note = ""
            if ground:
                text = s.squirrel(ground_code(ground, ox, oy))
                note += "" if "err=;" in text else f" 地形: {text}"
            if "deck" in c:
                text = s.squirrel(deck_code(c, a.walls, ox, oy))
                note += "" if "err=;" in text else f" 橋・高架: {text}"
            elif c["depot"] is None:
                code = ['local pl = player_x(0); local err = "";',
                        "local g = function(x, y) { local t = square_x(x, y).get_ground_tile(); return coord3d(x, y, t.z); };"]
                for u, v, r, _ in c["legs"]:
                    way = "ami_road_expressway" + ("" if r == "MAIN" else "_lane_" + r)
                    code.append(f'{{ local e = command_x.build_way(pl, g({ox + u[0]},{oy + u[1]}), g({ox + v[0]},{oy + v[1]}), way_desc_x("{way}"), true); if (e != null) err += "[" + e + "] "; }}')
                code.append('return "err=" + err + ";";')
                text = s.squirrel("\n".join(code))
                note += "" if "err=;" in text else f" 道路: {text}"
            else:
                code, want = trial.lay_code(c, "split", ox, oy)
                text = s.squirrel(code)
                m = re.search(r"err=(.*?);way=(.*?),;", text, re.S)
                if not (m and not m[1] and m[2].split(",") == want):
                    note += f" 道路: {text}"
            if "deck" not in c:
                text = s.squirrel(wall_code(c, a.walls, ox, oy))
                note += "" if "err=;" in text else f" 壁: {text}"
            s.squirrel(jump_code(ox, oy, 3))
            time.sleep(0.6)
            bg = os.path.join(a.out, name + "_bg.png")
            s.capture(bg)
            if c["depot"] is not None and not a.no_drive:
                im, tiles, err = trial.drive(s, c, ox, oy, bg, os.path.join(a.out, f"_tmp{a.port}.png"))
                if im is None or "時間切れ" in tiles:
                    note += f" 走行: {tiles} {err}"
                if im is not None:
                    im.save(os.path.join(a.out, name + ".png"))
            ok = ok and not note
            print(f"{'ok' if not note else 'NG'} {name} at={ox},{oy}{note}", flush=True)
    finally:
        s.close()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
