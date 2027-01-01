"""町家と、茶屋・土産物屋（#1718。catalog.MACHIYA_BUILDINGS）の形。どれも 1×1 の名所の建物で、正面は -y。特定の店や家の写しにしない。朱は使わない。

    plaster = 白壁の町家 2 軒（3:2。境に卯建）    board = 板壁の町家 2 軒（2:3。煙出し）    low = 低い板壁の町家 2 軒（漁村の民家を兼ねる）
    gangi = 板壁の町家 2 軒（3:2）の通り側に、雁木（柱で支えた低い屋根の通路）    gangi_plaster = 白壁の町家 2 軒（2:3。卯建）に、同じ雁木
    gangi_back0・gangi_back1 = gangi の裏を比べるための物（雪国の手掛かり無し・屋根の厚い雪だけ）。catalog には載せない
    teahouse = 茶屋と細い町家    souvenir = 土産物屋と細い町家
1 マス（26.4m）は町家 1 軒の間口より広いので、どの版も 2 軒に割る。左が棟の高い家、右が低い家で、並べるとマスの境にも棟の段が出る。
どの版も壁の線（YF・YB）と棟の線（YR）をそろえ、x はマスの端から端まで。マスの端の妻の壁は面一にして、隣のマスの絵が隠す（列の端だけ妻が見える）。
座標・材質・描く流れとシートの並びは wa_parts.py（1 マス = 10）、仕上げは shrine.py と同じ。寸法は世界の単位だけで書く（画素の値は無い）。
"""
import functools

import bpy
import shared_parts
import shrine
import sheetlib as R
from sheetlib import core
import wa_materials
import wa_parts
from sheetlib import depot_model as M
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.depot_model import box, cyl, ex_x, fbox, flat, mottled

EX = 5.16                                   # マスの端。約 1px 外へ出し、輪郭の半透明を捨てても隣とすき間が出ないようにする
YF, YB, YR = -3.2, 2.0, -0.6                # 正面の壁・裏の壁・棟
SNOW_YARD = 4.6                              # 雪の裏庭の帯の奥の端（板塀・物干しの外側）
STEP = 10 / 12                              # 瓦の筋の間隔（マスの端で隣と続く）
KAKI = flat("ma_kaki", (0.46, 0.185, 0.070), 0.85)      # 柿色
AI = flat("ma_ai", (0.050, 0.095, 0.200), 0.85)         # 藍
CLOTH = flat("ma_cloth", (0.74, 0.72, 0.66), 0.9)
EARTH = mottled("ma_earth", (0.36, 0.315, 0.245), 0.06, 2.2, 0.08)
KERB = mottled("ma_kerb", (0.47, 0.455, 0.42), 0.06, 2.2, 0.08)
GOODS = tuple(flat(f"ma_goods_{i}", c, 0.9) for i, c in enumerate(((0.62, 0.46, 0.20), (0.74, 0.69, 0.56), (0.18, 0.28, 0.38), (0.52, 0.24, 0.11))))
INSIDE = flat("ma_inside", (0.56, 0.37, 0.20), 0.9)         # 土産物屋の奥の壁
TRACK_SNOW = flat("ma_track_snow", (0.51, 0.55, 0.60), 0.9)   # 戸口の雪かきの跡。薄い踏み跡
GANGI_ROOF = (mottled("ma_gangi_roof", (0.300, 0.262, 0.215), 0.07, 2.2, 0.10), flat("ma_gangi_batten", (0.175, 0.145, 0.112), 0.9), flat("ma_gangi_cap", (0.175, 0.145, 0.112), 0.9))      # 雁木の屋根: 風雨で灰色がかった板葺きと押縁（瓦の庇と見分ける）
GANGI_ROOF_SHADE = (mottled("ma_gangi_roof_shade", (0.72, 0.63, 0.515), 0.07, 2.2, 0.10), flat("ma_gangi_batten_shade", (0.42, 0.35, 0.27), 0.9), flat("ma_gangi_cap_shade", (0.42, 0.35, 0.27), 0.9))      # 正面が日陰になる向き（東）の板。日なたの向きと同じくらいの明るさに見せる
GANGI_EDGE = flat("ma_gangi_edge", (0.60, 0.43, 0.26), 0.85)      # 雁木の軒先の、明るい木の線
GANGI_FLOOR = flat("ma_gangi_floor", (0.49, 0.44, 0.365), 0.9)      # 通路の床（たたき。軒の影の中でも床と分かる明るさ。むらを付けると、影の中で赤と緑の点に散る）
GANGI_FLOOR_SNOW = flat("ma_gangi_floor_snow", (0.37, 0.285, 0.195), 0.9)      # 雪の日の通路の床: 乾いた板。外の雪と、色と明るさの両方で分かれる
GANGI_FLOOR_SHADE = flat("ma_gangi_floor_shade", (0.66, 0.53, 0.38), 0.9)      # 同じ床の、正面が日陰になる向き
DEEP_SNOW = (flat("ma_deep_snow", (0.62, 0.66, 0.73), 0.9), flat("ma_deep_snow_low", (0.44, 0.49, 0.56), 0.9))      # 主屋の厚い雪の (面, 軒先の切り口)。日陰の面が、今の町家の雪（P.SNOW）と雁木の雪（P.ROOF_SNOW）の間の明るさになる
STEEL = flat("ma_steel", (0.38, 0.40, 0.41), 0.7)            # 雪下ろしのはしご（亜鉛めっき）。瓦・板壁・雪のどれの前でも見える中くらいの灰
TANK = flat("ma_tank", (0.60, 0.61, 0.53), 0.7)             # 灯油タンク
GANGI_Y, GANGI_Z, GANGI_RISE = -4.86, 1.82, 0.34      # 雁木の軒先の y・高さと、壁ぎわまでに上がる量。どの家・どの区画でも同じ
GANGI_POST, GANGI_STEP = -4.62, 2.5                  # 柱の中心の y と間隔。マスの端から間隔の半分に置くので、境をまたいでも同じ間隔になる
P.EMIT.update({INSIDE: 0.16, STEEL: 0.10, **{g: 0.31 for g in DEEP_SNOW}, **{g: 0.10 for g in GOODS}})      # 庇の影の中でも沈まないように、わずかに発光させる


def tone(f):
    """瓦の明るさを、画面の見た目で f 倍にした組（色みは変えない）"""
    return tuple((q[0], f"{q[1]}_t{round(f * 100)}", tuple(v * f ** 2.2 for v in q[2]), *q[3:]) for q in wa_parts.KAWARA)


