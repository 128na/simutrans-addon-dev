"""見比べの画像を作る（Pillow・numpy）。シートは draw_weeds.py・draw_worn.py で先に描く。

    python3 compare.py [straight] [net] [close] [weather] [snowy] [beside]
"""
import sys

from PIL import Image, ImageDraw, ImageFont

from scene import CELLS, HALF, HERE, THREE_QUARTER, Scene

ROAD, WALK = "ami_road_general", "ami_sidewalk"
MIX = ["many", "few", "back", "many", "few", "front", "many", "back", "few", "many"]
SOME = ["many", None, "few", None, None, "many", "front", None, None, "few"]
WMIX = ["light", "heavy", "light", "light", "heavy", "heavy", "light", "heavy", "light", "heavy"]
WSOME = [None, "light", "heavy", None, None, "light", None, "heavy", None, None]
FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                         "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc") if __import__("os").path.exists(p)), None)


def weed(place, v):
    return None if v is None else f"{place}_{v}" if v in ("many", "few") else f"{place}_many_{v}"


def label(im, text, size=16):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, size) if FONT else ImageFont.load_default()
    box = d.textbbox((8, 6), text, font=f)
    d.rectangle((box[0] - 5, box[1] - 4, box[2] + 5, box[3] + 4), fill=(255, 255, 255))
    d.text((8, 6), text, fill=(20, 20, 20), font=f)
    return im


def stack(rows, gap=6):
    """[[絵, ...], ...] を並べた 1 枚"""
    w = max(sum(i.width + gap for i in r) for r in rows) - gap
    h = sum(max(i.height for i in r) + gap for r in rows) - gap
    out, y = Image.new("RGB", (w, h), (255, 255, 255)), 0
    for r in rows:
        x = 0
        for i in r:
            out.paste(i, (x, y))
            x += i.width + gap
        y += max(i.height for i in r) + gap
    return out


def save(im, name):
    im.save(f"{HERE}/{name}.png", optimize=True)
    print(name, im.size, flush=True)


def street(n, walk=None, side=None, worn=None, snow=False, axis="ew", both=True):
    """道と両側の歩道の直線。walk・side・worn はマスごとの版の並び（歩道の草・路肩の草・傷み）"""
    s = Scene(snow)
    at = (lambda i, q: (i, q)) if axis == "ew" else (lambda i, q: (q, i))
    for i in range(n):
        s.way(*at(i, 1), ROAD, axis)
        if worn and worn[i]:
            s.way(*at(i, 1), f"worn_{worn[i]}", axis)
        if side and side[i]:
            s.obj(*at(i, 1), weed("road", side[i]), axis)
        for q in (0, 2) if both else ():
            s.way(*at(i, q), WALK, axis)
            if walk:
                v = walk[(i + 3 * (q == 2)) % n]
                if v:
                    s.obj(*at(i, q), weed("side", v), axis)
    return s


def straight():
    sets = {"weeds": ({"walk": ["many"] * 10, "side": ["many"] * 10}, {"walk": MIX, "side": MIX[3:] + MIX[:3]}, {"walk": SOME, "side": SOME[4:] + SOME[:4]}),
            "worn": ({"worn": ["heavy"] * 10}, {"worn": WMIX}, {"worn": WSOME}),
            "both": ({"walk": ["many"] * 10, "side": ["many"] * 10, "worn": ["heavy"] * 10}, {"walk": MIX, "side": MIX[3:] + MIX[:3], "worn": WMIX},
                     {"walk": SOME, "side": SOME[4:] + SOME[:4], "worn": WSOME})}
    for name, trio in sets.items():
        rows = []
        for text, kw in zip(("1 種類だけ", "版を混ぜる", "所々だけ"), trio):
            s = street(10, **kw)
            rows.append([label(s.render(), text + "（等倍）"), label(s.render(THREE_QUARTER), "3/4"), label(s.render(HALF), "1/2")])
        save(stack(rows), f"straight_{name}")
    s = [street(10, **{k: [v] * 10 for k, v in kw.items()}) for kw in ({"walk": "few", "side": "few"}, {"worn": "light"})]
    save(stack([[label(q.render(), t), label(q.render(THREE_QUARTER), "3/4"), label(q.render(HALF), "1/2")] for q, t in zip(s, ("草の少ない版だけ（等倍）", "軽い傷みだけ（等倍）"))]), "straight_light")


NET = {(0, 1): "ew", (1, 1): "ew", (2, 1): "nsew", (3, 1): "ew", (4, 1): "sew", (5, 1): "ew", (6, 1): "sw", (6, 2): "ns", (6, 3): "ns", (6, 4): "nw", (5, 4): "ew",
       (4, 4): "new", (3, 4): "ew", (2, 4): "ne", (2, 3): "ns", (2, 2): "ns", (4, 2): "ns", (4, 3): "ns", (2, 0): "ns"}


