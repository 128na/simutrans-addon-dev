"""#858 の見本: 「右左折の方向」（marking_turn.py）の前と後を、4 車線と 6 車線で同じ位置・同じ拡大率で描く。

縞と枠のつながり（縞の端を枠の中心線まで伸ばす）と、枠の角の段（頂点のくさびを埋める）を見るための絵。Blender は使わない。
前の版の marking_turn.py は引数で渡す（例: main の版を取ってきたファイル）。後の版はこのリポジトリの tools/blender/sheetlib のもの。

    python -X utf8 addons/ami/docs/858_junction6_turn/make_plan.py --before <前の版の marking_turn.py>
    （前の版は `gh api -H "Accept: application/vnd.github.raw" "repos/128na/simutrans-addon-dev/contents/tools/blender/sheetlib/marking_turn.py?ref=main"` で取る。#858 の直す前の main）

出力（このフォルダ）: zoom_{4,6}_{before,after}.png（中心 14m 四角・70px/m）、corner_{4,6}_{before,after}.png（頂点の近くを最近傍で 16 倍）、
compare_4_6_before_after.png（zoom の 4 枚を 2×2）。最後に、白と灰色のつながり（連結成分）を数えて表示する。
"""
import argparse
import importlib.util
import math
import os
import sys
from collections import deque

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
AFTER = os.path.join(ROOT, "tools", "blender", "sheetlib", "marking_turn.py")

PX = 70                  # 1 m の画素
SIZE = 980               # 14 m 四角
GROUND = (88, 88, 92)
WHITE = (235, 235, 235)
ORANGE = (255, 120, 40)
YELLOW = (255, 210, 60)
AXIS = (114, 114, 118)
CASES = {4: dict(H=10.0, X_IN=0.0, Y_OUT=3.315), 6: dict(H=15.0, X_IN=-1.685, Y_OUT=5.0)}
CORNER_PX = 64           # 角の拡大の切り抜き（画素）
CORNER_ZOOM = 16


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fig(mod, lanes):
    for k, v in CASES[lanes].items():
        setattr(mod, k, v)
    mod._FIG = None
    return mod.figure()


def to_px(p):
    return (SIZE / 2 + p[0] * PX, SIZE / 2 - p[1] * PX)


def path_pts(mod, f):
    """右折の動線（南から入って東へ）を 4 方向に回した点列"""
    turn = f["turn"]
    base = [(mod.X_IN, -60.0), (mod.X_IN, turn.C[1])] + turn.pts(120) + [(60.0, mod.Y_OUT)]
    return [[mod._rot(p, k) for p in base] for k in range(4)]


def draw(mod, lanes, label):
    f = fig(mod, lanes)
    im = Image.new("RGB", (SIZE, SIZE), GROUND)
    d = ImageDraw.Draw(im)
    d.line([(SIZE / 2, 0), (SIZE / 2, SIZE)], fill=AXIS, width=1)
    d.line([(0, SIZE / 2), (SIZE, SIZE / 2)], fill=AXIS, width=1)
    if lanes == 6:
        d.rectangle([to_px((-5, 5)), to_px((5, -5))], outline=YELLOW, width=7)
    for pts in path_pts(mod, f):
        d.line([to_px(p) for p in pts], fill=ORANGE, width=6)
    for poly in f["frame"] + f["stripes"] + f["arrows"]:
        d.polygon([to_px(p) for p in poly], fill=WHITE)
    d.rectangle([4, 2, 203, 19], fill=(0, 0, 0))
    d.text((7, 5), label, fill=(255, 255, 255))
    return im, f


def components(im, color, box):
    """box の中の color の画素の連結成分（4 近傍）の大きさの一覧"""
    x0, y0, x1, y1 = box
    px = im.load()
    seen = set()
    sizes = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if (x, y) in seen or px[x, y] != color:
                continue
            q = deque([(x, y)])
            seen.add((x, y))
            n = 0
            while q:
                cx, cy = q.popleft()
                n += 1
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if x0 <= nx < x1 and y0 <= ny < y1 and (nx, ny) not in seen and px[nx, ny] == color:
                        seen.add((nx, ny))
                        q.append((nx, ny))
            sizes.append(n)
    return sorted(sizes, reverse=True)


def diamond_box(f, pad=0.3):
    v = f["verts"]
    r = max(math.hypot(*p) for p in v) + pad
    a, b = to_px((-r, r)), to_px((r, -r))
    return (int(a[0]), int(a[1]), int(b[0]) + 1, int(b[1]) + 1)