def house(k, x0, x1, ze, slope, of, ob, wall, back, waist, roof, high):
    """町家 1 軒（x0〜x1）: 壁・切妻の屋根・妻の壁・軒。ze は正面の軒先の高さで、棟の高さは勾配で変える（隣と軒がつながる）。
    high の家は、両端の屋根の縁に降り棟を置く（棟の段と合わせて、家の境になる）。壁の線での屋根の下の高さを返す"""
    k.roof = roof
    top = ze + (YR - YF + of) * slope
    zw = top - (YR - YF) * slope
    k.add(wall[0], box(x0, x1, YF, YB, 0, zw))
    p = {"s": (-YF, x0, x1), "n": (YB, x0, x1), "e": (x1, YF, YB), "w": (-x0, YF, YB)}
    k.add(wall[1], fbox(k.shade, *p[k.shade], 0, zw, 0, 0.03))
    if back:
        k.add(back["n" == k.shade], fbox("n", *p["n"], 0, zw, 0, 0.05))
    for s, sg, x in (("e", 1, x1), ("w", -1, x0)):
        q = p[s][0]
        k.add(wall[s == k.shade], ex_x([(YF, zw - 0.02), (YB, zw - 0.02), (YR, top - 0.02)], *sorted((x - sg * 0.12, x + sg * (0.03 if s == k.shade else 0.0)))))
        for y, o in ((YF, -of), (YB, ob)):                   # 破風板（面一）
            ye = y + o
            z = top - abs(ye - YR) * slope
            k.add(wa_parts.TIMBER, ex_x([(ye, z - 0.24), (YR, top - 0.24), (YR, top + 0.02), (ye, z + 0.02)], *sorted((x - sg * 0.10, x + sg * 0.05))))
        if abs(x) > 5:                                      # マスの端の妻だけに、柱と腰板
            k.add(wa_parts.TIMBER, fbox(s, q, YF, YB, zw - 0.14, zw + 0.12, 0, 0.05), fbox(s, q, YR - 0.14, YR + 0.14, 0, top - 0.3, 0, 0.05),
                  fbox(s, q, YF, YF + 0.26, 0, zw, 0, 0.05), fbox(s, q, YB - 0.26, YB, 0, zw, 0, 0.05))
            if waist:
                k.add(wa_parts.BOARD[s == k.shade], fbox(s, q, YF, YB, 0, waist, 0, 0.045))
    out = [(sg * EX, sg * 7.5) for sg, x in ((-1, x0), (1, x1)) if abs(x) > 5]
    for sg, y, o in ((1, YF, of), (-1, YB, ob)):
        ye = y - sg * o
        z = top - abs(ye - YR) * slope
        k.plane([(x0, ye), (x1, ye), (x1, YR), (x0, YR)], lambda x, y: top - abs(y - YR) * slope, 1, STEP, 0.32, 0.0, sg != -k.far[1])
        k.add(wa_parts.TIMBER, box(x0, x1, *sorted((ye, ye + sg * 0.14)), z - 0.18, z + 0.02))
        k.m.add("ghost", wa_parts.TIMBER, *(box(*sorted(q), *sorted((ye, y)), z, z + 0.16) for q in out))
        if high:
            for x in (x0 + 0.20, x1 - 0.20):
                k.ridge((x, ye, z), (x, YR, top), big=False)
    k.ridge((x0, YR, top), (x1, YR, top), ends=False)
    if k.shade in "sn":                                     # 日陰の側の地面に、隣の家の影も落とす（無いと、マスの端に日なたの三角が残る）
        y = YF if k.shade == "s" else YB
        k.m.add("ghost", wa_parts.TIMBER, *(box(*sorted((a_, 9 * a_ / EX)), y - 0.05, y + 0.05, 0, zw + 0.3) for a_, _ in out))
    for s in "sn":                                          # 家の端の柱は、隣と合わせて 1 本に見える半分の幅
        k.add(wa_parts.TIMBER, *(fbox(s, p[s][0], *sorted((u, u + d_)), 0, zw, 0, 0.09) for u, d_ in ((x0, 0.16), (x1, -0.16))))
        k.add(H.STONE, fbox(s, p[s][0], x0, x1, 0, 0.16, 0, 0.12))
    return zw


def pair_of(k, xb, ze, s1, s2, of, wall, wall2=None, back=None, waist=0.0, tones=(1.05, 0.95)):
    """1 マスを x = xb で 2 軒に割る。左が高い家、右が低い家（どの版も同じ並びなので、マスの境にも必ず棟の段が出る）。
    (低い方の壁の上の高さ, 高い棟, 低い棟, 瓦の組 2 つ) を返す"""
    t1, t2 = tone(tones[0]), tone(tones[1])
    z1 = house(k, -EX, xb, ze, s1, of, 0.4, wall, back, waist, t1, True)
    z2 = house(k, xb, EX, ze, s2, of, 0.4, wall2 or wall, back, waist, t2, False)
    d_ = YR - YF + of
    return min(z1, z2), ze + d_ * s1, ze + d_ * s2, (t1, t2)


def udatsu(k, x, ze, top, of, z0, h=0.34, snow=P.SNOW):
    """卯建: 境に立つ袖の白壁。庇の上から軒先の前まで下り、屋根の上へ h だけ出て、瓦（雪）の笠を載せる"""
    y0, w = YF - of - 0.12, 0.17
    slope = (top - ze) / (YR - YF + of)
    zf = lambda y: top - abs(y - YR) * slope
    y1 = YB + 0.40
    ring = [(y0, z0), (YF + 0.1, z0), (YF + 0.1, zf(YB) - 0.3), (y1, zf(y1) - 0.05), (y1, zf(y1) + h), (YR, top + h), (y0, zf(y0) + h)]
    front = [(y0, z0), (YF + 0.1, z0), (YF + 0.1, zf(YF)), (y0, zf(y0))]
    above = [[(y0, zf(y0) - 0.1), (YR, top - 0.1), (YR, top + h), (y0, zf(y0) + h)], [(y1, zf(y1) - 0.1), (YR, top - 0.1), (YR, top + h), (y1, zf(y1) + h)]]
    for q in (front, *above):
        k.add(wa_parts.CREAM[0], ex_x(q, x - w, x + w))
        if k.shade in "ew":
            k.add(wa_parts.CREAM[1], ex_x(q, *sorted((x + (w if k.shade == "e" else -w), x + (w + 0.03 if k.shade == "e" else -w - 0.03)))))
    cap = snow if k.snow else k.roof[2]
    k.add(cap, wa_parts.beam((x, y0 - 0.06, zf(y0) + h), (x, YR, top + h), 0.50, 0, 0.17), wa_parts.beam((x, y1 + 0.06, zf(y1) + h), (x, YR, top + h), 0.50, 0, 0.17))


def awning(k, z, out, rise, xb, tones):
    """一階の庇（正面、マスの端から端まで。瓦は家ごと）。z は軒先、壁ぎわで rise だけ上がる"""
    y0 = YF - out
    for (x0, x1), k.roof in zip(((-EX, xb), (xb, EX)), tones):
        k.plane([(x0, y0), (x1, y0), (x1, YF), (x0, YF)], lambda x, y: z + (y - y0) * rise / out, 1, STEP, 0.32)
    k.add(wa_parts.TIMBER, box(-EX, EX, y0, y0 + 0.14, z - 0.18, z + 0.02), box(-EX, EX, YF - 0.08, YF, z + rise + 0.1, z + rise + 0.30))
    k.m.add("ghost", wa_parts.TIMBER, *(box(*sorted((s * EX, s * 7.5)), y0, YF, z, z + 0.16) for s in (-1, 1)))


def front_ground(k):
    """軒下の土と、道ぎわの石の縁。裏は壁ぎわの細い土だけ（あとは草地）。
    雪では裏庭も敷地の雪（SNOW_OPEN）を敷いて影を受け、壁の下端に暗い土台の線を引く（無いと、壁と物干しの脚が雪の地面から浮いて見える）"""
    if k.snow:
        k.ground(M.SNOW_OPEN, box(-5, 5, -5, YF, M.UNDER, 0.0), box(-5, 5, YB, SNOW_YARD, M.UNDER, 0.0))
        k.add(wa_parts.TIMBER, fbox("n", YB, -EX, EX, 0, 0.26, 0, 0.14))
        return
    k.ground(EARTH, box(-5, 5, -5, YF, M.UNDER, 0.0), box(-5, 5, YB, YB + 0.55, M.UNDER, 0.0))
    k.ground(KERB, box(-5, 5, -5, -4.62, M.UNDER, 0.03))


def yard_patch(k, x0, x1, y1):
    """裏の物の足元の土"""
    if not k.snow:
        k.ground(EARTH, box(x0, x1, YB, y1, M.UNDER, 0.0))


