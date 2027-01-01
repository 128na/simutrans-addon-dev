"""昭和の交番（#2202。catalog.KOBAN_BUILDINGS）の形。1×1 の名所の建物で、正面は -y。町家（machiya.py）の列に混ぜて置く。

モルタル塗りの二階建てに、寄棟の瓦屋根。正面に張り出した玄関があり、その上に紺の看板、脇に赤い丸灯。戸の前に警察官、窓の下に自転車。
特定の警察や町の名前・本物の紋章は描かない。看板の字は「交番」だけ。
正面が裏へ回る向きの手掛かり: 通りの角に立つ赤い灯と縦の看板の柱（屋根より手前の地面に立つが、裏からは軒の上に見える）、裏口の赤い灯。
赤い丸灯は、昼は暗い赤のガラス玉、夜だけ光る（glass_globes）。看板の字は grey5。窓と戸は LIT、地面は spills。座標・描く流れ・シートの並びは wa_parts.py（1 マス = 10）。
軒先の高さ・地面・瓦は町家にそろえる。寸法は世界の単位だけで書く。
"""
import machiya
import numpy as np
import shrine
import sheetlib as R
import wa_materials
import wa_parts
import warm_paper
from sheetlib import depot_model as M
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.cells import load_rgba8, save_rgba
from sheetlib.core import CELL, SPECIAL
from sheetlib.depot_model import box, cyl, disc, fbox, flat, mottled

X, YF, YB = 3.9, -2.9, 2.0                  # 壁の線（横は ±X、正面、裏）
ZE, SLOPE, EAVE = 3.50, 0.45, 0.42           # 軒先の高さ・屋根の勾配・軒の出
PX0, PX1, PY, PZ = -2.55, 1.35, -3.62, 1.66  # 張り出した玄関の左右・前の面・屋根の高さ
SIGN = 1.28                                  # 正面の看板の高さ
POLE = (-4.30, -4.22)                        # 赤い灯の柱


def lifted(name, rgb, emit, rough=0.7):
    """軒の影の中でも沈まないように、わずかに発光させる材質"""
    m = flat(name, rgb, rough)
    P.EMIT[m] = emit
    return m


NAVY = (lifted("kb_navy", (0.026, 0.062, 0.235), 0.10), lifted("kb_navy_shade", (0.034, 0.080, 0.300), 0.22))      # 看板の (日なた, 日陰)
MARK = flat("kb_mark", (0.74, 0.74, 0.74), 0.5, "grey5")            # 看板の字。夜も白い
GLOBE = flat("kb_globe", (0.22, 0.010, 0.010), 0.4, "light_red")    # 赤い丸灯。特別な色は印で、glass_globes が塗り替える（材質の色は縁の画素にだけ出る）
# 丸灯の (玉の中心からの離れの上限, 昼の色, 夜の光の段)。光は light_red の半透明で、段 / 32 の濃さ。昼の赤は 255 × 濃さより暗くできない
GLASS = ((0.50, (218, 38, 32), 26), (0.80, (184, 24, 22), 22), (9.0, (140, 18, 20), 17))
GLINT = (255, 118, 112), 20           # 左上の明るい点。白に近づけるには光の段を下げることになり、夜に灰色の穴に見える（9 段で見た）
GLASS_LOW = (116, 15, 18), 14         # 下の陰
MORTAR = mottled("kb_mortar", (0.50, 0.485, 0.45), 0.05, 2.0, 0.08)            # 玄関の庇・窓台・帯
APRON = mottled("kb_apron", (0.42, 0.405, 0.37), 0.05, 2.2, 0.08)             # 玄関の前のたたき
TRACK = lifted("kb_track", machiya.TRACK_SNOW[2], 0.5, 0.9)          # 玄関の前の雪かきの跡（町家の戸口と同じ色）
STEEL = flat("kb_steel", (0.40, 0.42, 0.43), 0.6)
UNIFORM = lifted("kb_uniform", (0.034, 0.072, 0.250), 0.22)
TROUSERS = lifted("kb_trousers", (0.014, 0.026, 0.090), 0.12)
SKIN = lifted("kb_skin", (0.72, 0.43, 0.28), 0.15)
GLOVE = lifted("kb_glove", (0.82, 0.82, 0.80), 0.15)
NOTICE = tuple(lifted(f"kb_notice_{i}", c, 0.10) for i, c in enumerate(((0.76, 0.74, 0.66), (0.70, 0.56, 0.26), (0.34, 0.50, 0.58))))

