"""draw_parts.py の部品を way-object のシートと dat に組む（#1526）。Pillow と numpy で動き、Blender は要らない。

    python3 -X utf8 assemble.py <部品の置き場> <出力の置き場>

シートの並びは今の歩道の柵・街灯と同じ（256px のセル、位置合わせ -64,-32。奥の絵は行 0〜3、手前の絵は行 4〜7）。
灯は 1 本の絵を画素の単位でずらして置く。光る所は 2 枚重ね: 奥の絵に特別な色（不透明）、手前の絵に別の特別な色（半透明）。
"""
import math
import os
import re
import sys

import numpy as np
from PIL import Image

N, FRONT, CY = 256, 4, 128
CLEAR = (231, 255, 255)
KX, KY, UP = 6.4, 3.2, 16                      # 1 単位の画面の px（横・縦）と、坂 1 段の px
EDGE = 3.7                                      # 灯の柱: マスの中心から辺の向きへ（今の歩道の街灯と同じ列）
OUT = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
DARK, LIT1, LIT2 = (0x57, 0x65, 0x6F), (0xC1, 0xB1, 0xD1), (0x4D, 0x4D, 0x4D)
RED, YELLOW = (0xFF, 0x21, 0x1D), (0xFF, 0xFF, 0x53)
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16

CELLS = {(0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e", (0, 9): "-",
         (1, 0): "up12", (1, 1): "up9", (1, 2): "up3", (1, 3): "up6", (1, 5): "up2_12", (1, 6): "up2_9", (1, 7): "up2_3", (1, 8): "up2_6",
         (2, 5): "sw", (2, 6): "nw", (2, 7): "ne", (2, 8): "se", (3, 5): "nse", (3, 6): "new", (3, 7): "nsw", (3, 8): "sew", (3, 9): "nsew"}
RISE = {"12": lambda x, y: y / 10 + 0.5, "9": lambda x, y: 0.5 - x / 10, "3": lambda x, y: 0.5 - y / 10, "6": lambda x, y: 0.5 + x / 10}
SIDES = {"back": "nw", "front": "se"}
# 光の輪: (特別な色, いちばん明るい所の段, 半径)。small = 今の色で小さく、pale = 昼に明るい灰の特別な色で薄く
POOLS = {"none": None, "small": (LIT2, 7.4, 2.0), "pale": (LIT1, 6.6, 2.9)}


def level_alpha(k):
    """濃さ k/32 の不透明度（docs/reference/pak-image-color.md の 2 章）"""
    return np.where(k > 0, 7 + 8 * np.asarray(k), 0).astype(np.uint8)


def exits(name):
    m = re.fullmatch(r"up2?_?(12|9|3|6)", name)
    if m:
        return "ns" if m[1] in ("12", "3") else "ew"
    return "" if name == "-" else name


def height(name):
    """坂の高さ（画面の px）"""
    m = re.fullmatch(r"(up2?)_?(12|9|3|6)", name)
    if not m:
        return lambda x, y: 0.0 * x
    n, f = (2 if m[1] == "up2" else 1) * UP, RISE[m[2]]
    return lambda x, y: n * f(x, y)


def lamp_sides(name, ver):
    """灯を立てる辺（sheetlib の fence_sides と同じ決まり）"""
    ex = exits(name)
    out = [d for d in "nsew" if d not in ex and d in SIDES[ver]]
    return [d for d in out if len(ex) != 1 or d != {"n": "s", "s": "n", "e": "w", "w": "e"}[ex]]


class Part:
    def __init__(self, path):
        self.im = np.array(Image.open(path + ".png").convert("RGBA"))
        x = np.array(Image.open(path + "_x.png").convert("RGB"))
        self.shadow, self.code = x[..., 0] > 127, x[..., 1] // 100
        self.im[self.im[..., 3] < 255] = 0


def moved(a, dx, dy):
    return np.roll(a, (dy, dx), (0, 1))


def sides_in(m):
    q = np.pad(m, 1)
    return q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]