def grid(k, side, plane, u0, u1, z0, z1, bar, step=0.56, w=0.26, out=0.0, lit=True):
    """格子の窓: 灯る奥と、縦の桟。out だけ箱を張り出す（出格子）"""
    if out:
        k.add(wa_parts.SASH, fbox(side, plane, u0 - 0.16, u1 + 0.16, z0 - 0.16, z1 + 0.14, 0, out))
        if k.snow:
            k.add(P.SNOW, fbox(side, plane, u0 - 0.16, u1 + 0.16, z1 + 0.14, z1 + 0.22, 0, out))
    else:
        k.add(wa_parts.SASH, fbox(side, plane, u0 - 0.14, u1 + 0.14, z0 - 0.14, z1 + 0.14, 0, 0.05))
    k.add(M.LIT if lit else M.SKY, fbox(side, plane + out, u0, u1, z0, z1, 0, 0.06))
    n = max(1, round((u1 - u0) / step))
    k.add(bar, *(fbox(side, plane + out, u0 + (u1 - u0) * i / n - w / 2, u0 + (u1 - u0) * i / n + w / 2, z0, z1, 0.02, 0.12) for i in range(1, n)))


def win(k, side, plane, u, w, z0, z1, lit=False):
    """小窓。灯る窓と灯らない窓"""
    k.add(wa_parts.SASH, fbox(side, plane, u - w / 2 - 0.2, u + w / 2 + 0.2, z0 - 0.2, z1 + 0.2, 0, 0.12))
    k.add(M.LIT if lit else M.SKY, fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0.02, 0.15))
    k.add(wa_parts.SASH, fbox(side, plane, u - 0.13, u + 0.13, z0, z1, 0.03, 0.18))


def door(k, side, plane, u0, n, w, top, lit, z0=0.05, zm=0.52):
    """引き戸 n 枚。下は紙か板、灯る枚の上はガラス（昼は青みの灰、夜に灯る）。昼に白く浮かないよう、白い灯りの材質は使わない"""
    shade = side == k.shade
    if k.snow and side == "s":                                # 正面の戸口の前だけ、雪かきをした細い跡
        c = u0 + n * w / 2
        core.material("depot_ma_track_snow", TRACK_SNOW[2], rough=TRACK_SNOW[3], emit=0.5)
        k.ground(TRACK_SNOW, box(c - 0.45, c + 0.45, -5, YF, M.UNDER, 0.01))
    k.add(wa_parts.SASH, fbox(side, plane, u0 - 0.14, u0 + n * w + 0.14, z0, top + 0.14, 0, 0.07))
    for i in range(n):
        a_, b_ = u0 + w * i + 0.14, u0 + w * (i + 1) - 0.14
        k.add(wa_parts.PAPER_SHADE if shade else wa_parts.PAPER, fbox(side, plane, a_, b_, z0 + 0.15, zm if i in lit else top, 0.02, 0.11))
        if i in lit:
            k.add(M.LIT, fbox(side, plane, a_, b_, zm, top, 0.02, 0.11))


def posts(k, side, plane, us, z0, z1, w=0.26):
    k.add(wa_parts.TIMBER, *(fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0, 0.10) for u in us))


def band(k, side, plane, z, u0=-EX, u1=EX):
    k.add(wa_parts.TIMBER, fbox(side, plane, u0, u1, z, z + 0.22, 0, 0.09))


def noren(k, x0, x1, y, z0, z1, mat, n):
    """暖簾: 切れ目のある n 枚。竿は 2px"""
    w = (x1 - x0) / n
    k.add(wa_parts.TIMBER, box(x0, x1, y - 0.02, y + 0.04, z0 + 0.08, z1))
    k.add(mat, *(box(x0 + w * i + 0.06, x0 + w * (i + 1) - 0.06, y - 0.09, y - 0.02, z0, z1) for i in range(n)))
    k.add(wa_parts.SASH, box(x0 - 0.12, x1 + 0.12, y - 0.10, y + 0.04, z1 - 0.04, z1 + 0.16))


def lean_to(k, x0, x1, y1, z, rise, wall):
    """裏の下屋: 台所・物置。壁と片流れの瓦"""
    zf = lambda x, y: z + (y1 + 0.35 - y) * rise / (y1 + 0.35 - YB)
    k.add(wall[0], box(x0, x1, YB, y1, 0, z + 0.05))
    for s, sg, x in (("e", 1, x1), ("w", -1, x0)):
        k.add(wall[s == k.shade], ex_x([(YB, 0), (y1, 0), (y1, zf(0, y1)), (YB, zf(0, YB))], *sorted((x, x - sg * 0.1))))
        k.add(wa_parts.TIMBER, fbox(s, sg * x, y1 - 0.26, y1, 0, z, 0, 0.06))
    if k.shade == "n":
        k.add(wall[1], fbox("n", y1, x0, x1, 0, z, 0, 0.03))
    k.add(wa_parts.TIMBER, *(fbox("n", y1, u, u + 0.26, 0, z, 0, 0.08) for u in (x0, x1 - 0.26)))
    k.add(wa_parts.TIMBER if k.snow else H.STONE, fbox("n", y1, x0, x1, 0, 0.24 if k.snow else 0.14, 0, 0.10))
    k.plane([(x0 - 0.25, YB), (x1 + 0.25, YB), (x1 + 0.25, y1 + 0.35), (x0 - 0.25, y1 + 0.35)], zf, 1, STEP, 0.32, 0.0, k.far[1] < 0)
    k.add(wa_parts.TIMBER, box(x0 - 0.25, x1 + 0.25, y1 + 0.21, y1 + 0.35, z - 0.16, z + 0.02))


def laundry(k, x0, x1, y, h=1.35):
    """物干し: 柱 2 本と竿、布 3 枚"""
    yard_patch(k, x0 - 0.3, x1 + 0.3, y + 0.35)
    k.add(wa_parts.RAIL, *(box(x - 0.12, x + 0.12, y - 0.12, y + 0.12, 0, h + 0.15) for x in (x0, x1)), box(x0 - 0.2, x1 + 0.2, y - 0.09, y + 0.09, h - 0.12, h + 0.08))
    if k.snow:                                              # 雪の日は干さない。竿に雪、柱の根元に雪の山
        k.add(P.SNOW, box(x0 - 0.2, x1 + 0.2, y - 0.11, y + 0.11, h + 0.08, h + 0.20))
        k.add(P.SNOW, *(cyl(x, y, 0.36, 0, 0.20, 0.16, n=10) for x in (x0, x1)))
    else:
        w = (x1 - x0 - 0.5) / 3
        for i, (mat, lo) in enumerate(((CLOTH, 0.45), (AI, 0.65), (CLOTH, 0.55))):
            a = x0 + 0.25 + w * i
            k.add(mat, box(a + 0.06, a + w - 0.06, y - 0.05, y + 0.05, lo, h - 0.1))


def pots(k, xs, y, seed):
    for i, x in enumerate(xs):
        k.add(wa_parts.ROCK, cyl(x, y, 0.20, 0, 0.28, 0.24, n=8))
        k.bush(x, y, 0.32, 0.72 + 0.12 * (i % 2), seed + 4 * i)


def barrel(k, x, y):
    """天水桶"""
    k.add(wa_parts.RAIL, cyl(x, y, 0.32, 0, 0.62, 0.34, n=12))
    k.add(P.SNOW if k.snow else wa_parts.TIMBER, cyl(x, y, 0.36, 0.60, 0.74, 0.30, n=12))


def eave_lamp(k, x, y, z):
    """軒下の小さな灯り"""
    k.add(wa_parts.TIMBER, box(x - 0.22, x + 0.22, y - 0.22, y + 0.22, z + 0.42, z + 0.56))
    k.add(wa_parts.PAPER, box(x - 0.17, x + 0.17, y - 0.17, y + 0.17, z, z + 0.42))
    k.add(M.LIT, box(x - 0.20, x + 0.20, y - 0.20, y + 0.20, z + 0.02, z + 0.26))