KOU = ("..#..", "#####", ".#.#.", "..#..", ".#.#.", "#...#")      # 1px の線で読める形まで画を減らした字
BAN = ("#.#.#", "#####", "..#..", "#####", "#...#", "#####")


def glyph(k, side, plane, u, z, rows, w=0.21, h=0.165):
    """看板の字 1 つ。u は中心、z は下の端。裏と西の面では u が逆に進むので、左右を返す"""
    flip = -1 if side in "nw" else 1
    for r, row in enumerate(rows):
        z1 = z + h * (len(rows) - r)
        c = 0
        while c < len(row):
            if row[c] != "#":
                c += 1
                continue
            e = c
            while e < len(row) and row[e] == "#":
                e += 1
            a, b = (u + flip * w * (q - len(row) / 2) for q in (c, e))
            k.add(MARK, fbox(side, plane, *sorted((a, b)), z1 - h, z1, 0, 0.03))
            c = e


def upright(k, side, plane, u, z0, w=0.66, d=0.12):
    """縦の看板（交・番を上下に）"""
    top = z0 + 2.40
    k.add(NAVY[side == k.shade], fbox(side, plane, u - w, u + w, z0, top, 0, d))
    glyph(k, side, plane + d, u, z0 + 1.27, KOU)
    glyph(k, side, plane + d, u, z0 + 0.14, BAN)
    return top


def globe(k, x, y, z, r=0.38):
    """赤い丸灯。z は中心。下に金具。雪は載せない（数 px の丸が欠けて見える）"""
    k.add(STEEL, cyl(x, y, r * 0.5, z - r - 0.16, z - r * 0.9, n=10))
    cut = (-0.96, -0.80, -0.45, 0.0, 0.45, 0.80, 0.96)
    k.add(GLOBE, *(cyl(x, y, r * (1 - a * a) ** 0.5, z + r * a, z + r * b, r * (1 - b * b) ** 0.5, n=16) for a, b in zip(cut, cut[1:])))


def glass_globes(path):
    """丸灯の画素（light_red の印）を、昼は陰と明るい点のあるガラス玉、夜は光る赤にする。
    light_red は昼も夜も同じ色なので、手前の絵に半透明で重ね、奥の絵は「重ねた後が昼の色になる」色に直す"""
    out = load_rgba8(path).copy()
    red = np.array(SPECIAL["light_red"][0], float)
    marks = (out[..., :3] == SPECIAL["light_red"][0]).all(-1) & (out[..., 3] > 0)
    marks[2 * CELL:] = False
    for face in warm_paper._faces(marks):
        ys, xs = np.array(face).T
        cy, cx, ry, rx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2, np.ptp(ys) / 2 + 0.5, np.ptp(xs) / 2 + 0.5
        for y, x in face:
            v, u = (y - cy) / ry, (x - cx) / rx
            day, level = next((c, n) for lim, c, n in GLASS if np.hypot(u + 0.15, v + 0.20) < lim)
            if v + 0.35 * u > 0.62:
                day, level = GLASS_LOW
            if -0.62 < v < -0.10 and -0.62 < u < -0.02:
                day, level = GLINT
            a = level / 32
            out[y, x, :3] = np.clip((np.array(day) - a * red) / (1 - a), 0, 255).astype(np.uint8)
            out[y + 2 * CELL, x] = (*SPECIAL["light_red"][0], 255 - 8 * (31 - level))
    save_rgba(path, out)


