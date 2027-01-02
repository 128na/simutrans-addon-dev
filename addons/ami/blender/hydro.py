"""水力発電所の建屋（#2298）の形。1×1 の名所の建物で、正面（-y）が下流、裏（+y）が堤体。横（x）に 1〜3 つ並べて長くする。

    hall = 平らな屋根の大ホール。柱・帯・屋上の天窓が升の左右の端まで通り、隣のホールと 1 棟に見える
    control = 制御室と、屋外の変圧器の升
堤体の側の台は hydro_pad（鉄管の升と共通）。ホールの裏には、鉄管の付け根（PIPE_*）が台の上から壁へ入る。
看板・字は付けない。座標・描く流れ・シートの並びは wa_parts.py（1 マス = 10）。
"""
import math

import shrine
import sheetlib as R
import wa_parts
from koban import lifted
from sheetlib import depot_model as M
from sheetlib import station_parts as P
from sheetlib.depot_model import _prism, box, cyl, fbox, flat, fpoly, mottled
from wa_parts import pair

PAD_X, PAD_Z = 3.5, 0.5                      # 堤体の側の台: 横は ±PAD_X（升の 15〜85%）、上の面の高さ
PIPE_XS, PIPE_R = (-2.5, 0.0, 2.5), 0.38     # 鉄管の付け根: 横の位置・半径
PIPE_Y, PIPE_Z, PIPE_BEND = 4.30, 1.66, 0.52  # 台から立ち上がる位置・壁へ入る高さ（どちらも管の中心）・曲がりの半径
BASE = 1.3                                   # 放水口のある基礎の高さ
PAD_RGB, PAD_KERB_RGB = (0.40, 0.39, 0.36), (0.56, 0.55, 0.51)
PAD = mottled("hy_pad", PAD_RGB, 0.05, 2.2, 0.08)
PAD_KERB = flat("hy_pad_kerb", PAD_KERB_RGB, 0.9)

PIPE = lifted("hy_pipe", (0.175, 0.255, 0.31), 0.10)                           # 鉄管
PIPE_RING = lifted("hy_pipe_ring", (0.47, 0.53, 0.56), 0.12)                 # 鉄管の継ぎ輪（根元・曲がりの下・壁ぎわ）

CONC = pair("hy_conc", (0.43, 0.42, 0.385), (0.55, 0.54, 0.50))              # 基礎のコンクリート
STAIN = pair("hy_stain", (0.34, 0.335, 0.30), (0.44, 0.43, 0.39))            # 雨だれ
WHITE = pair("hy_white", (0.66, 0.67, 0.65), (0.80, 0.815, 0.80), 0.03)      # 制御室の壁
WHITE_LT = pair("hy_white_lt", (0.80, 0.81, 0.79), (0.93, 0.945, 0.93), 0.02)
RAW = pair("hy_raw", (0.535, 0.515, 0.455), (0.66, 0.64, 0.57), 0.05)           # ホールの壁: 打ち放しのコンクリート
RAW_LT = pair("hy_raw_lt", (0.67, 0.65, 0.58), (0.80, 0.78, 0.70), 0.03)
RAW_ST = pair("hy_raw_st", (0.43, 0.415, 0.365), (0.54, 0.525, 0.465), 0.04)
BLUE = pair("hy_blue", (0.10, 0.22, 0.31), (0.145, 0.29, 0.40), 0.03)        # 軒の帯
BLUE_END = flat("hy_blue_end", (0.065, 0.15, 0.21), 0.8)                     # 帯の端の小口（日なたで、日陰の正面と同じ明るさに見える色）
DECK = mottled("hy_deck", (0.36, 0.37, 0.37), 0.05, 2.0, 0.10)               # 平らな屋根
DECK_RIB = flat("hy_deck_rib", (0.45, 0.455, 0.445), 0.9)                    # 屋根の継ぎ目の押さえ
RIM = lifted("hy_rim", (0.44, 0.445, 0.435), 0.50)                            # 屋根・床の板の、日陰になる端の小口（上の面と同じ明るさに見える色）
CAST = flat("hy_cast", (0.165, 0.16, 0.15), 0.9)                              # 隣のホールの影に入る床（cast_floor）
CAST_KERB = flat("hy_cast_kerb", (0.215, 0.21, 0.195), 0.9)
RIM_SNOW = lifted("hy_rim_snow", (0.84, 0.88, 0.94), 0.60)
GUTTER = flat("hy_gutter", (0.20, 0.205, 0.21), 0.9)                         # 天窓の根元の溝
SKY_GLASS = flat("hy_sky_glass", (0.13, 0.22, 0.28), 0.3)                    # 天窓のガラス（夜は灯らない所）
FRAME = lifted("hy_frame", (0.60, 0.61, 0.58), 0.12)                         # 窓の桟
DARK = flat("hy_dark", (0.022, 0.028, 0.030), 0.9)                           # 放水口の奥
LIT_LOW = flat("hy_lit_low", (0.10, 0.10, 0.10), 0.3, "window_lit2")         # 窓の下の方。昼は M.LIT より暗く、夜は同じ色
DOOR = lifted("hy_door", (0.13, 0.25, 0.31), 0.10)
WATER = mottled("hy_water", (0.055, 0.165, 0.175), 0.08, 1.6, 0.10)
WATER_HI = flat("hy_water_hi", (0.15, 0.32, 0.33), 0.3)
FOAM = lifted("hy_foam", (0.66, 0.77, 0.78), 0.10)
FOAM_LOW = lifted("hy_foam_low", (0.34, 0.50, 0.51), 0.08)
ASPHALT = mottled("hy_yard", (0.33, 0.325, 0.30), 0.06, 2.2, 0.08)
TANK = lifted("hy_tank", (0.27, 0.35, 0.33), 0.08)                           # 変圧器
TANK_DK = lifted("hy_tank_dk", (0.155, 0.21, 0.20), 0.08)
BUSHING = lifted("hy_bushing", (0.42, 0.20, 0.11), 0.12)                     # 碍管
INSUL = lifted("hy_insul", (0.80, 0.83, 0.83), 0.12)
GALV = lifted("hy_galv", (0.44, 0.47, 0.48), 0.12)                           # 亜鉛めっきの鉄骨