def flag(k, x, y, mat):
    """のぼり旗: 布の面を画面の正面へ向ける（どの向きでも幅いっぱいに見える）"""
    d_ = 0.30 if k.layout % 2 == 0 else -0.30
    h = 0.9 if k.layout > 1 else 0.0                        # 裏が見える向きでは低くする（棟の上に点でのぞく）
    p, q = (x - 0.30, y - d_), (x + 0.30, y + d_)
    def bar(a_, b_, w, z0, z1):
        at = lambda t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, 0)
        return wa_parts.beam(at(a_), at(b_), w, z0, z1)
    k.add(wa_parts.TIMBER, cyl(*p, 0.10, 0, 3.20 - h, n=8), cyl(*p, 0.24, 0, 0.18, n=8), bar(0, 1, 0.10, 3.02 - h, 3.14 - h))
    k.add(mat, bar(0.10, 1.0, 0.08, 1.05 - h, 3.02 - h))
    k.add(CLOTH, *(bar(0.40, 0.72, 0.16, z - h, z - h + 0.28) for z in (1.42, 1.92, 2.42)))


def mushiko(k, u, lit, half=0.92, z0=2.40, z1=2.98):
    """虫籠窓: 白い塗りの桟。z0〜z1 は窓の下と上"""
    f, wall = -YF, wa_parts.CREAM["s" == k.shade]
    k.add(wall, fbox("s", f, u - half - 0.2, u + half + 0.2, z0 - 0.16, z1 + 0.16, 0, 0.10))
    k.add(M.LIT if lit else M.SKY, fbox("s", f, u - half, u + half, z0, z1, 0.06, 0.12))
    n = round(half * 2 / 0.46)
    k.add(wall, *(fbox("s", f, u - half + 2 * half * i / n - 0.11, u - half + 2 * half * i / n + 0.11, z0, z1, 0.08, 0.16) for i in range(1, n)))


def plaster(k):
    """ア: 白壁の二階建て 2 軒（3:2）。二階は虫籠窓、一階は出格子。境に卯建"""
    front_ground(k)
    f, b, xb, ze = -YF, YB, 1.0, 3.405
    zw, top, _, t = pair_of(k, xb, ze, 0.45, 0.32, 0.5, wa_parts.CREAM, back=wa_parts.BOARD, waist=1.1, tones=(1.05, 0.95))
    k.add(wa_parts.BOARD["s" == k.shade], fbox("s", f, -EX, EX, 0, 1.9, 0, 0.05))
    awning(k, 1.72, 0.72, 0.30, xb, t)
    band(k, "s", f, zw - 0.30)
    udatsu(k, xb, ze, top, 0.5, 1.9)
    posts(k, "s", f, (xb,), 0, 1.8, 0.32)
    grid(k, "s", f, -4.2, -2.0, 0.42, 1.22, wa_parts.RAIL, out=0.28)
    door(k, "s", f, -1.35, 2, 0.85, 1.42, (0, 1))
    door(k, "s", f, 1.55, 2, 0.70, 1.42, (1,))
    grid(k, "s", f, 3.25, 4.6, 0.42, 1.22, wa_parts.RAIL, out=0.28, lit=False)
    mushiko(k, -3.3, False)
    mushiko(k, -0.75, True)
    mushiko(k, 3.05, True, 0.70)
    eave_lamp(k, -1.68, YF - 0.42, 1.0)
    barrel(k, 0.75, -4.05)
    k.spills += [(-0.8, -3.9, 2.1, 1.5, 9), (-3.1, -3.7, 1.5, 0.9, 5), (2.5, -3.8, 1.4, 1.1, 6)]
    # 裏
    k.add(wa_parts.CREAM["n" == k.shade], fbox("n", b, -EX, EX, 1.75, zw - 0.2, 0, 0.08))
    band(k, "n", b, 1.62)
    band(k, "n", b, zw - 0.32)
    posts(k, "n", b, (xb,), 0, zw)
    for u in (-3.3, -0.7, 3.0):
        win(k, "n", b, u, 0.95, 2.36, 2.92, lit=u > 2)
    k.roof = t[0]
    lean_to(k, -4.3, -0.6, 3.5, 1.35, 0.42, wa_parts.BOARD)
    win(k, "n", 3.5, -3.3, 0.9, 0.62, 1.06)
    door(k, "n", b, 1.6, 2, 0.70, 1.36, (1,))
    win(k, "n", b, 3.9, 0.9, 0.75, 1.25)
    laundry(k, 1.9, 4.5, 3.5)
    pots(k, (-0.1,), 3.3, 5)


def board(k):
    """イ: 板壁の二階建て 2 軒（2:3）。二階は横長の格子窓。低い方の広い家に煙出し"""
    front_ground(k)
    f, b_, xb, ze = -YF, YB, -1.0, 3.625
    zw, _, zt, t = pair_of(k, xb, ze, 0.45, 0.30, 0.5, wa_parts.BOARD, tones=(0.96, 1.06))
    awning(k, 1.84, 0.72, 0.30, xb, t)
    band(k, "s", f, zw - 0.30)
    k.add(wa_parts.CREAM["s" == k.shade], fbox("s", f, xb, EX, 2.2, zw - 0.28, 0, 0.05))           # 低い家の二階は白壁
    posts(k, "s", f, (xb,), 0, zw, 0.40)
    door(k, "s", f, -4.45, 2, 0.80, 1.50, (0, 1))
    grid(k, "s", f, -2.45, -1.5, 0.48, 1.32, wa_parts.RAIL)
    door(k, "s", f, -0.4, 2, 0.80, 1.50, (1,))
    grid(k, "s", f, 1.75, 3.0, 0.48, 1.32, wa_parts.RAIL)
    door(k, "s", f, 3.45, 2, 0.60, 1.50, ())
    grid(k, "s", f, -4.1, -1.9, 2.48, 3.12, wa_parts.RAIL)
    grid(k, "s", f, -0.1, 1.5, 2.48, 3.12, wa_parts.RAIL, lit=False)
    grid(k, "s", f, 2.7, 4.3, 2.48, 3.12, wa_parts.RAIL)
    eave_lamp(k, -2.62, YF - 0.42, 1.08)
    pots(k, (2.0, 2.8), -4.0, 21)
    k.spills += [(-3.5, -3.9, 2.0, 1.5, 9), (0.6, -3.8, 1.5, 1.1, 6), (2.4, -3.7, 1.4, 0.9, 5)]
    # 煙出し
    k.roof = t[1]
    k.add(wa_parts.BOARD[0], box(1.2, 3.4, YR - 0.55, YR + 0.55, zt - 0.3, zt + 0.55))
    k.add(wa_parts.BOARD[1], fbox(k.shade, {"s": -(YR - 0.55), "n": YR + 0.55, "e": 3.4, "w": -1.2}[k.shade], *((1.2, 3.4) if k.shade in "sn" else (YR - 0.55, YR + 0.55)), zt - 0.1, zt + 0.5, 0, 0.03))
    for sg in (1, -1):
        ye = YR - sg * 0.85
        k.plane([(0.95, ye), (3.65, ye), (3.65, YR), (0.95, YR)], lambda x, y: zt + 0.90 - abs(y - YR) * 0.45, 1, STEP, 0.32, 0.0, False)
    k.add(k.roof[2] if not k.snow else P.SNOW, wa_parts.beam((0.95, YR, zt + 0.9), (3.65, YR, zt + 0.9), 0.36, 0.1, 0.36))
    # 裏
    k.add(wa_parts.CREAM["n" == k.shade], fbox("n", b_, xb, EX, 1.85, zw - 0.28, 0, 0.06))
    band(k, "n", b_, 1.72)
    band(k, "n", b_, zw - 0.32)
    posts(k, "n", b_, (xb,), 0, zw, 0.32)
    grid(k, "n", b_, -3.9, -2.1, 2.52, 3.08, wa_parts.RAIL, lit=False)
    win(k, "n", b_, 0.6, 0.95, 2.52, 3.08, lit=True)
    win(k, "n", b_, 3.2, 0.95, 2.52, 3.08)
    lean_to(k, 1.1, 4.4, 3.3, 1.40, 0.45, wa_parts.CREAM)
    win(k, "n", 3.3, 3.2, 0.9, 0.62, 1.10)
    door(k, "n", b_, -0.65, 2, 0.65, 1.40, (0,))
    win(k, "n", b_, -3.6, 0.95, 0.78, 1.28, lit=True)
    yard_patch(k, -4.5, 0.8, 4.2)
    k.fence("n", 4.2, -4.5, -1.7, 0.85)
    k.bush(-3.7, 3.2, 0.55, 1.15, 31)
    k.bush(-2.6, 3.25, 0.42, 0.85, 36)


