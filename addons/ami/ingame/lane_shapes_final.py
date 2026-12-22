"""1 レーン道路の北東・南西のカーブと縦の階段を、坂・元の高速道路・高い地面の隣と、右側通行で確かめる（#1088）。

敷き方・走行の重ね撮りは ingame/lane_shapes_trial.py と同じ（split）。場面の名前:
  base_*    そのまま（雪・右側通行で見る組）
  slope_<形>_<in|out>_<up|down>  入る側（in）・出る側（out）のすぐ隣のタイルが 1 段の坂。up は形から離れる向きに上る、down は下る
  join_*    両側のすぐ隣から先が元の高速道路（ami_road_expressway）
  high_<形>_<nw|se>  形とその前後 2 タイルの、北・西（または南・東）の隣を 1 段上げる
使い方（アドオンのディレクトリで。ゲームは NUT 無しの ingame/game.sh で起動しておく）:
  python -X utf8 ingame/lane_shapes_final.py --port 47401 --out <出力のフォルダ> [--only slope_,join_] [--ox 532] [--shard 0/3] [--rhd] [--no-drive]
車のいない絵（<場面>_bg.png）と走行の重ね撮り（<場面>.png）を書く。--rhd は敷き分けの手前側と奥側を逆にする。
地図の通行の向きと --rhd が合わないときは、合わないと出して続ける（逆の敷き方の比べ用）。
終了コード: 0 = 全部敷けて走った、1 = そうでない。
"""
import argparse
import os
import re
import sys
import time

import lane_shapes_trial as trial
from catalog import load_client
from lane_shapes_trial import ARM, DIR, OPP, at
from state_shot import Session, jump_code

STEP = 20
SHAPES = ["curve_ne", "curve_en", "curve_sw", "curve_ws", "stair_es", "stair_se", "stair_wn", "stair_nw"]
SIDE = {"n": "north", "s": "south", "e": "east", "w": "west"}


def shape(name):
    """trial の場面に、入口・出口のタイルと、そこから外へ向かう向きを足す"""
    kind, d = name.split("_")
    if kind == "curve":
        c = trial.curve(*d)
        ends = [((0, 0), d[0]), ((0, 0), d[1])]
    else:
        c = trial.stair(*d)
        ts = [t for t, _ in c["check"]]
        ends = [(ts[0], OPP[d[0]]), (ts[-1], d[1])]  # 6 歩なので、最後の向きは d2
    return c, ends


def slope_tiles(c, ends, which, up):
    """坂の場面の地形。[(タイル, 坂の名前)]"""
    p, d = ends[which]
    sl = at(d, 1, p)
    if up:
        return [(at(d, n, p), "all_up_slope") for n in range(2, ARM + 1)] + [(sl, SIDE[OPP[d]])]
    q, e = ends[1 - which]
    high = [t for t, _ in c["check"]] + [at(e, n, q) for n in range(1, ARM + 1)]
    return [(t, "all_up_slope") for t in high] + [(sl, SIDE[d])]


def high_tiles(c, ends, dirs):
    path = [t for t, _ in c["check"]] + [at(d, n, p) for p, d in ends for n in range(1, ARM + 1)]
    near = [t for t, _ in c["check"]] + [at(d, n, p) for p, d in ends for n in (1, 2)]
    return [(t, "all_up_slope") for t in sorted({at(d, 1, t) for t in near for d in dirs} - set(path))]


def scenes():
    out = {}
    for s in SHAPES:
        out["base_" + s] = (shape(s)[0], [])
    for s in SHAPES:
        c, ends = shape(s)
        for i, w in enumerate(("in", "out")):
            for up in (True, False):
                out[f"slope_{s}_{w}_{'up' if up else 'down'}"] = (c, slope_tiles(c, ends, i, up))
    for s in SHAPES:
        c, ends = shape(s)
        c["legs"] = c["legs"] + [(at(d, ARM, p), at(d, 1, p), "MAIN", "line") for p, d in ends]
        out["join_" + s] = (c, [])
    for s in SHAPES:
        c, ends = shape(s)
        for dirs in ("nw", "se"):
            out[f"high_{s}_{dirs}"] = (c, high_tiles(c, ends, dirs))
    return out


def ground_code(tiles, ox, oy):
    s = ['local pl = player_x(0); local err = "";']
    for (x, y), k in tiles:
        s.append(f'{{ local t = square_x({ox + x}, {oy + y}).get_ground_tile(); local v = command_x.set_slope(pl, coord3d({ox + x}, {oy + y}, t.z), slope.{k}); if (v != null) err += "{x},{y} {k}=[" + v + "] "; }}')
    s.append('return "err=" + err + ";";')
    return "\n".join(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="", help="場面の名前の先頭（, 区切り）")
    ap.add_argument("--ox", type=int, default=20)
    ap.add_argument("--oy", type=int, default=20)
    ap.add_argument("--shard", default="0/1", help="何番目/何台（場面を分けて流す）")
    ap.add_argument("--rhd", action="store_true")
    ap.add_argument("--no-drive", action="store_true")
    a = ap.parse_args()
    if a.rhd:
        trial.road = lambda move: "back" if move in "sw" else "front"
    os.makedirs(a.out, exist_ok=True)
    only = tuple(x for x in a.only.split(",") if x)
    k, n = map(int, a.shard.split("/"))
    s, ok = Session(load_client(), a.port), True
    try:
        left = "left=true" in s.squirrel('return "left=" + settings.get_drive_on_left();')
        print(f"drive_on_left={left} rhd={a.rhd}" + ("（地図と敷き方が合わない）" if left == a.rhd else ""), flush=True)
        for i, (name, (c, ground)) in enumerate(scenes().items()):
            if i % n != k or (only and not name.startswith(only)):
                continue
            ox, oy = a.ox + 10 + STEP * (i % 8), a.oy + 10 + STEP * (i // 8)
            note = ""
            if ground:
                text = s.squirrel(ground_code(ground, ox, oy))
                note = "" if "err=;" in text else f" 地形: {text}"
            code, want = trial.lay_code(c, "split", ox, oy)
            text = s.squirrel(code.replace("ami_road_expressway_lane_MAIN", "ami_road_expressway"))
            m = re.search(r"err=(.*?);way=(.*?),;", text, re.S)
            good = not note and bool(m) and not m[1] and m[2].split(",") == want
            if not good:
                note += " " + text
            s.squirrel(jump_code(ox, oy, 3))
            time.sleep(0.6)
            bg = os.path.join(a.out, name + "_bg.png")
            s.capture(bg)
            if not a.no_drive:
                im, tiles, err = trial.drive(s, c, ox, oy, bg, os.path.join(a.out, f"_tmp{a.port}.png"))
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