# ---------------------------------------------------------------- 共通の部品
def hydro_pad(k, y0=3.0, y1=5.0):
    """堤体の側のコンクリートの台（y0〜y1）。鉄管の升は hydro_pad(k, -5, …) で同じ台を続ける"""
    k.add(PAD, box(-PAD_X, PAD_X, y0, y1, M.UNDER, PAD_Z))
    if k.snow:
        k.add(k.snow_roof[0], box(-PAD_X, PAD_X, y0, y1, PAD_Z, PAD_Z + 0.10))
    else:
        k.add(PAD_KERB, *(box(a, a + 0.28, y0, y1, PAD_Z, PAD_Z + 0.06) for a in (-PAD_X, PAD_X - 0.28)))


def snow_on(k, x0, x1, y0, y1, z, h=0.14):
    if k.snow:
        k.add(k.snow_roof[0], box(x0, x1, y0, y1, z, z + h))


def block(k, x0, x1, y0, y1, z0, z1, mat):
    """壁の箱。日陰の面だけ明るい材質を張る。面の表 {側: (距離, u0, u1)} を返す"""
    f = {"s": (-y0, x0, x1), "n": (y1, x0, x1), "e": (x1, y0, y1), "w": (-x0, y0, y1)}
    p, a, b = f[k.shade]
    t = 0.03 if p > 4.97 else 0.0                       # 升の端の面は、板の厚みだけ箱を引っ込めて、外へ出さない
    k.add(mat[0], box(x0 + t * (k.shade == "w"), x1 - t * (k.shade == "e"), y0 + t * (k.shade == "s"), y1 - t * (k.shade == "n"), z0, z1))
    k.add(mat[1], fbox(k.shade, p, a, b, z0, z1, -t, 0.03 - t))
    return f


def strip(k, mat, side, plane, u0, u1, z0, z1, d=0.14):
    """壁に張る帯・付け柱"""
    k.add(mat[side == k.shade], fbox(side, plane, u0, u1, z0, z1, 0, d))


def window(k, side, plane, u, w, z0, z1, cols, rows, trim):
    """縦長の大窓: 明るい縁と窓台、暗い枠、灯るガラス、細い桟。ガラスは上が空を映して明るい"""
    def pane(mat, grow, a, b, d0, d1):
        k.add(mat, fbox(side, plane, u - w / 2 - grow, u + w / 2 + grow, a, b, d0, d1))
    pane(trim[side == k.shade], 0.22, z0 - 0.06, z1 + 0.20, 0, 0.05)
    pane(trim[side == k.shade], 0.30, z0 - 0.24, z0, 0, 0.13)
    pane(M.STEEL, 0.05, z0, z1 + 0.06, 0.01, 0.06)
    pane(LIT_LOW, 0, z0, z1, 0.02, 0.07)
    pane(M.LIT, 0, z0 + (z1 - z0) * 0.55, z1, 0.03, 0.08)
    for i in range(1, cols):
        v = u - w / 2 + w * i / cols
        k.add(FRAME, fbox(side, plane, v - 0.08, v + 0.08, z0, z1, 0.04, 0.11))
    for i in range(1, rows):
        z = z0 + (z1 - z0) * i / rows
        pane(FRAME, 0, z - 0.07, z + 0.07, 0.04, 0.11)