def gangi_ground(k):
    """雁木の地面: 通路の床（雪でも出したまま）と、柱より外の細い帯（夏は石の縁、雪では雪）。裏は front_ground と同じ"""
    y = GANGI_POST + 0.10
    if k.snow:
        k.ground(M.SNOW_OPEN, box(-5, 5, -5, y, M.UNDER, 0.0), box(-5, 5, YB, SNOW_YARD, M.UNDER, 0.0))
        k.add(wa_parts.TIMBER, fbox("n", YB, -EX, EX, 0, 0.26, 0, 0.14))
    else:
        k.ground(KERB, box(-5, 5, -5, y, M.UNDER, 0.0))
        k.ground(EARTH, box(-5, 5, YB, YB + 0.55, M.UNDER, 0.0))
    k.ground((GANGI_FLOOR_SHADE if k.shade == "s" else GANGI_FLOOR_SNOW) if k.snow else GANGI_FLOOR, box(-5, 5, y, YF, M.UNDER, 0.03))


def arcade(k):
    """雁木: 壁から柱まで張り出す低い片流れの板屋根。x はマスの端から端までで、家の境でも切らない。雪は軒先で庇の約 4 倍の厚さ（二階の窓を埋めないよう、壁ぎわは薄くする）"""
    y0, z, slope = GANGI_Y, GANGI_Z, GANGI_RISE / (YF - GANGI_Y)
    zf = lambda x, y: z + (y - y0) * slope
    roof = [(-EX, y0), (EX, y0), (EX, YF), (-EX, YF)]
    k.roof = GANGI_ROOF_SHADE if k.shade == "s" else GANGI_ROOF
    if k.snow:
        k.add(k.roof[0], wa_parts.slab(roof, zf, 0, 0.16))
        for y, lo, hi, mat in ((y0, 0.16, 0.50, P.ROOF_SNOW[1]), (y0 + 0.20, 0.50, 0.64, P.ROOF_SNOW[0])):      # 上の段を少し引き、軒先の切り口を少し暗くして厚さを見せる
            at = lambda x, y_, d_: (x, y_, zf(x, y_) + d_ - (0.24 * (y_ - y0) / (YF - y0) if d_ > 0.16 else 0))
            ring = [(-EX, y), (EX, y), (EX, YF), (-EX, YF)]
            k.add(mat, M._prism([at(*q, lo) for q in ring], [at(*q, hi) for q in ring]))
    else:
        k.plane(roof, zf, 1, STEP, 0.24)
        k.add(wa_parts.TIMBER, box(-EX, EX, YF - 0.08, YF, z + GANGI_RISE + 0.1, z + GANGI_RISE + 0.28))
    k.add(GANGI_EDGE, box(-EX, EX, y0 - 0.03, y0 + 0.11, z - 0.10, z + 0.14))            # 軒先の明るい線
    k.add(wa_parts.TIMBER, box(-EX, EX, GANGI_POST - 0.13, GANGI_POST + 0.13, z - 0.26, z + 0.04))      # 桁
    for i in range(4):
        x = -5 + GANGI_STEP * (i + 0.5)
        k.add(wa_parts.RAIL, box(x - 0.16, x + 0.16, GANGI_POST - 0.16, GANGI_POST + 0.16, 0, z - 0.24))
        k.add(H.STONE, box(x - 0.24, x + 0.24, GANGI_POST - 0.24, GANGI_POST + 0.24, 0, 0.14))
        k.add(wa_parts.TIMBER, box(x - 0.11, x + 0.11, GANGI_POST, YF, z - 0.20, z + 0.02))      # 柱と壁をつなぐ梁
    k.m.add("ghost", wa_parts.TIMBER, *(box(*sorted((s * EX, s * 7.5)), y0, YF, z, z + 0.16) for s in (-1, 1)))


def passage(k):
    """雁木のうち、どの版でも同じ物: 地面・屋根・柱と、桁に吊る灯り（壁ぎわでは軒に隠れて見えない）。マスの境をまたいでも同じ間隔で、版を混ぜて並べても切れない"""
    gangi_ground(k)
    arcade(k)
    for x in (-2.5, 2.5):
        y = GANGI_POST
        k.add(wa_parts.TIMBER, box(x - 0.22, x + 0.22, y - 0.22, y + 0.22, 1.22, 1.34), box(x - 0.08, x + 0.08, y - 0.08, y + 0.08, 1.34, GANGI_Z - 0.24))
        k.add(M.LIT, box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.80, 1.22))
        k.add(wa_parts.PAPER, box(x - 0.20, x + 0.20, y - 0.20, y + 0.20, 0.68, 0.80))
    k.spills.append((0, -4.0, 60, 1.35, 8))                 # 通路に切れずに続く灯り


def deep_snow(k, poly, z, eave, back):
    """屋根の 1 つの面に積もった厚い雪: 瓦の筋を隠し、軒先 eave（y）から少し張り出す。back は棟（壁ぎわ）の y で、そこへ向けて薄くして棟の高さを変えない。
    下の段の切り口を少し暗くし、上の段を引いて、軒先に厚さと丸みを見せる"""
    out = 1 if eave > back else -1
    for push, lo, hi, mat in ((0.16, 0.14, 0.40, DEEP_SNOW[1]), (0.02, 0.38, 0.54, DEEP_SNOW[0])):
        ring = [(x, eave + out * push if abs(y - eave) < 1e-6 else y) for x, y in poly]
        thin = lambda y: 0.14 * (1 - abs(y - back) / abs(eave - back)) if hi > 0.5 else 0.0
        k.add(mat, M._prism([(x, y, z(x, y) + lo) for x, y in ring], [(x, y, z(x, y) + hi - max(0.0, thin(y))) for x, y in ring]))


