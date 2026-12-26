"""案の見比べの画像を作る（#1526）。使い方: python3 -X utf8 compare.py <シートの置き場> <出力の置き場>

色の段・夜・半透明は tools/zoom_preview.py（本体の描き方の写し）で計算する。下の歩道・道路・比べる物は addons/ami/src のシート。
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(REPO, "tools"))
import zoom_preview as Z  # noqa: E402

SRC = os.path.join(REPO, "addons", "ami", "src")
SHEETS, OUT = sys.argv[1:3]
GRASS, SNOW = (104, 120, 72), (206, 216, 230)
COL = {"ns": (0, 2), "ew": (0, 3), "s": (0, 5), "w": (0, 6), "n": (0, 7), "e": (0, 8), "sw": (2, 5), "nw": (2, 6), "ne": (2, 7), "se": (2, 8),
       "up12": (1, 0), "up9": (1, 1), "up3": (1, 2), "up6": (1, 3), "flat": (0, 0)}
_cache = {}
LANTERNS = ["ami_sidewalk_lantern_kasuga", "ami_sidewalk_lantern_low", "ami_sidewalk_light_andon", "ami_sidewalk_light_gas"]
FENCES = ["ami_wall_sidewalk_stone", "ami_wall_sidewalk_log"]
COMBO = "ami_wall_sidewalk_stone_andon"
TITLE = {LANTERNS[0]: "石灯籠（春日形）", LANTERNS[1]: "石灯籠（低）", LANTERNS[2]: "行灯の街灯", LANTERNS[3]: "ガス灯風", FENCES[0]: "石の欄干", FENCES[1]: "丸太の柵",
         COMBO: "石の欄干と行灯"}


def font(size):
    for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit("日本語のフォントが無い")


def cell(name, r, c):
    if name not in _cache:
        p = os.path.join(SHEETS, name + ".png")
        im = np.array(Image.open(p if os.path.exists(p) else os.path.join(SRC, name + ".png")).convert("RGBA"))
        im[(im[..., :3] == Z.CLEAR).all(-1)] = 0
        _cache[name] = im
    return _cache[name][r * 256:(r + 1) * 256, c * 256:(c + 1) * 256]


def scene(tiles, size, origin, snow=False, night=0, raw=False):
    """tiles = [(x, y, 高さの段, 道のシート, 道のセル, [(物のシート, セル, 種類)])]。種類は way-object = "w"、標識 = "s"。戻り値は RGB の配列"""
    w, h = size
    g = np.array(SNOW if snow else GRASS, np.int64)
    if raw:
        cv = np.broadcast_to(g, (h, w, 3)).astype(np.int64).copy()
    else:
        q = (g * Z._night_mult(night)).astype(np.int64)
        cv = np.broadcast_to(Z._to565(*q), (h, w, 3)).copy()

    def put(im, x, y, z):
        left, top = origin[0] + (x - y) * 64 - 128, origin[1] + (x + y) * 32 - 128 - z * 16
        if raw:
            Z._paste(cv, im[..., :3].astype(np.int64), im[..., 3].astype(np.int64), left, top, raw=True)
        else:
            Z._paste(cv, *Z.screen_colors(Z.encode(im), night), left, top)
    order = sorted(tiles, key=lambda t: (t[0] + t[1], t[1]))
    for x, y, z, way, c, _o in order:
        r, k = COL[c]
        put(cell(way, r + (4 if snow else 0), k), x, y, z)
    for x, y, z, _w, _c, objs in order:
        for n, c, kind in objs:
            r, k = COL[c] if isinstance(c, str) else c
            put(cell(n, r, k), x, y, z)
        for n, c, kind in objs:
            if kind == "w":
                put(cell(n, COL[c][0] + 4, COL[c][1]), x, y, z)
    return cv.astype(np.uint8) if raw else Z.to_rgb(cv)


def street(obj, n=3, axis="ew", pave="ami_sidewalk_tile", road="ami_road_general", every=1):
    """車道の両脇の歩道。奥の歩道に手前の版、手前の歩道に奥の版（どちらも車道の側の縁）"""
    out = []
    for i in range(n):
        for j, ver in ((0, "front"), (1, None), (2, "back")):
            x, y = (i, j) if axis == "ew" else (j, i)
            objs = [(o.format(ver=ver), axis, "w") for o in ([obj] if isinstance(obj, str) else obj)] if ver and i % every == 0 else []
            out.append((x, y, 0, pave if ver else road, axis, objs))
    return out


def label(im, text, size=14):
    band = Image.new("RGB", (im.width, size + 8), (250, 250, 248))
    ImageDraw.Draw(band).text((4, 3), text, font=font(size), fill=(20, 20, 20))
    out = Image.new("RGB", (im.width, im.height + band.height))
    out.paste(band, (0, 0))
    out.paste(im, (0, band.height))
    return out


def table(rows, gap=4):
    ws = [max(r[i].width for r in rows if i < len(r)) for i in range(max(map(len, rows)))]
    hs = [max(c.height for c in r) for r in rows]
    out = Image.new("RGB", (sum(ws) + gap * (len(ws) - 1), sum(hs) + gap * (len(hs) - 1)), (255, 255, 255))
    y = 0
    for r, h in zip(rows, hs):
        x = 0
        for c, w in zip(r, ws):
            out.paste(c, (x, y))
            x += w + gap
        y += h + gap
    return out


def pic(a, scale=1, crop=None):
    im = Image.fromarray(a)
    if crop:
        im = im.crop(crop)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def save(im, name):
    im.save(os.path.join(OUT, name), optimize=True)
    print(name, im.size)


STATES = (("夏", False, 0), ("雪", True, 0), ("夜", False, 4), ("雪の夜", True, 4))


def overview():
    names = LANTERNS + FENCES + [COMBO]
    for axis in ("ew", "ns"):
        big, small = [], []
        for n in names:
            obj = n + "_{ver}" + ("" if n in FENCES else "_pale")
            size, org = (322, 196), ((130, 44) if axis == "ew" else (194, 44))
            a = [(s, scene(street(obj, 3, axis), size, org, snow, night)) for s, snow, night in STATES]
            small.append([label(pic(im), f"{TITLE[n]}・{s}", 12) for s, im in a])
            crop = (66, 24, 226, 134) if axis == "ew" else (100, 24, 260, 134)
            big.append([label(pic(im, 3, crop), f"{TITLE[n]}・{s}（3 倍）") for s, im in a])
        save(table(small), f"overview_{axis}_1x.png")
        save(table(big[:4]), f"lamps_{axis}_3x.png")
        save(table(big[4:]), f"fences_{axis}_3x.png")


def close():
    """6 倍と、元の色・8 段の色の並び"""
    rows = []
    for n in LANTERNS + FENCES + [COMBO]:
        obj = n + "_{ver}" + ("" if n in FENCES else "_none")
        t = [(0, 0, 0, "ami_sidewalk_tile", "ew", [(obj.format(ver="back"), "ew", "w")])]
        r = []
        for s, snow, night, raw in (("元の色", False, 0, True), ("8 段の色", False, 0, False), ("8 段・雪", True, 0, False), ("8 段・夜", False, 4, False)):
            r.append(label(pic(scene(t, (140, 100), (70, 62), snow, night, raw), 6, (64, 14, 132, 72)), f"{TITLE[n]}・{s}（6 倍）", 13))
        rows.append(r)
    save(table(rows), "steps8_6x.png")


def pools():
    rows = []
    for n in ["ami_sidewalk_light"] + LANTERNS:
        for key, t in ((("", "今の街灯"),) if n == "ami_sidewalk_light" else (("_small", "小さい輪"), ("_pale", "薄い輪"), ("_none", "輪なし"))):
            if n in (LANTERNS[1], LANTERNS[3]) and key == "_small":
                continue
            obj = n + "_{ver}" + key
            rows.append([label(pic(scene(street(obj, 2), (258, 164), (130, 44), snow, night), 2, (60, 14, 230, 120)),
                               f"{TITLE.get(n, '')} {t}・{s}（2 倍）", 13) for s, snow, night in STATES])
    save(table(rows), "glow_2x.png")


def shapes():
    """柵のセル: 直線 2 向き・曲がりの角・端・1 段の坂"""
    P = "ami_sidewalk_tile"
    rows = []
    for n in FENCES + [COMBO]:
        suf = "_none" if n == COMBO else ""
        b, f = n + "_back" + suf, n + "_front" + suf
        o = lambda c, *v: [(k, c, "w") for k in v]
        loop = [(0, 0, 0, P, "se", o("se", b)), (1, 0, 0, P, "sw", o("sw", b, )), (0, 1, 0, P, "ne", o("ne", b)), (1, 1, 0, P, "nw", o("nw", b))]
        loopf = [(x, y, z, w, c, [(f, c, "w")]) for x, y, z, w, c, _ in loop]
        end = [(0, 0, 0, P, "e", o("e", b)), (1, 0, 0, P, "w", o("w", b))]
        endf = [(0, 0, 0, P, "e", o("e", f)), (1, 0, 0, P, "w", o("w", f))]
        # 東へ上がる坂・北へ上がる坂（画面の坂のセルは 6・12）
        upx = [(0, 0, 0, P, "ew", o("ew", b)), (1, 0, 0, P, "up6", o("up6", b)), (2, 0, 1, P, "ew", o("ew", b))]
        upy = [(0, 2, 0, P, "ns", o("ns", f)), (0, 1, 0, P, "up12", o("up12", f)), (0, 0, 1, P, "ns", o("ns", f))]
        r = []
        for t, title, size, org in ((loop, "輪・奥の版（角と内側の角）", (262, 170), (130, 50)), (loopf, "輪・手前の版", (262, 170), (130, 50)),
                                    (end, "両端・奥の版", (200, 136), (68, 50)), (endf, "両端・手前の版", (200, 136), (68, 50)),
                                    (upx, "1 段の坂（東へ上がる・奥の版）", (262, 164), (68, 60)), (upy, "1 段の坂（北へ上がる・手前の版）", (262, 164), (194, 60))):
            r.append(label(pic(scene(t, size, org), 2), f"{TITLE[n]}・{title}", 13))
        rows += [r[:3], r[3:]]
    save(table(rows), "fence_shapes_2x.png")


def lineup():
    """今ある AMI の物と同じ縮尺で並べる"""
    P = "ami_sidewalk_tile"
    objs = [("ami_sidewalk_light_back", "w"), (LANTERNS[0] + "_back_pale", "w"), (LANTERNS[1] + "_back_pale", "w"), (LANTERNS[2] + "_back_pale", "w"),
            (LANTERNS[3] + "_back_pale", "w"), ("ami_wall_sidewalk_back", "w"), (FENCES[0] + "_back", "w"), (FENCES[1] + "_back", "w"),
            (COMBO + "_back_pale", "w"), ("ami_wall_sidewalk_back_pole", "w"), ("ami_sidewalk_tree_dogwood_back", "w"), ("ami_sign_plaza_bench", "s")]
    t = []
    for i, (n, k) in enumerate(objs):
        t.append((i % 6, 3 * (i // 6), 0, P, "ew", [(n, "ew" if k == "w" else (0, 3), k)]))
        t.append((i % 6, 3 * (i // 6) + 1, 0, "ami_road_general", "ew", []))
    ims = [(s, scene(t, (740, 440), (290, 60), snow, night)) for s, snow, night in STATES]
    save(table([[label(pic(im), f"今ある物との並び・{s}（等倍）") for s, im in ims[:2]], [label(pic(im), f"今ある物との並び・{s}（等倍）") for s, im in ims[2:]]]),
         "lineup_1x.png")
    save(label(pic(ims[0][1], 3, (60, 0, 740, 440)), "今ある物との並び・夏（3 倍）。奥の列: 今の街灯・春日形・低い灯籠・行灯・ガス灯風・今の柵。"
               "手前の列: 石の欄干・丸太の柵・石の欄干と行灯・今の柵つきの電柱・街路樹・ベンチ", 20), "lineup_3x.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in [globals()[a] for a in sys.argv[3:]] or (overview, close, pools, shapes, lineup):
        f()