def stains(k, mat, side, plane, us, z1, drop):
    """帯や窓台の下の雨だれ（長さを変えた細い筋）"""
    for i, u in enumerate(us):
        k.add(mat[side == k.shade], fbox(side, plane, u - 0.09, u + 0.09 + 0.08 * (i % 2), z1 - drop * (0.55 + 0.45 * ((i * 7) % 5) / 4), z1, 0, 0.04))


def run(k, mat, end, side, plane, u0, u1, z0, z1, d):
    """正面・裏の壁に張る、升の端（±5）まで届く帯・柱。端の小口は、隣の升との境に 1px の線で出るので、
    正面の面と同じ明るさに見える色にする（end = 小口が日なたのときの暗い色。日陰のときは mat の日陰の色）"""
    t = 0.03
    a, b = max(u0, -5 + t), min(u1, 5 - t)
    strip(k, mat, side, plane, a, b, z0, z1, d)
    for edge, s, lo, hi in ((u0 == -5, "w", -5, a), (u1 == 5, "e", b, 5)):
        if edge:
            k.add(mat[1] if s == k.shade else end, fbox(side, plane, lo, hi, z0, z1, 0, d))


def rim(k, y0, y1, z0, z1):
    """升の端まで届く屋根・床の板の、日陰の側の小口を明るくする（隣の升との境に暗い線が出ない）"""
    if k.shade in "ew":
        k.add(RIM_SNOW if k.snow else RIM, box(*((4.97, 5) if k.shade == "e" else (-5, -4.97)), y0, y1, z0, z1 + 0.005))


def cast_floor(k, plane):
    """正面が東の向きで、西の隣のホールの影に入る床の三角を、影の色にする（隣の影は描けず、升の境だけ床が白く光る）"""
    if k.shade != "s" or k.snow:
        return
    y0, y1, z = -5.0, -plane, WALL_H + 0.061                # 光は画面の左上から 45 度で来るので、建物の角から 45 度の線が影の境
    def lay(mat, pts, z1):
        k.add(mat, _prism([(x, y, WALL_H) for x, y in pts], [(x, y, z1) for x, y in pts]))
    lay(CAST, [(-5, y0), (-4, y0), (-4, y1 - 1), (-5, y1)], z)
    lay(CAST_KERB, [(-4.24, y0), (-4, y0), (-4, y1 - 1), (-4.24, y1 - 0.76)], z + 0.005)
    lay(CAST_KERB, [(-5, y0), (-2.5 - GAP, y0), (-2.5 - GAP, -4.66), (-4, -4.66), (-4, -4.76), (-5, -4.76)], z + 0.01)
    k.add(CAST, box(-5, -4.97, y0, y1, M.UNDER, z))


def outlet(k, plane, u, w, top):
    """放水口: 明るい縁、暗い奥、流れ出る白い水"""
    k.add(CONC[k.shade == "s"], fbox("s", plane, u - w / 2 - 0.25, u + w / 2 + 0.25, M.UNDER, top + 0.20, 0, 0.07))
    k.add(DARK, fbox("s", plane, u - w / 2, u + w / 2, M.UNDER, top, 0.02, 0.10))
    def fan(mat, n, a, b, z):                            # 先の細る流れ
        k.ground(mat, _prism([(u - a, -plane, M.UNDER), (u - b, -plane - n, M.UNDER), (u + b, -plane - n, M.UNDER), (u + a, -plane, M.UNDER)], [(u - a, -plane, z), (u - b, -plane - n, z), (u + b, -plane - n, z), (u + a, -plane, z)]))
    fan(WATER_HI, 1.75, w * 0.46, w * 0.30, 0.02)
    fan(FOAM_LOW, 1.20, w * 0.42, w * 0.22, 0.03)
    fan(FOAM, 0.62, w * 0.40, w * 0.26, 0.04)


WALL_H, GAP = 0.42, 0.85                     # 放水槽の壁の高さ（制御室の升の擁壁とそろえる）と、正面の壁の切れ目の幅の半分


