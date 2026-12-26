"""見比べの画像を作る（#1532）。使い方: python3 scenes.py <シートのあるフォルダ> <出力の置き場>"""
import os
import sys

import compose_ropeway as K

K.HERE = os.path.abspath(sys.argv[1])
OUT = sys.argv[2]
H = {0: 5, 1: 5, 2: 5, 3: 5, 4: 5, 5: 5, 6: 5, 7: 3, 8: 1, 9: 1, 10: 1}      # 辺 y の高さ（段）。11 から南は 0
hill = lambda x, y: H.get(y, 0)
LEVEL = (10, 7, 6)              # 坂のマス


def way_col(y):
    return {10: 6, 7: 10, 6: 10}.get(y, 0)


def line(s, x, pillar, at, car, cars, summit=2, base=13):
    """南北の線 1 本。cars = [(向き, y, t)]。左側通行"""
    for y in range(summit + 1, base):
        s.put(x, y, "sheet", "way", way_col(y))
        if y in at:
            s.put(x, y, "sheet", pillar, {10: 2, 7: 6, 6: 6}.get(y, 0), (0, 1))
    s.put(x, base, "sheet", "way", 4)
    s.put(x, base, "sheet", "base", 2, (0, 1))
    s.put(x, summit, "sheet", "way", 2)
    s.put(x, summit, "sheet", "summit", 0, (0, 1))
    for d, y, t in cars:
        s.put(x, y, "car", car, d, t, -1)


def slope_scene(snow=False, every=False, pillars=("pillar_truss", "pillar_tube")):
    """坂の途中のすれ違い。奥の線が交走式、手前の線が循環式"""
    s = K.Scene(1010, 700, 590, 40, snow, hill)
    for y in range(2, 15):
        for x in range(4, 10):
            s.tiles.setdefault((x, y), [])
    at = () if pillars is None else range(3, 13) if every else (11, 8, 5)
    p = pillars or ("pillar_truss", "pillar_tube")
    line(s, 5, p[0], at, "tram", [("n", 7, 0.35), ("s", 6, 0.75)])
    line(s, 8, p[1], at, "cabin", [("n", 11, 0.6), ("n", 9, 0.3), ("n", 7, 0.7), ("n", 4, 0.6), ("s", 4, 0.1), ("s", 6, 0.5), ("s", 8, 0.8), ("s", 10, 0.6), ("s", 12, 0.4)])
    s.put(5, 14, "sheet", "hall", 2, (0, 1))
    return s.draw()


def one(items, snow=False, h=None, box=(150, 130), at=(75, 92)):
    s = K.Scene(*box, *at, snow, h)
    for it in items:
        s.put(0, 0, *it)
    return s.draw()


def variants(items, h=None, **kw):
    """夏・雪・夜・8 段の色"""
    a = one(items, False, h, **kw)
    return [("夏", a), ("雪", one(items, True, h, **kw)), ("夜", K.night(a)), ("8 段の色", K.steps8(a))]


def titled(name, cells):
    return [(f"{name} {t}", im) for t, im in cells]


NS, EW = ("sheet", "way", 0), ("sheet", "way", 1)
UP = [lambda x, y: 1 - y, lambda x, y: 1 - x, lambda x, y: y, lambda x, y: x]      # 北・西・南・東が上


def up(k, n):
    return lambda x, y: n * UP[k](x, y)


def save(name, rows):
    for k in (1, 3):
        K.grid(rows, k, 12).save(f"{OUT}/{name}_{k}x.png")


def rope_rows(snow=False):
    r = [[("南北", one([NS], snow)), ("東西", one([EW], snow)), ("端 南", one([("sheet", "way", 2)], snow)), ("端 東", one([("sheet", "way", 3)], snow)),
          ("端 北", one([("sheet", "way", 4)], snow)), ("端 西", one([("sheet", "way", 5)], snow))]]
    for n, c in ((1, 6), (2, 10)):
        r.append([(f"{n} 段 {d}が上", one([("sheet", "way", c + k)], snow, up(k, n), box=(150, 150), at=(75, 112))) for k, d in enumerate("北西南東")])
    r[2] += [("斜め 南西", one([("sheet", "way", 14)], snow)), ("斜め 北西", one([("sheet", "way", 15)], snow))]
    r[1] += [("斜め 北東", one([("sheet", "way", 16)], snow)), ("斜め 南東", one([("sheet", "way", 17)], snow))]
    return r