def roof(k):
    """寄棟の瓦屋根"""
    a, b, c, d = -X - EAVE, X + EAVE, YF - EAVE, YB + EAVE
    half = (d - c) / 2
    yc, top = (c + d) / 2, ZE + half * SLOPE
    p, q = (a + half, yc), (b - half, yc)
    for s, poly, z, flow in (("s", [(a, c), (b, c), q, p], lambda x, y: ZE + (y - c) * SLOPE, 1), ("n", [(b, d), (a, d), p, q], lambda x, y: ZE + (d - y) * SLOPE, 1),
                             ("e", [(b, c), (b, d), q], lambda x, y: ZE + (b - x) * SLOPE, 0), ("w", [(a, d), (a, c), p], lambda x, y: ZE + (x - a) * SLOPE, 0)):
        k.plane(poly, z, flow, machiya.STEP, 0.32, 0.0 if flow else yc)      # 勾配がゆるく、棟の向こうの面も見える。筋が無いと、雪で白い板が立って見える
    for x, e in ((a, p), (b, q)):
        for y in (c, d):
            if (x > 0) != (k.far[0] > 0) or (y > yc) != (k.far[1] > 0):      # いちばん奥の隅棟は、屋根の上に角のように突き出る
                k.ridge((x, y, ZE), (*e, top), big=False)
    k.ridge((*p, top), (*q, top), ends=not k.snow)
    k.fascia(a, b, c, d, ZE)


def sash_window(k, side, plane, u, w, z0, z1, lit):
    """引き違いの窓: 木の枠・桟と、モルタルの窓台・小庇"""
    machiya.win(k, side, plane, u, w, z0, z1, lit)
    k.add(P.SNOW if k.snow else MORTAR, fbox(side, plane, u - w / 2 - 0.30, u + w / 2 + 0.30, z0 - 0.32, z0 - 0.18, 0, 0.24))


def porch(k):
    """張り出した玄関: ガラスの引き戸 4 枚・両脇のガラス・平らな屋根・紺の看板・赤い丸灯"""
    k.add(k.wall[0], box(PX0, PX1, PY, YF, 0, PZ))
    for s, p in (("s", -PY), ("e", PX1), ("w", -PX0)):
        u0, u1 = (PX0, PX1) if s == "s" else (PY, YF)
        k.add(k.wall[s == k.shade], fbox(s, p, u0, u1, 0, PZ, 0, 0.03))
        k.add(H.STONE, fbox(s, p, u0, u1, 0, 0.16, 0, 0.08))
    u0, n, w = PX0 + 0.45, 4, (PX1 - PX0 - 0.90) / 4
    k.add(wa_parts.SASH, fbox("s", -PY, u0 - 0.14, u0 + n * w + 0.14, 0, PZ - 0.06, 0, 0.07))
    for i in range(n):
        a, b = u0 + w * i + 0.09, u0 + w * (i + 1) - 0.09
        k.add(M.LIT, fbox("s", -PY, a, b, 0.42, PZ - 0.16, 0.02, 0.11))
        k.add(wa_parts.RAIL, fbox("s", -PY, a, b, 0.08, 0.34, 0.02, 0.11))
    k.add(MORTAR, box(PX0 - 0.16, PX1 + 0.16, PY - 0.22, YF, PZ, PZ + 0.16))
    if k.snow:
        k.add(P.SNOW, box(PX0 - 0.14, PX1 + 0.14, PY - 0.20, YF, PZ + 0.16, PZ + 0.30))
    z, c = PZ + 0.10, (PX0 + PX1) / 2 + 0.30
    k.add(NAVY["s" == k.shade], box(c - 1.62, c + 1.62, PY - 0.26, PY - 0.06, z, z + SIGN))
    k.add(MORTAR if not k.snow else P.SNOW, box(c - 1.66, c + 1.66, PY - 0.28, PY - 0.04, z + SIGN, z + SIGN + 0.10))
    for u, g in ((-0.78, KOU), (0.78, BAN)):
        glyph(k, "s", -PY + 0.26, c + u, z + 0.14, g, 0.235)
    globe(k, PX0 + 0.20, PY - 0.12, PZ + 0.72)