def tailrace(k, plane, outs, w):
    """正面の放水槽: 放水口ごとに、コンクリートの壁で囲んだ水槽。正面の壁は真ん中だけ切れて、水が升の辺まで届く（川・運河につながる）"""
    top = k.snow_roof[0] if k.snow else PAD_KERB
    half = w / 2
    for u in outs:
        k.ground(WATER, box(u - half, u + half, -4.66, -plane, M.UNDER, 0.0), box(u - GAP, u + GAP, -5, -4.66, M.UNDER, 0.0))
        k.ground(WATER_HI, box(u - GAP + 0.1, u + GAP - 0.1, -4.74, -4.60, M.UNDER, 0.02))
        outlet(k, plane, u, w - 0.3, 0.86)
        k.spills.append((u, -plane - 0.8, 1.5, 1.4, 8))
        for a, b in ((u - half, u - GAP), (u + GAP, u + half)):             # 正面の壁
            k.add(CONC[0], box(a, b, -5, -4.66, M.UNDER, WALL_H))
            k.add(top, box(a, b, -5, -4.66, WALL_H, WALL_H + 0.06))
    cast_floor(k, plane)
    edges = [-5.0] + [e for u in outs for e in (u - half, u + half)] + [5.0]
    rim(k, -5, -plane, WALL_H - 0.16, WALL_H + (0.10 if k.snow else 0.0))
    for a, b in zip(edges[::2], edges[1::2]):                                # 水槽の間の床
        k.add(CONC[0], box(a, b, -5, -plane, M.UNDER, WALL_H))
        if k.snow:
            k.add(top, box(a, b, -5, -plane, WALL_H, WALL_H + 0.10))
        else:
            k.add(top, *(box(e - 0.24 * (e == b), e + 0.24 * (e == a), -5, -plane, WALL_H, WALL_H + 0.06) for e in (a, b) if abs(e) < 5), box(a, b, -5, -4.76, WALL_H, WALL_H + 0.06))


def foundation(k, y0, y1, outs, xw):
    """放水口の上の基礎と、上の縁の明るい笠"""
    block(k, -xw, xw, y0 + 0.08, y1, M.UNDER, BASE, CONC)
    run(k, CONC, STAIN[0], "s", -y0 - 0.08, -5, 5, M.UNDER, BASE, 0.08)
    run(k, CONC, STAIN[0], "n", y1, -5, 5, M.UNDER, BASE, 0.05)
    stains(k, STAIN, "s", -y0, [o + e for o in outs for e in (-0.4, 0.1, 0.45) if abs(o + e) < 4.8], BASE - 0.1, 0.75)
    run(k, RAW_LT, RAW_ST[0], "s", -y0, -5, 5, BASE - 0.20, BASE, 0.07)
    snow_on(k, -5, 5, y0, y0 + 0.3, BASE, 0.10)


def service_door(k, plane, u, w, top, above=False):
    """裏の戸（台の上）。上に庇。灯りは脇か、鉄管の陰になるときは庇の上（above）"""
    strip(k, CONC, "n", plane, u - w / 2 - 0.2, u + w / 2 + 0.2, PAD_Z, top + 0.2, 0.06)
    k.add(DOOR, fbox("n", plane, u - w / 2, u + w / 2, PAD_Z, top, 0.02, 0.10))
    k.add(M.STEEL, *(fbox("n", plane, u - w / 2, u + w / 2, z - 0.05, z + 0.05, 0.03, 0.12) for z in (PAD_Z + 0.5, PAD_Z + 1.0, PAD_Z + 1.5) if z < top - 0.1))
    k.add(CONC[0], box(u - w / 2 - 0.3, u + w / 2 + 0.3, plane, plane + 0.55, top + 0.2, top + 0.36))
    snow_on(k, u - w / 2 - 0.3, u + w / 2 + 0.3, plane, plane + 0.55, top + 0.36, 0.10)
    a, z = (u - 0.14, top + 0.46) if above else (u + w / 2 + 0.28, top - 0.55)
    k.add(P.LAMP, fbox("n", plane, a, a + 0.28, z, z + 0.30, 0, 0.16))
    k.spills.append((u, plane + 0.8, 1.8, 1.3, 10))


def railing(k, side, plane, u0, u1, z, h=0.62, step=1.25):
    """鉄の手すり"""
    n = max(1, round((u1 - u0) / step))
    k.add(GALV, fbox(side, plane, u0, u1, z + h - 0.14, z + h, -0.14, 0), *(fbox(side, plane, u0 + (u1 - u0 - 0.14) * i / n, u0 + (u1 - u0 - 0.14) * i / n + 0.14, z, z + h, -0.14, 0) for i in range(n + 1)))


