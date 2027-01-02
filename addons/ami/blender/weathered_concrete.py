"""漁港まわりのコンクリートの風合い（#1731）。土台の材質（core.tiled_concrete_material）の色に、numpy で作った「倍率の絵」を掛ける。

使う所: 岸壁・胸壁・消波ブロックの天端と壁、明るいコンクリートの舗装、漁港の飾り・荷さばき場・灯台の足元（quay.py が材質にする）。ダムの堤体の面（dam.py が格子と色の換算を使う。ここを直すとダムの絵も変わる）。
- 土台のまだらは ±3.5% しかなく、ゲームの色（8 段きざみの切り捨て）でほぼ 1 段になるので、骨材の粒とむらを足す
- 上を向いた面は升の x・y の絵（1 辺 10 が周期）、縦の面は辺に沿う座標と高さの絵（辺に沿う向きが周期）。どれも升の境で切れない
- 濃淡は、夏の日なたの明るさ REF（8 段の真ん中）からの差 dv で書き、反射率の倍率に直す。±4 を超えた所が、ゲームで隣の段になる
- 舗装には地のむらと目地だけ（flat）。染み（stains）は岸壁の天端と、物の足元だけに、升の境へ届かない形で置く。位置は物の名前と向きで変える
- 水の跡は魚と網を扱う升（WET）、油とタイヤの跡は車と荷のある升（WHEELS）だけ。どの升にも付けると、並べたときに模様になる
"""
import functools
import zlib

import bpy
import numpy as np
from sheetlib import core as C

REF = 164.0                                   # 濃淡 dv の基準（ゲームの段 160〜167 の真ん中）
BASE, STONE = (180, 180, 179), (165, 164, 159)   # 土台の天端の、描いた明るさと、地の色（sRGB）。わずかに黄みの古いコンクリート
BLOT, FINE = (2.6, 2.6), (0.60, 2.0)          # むら（波長, 濃さ）
GRAIN = (0.24, 1.00, 19.0)                    # 骨材の粒（波長, 出る敷居, 濃さ）
JOINT_AT, JOINT_W, JOINT_K = 2.5, 0.18, 0.64  # 打ち継ぎ目地（1 升に縦横 1 本ずつ）の位置・幅・色の倍率
ALGAE, DRY = (0.38, 0.47, 0.32), (1.46, 1.46, 1.36)   # 壁の潮の線の倍率: 濡れて藻の付いた帯と、その上の乾いた帯
ALGAE_Z, DRY_Z = 0.46, 0.86                   # 2 つの帯の上の端（壁の下端から）
WALL_H = 4.4                                  # 縦の面の絵の高さ（壁の下端から。岸壁の壁と胸壁が入る）
WET = ("net", "gear_a", "gear_b", "boat", "banya", "gear_shed", "market", "cargo")   # 名前にこの語のある升 = 水と魚を扱う
WHEELS = ("kei_truck", "forklift", "market", "cargo")                              # 車と荷のある升
OUT = {"S": (0, -1), "E": (1, 0), "N": (0, 1), "W": (-1, 0)}


def _lin(v):
    v = np.asarray(v, float) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def _k(dv):
    """明るさの差 dv → 反射率の倍率"""
    return _lin(REF + dv) / _lin(REF)


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Grid:
    """升の絵（1 辺 n 画素）の座標と、升の 1 辺（10）を周期にしたノイズ"""

    def __init__(self, n):
        self.n = n
        c = (np.arange(n) + 0.5) / n * 10 - 5
        self.x, self.y = np.meshgrid(c, c)
        self.cache = {}

    def noise(self, seed, wx, wy=None):
        """波長 wx・wy のまだら（平均 0・標準偏差 1）"""
        key = seed, wx, wy
        if key not in self.cache:
            f = np.fft.fftfreq(self.n, 1 / self.n) / 10
            r = np.hypot(f[None, :] * wx, f[:, None] * (wy or wx))
            a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(size=(self.n, self.n))) * np.exp(-((r - 0.8) / 0.45) ** 2)).real
            self.cache[key] = (a - a.mean()) / a.std()
        return self.cache[key]