def net():
    """曲がり・交差点。歩道は道に接するマスに敷く"""
    rows = []
    for text, pick in (("1 種類だけ", lambda i: ("many", "heavy")), ("版を混ぜる", lambda i: (MIX[i % 10], WMIX[i % 10])), ("所々だけ", lambda i: (SOME[i % 10], WSOME[(i + 1) % 10]))):
        s = Scene()
        walks = {(x + dx, y + dy) for x, y in NET for dx in (-1, 0, 1) for dy in (-1, 0, 1) if 0 <= x + dx <= 7 and 0 <= y + dy <= 5} - set(NET)
        for i, (p, k) in enumerate(NET.items()):
            v, w = pick(i)
            s.way(*p, ROAD, k)
            if w:
                s.way(*p, f"worn_{w}", k)
            if v:
                s.obj(*p, weed("road", v), k)
        for i, p in enumerate(sorted(walks)):
            k = "".join(d for d, q in zip("nsew", ((0, -1), (0, 1), (1, 0), (-1, 0))) if (p[0] + q[0], p[1] + q[1]) in walks) or "-"
            s.way(*p, WALK, k)
            v = pick(i * 7 + 3)[0]
            if v:
                s.obj(*p, weed("side", v), k)
        rows.append([label(s.render(), text + "（等倍）"), label(s.render(HALF), "1/2")])
    save(stack(rows), "net")
    s = Scene()                                                    # 斜めの道（1 マスおきの階段）と、坂の 4 向き
    for i in range(5):
        for p, k in (((i, -i), "dse"), ((i + 1, -i), "dnw")):
            s.way(*p, ROAD, k)
            s.way(*p, "worn_" + ("heavy" if i % 2 else "light"), k)
            s.obj(*p, "road_" + ("many" if i % 3 else "few"), k)
    a = s.render()
    a = a.crop((0, a.height // 2 - 50, a.width, a.height // 2 + 50))
    s = Scene()
    for i, c in enumerate((0, 1, 2, 3)):
        for name, f in ((ROAD, s.way), ("worn_heavy", s.way), ("road_many", s.obj)):
            f(i + 1, 1 - i, name, (1, c))
        s.way(i + 2, 2 - i, WALK, (1, c))
        s.obj(i + 2, 2 - i, "side_many", (1, c))
    b = s.render()
    b = b.crop((0, b.height // 2 - 110, b.width, b.height // 2 + 70))
    save(stack([[label(a, "斜め（等倍）")], [label(big(b, 2), "坂の 4 向き（上: 道、下: 歩道。2 倍）")]]), "diag_slope")


def close():
    """版ごとの寄り（3 倍と 6 倍）"""
    rows = []
    for v, w in (("many", "heavy"), ("few", "light")):
        a = street(3, walk=[v] * 3, side=[v] * 3, worn=[w] * 3)
        b = street(3, walk=[v] * 3, side=[v] * 3, worn=[w] * 3, axis="ns")
        rows.append([label(big(q.render(), 3), f"草 {'多い' if v == 'many' else '少ない'}・傷み {'重い' if w == 'heavy' else '軽い'}（3 倍）", 22) for q in (a, b)])
    save(stack(rows), "close_3x")
    rows = [[label(big(street(2, walk=[v] * 2, side=[v] * 2).render(), 3), t, 22) for v, t in (("back", "片側だけ（奥の側。3 倍）"), ("front", "片側だけ（手前の側。3 倍）"))]]
    save(stack(rows), "close_side_3x")
    a = street(2, walk=["many"] * 2, side=["many"] * 2, worn=["heavy"] * 2).render()
    save(big(a.crop((60, 50, 260, 180)), 6), "close_6x")


def big(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def weather():
    kw = dict(walk=MIX[:5], side=MIX[2:7], worn=WMIX[:5])
    s, t = street(5, **kw), street(5, snow=True, **kw)
    rows = [[label(s.render(), "夏（8 段の色）"), label(s.render(1, 4), "夜")], [label(t.render(), "雪（草に雪の絵は無い）"), label(t.render(1, 4), "雪の夜")]]
    save(stack(rows), "weather_1x")
    save(stack([[label(big(t.render(), 3), "雪（3 倍）", 22)], [label(big(s.render(1, 4), 3), "夜（3 倍）", 22)]]), "weather_3x")


def snowy():
    """路肩の草: way-object（夏の絵のまま）と、雪の絵を持てる種類（路面軌道の道具）の見本"""
    ims = []
    for name in ("road_many", "road_many_snow"):
        s = Scene(True)
        for i in range(4):
            s.way(i, 0, ROAD, "ew")
            s.obj(i, 0, name, "ew")
        ims.append(s.render())
    save(stack([[label(big(i, 3), t, 22) for i, t in zip(ims, ("way-object（夏の絵のまま）", "雪の絵を持てる種類の見本"))]]), "snow_grass_3x")


def beside():
    """今ある AMI の物との並び（同じ縮尺）"""
    s = Scene()
    for i in range(12):
        s.way(i, 1, ROAD, "ew")
        for q in (0, 2):
            s.way(i, q, WALK, "ew")
        if i < 4:
            s.obj(i, 0, "ami_sidewalk_flowers_yellow_front", "ew")
            s.obj(i, 2, "ami_sidewalk_hedge_back" if i < 2 else "ami_sidewalk_flowers_pink_back", "ew")
        elif i < 8:
            pass
        else:
            s.way(i, 1, "worn_" + WMIX[i % 10], "ew")
            for q in (0, 2):
                s.obj(i, q, weed("side", MIX[(i + q) % 10]), "ew")
            s.obj(i, 1, weed("road", MIX[i - 5]), "ew")
    save(stack([[label(s.render(), "左上から: 今ある草花・生け垣 → 何も足さない → 草と傷み（等倍）")], [label(s.render(HALF), "1/2")]]), "beside")


if __name__ == "__main__":
    assert CELLS
    for f in sys.argv[1:] or ("straight", "net", "close", "weather", "snowy", "beside"):
        globals()[f]()