def insulator(k, x, y, z, h=0.9, mat=INSUL):
    """碍子: ひだのある短い柱"""
    k.add(M.IRON, cyl(x, y, 0.07, z, z + h + 0.12, n=8))
    n = 3
    k.add(mat, *(cyl(x, y, 0.20, z + h * i / n + 0.05, z + h * (i + 0.75) / n, 0.12, n=10) for i in range(n)))


# ---------------------------------------------------------------- ホール
def hall(k):
    """平らな屋根の大ホール: 縦の柱と細長い窓のくり返し、青い帯、棟の長さに通る天窓"""
    yf, yb, zt, xw = -2.2, 3.2, 5.75, 4.86                # 左右の壁は xw まで引っ込め、正面・裏の帯と柱だけを升の端まで通す
    outs = (-2.5, 2.5)
    hydro_pad(k)
    tailrace(k, -yf + 0.25, outs, 3.0)
    foundation(k, yf - 0.25, yb, (-5.0, 0.0, 5.0), xw)
    f = block(k, -xw, xw, yf, yb, BASE, zt, RAW)
    for s in "sn":
        p = f[s][0]
        low, rows = (1.75, 4) if s == "s" else (2.95, 2)
        for u in (-3.75, -1.25, 1.25, 3.75):
            window(k, s, p, u, 1.05, low, 4.15, 2, rows, RAW_LT)
            stains(k, RAW_ST, s, p, (u - 0.75, u - 0.2, u + 0.35, u + 0.7), zt - 0.6, 0.72)
        for v in (-5.0, -2.5, 0.0, 2.5, 5.0):
            run(k, RAW_LT, RAW_ST[0], s, p, max(-5, v - 0.24), min(5, v + 0.24), BASE, zt - 0.55, 0.34)
        run(k, BLUE, BLUE_END, s, p, -5, 5, zt - 0.62, zt + 0.02, 0.36)
        run(k, RAW_LT, RAW_ST[0], s, p, -5, 5, zt + 0.02, zt + 0.20, 0.40)
    for s in "ew":
        p, a, b = f[s]
        w = (b - a) / 2
        for u in (a + w / 2, b - w / 2):
            window(k, s, p, u, 1.05, 1.75, 4.15, 2, 4, RAW_LT)
            stains(k, RAW_ST, s, p, (u - 0.75, u - 0.2, u + 0.35, u + 0.7), zt - 0.6, 0.72)
        for v in (a, a + w, b):
            strip(k, RAW_LT, s, p, max(a, v - 0.24), min(b, v + 0.24), BASE, zt - 0.55, 0.08)
        strip(k, BLUE, s, p, a, b, zt - 0.62, zt - 0.08, 0.10)
    for u in outs:
        gate_hoist(k, u, yf - 0.25)
    for x in PIPE_XS:
        penstock(k, x, yb)
    service_door(k, yb + 0.05, 1.25, 0.72, 2.0, above=True)
    roof(k, yf, yb, zt)


RISE = 0.64                                  # 天窓の棟の高さ。画面の見下ろし（30 度）より急にして、裏の面の桟が棟の上に点でのぞかないようにする