def officer(k, x, y):
    """警察官: 紺の制服・制帽、白い手袋と帯革"""
    k.add(TROUSERS, box(x - 0.17, x - 0.02, y - 0.11, y + 0.11, 0, 0.52), box(x + 0.02, x + 0.17, y - 0.11, y + 0.11, 0, 0.52))
    k.add(UNIFORM, box(x - 0.20, x + 0.20, y - 0.14, y + 0.14, 0.50, 1.02), *(box(x + s * 0.27 - 0.07, x + s * 0.27 + 0.07, y - 0.09, y + 0.09, 0.56, 1.00) for s in (-1, 1)))
    k.add(GLOVE, box(x - 0.21, x + 0.21, y - 0.15, y + 0.15, 0.56, 0.66), *(box(x + s * 0.27 - 0.08, x + s * 0.27 + 0.08, y - 0.10, y + 0.10, 0.44, 0.56) for s in (-1, 1)))
    k.add(SKIN, cyl(x, y, 0.15, 1.02, 1.24, n=10))
    k.add(TROUSERS, cyl(x, y - 0.05, 0.20, 1.22, 1.28, n=10))          # つば
    k.add(UNIFORM, cyl(x, y, 0.18, 1.27, 1.42, 0.24, n=10))


def bicycle(k, x, y):
    """壁ぎわの黒い自転車。後ろに白い箱"""
    for u in (-0.44, 0.44):
        k.add(M.RUBBER, disc("s", -y, x + u, 0.32, 0.32, -0.04, 0.04))
        k.add(STEEL, disc("s", -y, x + u, 0.32, 0.19, -0.05, 0.05))
    k.add(M.STEEL, box(x - 0.44, x + 0.40, y - 0.06, y + 0.06, 0.56, 0.68), box(x + 0.30, x + 0.42, y - 0.06, y + 0.06, 0.32, 0.92), box(x + 0.24, x + 0.48, y - 0.18, y + 0.18, 0.86, 0.96),
          box(x - 0.24, x - 0.02, y - 0.10, y + 0.10, 0.74, 0.86))
    k.add(GLOVE, box(x - 0.66, x - 0.30, y - 0.16, y + 0.16, 0.68, 0.96))


def notice(k, u0, u1):
    """掲示板"""
    k.add(wa_parts.SASH, fbox("s", -YF, u0, u1, 0.50, 1.44, 0, 0.12))
    w = (u1 - u0 - 0.12) / 2
    for i, (c, z) in enumerate(((0, 1.00), (1, 1.00), (0, 0.60), (1, 0.60))):
        k.add(NOTICE[(0, 1, 2, 0)[i]], fbox("s", -YF, u0 + 0.10 + w * c, u0 + w * (c + 1) + 0.02, z, z + 0.32, 0.02, 0.15))


def lamp_post(k):
    """通りの角の柱: 縦の看板（表と裏）と赤い丸灯"""
    x, y = POLE
    k.add(H.STONE, box(x - 0.28, x + 0.28, y - 0.28, y + 0.28, 0, 0.18))
    k.add(STEEL, cyl(x, y, 0.12, 0.1, 4.10, n=8))
    z0 = 1.62
    for s, p in (("s", -y), ("n", y)):
        top = upright(k, s, p, x, z0, d=0.14)
    k.add(P.SNOW if k.snow else STEEL, box(x - 0.68, x + 0.68, y - 0.17, y + 0.17, top, top + 0.10))
    globe(k, x, y, top + 0.56, 0.42)