def pillar_rows(p):
    big = dict(box=(170, 150), at=(75, 112))
    r = [titled("南北", variants([NS, ("sheet", p, 0, (0, 1)), ("car", "tram", "n", 0.3, -1), ("car", "cabin", "s", 0.6, -1)], **big))]
    r.append([("東西", one([EW, ("sheet", p, 1, (0, 1))], **big)), ("斜め（横）", one([("sheet", "way", 15), ("sheet", p, 11, (0, 1), 0, 0, -16)], **big)), ("斜め（縦）", one([("sheet", "way", 14), ("sheet", p, 10, (0, 1), 0, -32, 0)], **big)),
              ("高架", one([("sheet", "way", 0, (0, None), 2), ("sheet", p, 12, (0, 1), 2)], box=(170, 150), at=(75, 122)))])
    for n, w, c in ((1, 6, 2), (2, 10, 6)):
        r.append([(f"{n} 段 {d}が上", one([("sheet", "way", w + k), ("sheet", p, c + k, (0, 1))], False, up(k, n), box=(170, 150), at=(75, 122))) for k, d in enumerate("北西南東")])
    return r


def car_rows(c):
    dirs = K.DIRS
    name = dict(n="北", w="西", s="南", e="東", nw="北西", sw="南西", se="南東", ne="北東")

    def plain(d, snow=False):
        s = K.Scene(100, 90, 50, 72, snow)
        im = s.im
        K.over(im, K.cell(c, 0, dirs.index(d)), 50 - K.CX, 72 - K.CY)
        return im
    r = [[(name[d], plain(d)) for d in dirs]]
    n = plain("n"), plain("e")
    r.append([("雪", plain("n", True)), ("夜", K.night(n[0])), ("夜 東", K.night(n[1])), ("8 段の色", K.steps8(n[0])), ("8 段 東", K.steps8(n[1]))]
             + [(f"坂 {d}へ", one([("sheet", "way", 10 + k), ("car", c, q, 0.5, -1)], False, up(k, 2), box=(100, 90), at=(50, 80))) for k, q, d in ((0, "n", "北"), (1, "w", "西"), (3, "e", "東"))])
    return r


def station_rows(b):
    r = []
    car = "tram" if b == "base" else "cabin"
    for k, d in enumerate(("南", "東", "北", "西")):
        items = [("sheet", b, k, (0, 1))]
        if b != "hall":
            items = [("sheet", "way", 2 + k)] + items + ([("car", car, "nw"[k], 0.35, -1)] if k < 2 else [])
        r.append(titled(("索 " if b != "hall" else "駅の側 ") + d, variants(items)))
    return r


def beside():
    """今ある AMI の物との並び（同じ縮尺）"""
    out = []
    for snow in (False, True):
        s = K.Scene(860, 330, 330, 80, snow)
        for y in range(5):
            for x in range(-1, 7):
                s.tiles.setdefault((x, y), [])
        for y in range(1, 5):
            s.put(0, y, *NS)
            s.put(2, y, "ami", "ami_monorail_suspended_center", "image[ns]")
            s.put(3, y, "ami", "ami_rail_ballast", "image[ns]")
            s.put(5, y, "ami", "ami_road_general", "image[ns]")
        s.put(0, 0, "sheet", "way", 2)
        s.put(0, 0, "sheet", "summit", 0, (0, 1))
        s.put(0, 2, "sheet", "pillar_tube", 0, (0, 1))
        s.put(0, 3, "car", "tram", "n", 0.6, -1)
        s.put(0, 1, "car", "cabin", "s", 0.6, -1)
        s.put(3, 0, "depot", "ami_rail_depot", 0)
        s.put(5, 0, "depot", "ami_road_depot", 0)
        s.put(2, 0, "depot", "ami_monorail_depot", 0)
        out.append(s.draw())
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    day = slope_scene()
    K.grid([[("夏", day)]]).save(OUT + "/slope_day_1x.png")
    K.grid([[("雪", slope_scene(True))], [("夜", K.night(day))]]).save(OUT + "/slope_snow_night_1x.png")
    K.grid([[("8 段の色", K.steps8(day))]]).save(OUT + "/slope_steps8_1x.png")
    K.grid([[("坂の途中のすれ違い（3 倍）", day[170:420, 250:610])]], 3).save(OUT + "/slope_3x.png")
    K.grid([[("支柱なし", slope_scene(pillars=None)[190:560, 190:800])], [("間を空ける（3〜4 マスおき）", day[190:560, 190:800])], [("毎マス", slope_scene(every=True)[190:560, 190:800])]]).save(OUT + "/pillar_spacing_1x.png")
    save("rope", rope_rows())
    save("rope_snow", rope_rows(True))
    for p in ("pillar_tube", "pillar_truss"):
        save(p, pillar_rows(p))
    for c in ("tram", "cabin"):
        save("car_" + c, car_rows(c))
        K.grid(car_rows(c)[:1], 6).crop((0, 0, 4 * 604, 6 * 90 + 26)).save(f"{OUT}/car_{c}_6x.png")
    for b in ("base", "summit", "hall"):
        save("station_" + b, station_rows(b))
    a, b = beside()
    K.grid([[("今ある AMI の物との並び 夏", a)], [("雪", b)], [("夜", K.night(a))]]).save(OUT + "/beside_1x.png")