def roof(k, yf, yb, zt):
    """屋上: 柱の線にそろえた継ぎ目の押さえ、左右の端まで通る天窓、柱の間ごとの小さい換気筒。
    升の端に縁を立てない（隣のホールとの境が線で見える）。天窓は影を落とさない（影が升の境で切れる）"""
    snow = k.snow_roof[0]
    k.add(snow if k.snow else DECK, box(-5, 5, yf + 0.1, yb - 0.1, zt - 0.1, zt + 0.06))
    for y0, y1 in ((yf - 0.40, yf + 0.06), (yb - 0.06, yb + 0.40)):
        k.add(snow if k.snow else RAW_LT[0], box(-5, 5, y0, y1, zt + 0.02, zt + (0.32 if k.snow else 0.24)))
    if not k.snow:
        k.add(DECK_RIB, *(box(max(-5, x - 0.14), min(5, x + 0.14), yf + 0.06, yb - 0.06, zt, zt + 0.09) for x in (-5.0, -2.5, 0.0, 2.5, 5.0)))
    rim(k, yf - 0.40, yb + 0.40, zt - 0.06, zt + 0.06)
    for y0, y1 in ((yf - 0.40, yf + 0.06), (yb - 0.06, yb + 0.40)):
        rim(k, y0, y1, zt + 0.06, zt + (0.32 if k.snow else 0.24))
    yc, h, z = 1.0, 0.85, zt + 0.34
    def fin(mat, *geos):
        k.m.add("fin", mat, *geos)
    def gable(g, x0, x1, up, z0=z):                      # 天窓の切妻の形を x0〜x1 に通す
        return fpoly("e", x1, [(yc - g, z0), (yc + g, z0), (yc + g, z + up), (yc, z + RISE + up), (yc - g, z + up)], x0 - x1, 0)
    if not k.snow:
        fin(GUTTER, box(-5, 5, yc - h - 0.34, yc + h + 0.34, zt, zt + 0.10))
    fin(WHITE_LT[0], box(-5, 5, yc - h - 0.10, yc + h + 0.10, zt, z))
    fin(SKY_GLASS, gable(h, -5, 5, 0.0))
    fin(M.ROOF_LIT, *(gable(h, x - 0.15, x + 0.15, 0.03) for x in (-4.375 + 1.25 * i for i in range(8))))      # 灯るのはガラスの真ん中だけで、夜も灰のまま（壁の窓より暗い）
    fin(FRAME, *(gable(h + 0.03, max(-5, x - 0.08), min(5, x + 0.08), 0.07) for x in (-5 + 1.25 * i for i in range(9))))
    fin(snow if k.snow else WHITE_LT[0], box(-5, 5, yc - 0.12, yc + 0.12, z + RISE - 0.10, z + RISE + 0.10))
    for x in (-3.75, -1.25, 1.25, 3.75):
        k.add(GALV, cyl(x, -1.20, 0.24, zt, zt + 0.34, n=14))
        k.add(snow if k.snow else GALV, cyl(x, -1.20, 0.38, zt + 0.34, zt + 0.50, 0.22, n=14))


def tube(x, path, r, n=16):
    """(y, z, 向きの角) の列 path に沿う、太さ r の管。角 0 = 真上へ、90 度 = 壁（-y）へ"""
    vs, fs = [], []
    for y, z, t in path:
        for i in range(n):
            a = 2 * math.pi * i / n
            out = r * math.sin(a)                       # 曲がりの外側（上・堤体の側）への量
            vs.append((x + r * math.cos(a), y + out * math.cos(t), z + out * math.sin(t)))
    for q in range(len(path) - 1):
        fs += [(q * n + i, q * n + (i + 1) % n, (q + 1) * n + (i + 1) % n, (q + 1) * n + i) for i in range(n)]
    last = (len(path) - 1) * n
    return vs, fs + [tuple(range(n))[::-1], tuple(range(last, last + n))]


def penstock(k, x, y):
    """鉄管の付け根: 台の上面から立ち上がり、曲がって壁へ入る（斜面の升の管は、台の中へ入って終わる）"""
    cy, cz = PIPE_Y - PIPE_BEND, PIPE_Z - PIPE_BEND        # 曲がりの中心
    def bend(r, a, b, m=8):
        ts = [math.radians(a + (b - a) * i / m) for i in range(m + 1)]
        return [(cy + r * math.cos(t), cz + r * math.sin(t), t) for t in ts]
    strip(k, CONC, "n", y, x - 0.66, x + 0.66, PAD_Z, PIPE_Z + 0.64, 0.40)
    snow_on(k, x - 0.66, x + 0.66, y + 0.10, y + 0.40, PIPE_Z + 0.64, 0.10)
    k.add(CONC[0], box(x - 0.62, x + 0.62, PIPE_Y - 0.62, PIPE_Y + 0.62, PAD_Z, PAD_Z + 0.16))
    k.add(PIPE, tube(x, [(PIPE_Y, PAD_Z, 0.0)] + bend(PIPE_BEND, 0, 90) + [(y + 0.1, PIPE_Z, math.pi / 2)], PIPE_R))
    k.add(PIPE_RING, tube(x, [(PIPE_Y, PAD_Z + 0.16, 0.0), (PIPE_Y, PAD_Z + 0.32, 0.0)], PIPE_R + 0.10),
          tube(x, [(PIPE_Y, cz - 0.16, 0.0), (PIPE_Y, cz, 0.0)], PIPE_R + 0.07),
          tube(x, [(y + 0.54, PIPE_Z, math.pi / 2), (y + 0.40, PIPE_Z, math.pi / 2)], PIPE_R + 0.10))
    if k.snow:
        k.add(k.snow_roof[0], tube(x, bend(PIPE_BEND + 0.18, 50, 90, 5), 0.27))


