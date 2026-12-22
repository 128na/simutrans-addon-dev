"""1 レーン道路（手前側・奥側）の足りない形の、線の下絵を描く（#1088）。ゲームの絵ではなく、帯と 2 本の白線だけをタイルの菱形に投影した平らな図。
使い方（アドオンのディレクトリで）: python -X utf8 ingame/lane_sketch.py <出力のフォルダ>

座標はタイル単位で、タイル (x, y) の中心が整数。+x は東（画面の右下）、+y は南（画面の左下）。
帯の寸法は blender/render.py の LANE_STRIP と同じ（タイル 10 に対し、路側線から路側線まで 3.37、外の路肩 1.63）。
手前側は南北の辺で東寄り・東西の辺で南寄り、奥側はその反対。
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HW = 0.3315      # 帯の半幅
HL = 0.1685      # 帯の中心から路側線まで
S = 0.5 - HW     # 帯の中心のタイル中心からのずれ
LW = 0.022       # 白線の半幅
DIRS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}


def font(size):
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


# ---- 経路 ----
def edge_point(tile, d, sg, off=None):
    """タイル tile の d の辺を帯の中心が通る点。off を渡すと、そのずれ（0 = 辺の中点）"""
    s = sg * S if off is None else off
    x, y = tile
    dx, dy = DIRS[d]
    if d in "NS":
        return (x + s, y + 0.5 * dy)
    return (x + 0.5 * dx, y + s)


def bezier(p0, p1, p2, p3, n=30):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append(tuple(u * u * u * p0[k] + 3 * u * u * t * p1[k] + 3 * u * t * t * p2[k] + t * t * t * p3[k] for k in (0, 1)))
    return out


def curve(pa, pb, da, db, style):
    """曲がりのタイルの中の帯の中心線。pa は da の辺の点、pb は db の辺の点。style: S（なめらか）・L（直角）・H（今の高速道路のように角を落とす）"""
    na = (-DIRS[da][0], -DIRS[da][1])
    nb = (-DIRS[db][0], -DIRS[db][1])
    q = (pa[0], pb[1]) if da in "NS" else (pb[0], pa[1])
    if style == "S":
        la, lb = math.dist(pa, q), math.dist(pb, q)
        k = 0.55
        return bezier(pa, (pa[0] + na[0] * la * k, pa[1] + na[1] * la * k), (pb[0] + nb[0] * lb * k, pb[1] + nb[1] * lb * k), pb)
    if style == "L":
        return [pa, q, pb]
    c = 0.3
    out = [pa]
    for p in (pa, pb):
        ln = math.dist(p, q)
        m = min(c, max(ln - 0.02, 0))
        out.append((q[0] + (p[0] - q[0]) * m / ln, q[1] + (p[1] - q[1]) * m / ln) if ln > 0 else q)
    out.append(pb)
    return out


def chain(tiles, sg, style):
    """隣り合うタイルの並びを通る帯の中心線（両端は端のタイルの外の辺まで）"""
    moves = []
    for a, b in zip(tiles, tiles[1:]):
        moves.append(next(d for d, v in DIRS.items() if (a[0] + v[0], a[1] + v[1]) == b))
    arms = []
    for i in range(len(tiles)):
        inn = OPP[moves[i - 1]] if i > 0 else OPP[moves[0]]
        out = moves[i] if i < len(moves) else moves[-1]
        arms.append((inn, out))
    turning = [OPP[a] != b for a, b in arms]
    path = []
    for i, t in enumerate(tiles):
        a, b = arms[i]
        pa, pb = edge_point(t, a, sg), edge_point(t, b, sg)
        if turning[i]:
            seg = curve(pa, pb, a, b, style)
        else:
            seg = [pa, pb]
        path += seg
    return path


# ---- 描画 ----
def dist_field(px, py, path):
    d = np.full(px.shape, 1e9)
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        vx, vy = bx - ax, by - ay
        ll = vx * vx + vy * vy
        t = np.clip(((px - ax) * vx + (py - ay) * vy) / ll, 0, 1) if ll > 1e-12 else 0.0
        d = np.minimum(d, np.hypot(px - ax - t * vx, py - ay - t * vy))
    return d


def panel(tiles, strips, title, tw=80, size=None, full=(), own=None):
    """tiles = 道路のあるタイル、strips = 帯の中心線の一覧。full は全面を黒くするタイル（つながりなし）。own は帯ごとの描く範囲 (x の下限, 上限, y の下限, 上限)（つなぐ辺の線で切る）"""
    th = tw // 2
    xs = [(x - y) * tw / 2 for x, y in tiles]
    ys = [(x + y) * th / 2 for x, y in tiles]
    minx, maxx, miny, maxy = min(xs) - tw / 2, max(xs) + tw / 2, min(ys) - th / 2, max(ys) + th / 2
    W, H = size or (int(maxx - minx) + 8, int(maxy - miny) + 30)
    ox = (W - (minx + maxx)) / 2
    oy = (H + 22 - (miny + maxy)) / 2
    ss = 3
    gx, gy = np.meshgrid((np.arange(W * ss) + 0.5) / ss - ox, (np.arange(H * ss) + 0.5) / ss - oy)
    a, b = gx / (tw / 2), gy / (th / 2)
    px, py = (a + b) / 2, (b - a) / 2
    rx, ry = np.floor(px + 0.5).astype(int), np.floor(py + 0.5).astype(int)
    road = np.zeros(px.shape, bool)
    for x, y in tiles:
        road |= (rx == x) & (ry == y)
    img = np.zeros(px.shape + (3,), np.uint8)
    img[:] = (104, 150, 66)
    # 道路のタイルの境を薄い線で見せる
    edge = np.minimum(np.abs(px + 0.5 - np.round(px + 0.5)), np.abs(py + 0.5 - np.round(py + 0.5)))
    img[road & (edge < 0.012)] = (136, 176, 96)
    ds = [dist_field(px, py, p) for p in strips]
    asph = [(d <= HW) & (road if own is None else road & (px >= own[i][0]) & (px <= own[i][1]) & (py >= own[i][2]) & (py <= own[i][3])) for i, d in enumerate(ds)]
    for m in asph:
        img[m] = (38, 40, 48)
    for x, y in full:
        img[(rx == x) & (ry == y)] = (38, 40, 48)
    for i, d in enumerate(ds):
        line = (np.abs(d - HL) < LW) & asph[i]
        for j, m in enumerate(asph):
            if j != i and own is None:
                line &= ~((ds[j] < HL + LW) & m)
        img[line] = (235, 235, 235)
    out = Image.fromarray(img).resize((W, H), Image.LANCZOS)
    dr = ImageDraw.Draw(out)
    dr.rectangle((0, 0, W - 1, H - 1), outline=(255, 255, 255))
    dr.rectangle((0, 0, W - 1, 20), fill=(255, 255, 255))
    dr.text((4, 2), title, fill=(0, 0, 0), font=font(14))
    return out


def sheet(rows, heading, path):
    f = font(18)
    W = max(sum(p.width for p in r) for r in rows)
    head_h = 26 * len(heading) + 10
    H = head_h + sum(max(p.height for p in r) for r in rows)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    for i, t in enumerate(heading):
        d.text((8, 4 + 26 * i), t, fill=(0, 0, 0), font=f)
    y = head_h
    for r in rows:
        x = 0
        for p in r:
            img.paste(p, (x, y))
            x += p.width
        y += max(p.height for p in r)
    img.save(path)
    print(path, img.size)


# ---- 配置 ----
CURVES = {"北と東": ("N", "E"), "南と東": ("S", "E"), "南と西": ("S", "W"), "北と西": ("N", "W")}
STYLES = [("S", "曲がり-S"), ("L", "曲がり-L"), ("H", "今の高速道路に沿う")]
SIDES = [(1, "手前"), (-1, "奥")]


def curve_panel(a, b, sg, style, title):
    va, vb = DIRS[a], DIRS[b]
    tiles = [(va[0] * 2, va[1] * 2), va, (0, 0), vb, (vb[0] * 2, vb[1] * 2)]
    return panel(tiles, [chain(tiles, sg, style)], title, size=(330, 190))


def stair(first, second, n=3):
    """first の向きに 2 タイル進んでから、second・first を n 回くり返し、first の向きにもう 1 タイル"""
    moves = [first, first] + [second, first] * n + [first]
    t = [(0, 0)]
    for m in moves:
        v = DIRS[m]
        t.append((t[-1][0] + v[0], t[-1][1] + v[1]))
    return t


def stair_panel(tiles, sg, mid, title):
    """階段。曲がりのタイルは全部 diagonal の絵（weg_t::calc_diagonal は反対の曲がりが片側にあれば斜めにする）で、
    絵は辺から辺の直線。mid なら斜めの絵は辺の中点に通す（直線のタイルとの境がずれる）"""
    moves = [next(d for d, v in DIRS.items() if (a[0] + v[0], a[1] + v[1]) == b) for a, b in zip(tiles, tiles[1:])]
    arms = [(OPP[moves[max(i - 1, 0)]], moves[min(i, len(moves) - 1)]) for i in range(len(tiles))]
    diag = [i for i, (a, b) in enumerate(arms) if OPP[a] != b]
    first, last = diag[0], diag[-1]
    edges = lambda i, off: [edge_point(tiles[i], d, sg, off) for d in arms[i]]
    head = [edges(0, None)[0]] + [edges(i, None)[1] for i in range(first)]
    tail = [edges(last + 1, None)[0]] + [edges(i, None)[1] for i in range(last + 1, len(tiles))]
    off = 0.0 if mid else None
    body = [edges(first, off)[0]] + [edges(i, off)[1] for i in diag]
    if not mid:
        return panel(tiles, [head + body + tail], title, tw=64, size=(400, 225))
    # 中点: 直線と斜めの境の辺の線で切る
    return panel(tiles, [step(head), step(body), step(tail)], title, tw=64, size=(400, 225), own=[
        half(tiles[first], arms[first][0], False), inter(half(tiles[first], arms[first][0], True), half(tiles[last], arms[last][1], True)),
        half(tiles[last], arms[last][1], False)])


def half(t, d, inside):
    """タイル t の d の辺の線で分けた半分の範囲 (x の下限, 上限, y の下限, 上限)。inside はタイルの側"""
    box = [-1e9, 1e9, -1e9, 1e9]
    lo_x, hi_x, lo_y, hi_y = 0, 1, 2, 3
    i, v = {"W": (lo_x, t[0] - 0.5), "E": (hi_x, t[0] + 0.5), "N": (lo_y, t[1] - 0.5), "S": (hi_y, t[1] + 0.5)}[d]
    if inside:
        box[i] = v
    else:
        box[i ^ 1] = v
    return box


def inter(a, b):
    return [max(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), min(a[3], b[3])]


def step(path):
    """帯の端が丸くならないように両端を延ばす（境の線とタイルで切る）"""
    def ext(p, q):
        k = 0.6 / math.dist(p, q)
        return (p[0] + (p[0] - q[0]) * k, p[1] + (p[1] - q[1]) * k)
    return [ext(path[0], path[1])] + path + [ext(path[-1], path[-2])]


STAIRS = [("南東へ・東西の直線から", stair("E", "S")), ("南東へ・南北の直線から", stair("S", "E")),
          ("南西へ・東西の直線から", stair("W", "S")), ("南西へ・南北の直線から", stair("S", "W"))]


def t_panel(missing, sg, kind, title):
    stub = OPP[missing]                      # 本線に直角の枝の向き
    main = [d for d in "NESW" if d not in (missing, stub)]
    mt = [(DIRS[main[0]][0] * k, DIRS[main[0]][1] * k) for k in (2, 1)] + [(0, 0)] + [(DIRS[main[1]][0] * k, DIRS[main[1]][1] * k) for k in (1, 2)]
    arm = [(DIRS[stub][0] * k, DIRS[stub][1] * k) for k in (1, 2)]
    strips = [chain(mt, sg, "L")]
    far = edge_point(arm[1], stub, sg)
    if kind == "join":
        # 枝の帯を、本線の帯の中心まで伸ばす
        end = (sg * S, far[1]) if stub in "EW" else (far[0], sg * S)
    else:
        # 枝の帯は、枝のタイルの端（中心のタイルの辺）で切る
        end = edge_point(arm[0], OPP[stub], sg)
    strips.append([far, end])
    return panel(mt + arm, strips, title, size=(330, 190))


def cross_panel(sg, title):
    ns = [(0, -2), (0, -1), (0, 0), (0, 1), (0, 2)]
    ew = [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0)]
    return panel(sorted(set(ns + ew)), [chain(ns, sg, "L"), chain(ew, sg, "L")], title, size=(330, 190))


def main(out):
    os.makedirs(out, exist_ok=True)
    rows = []
    for style, sname in STYLES:
        for sg, side in SIDES:
            rows.append([curve_panel(a, b, sg, style, f"{sname}・{side}・{n}") for n, (a, b) in CURVES.items()])
    rows.append([t_panel(m, 1, "join", f"T-つなぐ・手前・{n}なし") for m, n in (("N", "北"), ("E", "東"), ("S", "南"), ("W", "西"))])
    rows.append([t_panel(m, -1, "join", f"T-つなぐ・奥・{n}なし") for m, n in (("N", "北"), ("E", "東"), ("S", "南"), ("W", "西"))])
    rows.append([t_panel(m, 1, "cut", f"T-切る・手前・{n}なし") for m, n in (("N", "北"), ("E", "東"), ("S", "南"), ("W", "西"))])
    rows.append([t_panel(m, -1, "cut", f"T-切る・奥・{n}なし") for m, n in (("N", "北"), ("E", "東"), ("S", "南"), ("W", "西"))])
    rows.append([cross_panel(1, "十字-重ねる・手前"), cross_panel(-1, "十字-重ねる・奥"),
                 panel([(0, 0)], [], "つながりなし=黒（決定）", size=(330, 190), full=[(0, 0)])])
    sheet(rows, ["下絵 1: 曲がり・T 字・十字（+x は東=右下、+y は南=左下。平らな図で、ゲームの絵ではない）",
                 "手前側は帯が東・南に寄る。奥側は西・北に寄る"], os.path.join(out, "sketch_1_curve_t_cross.png"))
    rows = []
    for name, t in STAIRS:
        rows.append([stair_panel(t, sg, mid, f"{opt}・{side}・{name}")
                     for sg, side in SIDES for mid, opt in ((False, "斜め-寄せたまま"), (True, "斜め-中点"))])
    sheet(rows, ["下絵 2: 長い斜め（両端は直線）。階段の曲がりのタイルは全部 diagonal の絵で、辺から辺の直線になる",
                 "寄せたまま = 直線と切れ目なくつながる（南東向きは小さく蛇行、南西向きはまっすぐ）",
                 "中点 = 斜めの絵を辺の中点に通す（南東向きもまっすぐだが、直線との境に段差が出る）"],
          os.path.join(out, "sketch_2_diagonal.png"))


if __name__ == "__main__":
    main(sys.argv[1])