def put_shadow(cell, sh):
    """影（半透明の黒）。縁の 1px は薄い。広場の小物・街路樹に近い濃さ"""
    inner = sides_in(sh)
    q = np.pad(inner, 1)
    near = q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]
    al = np.where(inner | (sh & ~near), 76, 44)
    m = sh & (cell[..., 3] == 0)
    cell[m] = 0
    cell[m, 3] = al[m]


def put_glow(back, front, code):
    """光る所。1 = 火口・ガラス（昼は暗い灰、夜は淡い橙）、2 = 行灯の紙（昼は生成り、夜は黄。上と下の端の 1px は、昼は暗く夜は橙）"""
    paper = code == 2
    core_ = np.zeros_like(paper)
    if paper.any():                              # 紙の列ごとに、上の端（軒の影）と下の端（枠の影）の 1px を橙にする
        q = np.pad(paper, 1)
        core_ = paper & q[:-2, 1:-1] & q[2:, 1:-1]
    for m, base, over, k in ((code == 1, DARK, RED, 3), (paper & ~core_, DARK, RED, 4), (core_, LIT1, YELLOW, 7)):
        back[m] = (*base, 255)
        front[m] = (*over, level_alpha(k))


def put_pool(back, foot, name, pool):
    if not pool:
        return
    color, peak, radius = pool
    h = height(name)
    a = float(h(0.0, 0.0)) + 2.0
    b, c = float(h(1.0, 0.0) - h(0.0, 0.0)), float(h(0.0, 1.0) - h(0.0, 0.0))
    yy, xx = np.mgrid[0:N, 0:N] + 0.5
    s = (xx - N / 2) / KX
    q = (yy - CY + a + (b + c) / 2 * s) / (KY - (b - c) / 2)
    r = np.hypot((s + q) / 2 - foot[0], (s - q) / 2 - foot[1]) / radius
    v = np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * np.minimum(r, 1)), 0) * peak
    k = np.floor(v + np.tile(BAYER, (N // 4, N // 4))).astype(int)
    k[k == 8] = 7                                # 8 段は本体の計算が粗い
    m = (k > 0) & (back[..., 3] < 255)
    back[m, :3] = color
    back[m, 3] = level_alpha(k)[m]


def clear_around(back):
    """不透明な画素のまわり 1px は光の輪を空ける。縮小の画面では、区画に特別な色があると区画全体がその色になり、柱が途切れる"""
    q = np.pad(back[..., 3] == 255, 1)
    near = np.zeros((N, N), bool)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            near |= q[dy:dy + N, dx:dx + N]
    back[near & (back[..., 3] < 255) & (back[..., :3] != 0).any(-1)] = 0


def put_lamp(back, front, part, name, ver, pool):
    for d in lamp_sides(name, ver):
        x, y = OUT[d][0] * EDGE, OUT[d][1] * EDGE
        dx, dy = round((x + y) * KX), round((x - y) * KY - float(height(name)(x, y)))
        im, code, sh = moved(part.im, dx, dy), moved(part.code, dx, dy), moved(part.shadow, dx, dy)
        put_pool(back, (x, y), name, pool)
        on = im[..., 3] == 255
        body = on & (code == 0)
        dst = back if ver == "back" else front
        dst[body] = im[body]
        put_glow(back, front, np.where(on, code, 0))
        put_shadow(front, sh & ~on & (back[..., 3] < 255))   # 影は手前の絵: 光の輪と重なっても両方見える


def sheet(parts, lamp=None, fence=None, ver="back", pool=None):
    out = np.zeros((2 * FRONT * N, 10 * N, 4), np.uint8)
    for (r, c), name in CELLS.items():
        back, front = out[r * N:(r + 1) * N, c * N:(c + 1) * N], out[(r + 4) * N:(r + 5) * N, c * N:(c + 1) * N]
        f = os.path.join(parts, f"{fence}_{r}_{c}_{ver[0]}")
        rail = Part(f) if fence and os.path.exists(f + ".png") else None
        if rail and ver == "back":
            on = rail.im[..., 3] == 255
            back[on] = rail.im[on]
            put_shadow(back, rail.shadow)
        if lamp:
            put_lamp(back, front, Part(os.path.join(parts, lamp)), name, ver, pool)
            clear_around(back)
        if rail and ver == "front":
            on = rail.im[..., 3] == 255
            front[on] = rail.im[on]
            put_shadow(back, rail.shadow & (front[..., 3] < 255))
    return out


def icon(out, name, ver):
    """仮のアイコン（0,0 の左上 32px）とカーソル（0,1 = 南北の直線）"""
    r, c = (0, 3)
    back, front = out[:N, c * N:(c + 1) * N], out[4 * N:5 * N, c * N:(c + 1) * N]
    a = back.copy()
    m = front[..., 3] == 255
    a[m] = front[m]
    a[a[..., 3] < 255] = 0
    ys, xs = np.nonzero(a[..., 3])
    if "light" in name or "lantern" in name:
        ys, xs = np.nonzero(front[..., 3] == 255) if ver == "front" else (ys, xs)
        cx = 128 + (24 if ver == "back" else -24)
        y0 = max(ys.min() - 1, 0)
    else:
        cx, y0 = 128 + (36 if ver == "back" else -36), int(np.median(ys)) - 16
    out[:32, :32] = a[y0:y0 + 32, cx - 16:cx + 16]
    out[:N, N:2 * N] = a


def dat(name, title, ver, cost, keep, speed):
    lines = [f"# AMI の案（#1526。試し。本番ではない）: {title}（{ver}）", "obj=way-object", f"name={name}", "copyright=AMI (CC BY 4.0)",
             "intro_year=1900", "intro_month=1", "retire_year=2999", "retire_month=1", "waytype=water", "own_waytype=water",
             f"cost={cost}", f"maintenance={keep}", f"topspeed={speed}", f"icon=> {name}.0.0", f"cursor={name}.0.1,-64,-40"]
    for (r, c), cell in CELLS.items():
        m = re.fullmatch(r"(up2?)_?(12|9|3|6)", cell)
        key = f"image{m[1]}[{m[2]}]" if m else f"image[{cell}]"
        lines += [f"back{key}={name}.{r}.{c},-64,-32", f"front{key}={name}.{r + 4}.{c},-64,-32"]
    return "\n".join(lines) + "\n"


# 名前の案 → (日本語, 灯, 柵, 費用, 維持費, 速さ)
ITEMS = {
    "ami_sidewalk_lantern_kasuga": ("石灯籠", "kasuga", None, 1000, 20, 1000),
    "ami_sidewalk_lantern_low": ("石灯籠（低）", "yukimi", None, 1000, 20, 1000),
    "ami_sidewalk_light_andon": ("行灯の街灯", "andon", None, 1000, 20, 1000),
    "ami_sidewalk_light_gas": ("ガス灯風の街灯", "gas", None, 1000, 20, 1000),
    "ami_wall_sidewalk_stone": ("石の欄干", None, "stone", 3000, 60, 1000),
    "ami_wall_sidewalk_log": ("丸太の柵", None, "wood", 2000, 40, 1000),
    "ami_wall_sidewalk_stone_andon": ("石の欄干と行灯", "andon", "stone", 4000, 80, 1010),
}


def main():
    parts, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    for name, (title, lamp, fence, cost, keep, speed) in ITEMS.items():
        for ver in SIDES:
            for pool in (POOLS if lamp else ("none",)):
                n = f"{name}_{ver}" + (f"_{pool}" if lamp else "")
                im = sheet(parts, lamp, fence, ver, POOLS[pool])
                icon(im, name, ver)
                im[im[..., 3] == 0] = (*CLEAR, 255)
                Image.fromarray(im).save(os.path.join(out, n + ".png"), optimize=True)
                with open(os.path.join(out, n + ".dat"), "w", encoding="utf-8", newline="\n") as f:
                    f.write(dat(n, title + (f"・光の輪 {pool}" if lamp else ""), ver, cost, keep, speed))
    print("sheets:", len(os.listdir(out)) // 2)


if __name__ == "__main__":
    main()