def gate_hoist(k, u, y):
    """放水口のゲートと、巻き上げ機の載る低い門（鉄骨の灰と機械の緑。目立つ色を使わない）"""
    for o in (-1.42, 1.42):
        k.add(GALV, box(u + o - 0.12, u + o + 0.12, y - 0.42, y - 0.18, 0, 1.95))
    k.add(TANK_DK, box(u - 1.30, u + 1.30, y - 0.34, y - 0.22, 0.98, 1.42))      # 引き上げたゲート
    k.add(GALV, box(u - 1.62, u + 1.62, y - 0.50, y - 0.10, 1.90, 2.10))
    k.add(TANK, box(u - 0.42, u + 0.42, y - 0.54, y - 0.06, 2.10, 2.46))
    k.add(TANK_DK, *(box(u + o - 0.16, u + o + 0.16, y - 0.46, y - 0.14, 2.10, 2.32) for o in (-1.2, 1.2)))
    snow_on(k, u - 1.62, u + 1.62, y - 0.50, y - 0.10, 2.10, 0.08)


# ---------------------------------------------------------------- 制御室と変圧器
def transformer(k, x, y, z0=0.0):
    """屋外の変圧器: 胴、両脇の放熱器、油の槽、碍管 3 本。碍管の先の高さを返す"""
    add = k.add
    k.add = lambda mat, *geos: add(mat, *(([(v[0], v[1], v[2] + z0) for v in vs], fs) for vs, fs in geos))
    k.add(CONC[0], box(x - 1.35, x + 1.35, y - 1.0, y + 1.0, 0, 0.26))
    k.add(TANK, box(x - 0.85, x + 0.85, y - 0.55, y + 0.55, 0.26, 1.72))
    k.add(TANK_DK, box(x - 0.95, x + 0.95, y - 0.64, y + 0.64, 1.60, 1.76))
    for s in (-1, 1):
        k.add(TANK_DK, box(*sorted((x + s * 0.85, x + s * 1.12)), y - 0.50, y + 0.50, 0.46, 1.50))
        k.add(TANK, *(box(*sorted((x + s * 0.85, x + s * 1.22)), y + o - 0.08, y + o + 0.08, 0.42, 1.54) for o in (-0.42, 0.0, 0.42)))
    k.add(TANK_DK, *(box(x + o - 0.07, x + o + 0.07, y - 0.60, y - 0.54, 0.34, 1.60) for o in (-0.5, 0.0, 0.5)))
    k.add(TANK, box(x - 0.75, x + 0.75, y + 0.30, y + 0.74, 2.02, 2.42))
    snow_on(k, x - 0.95, x + 0.95, y - 0.64, y + 0.25, 1.76, 0.10)
    snow_on(k, x - 0.75, x + 0.75, y + 0.30, y + 0.74, 2.42, 0.10)
    for o in (-0.55, 0.0, 0.55):
        insulator(k, x + o, y - 0.22, 1.76, 0.78, BUSHING)
    k.add = add
    return z0 + 2.66