@functools.lru_cache(None)
def _grid():
    return Grid(512 * C.SCALE)


# ---------------------------------------------------------------- 倍率の絵
def _stone():
    """地のむらと骨材の粒"""
    g = _grid()
    dv = BLOT[1] * np.tanh(g.noise(11, BLOT[0])) + FINE[1] * g.noise(12, FINE[0])
    w, cut, amp = GRAIN
    n = g.noise(13, w)
    dv += amp * (ramp(n, cut + 0.35, cut + 0.75) * 0.8 - ramp(-n, cut, cut + 0.4))
    return _k(dv)[..., None] * (_lin(STONE) / _lin(BASE))


def _joint(s):
    return np.where(abs(s - JOINT_AT) < JOINT_W / 2, JOINT_K, 1.0)


def flat():
    """上を向いた面の地と目地。どの面も同じで、舗装と天端の境で合う"""
    g = _grid()
    return _stone() * np.minimum(_joint(g.x), _joint(g.y))[..., None]


def wall(tide):
    """縦の面。横が辺に沿う座標、縦が下端からの高さ（0〜WALL_H）。tide なら潮の線を入れる"""
    g = _grid()
    out = _stone() * _joint(g.x)[..., None]
    if tide:
        z = (g.y + 5) / 10 * WALL_H + 0.035 * g.noise(61, 2.7, 40.0)
        bits = g.noise(62, 0.32, 0.8)
        green = 1 - ramp(z, ALGAE_Z - 0.05, ALGAE_Z + 0.05)
        dry = (1 - green) * (1 - ramp(z, DRY_Z - 0.12, DRY_Z + 0.06)) * np.clip(0.75 + 0.3 * bits, 0.2, 1)
        out *= 1 + dry[..., None] * (np.array(DRY) - 1)
        out *= 1 - green[..., None] * (1 - np.array(ALGAE) * (1 + 0.16 * bits[..., None]))
    return out


def _inside():
    """升の境の手前で 0 になる重み"""
    g = _grid()
    return 1 - ramp(np.maximum(abs(g.x), abs(g.y)), 4.2, 4.8)


def _blob(seed, cx, cy, rx, ry, soft=0.25):
    """いびつな楕円の染み（0〜1）"""
    g = _grid()
    r = np.hypot((g.x - cx) / rx, (g.y - cy) / ry) + 0.16 * g.noise(seed % 5 + 31, 1.5)
    return (1 - ramp(r, 1 - soft, 1)) * _inside()


def stains(name, layout, sides="", inner=False):
    """上を向いた面の、升ごとの汚れ。sides は水の側（水際に塩の白い帯が付く）、inner は水が斜め向かいの升だけにある入り隅"""
    g = _grid()
    out = np.ones((g.n, g.n, 3))
    rnd = np.random.default_rng(zlib.crc32(f"{name}{layout}".encode()))
    wet, wheels = (any(k in name for k in ks) for ks in (WET, WHEELS))
    for _ in range(3 if wet else 0):                             # 水の跡。縁が少し濃い
        (x, y), size = rnd.uniform(-2.6, 2.6, 2), rnd.uniform(1.3, 2.3)
        m = _blob(int(rnd.integers(99)), x, y, size, size * rnd.uniform(0.6, 0.9))
        out *= _k(-13 * m - 5 * m * (1 - m) * 4)[..., None] * (1 - m[..., None] * np.array((0.02, 0.005, 0)))
    for i in range(4 if wheels else 2 if wet else 0):            # 油染み
        (x, y), size = rnd.uniform(-3.4, 3.4, 2), rnd.uniform(0.28, 0.60)
        core, halo = _blob(i, x, y, size, size), _blob(i, x, y, size * 1.8, size * 1.7, 0.6)
        out *= _k(-24 * core - 8 * halo)[..., None] * (1 - core[..., None] * np.array((0.0, 0.03, 0.08)))
    if wheels:                                                   # ゆるく曲がるタイヤの跡
        x0, bend = rnd.uniform(-1.5, 1.5), rnd.uniform(0.05, 0.09)
        along, across = (g.x, g.y) if layout % 2 else (g.y, g.x)
        m = tyres(across - x0 - bend * along ** 2, 0.62, 0.10, 0.24) * _inside()
        out *= _k(-19 * m * np.clip(0.75 + 0.35 * g.noise(42, 1.4), 0.2, 1))[..., None]
    if sides:                                                    # 塩: 水際から陸へかすれる白い帯。入り隅は、両隣の升とつながる方の距離
        d = (np.maximum if inner else np.minimum).reduce([5 - (g.x * OUT[s][0] + g.y * OUT[s][1]) for s in sides])
        m = (1 - ramp(d, 1.2, 3.2)) * ramp(g.noise(45, 0.75) + 0.8 * g.noise(46, 2.2), -0.7, 0.5)
        out *= _k(15 * m)[..., None] * (1 + m[..., None] * np.array((-0.01, 0.0, 0.03)))
    return out


