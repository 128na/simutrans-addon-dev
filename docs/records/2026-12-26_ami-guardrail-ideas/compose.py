"""描いた部品（draw_parts.py の raw/）にロープと金網の線を足し、way-object のシートと dat を書く（#1530）。Pillow と numpy。

    python3 -X utf8 compose.py <作業用のフォルダ>      … raw/ を読み、sheets/ に png と dat を書く

シートの並びは道路の壁と同じ（256px のセル、offset -64,-32。行 0〜3 が車両の後ろの絵、4〜7 が前の絵）。列 10〜13 は L 字の曲がり。
"""
import math
import multiprocessing
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lines as L  # noqa: E402

CLEAR = (231, 255, 255)
SPECIAL = {0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF, 0x7B5803, 0x8E6F04, 0xA18605, 0xB49D07,
           0xC6B408, 0xD9CB0A, 0xECE20B, 0xFFF90D, 0x57656F, 0x7F9BF1, 0xFFFF53, 0xFF211D, 0x01DD01, 0x6B6B6B, 0x9B9B9B, 0xB3B3B3,
           0xC9C9C9, 0xDFDFDF, 0xE3E3FF, 0xC1B1D1, 0x4D4D4D, 0xFF017F, 0x0101FF}
CW, CH, CY_IN = 144, 128, 84                    # draw_parts.py と同じ
ROPES = (0.72, 1.06, 1.40, 1.74, 2.08)          # ロープの高さ（画面で 2.7px おき。上端は支柱の頭のすぐ下）
ROPES_A = (0.96, 1.52, 2.08)                     # 案 A だけは 3 本（4.4px おき）。5 本だと、縮めた表示で間が埋まって板に見えた
ROPE, ROPE_TOP = (152, 160, 160), (192, 200, 200)
NET_Z = (0.42, 2.08)
WIRE = (72, 80, 80)                          # 案 B の金網の線
WIRE_S, WIRE_Z = 1.25, 0.83                     # 網の目（柵に沿う幅・高さ）
FILM, FILM_A = (64, 64, 64), 52                 # 案 C の薄い膜（半透明。濃さ 6/32。10/32 はゲームの雪で灰色の板に見えた）
# 案の名前 → (描いた部品, 金網の描き方)
KINDS = {"guard_a": ("guard", None), "guard_b": ("guard_r", None),
         "rock_a": ("rock", "ropes"), "rock_b": ("rock", "wire"), "rock_c": ("rock", "film")}
# シート → (奥の側の柵, 手前の側の柵)
SHEETS = {}
for _k in KINDS:
    SHEETS.update({f"{_k}_back": (_k, None), f"{_k}_front": (None, _k)})
for _g in "ab":
    SHEETS[f"guard_{_g}_single"] = (f"guard_{_g}", f"guard_{_g}")
SHEETS["pair_valley_front"] = ("rock_a", "guard_b")     # 奥が山・手前が谷
SHEETS["pair_valley_back"] = ("guard_b", "rock_a")      # 奥が谷・手前が山

_raw = {}