def deep_snow_house(k, x0, x1, ze, slope, of, ob, mounds):
    """house で建てた家の屋根に、厚い雪を載せる。mounds は、降り棟の上の雪の盛り上がりの x（家の境が雪でも読めるように残す）"""
    top = ze + (YR - YF + of) * slope
    zf = lambda x, y: top - abs(y - YR) * slope
    for ye in (YF - of, YB + ob):
        deep_snow(k, [(x0, ye), (x1, ye), (x1, YR), (x0, YR)], zf, ye, YR)
        for x in mounds:
            k.add(DEEP_SNOW[0], wa_parts.beam((x, ye, zf(x, ye)), (x, YR, top), 0.44, 0.40, 0.66))
    k.add(DEEP_SNOW[0], wa_parts.beam((x0, YR, top), (x1, YR, top), 0.64, 0.30, 0.50))      # 棟の雪
    if mounds:                                              # 低い隣の上に出る棟の端の、瓦の黒い切り口を雪で包む
        k.add(DEEP_SNOW[0], *(box(*sorted((x, x + o)), YR - 0.34, YR + 0.34, top - 0.05, top + 0.48) for x, o in ((x0, -0.05), (x1, 0.05))))
        if abs(x1) < 5 and len(mounds) > 1:                 # 卯建の無い境: 棟の向こうの面の段の、破風板の暗い線も包む
            ye = YB + ob if k.layout < 2 else YF - of
            k.add(DEEP_SNOW[0], wa_parts.beam((x1, ye, zf(x1, ye)), (x1, YR, top), 0.16, -0.26, 0.42))


def roof_ladder(k, x, z):
    """雪下ろし用の固定はしご: 裏の壁から離して立て、軒先（高さ z）の上まで伸ばす。正面が見える向きでは軒の下で止める（棟の上に点でのぞく）"""
    y, w, top = YB + 0.64, 0.38, z + (0.95 if k.layout > 1 else 0.0)
    k.add(STEEL, *(box(x + s * w - 0.08, x + s * w + 0.08, y - 0.08, y + 0.08, 0, top) for s in (-1, 1)),
          *(box(x - w, x + w, y - 0.05, y + 0.05, 0.40 + 0.60 * i, 0.54 + 0.60 * i) for i in range(int((top - 0.54) / 0.60) + 1)),
          *(box(x + s * w - 0.06, x + s * w + 0.06, YB, y, z - 0.75, z - 0.63) for s in (-1, 1)))      # 壁への支え


def oil_tank(k, x, y):
    """灯油タンク: 壁 y の前に、脚つきの箱。台の石と、上の給油口"""
    k.add(H.STONE, box(x - 0.44, x + 0.44, y + 0.04, y + 0.50, 0, 0.10))
    k.add(wa_parts.TIMBER, *(box(x + s * 0.28 - 0.06, x + s * 0.28 + 0.06, y_, y_ + 0.12, 0.10, 0.34) for s in (-1, 1) for y_ in (y + 0.08, y + 0.34)))
    k.add(TANK, box(x - 0.38, x + 0.38, y + 0.06, y + 0.48, 0.32, 0.86))
    k.add(P.SNOW if k.snow else STEEL, box(x - 0.34, x + 0.34, y + 0.10, y + 0.44, 0.86, 0.96) if k.snow else box(x - 0.10, x + 0.10, y + 0.18, y + 0.34, 0.86, 0.98))


def snow_lean_to(k, x0, x1, y1, z, rise, wall, deep):
    """下屋と、deep ならその屋根の厚い雪"""
    lean_to(k, x0, x1, y1, z, rise, wall)
    if deep and k.snow:
        e = y1 + 0.35
        deep_snow(k, [(x0 - 0.25, e), (x1 + 0.25, e), (x1 + 0.25, YB), (x0 - 0.25, YB)], lambda x, y: z + (e - y) * rise / (e - YB), e, YB)


def gangi(k, deep=True, gear=True):
    """雁木の町家: 板壁の二階建て 2 軒（3:2）。通り側に、どの家でも同じ高さで続く雁木。
    軒が低く、戸と格子は下の端だけが見えるので、灯る所を床の近くまで下げる。戸と格子は、斜めの 2 つの見え方のどちらでも柱に隠れない間（柱の間隔ごとに 1.7）に置く。
    裏の雪国の手掛かり: deep = 屋根の厚い雪、gear = 雪下ろしのはしごと灯油タンク"""
    f, b_, xb, ze, s1, s2 = -YF, YB, 1.0, 3.625, 0.45, 0.30
    zw, top, _, t = pair_of(k, xb, ze, s1, s2, 0.5, wa_parts.BOARD, tones=(1.04, 0.94))
    if deep and k.snow:
        deep_snow_house(k, -EX, xb, ze, s1, 0.5, 0.4, (-EX + 0.20, xb - 0.20))
        deep_snow_house(k, xb, EX, ze, s2, 0.5, 0.4, ())
    passage(k)
    band(k, "s", f, zw - 0.30)
    k.add(wa_parts.CREAM["s" == k.shade], fbox("s", f, xb, EX, 2.3, zw - 0.28, 0, 0.05))           # 低い家の二階は白壁
    posts(k, "s", f, (xb,), 0, zw, 0.40)
    door(k, "s", f, -4.55, 2, 0.80, 1.45, (0, 1), -0.06, 0.12)
    grid(k, "s", f, -2.05, -0.45, 0.12, 1.32, wa_parts.RAIL)
    grid(k, "s", f, 1.35, 2.15, 0.12, 1.32, wa_parts.RAIL)
    door(k, "s", f, 2.95, 2, 0.80, 1.45, (0, 1), -0.06, 0.12)
    grid(k, "s", f, -4.2, -2.3, 2.64, 3.18, wa_parts.RAIL, lit=False)
    grid(k, "s", f, -1.5, 0.3, 2.64, 3.18, wa_parts.RAIL)
    grid(k, "s", f, 2.1, 4.1, 2.64, 3.18, wa_parts.RAIL, lit=False)
    k.spills += [(-3.75, -3.9, 1.7, 1.4, 11), (3.75, -3.9, 1.7, 1.4, 11)]      # 戸の前
    # 裏
    k.roof = t[0]
    k.add(wa_parts.CREAM["n" == k.shade], fbox("n", b_, xb, EX, 1.85, zw - 0.28, 0, 0.06))
    band(k, "n", b_, 1.72)
    band(k, "n", b_, zw - 0.32)
    posts(k, "n", b_, (xb,), 0, zw, 0.32)
    grid(k, "n", b_, -4.2, -2.4, 2.52, 3.08, wa_parts.RAIL, lit=False)
    win(k, "n", b_, -0.95, 0.95, 2.52, 3.08, lit=True)
    win(k, "n", b_, 3.1, 0.95, 2.52, 3.08)
    snow_lean_to(k, -4.5, -1.7, 3.4, 1.40, 0.45, wa_parts.BOARD, deep)
    win(k, "n", 3.4, -2.5, 0.9, 0.62, 1.10, lit=True)
    door(k, "n", b_, -1.25, 2, 0.58, 1.40, (0,))
    win(k, "n", b_, 3.2, 0.95, 0.78, 1.28)
    yard_patch(k, 1.5, 4.5, 4.2)
    k.fence("n", 4.2, 1.9, 4.5, 0.85)
    k.bush(2.6, 3.2, 0.50, 1.05, 131)
    k.bush(3.7, 3.25, 0.42, 0.85, 136)
    if gear:
        roof_ladder(k, 0.42, top - (b_ + 0.4 - YR) * s1)
        oil_tank(k, -3.80, 3.4)