def control(k):
    """低い制御室と、変圧器 2 台・引き出しの鉄構のある屋外の升"""
    hydro_pad(k)
    k.ground(M.SNOW_OPEN if k.snow else ASPHALT, box(-5, 5, -5, 3.2, M.UNDER, 0.0))
    block(k, -5, 5, -5, -4.66, M.UNDER, 0.42, CONC)
    snow_on(k, -5, 5, -5, -4.66, 0.42, 0.10)
    railing(k, "s", 4.72, -5, 5, 0.42)
    # 制御室
    x0, x1, yf, yb, zt = -4.75, 0.55, -1.5, 3.2, 2.95
    f = block(k, x0, x1, yf, yb, 0, zt, WHITE)
    for s, (p, a, b) in f.items():
        strip(k, CONC, s, p, a, b, 0, 0.42, 0.07)
        strip(k, BLUE, s, p, a - 0.1, b + 0.1, zt - 0.42, zt, 0.14)
        strip(k, WHITE_LT, s, p, a - 0.14, b + 0.14, zt, zt + 0.16, 0.18)
    k.add(k.snow_roof[0] if k.snow else DECK, box(x0, x1, yf, yb, zt, zt + (0.26 if k.snow else 0.10)))
    window(k, "s", -yf, -3.0, 2.7, 1.20, 2.20, 4, 2, WHITE_LT)
    k.add(DOOR, fbox("s", -yf, -0.95, -0.15, 0.1, 1.95, 0, 0.10))
    k.add(M.LIT, fbox("s", -yf, -0.78, -0.32, 1.10, 1.75, 0.02, 0.13))
    k.add(WHITE_LT[0], box(-1.25, 0.15, yf - 0.60, yf, 2.10, 2.26))
    snow_on(k, -1.25, 0.15, yf - 0.60, yf, 2.26, 0.10)
    k.spills.append((-0.55, yf - 0.7, 1.9, 1.5, 12))
    window(k, "w", 4.75, 0.4, 2.4, 1.20, 2.20, 3, 2, WHITE_LT)
    window(k, "e", x1, 0.9, 2.2, 1.20, 2.20, 3, 2, WHITE_LT)
    window(k, "n", yb, -3.4, 1.9, 1.35, 2.25, 3, 2, WHITE_LT)
    service_door(k, yb, -0.9, 1.3, 2.0)
    # 階段室と、屋上の空調
    t = block(k, x0 + 0.05, -2.65, 0.75, yb - 0.05, zt, 4.35, WHITE)
    for s, (p, a, b) in t.items():
        strip(k, WHITE_LT, s, p, a - 0.1, b + 0.1, 4.25, 4.45, 0.14)
        window(k, s, p, (a + b) / 2, 0.8, 3.35, 4.0, 2, 1, WHITE_LT)
    k.add(k.snow_roof[0] if k.snow else DECK, box(x0 + 0.05, -2.65, 0.75, yb - 0.05, 4.35, 4.58 if k.snow else 4.48))
    k.add(GALV, box(-1.6, -0.3, 1.2, 2.2, zt + 0.1, zt + 0.72))
    k.add(M.STEEL, cyl(-0.95, 1.7, 0.36, zt + 0.72, zt + 0.80, n=14))
    # 変圧器と防火壁
    tx, ys = 2.95, (-2.15, 1.35)
    tops = [transformer(k, tx, y) for y in ys]
    block(k, 1.45, 4.55, -0.55, -0.25, 0, 2.35, CONC)
    snow_on(k, 1.45, 4.55, -0.55, -0.25, 2.35, 0.10)
    # 引き出しの鉄構（y の向きの門）
    zb = 4.75
    for y in (-3.75, 2.9):
        k.add(CONC[0], box(tx - 0.42, tx + 0.42, y - 0.30, y + 0.30, 0, 0.22))
        for o in (-0.27, 0.27):
            k.add(GALV, box(tx + o - 0.09, tx + o + 0.09, y - 0.09, y + 0.09, 0.2, zb + 0.5))
        for i in range(5):
            z = 0.4 + i * 0.95
            s = 1 if i % 2 else -1
            k.add(GALV, fpoly("s", -y, [(tx - 0.27 * s - 0.06, z), (tx - 0.27 * s + 0.06, z), (tx + 0.27 * s + 0.06, z + 0.95), (tx + 0.27 * s - 0.06, z + 0.95)], -0.05, 0.05))
    for o in (-0.27, 0.27):
        k.add(GALV, box(tx + o - 0.08, tx + o + 0.08, -3.75, 2.9, zb, zb + 0.18))
    k.add(GALV, *(box(tx - 0.30, tx + 0.30, y - 0.07, y + 0.07, zb, zb + 0.16) for y in (-3.0, -2.15, -1.3, -0.4, 0.5, 1.35, 2.2)))
    for y, t in zip(ys, tops):
        for o in (-0.27, 0.27):
            insulator(k, tx + o, y - 0.22, zb - 0.95, 0.80)
            k.add(M.IRON, box(tx + o - 0.06, tx + o + 0.06, y - 0.28, y - 0.16, t, zb - 0.9))
    if not k.snow:
        k.ground(wa_parts.MOSS, box(-4.9, 0.3, -4.66, -3.7, M.UNDER, 0.03))
    for i, (x, r) in enumerate(((-4.1, 0.50), (-2.9, 0.42), (-1.75, 0.50), (-0.6, 0.40))):
        k.bush(x, -4.15, r, 0.72, 50 + i)
        snow_on(k, x - r, x + r, -4.15 - r, -4.15 + r, 0.66, 0.16)


KINDS = {"hall": hall, "control": control}


def _build(kind):
    def build(m, layout):
        k = wa_parts.Builder(m, layout, wa_parts.KAWARA, RAW)
        k.snow_roof = P.ROOF_SNOW
        KINDS[kind](k)
        return k
    return build


def sheet(name, kind):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の足元の光・雪の足元の光、列 = 向き（正面が南・東・北・西）"""
    wa_parts.sheet(name, (1, 1), _build(kind))
    shrine._finish(R.sheet_path(name + ".png"))