def tyres(s, half, a, b):
    """中心線からの距離 s の、間隔 half × 2 の 2 本のタイヤの跡（0〜1）。a・b は跡の縁のぼかし"""
    return 1 - ramp(abs(abs(s) - half), a, b)


# ---------------------------------------------------------------- 材質
def material(name, rgb, amp, picture, key="", zb=None, **kw):
    """土台の材質 name の色に、picture() の絵を掛けた材質。key は同じ土台で絵の違う物を分ける名前、
    zb は縦の面の下端の高さ（上を向いた面は None）。kw は core.tiled_concrete_material に渡す"""
    full = f"weathered_{name}{key}"
    m = bpy.data.materials.get(full)
    if m is None:
        m = C.tiled_concrete_material(name + "_base", rgb, amp, 3.0, **kw).copy()
        m.name = full
        assert m.name == full, f"材質の名前が長すぎる: {full}"   # 63 文字で切れると、次に見つからず作り直しになる
        _multiply(m, picture(), zb)
    return m


def _multiply(m, picture, zb):
    n = picture.shape[0]
    im = bpy.data.images.new(m.name, n, n, float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.dstack([picture, np.ones((n, n))]).astype(np.float32).ravel())
    im.pack()
    N, L = m.node_tree.nodes, m.node_tree.links
    coord = next(q.to_node for q in L if q.from_node.type == "TEX_COORD").outputs

    def op(kind, a, b):
        q = N.new("ShaderNodeMath")
        q.operation = kind
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            else:
                L.new(v, q.inputs[i])
        return q.outputs[0]
    if zb is None:
        u, v = coord["X"], op("ADD", op("DIVIDE", coord["Y"], 10.0), 0.5)
    else:                                                        # x に沿う壁（法線が y）は x、y に沿う壁は y
        ns = N.new("ShaderNodeSeparateXYZ")
        L.new(N.new("ShaderNodeNewGeometry").outputs["True Normal"], ns.inputs[0])
        side = op("GREATER_THAN", op("ABSOLUTE", ns.outputs["X"], 0.0), op("ABSOLUTE", ns.outputs["Y"], 0.0))
        u = op("ADD", op("MULTIPLY", coord["Y"], side), op("MULTIPLY", coord["X"], op("SUBTRACT", 1.0, side)))
        v = op("DIVIDE", op("SUBTRACT", coord["Z"], float(zb)), WALL_H)
    uv, tex = N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeTexImage")
    L.new(op("ADD", op("DIVIDE", u, 10.0), 0.5), uv.inputs["X"])
    L.new(v, uv.inputs["Y"])
    tex.image = im
    L.new(uv.outputs[0], tex.inputs["Vector"])
    sock = N["Principled BSDF"].inputs["Base Color"]
    mul = N.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    L.new(next(q for q in L if q.to_socket == sock).from_socket, mul.inputs[0])
    L.new(tex.outputs["Color"], mul.inputs[1])
    L.new(mul.outputs[0], sock)