def gangi_plaster(k):
    """雁木の町家の白壁の版: plaster と同じ軒と棟の高い家・白壁・虫籠窓・卯建に、gangi と同じ雁木。
    割りは 2:3 で、戸と格子の順も gangi と変え、混ぜて並べたときに同じ家のくり返しに見えないようにする。卯建は雁木の屋根（雪）の上から立てる"""
    f, b, xb, ze, s1, s2 = -YF, YB, -1.0, 3.405, 0.45, 0.32
    zw, top, _, t = pair_of(k, xb, ze, s1, s2, 0.5, wa_parts.CREAM, back=wa_parts.BOARD, waist=1.1, tones=(0.98, 1.06))
    if k.snow:
        deep_snow_house(k, -EX, xb, ze, s1, 0.5, 0.4, (-EX + 0.20,))      # 境の側は卯建があるので盛り上げない
        deep_snow_house(k, xb, EX, ze, s2, 0.5, 0.4, ())
    k.add(wa_parts.BOARD["s" == k.shade], fbox("s", f, -EX, EX, 0, 1.9, 0, 0.05))
    passage(k)
    band(k, "s", f, zw - 0.30)
    k.roof = t[0]                                           # passage が雁木の板の組に替えている
    udatsu(k, xb, ze, top, 0.5, 2.60 if k.snow else 2.44, 0.52, DEEP_SNOW[0])
    posts(k, "s", f, (xb,), 0, 1.8, 0.32)
    door(k, "s", f, -4.55, 2, 0.80, 1.45, (1,), -0.06, 0.12)
    grid(k, "s", f, -2.15, -1.35, 0.12, 1.32, wa_parts.RAIL)
    door(k, "s", f, 0.45, 2, 0.80, 1.45, (0, 1), -0.06, 0.12)
    grid(k, "s", f, 2.95, 4.55, 0.12, 1.32, wa_parts.RAIL)
    mushiko(k, -3.1, True, 0.92, 2.60, 3.02)
    mushiko(k, 0.7, False, 0.92, 2.60, 3.02)
    mushiko(k, 3.3, True, 0.92, 2.60, 3.02)
    k.spills += [(-3.35, -3.9, 1.4, 1.4, 11), (1.25, -3.9, 1.7, 1.4, 11), (3.75, -3.9, 1.5, 1.2, 10)]
    # 裏
    k.add(wa_parts.CREAM["n" == k.shade], fbox("n", b, -EX, EX, 1.75, zw - 0.2, 0, 0.08))
    band(k, "n", b, 1.62)
    band(k, "n", b, zw - 0.32)
    posts(k, "n", b, (xb,), 0, zw)
    for u in (-3.6, 0.6, 3.3):
        win(k, "n", b, u, 0.95, 2.36, 2.92, lit=u > 3)
    k.roof = t[1]
    snow_lean_to(k, 1.5, 4.5, 3.5, 1.35, 0.42, wa_parts.BOARD, True)
    win(k, "n", 3.5, 2.4, 0.9, 0.62, 1.06)
    door(k, "n", b, -0.4, 2, 0.65, 1.36, (1,))
    win(k, "n", b, -3.4, 0.9, 0.75, 1.25, lit=True)
    laundry(k, -4.6, -3.0, 3.05)
    pots(k, (1.05,), 3.3, 5)
    roof_ladder(k, -1.75, top - (b + 0.4 - YR) * s1)
    oil_tank(k, 3.75, 3.5)


def low(k):
    """ウ: 平屋に近い低い板壁 2 軒。境は屋根の段だけ。漁村の民家を兼ねる"""
    front_ground(k)
    f, b_, xb, ze = -YF, YB, 0.6, 2.148
    zw, _, _, t = pair_of(k, xb, ze, 0.44, 0.28, 0.5, wa_parts.BOARD, tones=(1.0, 0.94))
    band(k, "s", f, zw - 0.42)
    k.add(wa_parts.CREAM["s" == k.shade], fbox("s", f, xb, EX, 1.52, zw - 0.36, 0, 0.05))
    posts(k, "s", f, (xb,), 0, zw, 0.36)
    door(k, "s", f, -3.6, 2, 0.85, 1.46, (0, 1))
    grid(k, "s", f, -1.2, 0.1, 0.55, 1.30, wa_parts.RAIL)
    door(k, "s", f, 1.1, 2, 0.65, 1.40, ())
    door(k, "s", f, 2.8, 2, 0.90, 1.38, (0,), 0.40, 0.90)
    posts(k, "s", f, (-4.15, -1.6), 0, zw - 0.2)
    k.add(wa_parts.RAIL, box(2.6, 4.8, YF - 0.62, YF - 0.12, 0.24, 0.40))                  # 濡れ縁
    k.add(wa_parts.TIMBER, *(box(x, x + 0.26, YF - 0.60, YF - 0.34, 0, 0.26) for x in (2.7, 4.4)))
    eave_lamp(k, -1.6, YF - 0.34, 1.05)
    barrel(k, 0.55, -3.85)
    k.spills += [(-2.7, -3.9, 2.0, 1.5, 8), (3.5, -3.9, 1.4, 1.0, 5)]
    # 裏
    k.roof = t[1]
    band(k, "n", b_, zw - 0.36)
    posts(k, "n", b_, (xb,), 0, zw, 0.32)
    lean_to(k, 1.2, 4.3, 3.4, 1.18, 0.40, wa_parts.BOARD)
    door(k, "n", 3.4, 1.8, 2, 0.72, 1.02, (0,))
    win(k, "n", b_, -0.6, 0.95, 0.85, 1.35)
    win(k, "n", b_, -3.4, 0.95, 0.85, 1.35)
    laundry(k, -4.3, -1.3, 3.3, 1.15)
    pots(k, (0.7,), 2.9, 41)


def teahouse(k):
    """エ: 茶屋。低い軒に藍の暖簾、縁台と番傘。右に細い板壁の町家"""
    front_ground(k)
    f, b_, xb, ze = -YF, YB, 2.1, 2.303
    zw, _, _, t = pair_of(k, xb, ze, 0.44, 0.28, 0.62, wa_parts.CREAM, wa_parts.BOARD, wa_parts.BOARD, 0.9, (0.95, 1.05))
    band(k, "s", f, zw - 0.42)
    k.add(wa_parts.BOARD["s" == k.shade], fbox("s", f, -EX, xb, 0, 0.5, 0, 0.05))
    posts(k, "s", f, (xb,), 0, zw, 0.36)
    door(k, "s", f, -4.3, 4, 0.75, 1.62, (0, 1, 2, 3))
    door(k, "s", f, -0.8, 3, 0.80, 1.55, (0, 1), 0.55, 1.0)
    posts(k, "s", f, (-4.65, -1.07, 1.75), 0, zw - 0.2)
    noren(k, -4.3, -1.3, YF - 0.50, 1.18, 1.72, AI, 4)
    door(k, "s", f, 2.6, 2, 0.65, 1.42, (0,))
    grid(k, "s", f, 4.2, 4.75, 0.55, 1.30, wa_parts.RAIL, lit=False)
    for x0, x1 in ((-0.9, 0.4), (1.2, 2.5)):                # 縁台
        k.add(wa_parts.TIMBER, *(box(x, x + 0.24, y, y + 0.24, 0, 0.34) for x in (x0 + 0.06, x1 - 0.30) for y in (-4.42, -3.86)))
        k.add(wa_parts.RAIL, box(x0, x1, -4.48, -3.56, 0.32, 0.46))
        k.add(P.SNOW if k.snow else wa_parts.OCHRE[0], box(x0 + 0.22, x1 - 0.22, -4.50, -3.54, 0.44, 0.52))
    x, y, h = 0.8, -4.02, 0.6 if k.layout > 1 else 0.0      # 番傘（裏が見える向きでは低くする。棟の上に点でのぞく）
    k.add(wa_parts.TIMBER, cyl(x, y, 0.11, 0, 2.35 - h, n=8), cyl(x, y, 0.28, 0, 0.20, n=8))
    k.add(P.SNOW if k.snow else KAKI, cyl(x, y, 0.96, 1.86 - h, 2.30 - h, 0.10, n=16))
    k.add(P.SNOW_LOW if k.snow else CLOTH, cyl(x, y, 0.68, 2.02 - h, 2.20 - h, 0.44, n=16))
    lx = -1.07                                              # 提灯
    k.add(wa_parts.PAPER, cyl(lx, YF - 0.42, 0.27, 1.02, 1.60, n=12))
    k.add(M.LIT, cyl(lx, YF - 0.42, 0.29, 1.10, 1.40, n=12))
    k.add(wa_parts.TIMBER, cyl(lx, YF - 0.42, 0.25, 1.60, 1.76, n=12), cyl(lx, YF - 0.42, 0.23, 0.90, 1.02, n=12))
    k.spills += [(-2.8, -4.0, 2.5, 1.6, 10), (0.8, -3.8, 2.2, 1.2, 6)]
    # 裏
    k.roof = t[0]
    band(k, "n", b_, zw - 0.36)
    k.add(wa_parts.CREAM["n" == k.shade], fbox("n", b_, -EX, xb, 1.30, zw - 0.3, 0, 0.07))
    posts(k, "n", b_, (xb,), 0, zw, 0.32)
    lean_to(k, -3.9, 0.3, 3.5, 1.28, 0.42, wa_parts.BOARD)
    win(k, "n", 3.5, -2.8, 1.0, 0.62, 1.02, lit=True)
    door(k, "n", 3.5, -1.4, 2, 0.70, 1.10, (0,))
    door(k, "n", b_, 2.5, 2, 0.60, 1.32, ())
    win(k, "n", b_, 4.3, 0.7, 0.85, 1.35, lit=True)
    k.add(wa_parts.RAIL, *(cyl(x, 2.75, 0.30, z, z + 0.5, 0.32, n=12) for x, z in ((1.0, 0), (1.7, 0), (1.35, 0.5))))      # 積んだ樽
    if k.snow:
        k.add(P.SNOW, cyl(1.35, 2.75, 0.30, 1.0, 1.1, 0.24, n=12))
    pots(k, (4.0, 4.6), 3.0, 61)