def raw(part, name, v, base):
    if part not in _raw:
        im = np.asarray(Image.open(os.path.join(base, "raw", part + ".png")).convert("RGBA"))
        idx = {}
        for ln in open(os.path.join(base, "raw", part + ".txt"), encoding="utf8"):
            n, vv, x, y = ln.split()
            idx[(n, vv)] = (int(x), int(y))
        _raw[part] = im, idx
    im, idx = _raw[part]
    out = np.zeros((256, 256, 4), np.uint8)
    if (name, v) in idx:
        x, y = idx[(name, v)]
        c = im[y:y + CH, x:x + CW].copy()
        c[..., 3] = np.where(c[..., 3] >= 128, 255, 0)      # 半透明の縁は残さない（道路の壁・歩道の柵と同じ）
        out[128 - CY_IN:128 - CY_IN + CH, 128 - CW // 2:128 + CW // 2] = c
    return out


def stroke(im, a, b, rgb):
    """画面の点 a から b へ 1px の線。長い向きに 1 画素ずつ進むので、隣のマスの線と同じ段になる"""
    if abs(b[0] - a[0]) >= abs(b[1] - a[1]):
        if a[0] > b[0]:
            a, b = b, a
        for x in range(math.ceil(a[0] - 0.5), math.ceil(b[0] - 0.5)):
            im[math.floor(a[1] + (b[1] - a[1]) * (x + 0.5 - a[0]) / (b[0] - a[0])), x] = (*rgb, 255)
    elif abs(b[1] - a[1]) > 1e-6:
        if a[1] > b[1]:
            a, b = b, a
        for y in range(math.ceil(a[1] - 0.5), math.ceil(b[1] - 0.5)):
            im[y, math.floor(a[0] + (b[0] - a[0]) * (y + 0.5 - a[1]) / (b[1] - a[1]))] = (*rgb, 255)


def net(name, line, near, style):
    """1 本の柵のロープと金網。near は手前の絵に入る区間だけを描くか"""
    im = np.zeros((256, 256, 4), np.uint8)
    h = L.height(name)
    s0 = line.posts[0] if line.posts else None
    span = [0.0, line.length]
    if line.ends[0]:
        span[0] = 0.12
    if line.ends[1]:
        span[1] = line.length - 0.12
    # 区間を折れ線の点で切る
    cuts = sorted({span[0], span[1], *[a for a in line.acc if span[0] < a < span[1]]})
    segs = []
    for a, b in zip(cuts, cuts[1:]):
        n = line.at((a + b) / 2)[2]
        if L.is_near(n) == near:
            segs.append((a, b))
    pt = lambda s, z: (lambda p: L.project(p[0], p[1], z + h(p[0], p[1])))(line.at(s))
    if style == "film":
        yy, xx = np.mgrid[0:256, 0:256] + 0.5
        for a, b in segs:
            q = [pt(a, NET_Z[0]), pt(b, NET_Z[0]), pt(b, NET_Z[1]), pt(a, NET_Z[1])]
            if abs(q[0][0] - q[1][0]) < 1.5:        # 画面で縦の柵は、真横から見るので膜の面が無い
                continue
            x0, x1 = sorted((q[0][0], q[1][0]))
            t = (xx - q[0][0]) / (q[1][0] - q[0][0])
            lo = q[0][1] + (q[1][1] - q[0][1]) * t
            hi = q[3][1] + (q[2][1] - q[3][1]) * t
            im[(xx >= x0) & (xx < x1) & (yy >= hi) & (yy < lo)] = (*FILM, FILM_A)
    if style == "wire":
        for a, b in segs:
            k0, k1 = math.floor(a / WIRE_S) - 3, math.ceil(b / WIRE_S) + 3
            for k in range(k0, k1):
                for sg in (1, -1):
                    # 斜めの針金 1 本を、区間と高さの中に切る
                    s_at = lambda z: k * WIRE_S + sg * (z - NET_Z[0]) / WIRE_Z * WIRE_S
                    za, zb = NET_Z
                    zs = [NET_Z[0] + (s - k * WIRE_S) * sg * WIRE_Z / WIRE_S for s in (a, b)]
                    lo, hi = max(za, min(zs)), min(zb, max(zs))
                    if hi > lo:
                        stroke(im, pt(max(a, min(b, s_at(lo))), lo), pt(max(a, min(b, s_at(hi))), hi), WIRE)
    for z in ROPES_A if style == "ropes" else ROPES:
        for a, b in segs:
            stroke(im, pt(a, z), pt(b, z), ROPE_TOP if z == ROPES[-1] else ROPE)
    return im


def own(name, thin):
    """このマスが描く画素（菱形の列の中で、手前の 2 辺より上）"""
    h = L.height(name)
    c = {k: L.project(x, y, h(x, y)) for k, (x, y) in dict(l=(-5, -5), b=(5, -5), r=(5, 5)).items()}
    yy, xx = np.mgrid[0:256, 0:256] + 0.5
    left = c["l"][1] + (c["b"][1] - c["l"][1]) * (xx - c["l"][0]) / 64
    right = c["b"][1] + (c["r"][1] - c["b"][1]) * (xx - 128) / 64
    pad = 0 if thin else 1      # 坂の柵の最後の 1 列が切れないように（道路の壁と同じ）
    return (xx > 64 - pad) & (xx < 192 + pad) & (yy < np.where(xx < 128, left, right) + 0.5)


def over(dst, src):
    a = src[..., 3]
    dst[a == 255] = src[a == 255]
    semi = (a > 0) & (a < 255) & (dst[..., 3] == 0)
    dst[semi] = src[semi]


def cell(kind, name, v, base):
    """案 kind の、版 v[0]・絵 v[1] の 1 セル"""
    part, style = KINDS[kind]
    im = np.zeros((256, 256, 4), np.uint8)
    if style:
        for ln in L.lines(name):
            if ln.near == (v[0] == "f"):
                over(im, net(name, ln, v[1] == "f", style))
        im[~own(name, True)] = 0
    solid = raw(part, name, v, base)
    solid[~own(name, name not in L.SLOPES)] = 0
    if name in ("diag_nw", "diag_se"):      # 画面で横の斜め: 柵の端の列で切る（切り口の明るい面が、隣のマスの柵の間に欠片で残る）
        for ln in L.lines(name):
            if ln.near == (v[0] == "f"):
                xs = [L.project(*p, 0)[0] for p in ln.pts]
                solid[:, :round(min(xs))] = 0
                solid[:, round(max(xs)):] = 0
    over(im, solid)
    return im


def finish(im):
    rgb = im[..., :3].astype(int)
    key = rgb[..., 0] << 16 | rgb[..., 1] << 8 | rgb[..., 2]
    hit = np.isin(key, list(SPECIAL)) & (im[..., 3] > 0)        # 偶然できた特別な色は 1 ずらす
    im[..., :3][hit] = np.minimum(rgb[hit] + 1, 255)
    im[im[..., 3] == 0] = (*CLEAR, 255)
    return im


def sheet(name, base):
    back, front = SHEETS[name]
    out = np.zeros((8 * 256, 14 * 256, 4), np.uint8)
    for (r, c), cname in L.CELLS.items():
        for w, dr in (("b", 0), ("f", 4)):
            for side, kind in (("b", back), ("f", front)):
                if kind:
                    over(out[(r + dr) * 256:(r + dr + 1) * 256, c * 256:(c + 1) * 256], cell(kind, cname, side + w, base))
    return finish(out)


RIBI = ("ns", "ew", "s", "w", "n", "e")
TEES = {"nse": ("ns", "b"), "nsw": ("ns", "f"), "new": ("ew", "f"), "sew": ("ew", "b")}      # 枝の無い側だけに立てる


def dat(name, value):
    """曲がりが円弧の版（_arc）と L 字の版（_ell）の dat。T 字・十字・2 段の坂は書かない（見本なので）"""
    out = []
    for curve, col in (("arc", 5), ("ell", 10)):
        obj = f"trial_{name}_{curve}"
        ls = ["obj=way-object", f"name={obj}", "copyright=AMI (CC BY 4.0)", "intro_year=1900", "intro_month=1", "retire_year=2999",
              "retire_month=1", "waytype=road", "own_waytype=road", f"cost={value[0]}", f"maintenance={value[1]}", "topspeed=1000",
              f"icon=> {name}.0.3", f"cursor={name}.0.3,-64,-32"]
        put = lambda key, idx, r, c: ls.extend((f"back{key}[{idx}]={name}.{r}.{c},-64,-32", f"front{key}[{idx}]={name}.{r + 4}.{c},-64,-32"))
        for (r, c), n in L.CELLS.items():
            if n in RIBI:
                put("image", n, r, c)
            elif n in L.SLOPES:
                put("imageup", n[2:], r, c)
            elif n.startswith("diag"):
                put("diagonal", n[5:], r, c)
        for i, d in enumerate(("sw", "nw", "ne", "se")):
            put("image", d, 2, col + i)
        out.append("\n".join(ls) + "\n")
    return ("-" * 10 + "\n").join(out)


def write(job):
    n, base = job
    im = sheet(n, base)
    p = Image.fromarray(im)
    (p if (im[..., 3] < 255).any() else p.convert("RGB")).save(os.path.join(base, "sheets", n + ".png"), optimize=True)
    v = (3000, 60) if n.startswith("guard") else (6000, 90) if n.startswith("rock") else (9000, 150)
    with open(os.path.join(base, "sheets", n + ".dat"), "w", encoding="utf8", newline="\n") as f:
        f.write(dat(n, v))


if __name__ == "__main__":
    os.makedirs(os.path.join(sys.argv[1], "sheets"), exist_ok=True)
    with multiprocessing.Pool(4) as pool:
        pool.map(write, [(n, sys.argv[1]) for n in SHEETS], 1)
    print("[compose]", len(SHEETS), "シート")