def stripe_bands(mod, f):
    """縞の帯（縞に垂直な位置 s の範囲）。中心はすき間、幅 = すき間 = STRIPE_W_RATIO × 頂点までの平均距離"""
    a = sum(math.hypot(*v) for v in f["verts"]) / 4
    w = mod.STRIPE_W_RATIO * a
    bands = []
    m = 0
    while w / 2 + 2 * w * m < a * 1.6:
        bands += [(w / 2 + 2 * w * m, 1.5 * w + 2 * w * m), (-(1.5 * w + 2 * w * m), -(w / 2 + 2 * w * m))]
        m += 1
    return bands


def check(mod, f, name):
    """枠と縞だけを地に描き直して（軸・動線・矢印なし）、菱形のまわりの白と灰色の連結成分を数える。
    白が 1 つなら、縞はすべて枠につながっている。灰色は、外の 1 つと、縞の間のすき間（菱形の中）。
    gap px: 枠の中心線の内で、画素の中心が縞の帯（両側 1px 控える）に入るのに灰色の画素の数（縞と枠の間の地の見え）"""
    im = Image.new("RGB", (SIZE, SIZE), GROUND)
    d = ImageDraw.Draw(im)
    for poly in f["frame"] + f["stripes"]:
        d.polygon([to_px(p) for p in poly], fill=WHITE)
    box = diamond_box(f)
    w = components(im, WHITE, box)
    g = components(im, GROUND, box)
    th = math.radians(mod.STRIPE_ANG)
    n = (math.sin(th), -math.cos(th))
    bands = stripe_bands(mod, f)
    px = im.load()
    gap = 0
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            if px[x, y] != GROUND:
                continue
            p = ((x - SIZE / 2) / PX, (SIZE / 2 - y) / PX)
            if not mod._contains(f["outline"], p):
                continue
            s = p[0] * n[0] + p[1] * n[1]
            if any(s0 + 1 / PX <= s <= s1 - 1 / PX for s0, s1 in bands):
                gap += 1
    tips = [q[2] for q in f["frame"] if q[0] in set(f["outline"])]
    reach = max(min(math.dist(t, v) for v in f["verts"]) for t in tips) if tips else 0.0
    print(f"{name}: white parts {len(w)} {w} / ground parts {len(g)} (outside {g[0]}, inside {g[1:]}) / gap px in stripe bands {gap}"
          f" / plates frame {len(f['frame'])} stripes {len(f['stripes'])} / corner miter reach {reach:.4f}")


def corner(im, f, name, out):
    """頂点 verts[0]（東）と、そこへ来る縞の端が入る所を最近傍で拡大"""
    v = f["verts"][0]
    c = to_px((v[0] - 0.2, v[1] - 0.05))
    x0, y0 = int(c[0] - CORNER_PX / 2), int(c[1] - CORNER_PX / 2)
    crop = im.crop((x0, y0, x0 + CORNER_PX, y0 + CORNER_PX)).resize((CORNER_PX * CORNER_ZOOM,) * 2, Image.NEAREST)
    d = ImageDraw.Draw(crop)
    d.rectangle([4, 2, 260, 19], fill=(0, 0, 0))
    d.text((7, 5), f"{name} corner x{CORNER_ZOOM} (E vertex)", fill=(255, 255, 255))
    crop.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True, help="前の版の marking_turn.py")
    args = ap.parse_args()
    mods = {"before": load(args.before, "marking_turn_before"), "after": load(AFTER, "marking_turn_after")}
    zooms = {}
    for lanes in (4, 6):
        for when in ("before", "after"):
            name = f"{lanes} lane {when}"
            im, f = draw(mods[when], lanes, name)
            im.save(os.path.join(HERE, f"zoom_{lanes}_{when}.png"))
            corner(im, f, name, os.path.join(HERE, f"corner_{lanes}_{when}.png"))
            check(mods[when], f, name)
            zooms[(lanes, when)] = im
    tile = 800
    sheet = Image.new("RGB", (tile * 2, tile * 2), (0, 0, 0))
    for col, lanes in enumerate((4, 6)):
        for row, when in enumerate(("before", "after")):
            sheet.paste(zooms[(lanes, when)].resize((tile, tile), Image.LANCZOS), (col * tile, row * tile))
    d = ImageDraw.Draw(sheet)
    d.line([(tile, 0), (tile, 2 * tile)], fill=(0, 0, 0), width=3)
    d.line([(0, tile), (2 * tile, tile)], fill=(0, 0, 0), width=3)
    sheet.save(os.path.join(HERE, "compare_4_6_before_after.png"))


if __name__ == "__main__":
    sys.exit(main())