def souvenir(k):
    """オ: 土産物屋。店先を開き、奥の明るい板壁の前に台と品物、のぼり旗 2 本。右に細い板壁の町家。文字は点だけ"""
    front_ground(k)
    f, b_, xb, ze = -YF, YB, 2.5, 3.405
    zw, _, _, t = pair_of(k, xb, ze, 0.45, 0.30, 0.5, wa_parts.CREAM, wa_parts.BOARD, wa_parts.BOARD, 1.1, (1.0, 0.94))
    awning(k, 1.88, 0.66, 0.24, xb, t)
    band(k, "s", f, zw - 0.30)
    u0, u1 = -4.5, 2.1
    k.add(wa_parts.TIMBER, fbox("s", f, -EX, xb, 0, 1.95, 0, 0.05))
    k.add(INSIDE, fbox("s", f, u0, u1, 0.1, 1.75, 0, 0.08))
    w = (u1 - u0) / 3
    k.add(M.LIT, *(fbox("s", f, u0 + w * i + 0.35, u0 + w * (i + 1) - 0.35, 0.98, 1.34, 0.02, 0.10) for i in range(3)))      # 奥の灯り
    posts(k, "s", f, (u0, u1), 0, 1.8)
    posts(k, "s", f, (xb,), 0, zw, 0.36)
    for n, (x0, x1) in enumerate(((-4.3, -2.1), (-0.3, 1.9))):      # 品物の台（2 段）
        k.add(wa_parts.RAIL, box(x0, x1, -4.05, YF, 0, 0.34), box(x0, x1, -3.62, YF, 0.3, 0.62))
        for y, z in ((-3.98, 0.34), (-3.56, 0.62)):
            for i in range(4):
                a_ = x0 + 0.08 + (x1 - x0 - 0.08) * i / 4
                k.add(GOODS[(n * 3 + i + (z > 0.5)) % 4], box(a_, a_ + 0.44, y, y + 0.30, z, z + 0.22))
    noren(k, -2.0, -0.4, YF - 0.54, 1.30, 1.70, KAKI, 3)
    grid(k, "s", f, -4.1, -1.6, 2.44, 3.00, wa_parts.RAIL, lit=False)
    grid(k, "s", f, -0.7, 1.8, 2.44, 3.00, wa_parts.RAIL)
    door(k, "s", f, 2.95, 2, 0.70, 1.45, (1,))
    grid(k, "s", f, 3.05, 4.45, 2.44, 3.00, wa_parts.RAIL, lit=False)
    flag(k, -4.6, -4.55, KAKI)
    flag(k, 2.45, -4.55, AI)
    k.spills += [(-3.0, -4.0, 2.2, 1.5, 9), (0.8, -4.0, 2.2, 1.5, 9), (-1.2, -4.0, 1.8, 1.4, 9)]
    # 裏
    k.roof = t[0]
    band(k, "n", b_, 1.62)
    band(k, "n", b_, zw - 0.32)
    k.add(wa_parts.CREAM["n" == k.shade], fbox("n", b_, -EX, xb, 1.84, zw - 0.3, 0, 0.07))
    posts(k, "n", b_, (xb,), 0, zw, 0.32)
    for u in (-3.4, -0.4, 3.8):
        win(k, "n", b_, u, 0.95, 2.36, 2.92, lit=u < -3)
    door(k, "n", b_, -4.2, 2, 0.75, 1.38, (0,))
    lean_to(k, -0.5, 2.1, 3.2, 1.35, 0.42, wa_parts.BOARD)
    win(k, "n", 3.2, 0.8, 0.9, 0.62, 1.06)
    win(k, "n", b_, 3.8, 0.9, 0.76, 1.24, lit=True)
    for x, y, z, s in ((-2.0, 2.7, 0, 0.55), (-1.35, 2.75, 0, 0.5), (-1.7, 2.7, 0.52, 0.5)):      # 積んだ木箱
        k.add(wa_parts.RAIL, box(x - s / 2, x + s / 2, y - s / 2, y + s / 2, z, z + 0.5))
        k.add(wa_parts.SASH, box(x - s / 2 - 0.02, x + s / 2 + 0.02, y - s / 2 - 0.02, y + s / 2 + 0.02, z + 0.18, z + 0.32))
    pots(k, (2.9,), 2.9, 81)


KINDS = {"plaster": plaster, "board": board, "low": low, "gangi": gangi, "gangi_plaster": gangi_plaster,
         "gangi_back0": functools.partial(gangi, deep=False, gear=False), "gangi_back1": functools.partial(gangi, gear=False), "teahouse": teahouse, "souvenir": souvenir}
LOOK = wa_materials.Look(tile=0.7, wall=1.0)      # 小さい屋根なので、瓦の濃淡は旅館・本堂より控えめ
GHOSTS = set()                     # いま描いている絵の、影だけを落とす物の名前


def _hide_ghosts(*_):
    """隣のマスの家の代わり（影だけを落とす物。札 ghost）を、カメラから隠す"""
    for name in GHOSTS:
        bpy.data.objects[name].visible_camera = False


def _build(kind):
    def build(m, layout):
        k = wa_parts.Builder(m, layout, wa_parts.KAWARA, wa_parts.CREAM)
        shared_parts.note("depot_st_kawara")          # tone() の瓦は材質の名前が変わるので、共有の瓦を使うことをここで控える
        KINDS[kind](k)
        GHOSTS.clear()
        GHOSTS.update(f"wa_{i}" for i, (tag, _) in enumerate(m.parts) if tag == "ghost")      # wa_parts._draw が付ける物の名前
        return k
    return build


def sheet(name, kind):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の足元の光・雪の足元の光、列 = 向き（正面が南・東・北・西）"""
    bpy.app.handlers.render_pre.append(_hide_ghosts)
    try:
        wa_parts.sheet(name, (1, 1), _build(kind), LOOK)
    finally:
        bpy.app.handlers.render_pre.remove(_hide_ghosts)
    shrine._finish(R.sheet_path(name + ".png"))