def grounds(k):
    """敷地: 町家と同じ土と石の縁。玄関の前はたたき"""
    c = (PX0 + PX1) / 2
    if k.snow:
        k.ground(M.SNOW_OPEN, box(-5, 5, -5, machiya.SNOW_YARD, M.UNDER, 0.0))
        k.ground(TRACK, box(c - 0.75, c + 0.75, -5, PY, M.UNDER, 0.01))
        return
    k.ground(machiya.EARTH, box(-5, 5, -5, YB + 0.55, M.UNDER, 0.0))
    k.ground(machiya.KERB, box(-5, 5, -5, -4.62, M.UNDER, 0.03))
    k.ground(APRON, box(PX0 - 0.1, PX1 + 0.9, -4.62, YF, M.UNDER, 0.02))


def koban(k):
    grounds(k)
    k.roof = machiya.tone(1.0)
    f = k.body(-X, X, YF, YB, 0, ZE + 0.10, posts=False)
    for s, (p, a, b) in f.items():
        k.add(H.STONE, fbox(s, p, a - 0.04, b + 0.04, 0, 0.30, 0, 0.10))
        k.add(MORTAR, fbox(s, p, a - 0.03, b + 0.03, 1.80, 1.96, 0, 0.09))      # 一階と二階の境の帯
    roof(k)
    porch(k)
    # 正面
    for u, lit in ((-2.65, False), (0.0, True), (2.65, True)):
        sash_window(k, "s", -YF, u, 1.15, 2.46, 3.04, lit)
    sash_window(k, "s", -YF, 2.65, 1.45, 0.86, 1.46, True)
    notice(k, -3.80, -2.72)
    bicycle(k, 3.05, -3.34)
    officer(k, 1.12, -4.36)
    lamp_post(k)
    # 両脇
    for s in "ew":
        sash_window(k, s, X, 0.45, 1.05, 2.46, 3.04, s == "e")
        sash_window(k, s, X, 0.45, 1.05, 0.90, 1.46, s == "w")
        k.add(STEEL, fbox(s, X, YB - 0.34, YB - 0.16, 0.1, ZE - 0.1, 0, 0.16))      # 雨どい
    # 裏
    for u, lit in ((-2.5, True), (0.1, False), (2.6, False)):
        sash_window(k, "n", YB, u, 1.05, 2.46, 3.04, lit)
    machiya.door(k, "n", YB, -0.75, 2, 0.72, 1.40, (0, 1))
    k.add(P.SNOW if k.snow else MORTAR, box(-1.05, 0.98, YB, YB + 0.62, 1.56, 1.70))
    k.add(STEEL, box(1.42, 1.58, YB, YB + 0.40, 1.24, 1.38))
    globe(k, 1.50, YB + 0.42, 1.74, 0.36)
    sash_window(k, "n", YB, 2.75, 1.05, 0.90, 1.42, True)
    sash_window(k, "n", YB, -2.55, 0.90, 0.90, 1.42, False)
    for x in (-3.55, -3.05):                                    # ガスのボンベ
        k.add(STEEL, cyl(x, YB + 0.34, 0.22, 0, 0.72, n=10), cyl(x, YB + 0.34, 0.22, 0.72, 0.84, 0.10, n=10))
    machiya.pots(k, (2.2, 3.0), YB + 0.42, 12)
    k.spills += [((PX0 + PX1) / 2, -4.0, 3.0, 1.9, 10), (2.7, -3.7, 1.7, 1.2, 7), (0.0, 2.6, 1.6, 1.2, 8), (*POLE, 1.2, 1.0, 5)]


KINDS = {"koban": koban}
LOOK = wa_materials.Look(tile=0.7, wall=1.0)      # 隣の町家と同じ濃さ


def _build(kind):
    def build(m, layout):
        k = wa_parts.Builder(m, layout, wa_parts.KAWARA, wa_parts.CREAM)
        KINDS[kind](k)
        return k
    return build


def sheet(name, kind):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の足元の光・雪の足元の光、列 = 向き（正面が南・東・北・西）"""
    wa_parts.sheet(name, (1, 1), _build(kind), LOOK)
    shrine._finish(R.sheet_path(name + ".png"))
    glass_globes(R.sheet_path(name + ".png"))
