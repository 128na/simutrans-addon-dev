"""漁港まわりの精細化のラウンド（#1731）の描き分け。blender/refine/round.py が AMI_FAMILY=harbor のときに読む。

対象: 岸壁と同じコンクリートの物（岸壁・胸壁・消波ブロックの停留所・灯台・漁港の飾り・荷さばき場・明るいコンクリートの舗装）、消防車庫、ロープウェイの駅の内壁。
土台のコンクリートは、まだらが ±3.5% しかなく、ゲームの色（8 段きざみの切り捨て）でほぼ 1 段になる。

作り: quay.LOOK（コンクリートの材質を作る所の口）で、土台の材質の色に「倍率の絵」を掛ける。倍率の絵は numpy で作る。
- 上を向いた面は升の x・y の絵（1 辺 10 が周期）、縦の面は辺に沿う座標と高さの絵（辺に沿う向きが周期）。どれも升の境で切れない
- 濃淡は、夏の日なたの明るさ REF（8 段の真ん中）からの差 dv で書き、反射率の倍率に直す。±4 を超えた所が、ゲームで隣の段になる
- 舗装には地のむら（ground）と目地（joint）だけ。染みは岸壁の版と、飾り・荷さばき場・灯台の足元だけに、升の境へ届かない形で置く
- 染みの位置はシートの名前と向きで変える。雪の絵には何もしない（quay.py が口を呼ばない）
消防車庫は apron_vehicles の LOOK_ITEM・LOOK_FLOOR、駅の内壁は ropeway_models の LOOK_INNER。

鍵（どれも無くてよい）: ground・joint・wet・oil・salt・tide・rust・dirt・fire・inner。値は案の名前
"""
import math
import os
import zlib

import numpy as np

ROUND = "1"

_PAVE = ("ami_sidewalk_concrete",)            # ami_sidewalk_concrete_road はこのシートの絵を使う（自分のシートはアイコンだけ）
_STOPS = ("ami_quay_*", "ami_wave_stop*")
_YARDS = ("ami_fishing_*", "ami_market_*", "ami_lighthouse_*")
_ALL = (*_PAVE, *_STOPS, *_YARDS)
_WALLS = ("ami_quay_stop*", "ami_quay_*_stop", "ami_quay_wall_stop_*")
_P, _Q, _W, _N, _M, _T = "ami_sidewalk_concrete", "ami_quay_stop", "ami_quay_wall_stop", "ami_fishing_net", "ami_market_fish", "ami_fishing_kei_truck"


def _scene(*rows):
    """升を並べた 1 枚。rows は奥（北）の列から、(シート, 行, 列) を西から東へ。停留所は 16px 下げて置く"""
    layer = []
    for j, row in enumerate(rows):
        for i, (sheet, r, c) in enumerate(row):
            layer.append((sheet, r, c, 64 * i - 64 * j, 32 * i + 32 * j + (16 if "stop" in sheet else 0)))
    return {"stack": (tuple(sorted(layer, key=lambda t: t[4])),)}


_FLOOR = (_P, 3, 9)
_WIDE = _scene((_FLOOR, _FLOOR, _FLOOR), (_FLOOR, (_N, 0, 0), _FLOOR), ((_Q, 0, 0), (_Q, 0, 0), (_W, 0, 0)))
_YARD = _scene(((_M, 0, 0), (_M, 0, 0), (_T, 0, 0)), ((_N, 0, 0), _FLOOR, _FLOOR), ((_Q, 0, 0), (_Q, 0, 0), ("ami_quay_cargo_stop", 0, 0)))
_SHORE = _scene(((_Q, 0, 0), (_Q, 0, 0), (_W, 0, 0), (_W, 0, 0)))
_EAST = _scene(*((((_Q, 0, 1)),),) * 2)

LEAVES = {
    "ground": {
        "label": "地のむらと骨材の粒", "targets": _ALL, "cells": (_WIDE, _YARD), "recommend": "a",
        "why": "空港の駐機場より 1 段暗く、わずかに黄み。粒とむらが 8 段きざみで残り、くり返しの目立つ塊が無い",
        "cases": {"a": ("わずかに黄みの古いコンクリート。細かい粒と淡いむら", {"ground": "a"}),
                  "b": ("わずかに緑みで 1 段暗い。粒が大きく、すり減った所が明るい", {"ground": "b"})}},
    "joint": {
        "label": "打ち継ぎ目地", "targets": _ALL, "cells": (_WIDE, _YARD), "recommend": "a",
        "why": "線が半分になり、網に見えない。1 枚の版が大きく、岸壁らしい",
        "cases": {"a": ("1 升に縦横 1 本ずつ。少し濃く", {"joint": "a"}),
                  "b": ("間隔は今のまま。濃さにむら", {"joint": "b"})}},
    "wet": {
        "label": "濡れ・水たまりの跡", "targets": (*_STOPS, *_YARDS), "cells": (_YARD, _WIDE), "recommend": "a",
        "why": "水を使う物の升だけが濡れ、岸壁の並びに同じ染みが続かない",
        "cases": {"a": ("魚と網を扱う升にだけ水の跡", {"wet": "a"}),
                  "b": ("水際に沿った、しぶきの湿り", {"wet": "b"})}},
    "oil": {
        "label": "油染みとタイヤの跡", "targets": (*_STOPS, *_YARDS), "cells": (_YARD, _WIDE), "recommend": "a",
        "why": "車と荷のある升だけに出るので、並べても模様にならない",
        "cases": {"a": ("車・荷のある升に油染みとタイヤの跡。ほかの岸壁には付けない", {"oil": "a"}),
                  "b": ("岸壁に沿って続く薄いタイヤの跡と、小さな油染み", {"oil": "b"})}},
    "salt": {
        "label": "塩の白い筋", "targets": _STOPS, "cells": (_SHORE, _WIDE), "recommend": "b",
        "why": "かすれた帯が水際をぼかし、線がもう 1 本増えたようには見えない",
        "cases": {"a": ("波の形の細い白い筋 2 本", {"salt": "a"}),
                  "b": ("水際から陸へかすれる白い帯", {"salt": "b"})}},
    "tide": {
        "label": "側面の潮の線とフジツボ", "targets": _WALLS, "cells": (_SHORE, _EAST), "recommend": "a",
        "why": "等倍でも水面と壁の境が読め、壁の下が締まる",
        "cases": {"a": ("暗い緑の帯と、その上の白っぽい乾いた帯", {"tide": "a"}),
                  "b": ("緑は細く、フジツボの白い粒を多く", {"tide": "b"})}},
    "rust": {
        "label": "側面の錆の垂れ", "targets": _WALLS, "cells": (_SHORE, _EAST), "recommend": "a",
        "why": "金具のある所からだけ垂れるので、理由のある汚れに見える",
        "cases": {"a": ("防舷材の金具と目地から", {"rust": "a"}),
                  "b": ("壁の所々に細く薄く", {"rust": "b"})}},
    "dirt": {
        "label": "係船柱・防舷材・車止めのまわりの汚れ", "targets": ("ami_quay_*",), "cells": (_SHORE, _EAST), "recommend": "a",
        "why": "物が床に接して見える。綱の擦れまで足すと、係船柱ごとに同じ印が並ぶ",
        "cases": {"a": ("足元の暗い汚れと、防舷材のまわりの擦れ", {"dirt": "a"}),
                  "b": ("a に、係船柱の錆の輪と、綱で擦れた明るい跡を足す", {"dirt": "b"})}},
    "fire": {
        "label": "消防車庫の床と壁", "targets": ("ami_fire_station",), "cells": tuple(("ami_fire_station", 0, c) for c in range(4)), "recommend": "a",
        "why": "壁が縦の目地で割れ、車の出入りが床に読める",
        "cases": {"a": ("床に水とタイヤの跡、壁は縦の目地", {"fire": "a"}),
                  "b": ("床の跡は薄く、壁は縦横の目地", {"fire": "b"})}},
    "inner": {
        "label": "ロープウェイの駅舎の内壁", "targets": ("ami_ropeway_hall", "ami_ropeway_base", "ami_ropeway_summit"),
        "cells": tuple((f"ami_ropeway_{k}", 0, c) for k in ("hall", "base", "summit") for c in (0, 1)), "recommend": "a",
        "why": "外の壁と同じ木の骨で面が割れ、駅の種類にも合う",
        "cases": {"a": ("柱と梁で割り、腰から下を暗く", {"inner": "a"}),
                  "b": ("板の目地で細かく割り、腰から下を少し暗く", {"inner": "b"})}},
}

# ---------------------------------------------------------------- 値
REF = 164.0                                   # 濃淡 dv の基準（ゲームの段 160〜167 の真ん中）
BASE = 180.0, 180.0, 179.0                    # 土台の天端の、描いた明るさ（sRGB）
GROUND = {"a": dict(rgb=(165, 164, 159), blot=(2.6, 2.6), fine=(0.60, 2.0), grain=(0.24, 1.00, 19.0)),
          "b": dict(rgb=(157, 160, 155), blot=(1.9, 2.4), fine=(0.80, 2.6), grain=(0.34, 1.05, 18.0))}   # 地の色・(波長, 濃さ)・粒 (波長, 出る敷居, 濃さ)
RUST, ALGAE, BARNACLE = (0.92, 0.64, 0.40), (0.38, 0.47, 0.32), (1.46, 1.46, 1.36)   # 反射率の倍率
ZH = 4.4                                      # 縦の面の絵の高さ（壁の下端から）
BUSY = ("fishing", "net", "pots", "boxes", "boat", "banya", "gear_shed", "market", "cargo")   # 水と魚を扱う升
WHEELS = ("kei_truck", "forklift", "market", "cargo")
OUT = {"S": (0, -1), "E": (1, 0), "N": (0, 1), "W": (-1, 0)}


def _lin(v):
    v = np.asarray(v, float) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def _k(dv):
    """明るさの差 dv → 反射率の倍率"""
    return _lin(REF + dv) / _lin(REF)


def _ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Grid:
    """升の絵の画素の座標と、升の 1 辺（10）を周期にしたノイズ"""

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


class Look:
    def __init__(self, cfg, render, C):
        self.C, self.g = C, Grid(512 * C.SCALE)
        self.c = {k: cfg.get(k) for k in ("ground", "joint", "wet", "oil", "salt", "tide", "rust", "dirt")}
        self.made = {}

    # ------------------------------------------------ 倍率の絵
    def flat(self):
        """地と目地（どの上向きの面も同じ。舗装と天端の境で合う）"""
        g, out = self.g, np.ones((self.g.n, self.g.n, 3))
        if self.c["ground"]:
            out *= self.stone(GROUND[self.c["ground"]])
        return out * self.joints(g.x, g.y)[..., None]

    def stone(self, p, wall=False):
        g = self.g
        dv = p["blot"][1] * np.tanh(g.noise(11, p["blot"][0])) + p["fine"][1] * g.noise(12, p["fine"][0])
        w, cut, amp = p["grain"]
        n = g.noise(13, w)
        dv += amp * (_ramp(n, cut + 0.35, cut + 0.75) * 0.8 - _ramp(-n, cut, cut + 0.4))
        if self.c["ground"] == "b":
            dv += 3.5 * _ramp(g.noise(14, 2.9, 1.3), 0.9, 1.6)
        return _k(dv)[..., None] * (_lin(p["rgb"]) / _lin(BASE))

    def joints(self, *axes):
        """目地の倍率。axes は線を引く座標"""
        j, g = self.c["joint"], self.g
        out = np.ones((g.n, g.n))
        for i, s in enumerate(axes):
            if j == "a":
                out = np.minimum(out, np.where(abs(s - 2.5) < 0.09, 0.64, 1.0))
            elif j == "b":
                on = np.minimum(abs(s - 2.5), abs(s + 2.5)) < 0.075
                deep = np.clip(0.76 + 0.15 * g.noise(21 + i, 1.8), 0.54, 0.97)
                out = np.minimum(out, np.where(on, deep, 1.0))
        return out

    def blob(self, seed, cx, cy, rx, ry, soft=0.25):
        """いびつな楕円の染み（0〜1）。升の境の手前で必ず 0 になる"""
        g = self.g
        r = np.hypot((g.x - cx) / rx, (g.y - cy) / ry) + 0.16 * g.noise(seed % 5 + 31, 1.5)
        return (1 - _ramp(r, 1 - soft, 1)) * self.inside()

    def inside(self):
        return 1 - _ramp(np.maximum(abs(self.g.x), abs(self.g.y)), 4.2, 4.8)

    def shore(self, at):
        """水際からの距離（入り隅は、両隣の升とつながる方）。水際が無ければ None"""
        if not at.get("sides"):
            return None
        d = [5 - (self.g.x * OUT[s][0] + self.g.y * OUT[s][1]) for s in at["sides"]]
        return (np.maximum if at["kind"] == "inner" else np.minimum).reduce(d)

    def top(self, at, yard):
        """上を向いた面の、升ごとの汚れ"""
        g, c, out = self.g, self.c, np.ones((self.g.n, self.g.n, 3))
        name, d = at["name"], self.shore(at)
        rnd = np.random.default_rng(zlib.crc32(f"{name}{at['layout']}".encode()))
        busy, wheels = (any(k in name for k in ks) for ks in (BUSY, WHEELS))
        spot = lambda r: rnd.uniform(-r, r, 2)   # noqa: E731
        if c["wet"] == "a":
            for i in range(3 if busy else 0):   # 何も無い升には描かない（升ごとに同じ染みが並ぶ）
                (x, y), size = spot(2.6), rnd.uniform(1.3, 2.3) if busy else 1.5
                m = self.blob(int(rnd.integers(99)), x, y, size, size * rnd.uniform(0.6, 0.9))
                rim = m * (1 - m) * 4
                out *= _k(-(13 if busy else 6) * m - (5 if busy else 2) * rim)[..., None] * (1 - m[..., None] * np.array((0.02, 0.005, 0)))
        if c["wet"] == "b" and d is not None:
            m = 1 - _ramp(d + 0.55 * g.noise(41, 2.4), 1.5, 2.3)
            out *= _k(-10 * m)[..., None]
        if c["wet"] == "b" and yard and busy:
            x, y = spot(1.5)
            out *= _k(-9 * self.blob(3, x, y, 3.0, 2.2))[..., None]
        if c["oil"]:
            n = {"a": 4 if wheels else 2 if busy else 0, "b": 2 if yard or busy else 1}[c["oil"]]
            for i in range(n):
                (x, y), size = spot(3.4), rnd.uniform(0.28, 0.60)
                core, halo = self.blob(i, x, y, size, size), self.blob(i, x, y, size * 1.8, size * 1.7, 0.6)
                out *= _k((-24 * core - 8 * halo) * (1.0 if c["oil"] == "a" or yard else 0.6))[..., None] * (1 - core[..., None] * np.array((0.0, 0.03, 0.08)))
            rub = np.clip(0.75 + 0.35 * g.noise(42, 1.4), 0.2, 1)
            if c["oil"] == "a" and wheels:
                x0, bend = rnd.uniform(-1.5, 1.5), rnd.uniform(0.05, 0.09)
                along, across = (g.x, g.y) if at["layout"] % 2 else (g.y, g.x)
                m = self.track(across - x0 - bend * along ** 2) * self.inside()
                out *= _k(-19 * m * rub)[..., None]
            if c["oil"] == "b" and d is not None:
                if len(at["sides"]) == 1:                       # 升の真ん中を岸に沿って通る。角では弧でつながる
                    s = d - 5
                else:
                    sx, sy = (sum(OUT[q][i] for q in at["sides"]) * (1 if at["kind"] == "inner" else -1) for i in (0, 1))
                    s = np.hypot(g.x - 5 * sx, g.y - 5 * sy) - 5
                out *= _k(-16 * self.track(s) * rub)[..., None]
        if c["salt"] and d is not None:
            wave = 0.22 * g.noise(43, 2.6)
            if c["salt"] == "a":
                m = sum(k * (1 - _ramp(abs(d + wave * f - at_), 0.09, 0.22)) for at_, k, f in ((1.50, 1.0, 1.0), (2.25, 0.8, 1.6)))
                m *= _ramp(g.noise(44, 1.8), -0.7, 0.3)
            else:
                m = (1 - _ramp(d, 1.2, 3.2)) * _ramp(g.noise(45, 0.75) + 0.8 * g.noise(46, 2.2), -0.7, 0.5)
            out *= _k((24 if c["salt"] == "a" else 15) * m)[..., None] * (1 + m[..., None] * np.array((-0.01, 0.0, 0.03)))
        if c["dirt"] and d is not None and not at.get("wave"):
            wall = "_wall" in name
            foot = 1 - _ramp(d + 0.10 * g.noise(47, 1.0), 1.05, 1.60)
            out *= _k(-16 * foot * np.clip(0.75 + 0.35 * g.noise(48, 1.6), 0.2, 1))[..., None]
            if not wall and at["kind"] in ("stop", "straight", "corner"):
                px, py = (sum(OUT[s][i] for s in at["sides"]) * 3.55 for i in (0, 1))
                r = np.hypot(g.x - px, g.y - py) + 0.07 * g.noise(49, 0.9)
                ring = 1 - _ramp(r, 0.55, 1.0)
                out *= _k(-22 * ring)[..., None]
                if c["dirt"] == "b":
                    rust = _ramp(r, 0.6, 0.75) * (1 - _ramp(r, 0.85, 1.2))
                    out *= 1 - rust[..., None] * (1 - np.array((0.98, 0.82, 0.62)))
                    ax, ay = (px, py) / np.hypot(px, py)
                    t, u = g.x * ax + g.y * ay - math.hypot(px, py), -g.x * ay + g.y * ax
                    fan = _ramp(t, 0.2, 0.5) * (1 - _ramp(abs(abs(u) - 0.45 * t), 0.08, 0.25))
                    out *= _k(14 * fan * np.clip(0.6 + 0.4 * g.noise(50, 0.5), 0, 1))[..., None]
        return out

    @staticmethod
    def track(s):
        """中心線からの距離 s の、2 本のタイヤの跡（0〜1）"""
        return 1 - _ramp(abs(abs(s) - 0.62), 0.10, 0.24)

    def wall(self, at, plain):
        """縦の面。横が辺に沿う座標、縦が壁の下端からの高さ（0〜ZH）。plain は地と目地だけ"""
        g, c, out = self.g, self.c, np.ones((self.g.n, self.g.n, 3))
        t, z = g.x, (g.y + 5) / 10 * ZH
        if c["ground"]:
            out *= self.stone(GROUND[c["ground"]])
        out *= self.joints(t)[..., None]
        if plain or at["kind"] not in ("stop", "end"):
            return out
        H = self.C.H
        wave, bits = 0.035 * g.noise(61, 2.7, 40.0), g.noise(62, 0.32, 0.8)
        low = z + wave
        if c["rust"]:
            rnd = np.random.default_rng(zlib.crc32(f"{at.get('name', '')}{at['sides']}".encode()))
            if c["rust"] == "a":
                runs = [(2.02, 0.13, 1.35, 1.0), (2.98, 0.12, 0.95, 0.8), (-2.5, 0.12, 1.2, 0.8)]
            else:
                runs = [(float(rnd.uniform(-4.6, 4.6)), 0.09, float(rnd.uniform(0.6, 1.3)), 0.6) for _ in range(5)]
            for t0, w, length, k in runs:
                fall = _ramp(z, H - 0.15 - length, H - 0.25) * (z < H - 0.02)
                m = (1 - _ramp(abs(t - t0 + 0.03 * g.noise(63, 9.0, 0.9)), w * 0.6, w * 1.5)) * fall * k
                out *= 1 - m[..., None] * (1 - np.array(RUST))
        if c["dirt"] and "face" not in at:
            m = np.exp(-(((t - 2.5) / 0.55) ** 2 + ((z - H + 0.85) / 0.75) ** 2) ** 2)
            out *= 1 - 0.34 * (m * np.clip(0.8 + 0.3 * bits, 0, 1))[..., None]
        if c["tide"]:
            top, dry = {"a": (0.46, 0.86), "b": (0.30, 0.84)}[c["tide"]]
            green = 1 - _ramp(low, top - 0.05, top + 0.05)
            band = (1 - green) * (1 - _ramp(low, dry - 0.12, dry + 0.06))
            shell = band * (np.clip(0.75 + 0.3 * bits, 0.2, 1) if c["tide"] == "a" else 1.5 * _ramp(g.noise(64, 0.55, 1.1) + 0.6 * g.noise(65, 1.9, 6.0), 0.0, 0.6))
            out *= 1 + shell[..., None] * (np.array(BARNACLE) - 1)
            out *= 1 - green[..., None] * (1 - np.array(ALGAE) * (1 + 0.16 * bits[..., None]))
        return out

    # ------------------------------------------------ 材質
    def __call__(self, name, rgb, joint, part, at, **kw):
        """quay.LOOK。土台の材質の写しに、倍率の絵を掛けて返す"""
        import bpy
        import quay
        c, up = self.c, part in ("top", "yard", "pave") or at.get("face") in ("top", "edge")
        spots = part in ("top", "yard", "wall") or (part == "parapet" and not up)
        key = name if not spots else "_".join([name, *(str(at.get(k, "")) for k in ("name", "kind", "layout", "sides", "face"))])
        m = self.made.get(key)
        if m is not None:
            try:
                m.name
                return m
            except ReferenceError:
                pass
        img = self.flat() * (self.top(at, part == "yard") if part in ("top", "yard") else 1) if up else self.wall(at, not spots)
        base = self.C.tiled_concrete_material(name + ("_nojoint" if c["joint"] else ""), rgb, quay.AMP, 3.0, joint=None if c["joint"] else joint, **kw)
        m = self.made[key] = base.copy()
        m.name = "harbor_" + key
        if not np.allclose(img, 1):
            self.multiply(bpy, m, img, None if up else at.get("zb", 0.0))
        return m

    def multiply(self, bpy, m, img, zb):
        """色に絵を掛ける。zb は縦の面の下端の高さ（上を向いた面は None）"""
        n = self.g.n
        im = bpy.data.images.new(m.name, n, n, float_buffer=True, is_data=True)
        im.pixels.foreach_set(np.dstack([img, np.ones((n, n))]).astype(np.float32).ravel())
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
        else:                                                    # x に沿う壁（法線が y）は x、y に沿う壁は y
            ns = N.new("ShaderNodeSeparateXYZ")
            L.new(N.new("ShaderNodeNewGeometry").outputs["True Normal"], ns.inputs[0])
            side = op("GREATER_THAN", op("ABSOLUTE", ns.outputs["X"], 0.0), op("ABSOLUTE", ns.outputs["Y"], 0.0))
            u = op("ADD", op("MULTIPLY", coord["Y"], side), op("MULTIPLY", coord["X"], op("SUBTRACT", 1.0, side)))
            v = op("DIVIDE", op("SUBTRACT", coord["Z"], float(zb)), ZH)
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


# ---------------------------------------------------------------- 消防車庫
DOORS = (0.4 / 2.64, 6.4 / 2.64)              # シャッターの中心（升の単位）
FRONT = 4.85 - 14 / 2.64                      # 建物の正面の y


def _fire(case, R, AV):
    seam = tuple(round(v * (0.76 if case == "a" else 0.80)) for v in AV.WALL)
    grid = Grid(512)

    def item(name, k):
        """壁の目地。窓とシャッターに掛からない所に、壁から 2cm だけ出す"""
        if name != "ami_fire_station":
            return
        import bpy
        before = set(bpy.context.scene.objects)
        q = AV.metres(k, 0, 4.85 - 7 / AV.M, 1)
        w, lo, top = 0.36, 0.92, 6.48
        for x in (-9.1, -3.0, 3.4, 9.3):
            q.box(x, -7.0, lo if x < 0 or x > 9 else 5.6, w, 0.05, top - (lo if x < 0 or x > 9 else 5.6), seam)
        for x in (-3.0, 3.0):
            q.box(x, 7.0, lo if x < 0 else 3.3, w, 0.05, top - (lo if x < 0 else 3.3), seam)
        for s in (-1, 1):
            for y in (-2.1, 2.1):
                q.box(s * 10.0, y, lo, 0.05, w, top - lo, seam)
        if case == "b":
            for s in (-1, 1):
                q.box(s * 10.0, 0, 2.35, 0.05, 13.9, w, seam)
                q.box(0, s * 7.0, 5.95 if s < 0 else 3.45, 19.9, 0.05, w, seam)
        for ob in set(bpy.context.scene.objects) - before:
            ob["snow"] = "roof"

    def floor(name, layout, rgb, ground):
        if name != "ami_fire_station":
            return rgb
        S, n = R.SCALE, R.CELL
        yy, xx = np.indices((n, n)) + 0.5
        a, b = (xx - n / 2) / (6.4 * S), (yy - AV.F.CY) / (3.2 * S)
        x, y = (a + b) / 2, (a - b) / 2
        for _ in range(layout):                                  # 置いた向き（90 度ずつ）を戻す
            x, y = y, -x
        at = tuple(np.clip(((v + 5) / 10 * grid.n).astype(int), 0, grid.n - 1) for v in (y, x))
        wob, rub = grid.noise(71, 1.7)[at], np.clip(0.8 + 0.35 * grid.noise(72, 1.1)[at], 0.3, 1)
        near = _ramp(y, -4.85, -4.3) * (y < FRONT + 0.1)         # 升の辺の手前で消す
        wet = np.zeros(x.shape)
        for i, d in enumerate(DOORS):
            wet = np.maximum(wet, 1 - _ramp(np.hypot((x - d) / 1.25, (y + 3.0) / 2.3) + 0.16 * wob, 0.75, 1.0))
        wet = np.maximum(wet, 0.8 * (1 - _ramp(np.hypot((x + 1.5) / 1.5, (y + 2.4) / 1.4) + 0.2 * wob, 0.7, 1.0)))   # 洗った水が詰所の前へ流れた所
        run = FRONT - y                                          # まっすぐ出る跡と、左へ曲がって出る跡
        paths = [x - d for d in DOORS] + [(x - DOORS[0] + 0.2 * run ** 2) / np.hypot(1, 0.4 * run)]
        tyre = np.maximum.reduce([1 - _ramp(abs(abs(s) - 0.40), 0.09, 0.2) for s in paths])
        k = 1.0 if case == "a" else 0.62
        dv = -(14 * wet + 20 * tyre * rub) * near * k
        out = rgb.astype(float) + np.where(ground, dv, 0)[..., None]
        return np.clip(np.rint(out), 0, 255).astype(np.uint8)
    AV.LOOK_ITEM, AV.LOOK_FLOOR = item, floor


# ---------------------------------------------------------------- 駅の内壁
def _inner(case, M):
    from sheetlib.depot_model import fbox, flat, fpoly
    low = {"base_hall": (0.36, 0.33, 0.27), "": (0.15, 0.12, 0.09)}
    line = {"base_hall": (0.40, 0.37, 0.31), "": (0.13, 0.105, 0.08)}
    post = {"base_hall": M.TIMBER_HI, "": flat("rw_in_post", (0.38, 0.30, 0.215), 0.9)}

    def look(m, kind):
        hall = kind == "base_hall"
        key = kind if hall else ""
        z0, z1, foot = (0.0, 3.7, 1.15) if hall else (0.95, 5.6, 2.2)
        dado, seam = flat(f"rw_in_low_{key}", low[key], 0.9), flat(f"rw_in_line_{key}", line[key], 0.9)
        # (面, 面の位置, 左右の端)。内側の面から中へ張る
        walls = [("e", 3.9, -4.4, 3.8), ("w", 3.9, -4.4, 3.8), ("n", 3.9, -3.8, 3.8), ("s", 4.5, -3.8, 3.8)] if hall else \
                [("e", 4.38, -M.MOUTH, 4.3), ("w", 4.38, -M.MOUTH, 4.3), ("n", 4.34, -4.3, 4.3)]
        for sd, pl, a, b in walls:
            tag, w = "in_" + sd, 0.17 if case == "a" else 0.085
            m.add(tag, dado, fbox(sd, pl, a, b, z0, foot, -0.03, 0))
            if case == "a":
                us = [a + w + (b - a - 2 * w) * i / 3 for i in range(4)]
                m.add(tag, post[key], *(fbox(sd, pl, u - w, u + w, z0, z1, -0.08, 0) for u in us))
                m.add(tag, post[key], fbox(sd, pl, a, b, foot, foot + 0.28, -0.07, 0), fbox(sd, pl, a, b, z1 - 0.3, z1, -0.07, 0))
            else:
                n = 7
                m.add(tag, seam, *(fbox(sd, pl, a + (b - a) * i / n - w, a + (b - a) * i / n + w, foot, z1, -0.05, 0) for i in range(1, n)))
                m.add(tag, seam, fbox(sd, pl, a, b, foot, foot + 0.2, -0.05, 0))
        if hall:                                                 # 妻の壁の三角の所: 棟の束と梁
            for sd, pl in (("n", 3.9), ("s", 4.5)):
                mat = post[key] if case == "a" else seam
                m.add("in_" + sd, mat, fpoly(sd, pl, [(-0.15, 3.7), (0.15, 3.7), (0.15, 5.8), (-0.15, 5.8)], -0.08, 0))
    M.LOOK_INNER = look


def apply(cfg, n, R, render):
    import quay
    from sheetlib import core as C
    look = Look(cfg, render, C)
    if any(look.c.values()):
        quay.LOOK = look
    if look.c["ground"]:                                         # 日の当たる坂を 1 段下げる範囲を、暗くした地の色に合わせる
        quay.SUMMER_SLOPE = {k: ((-8, -8, -8), (128, 255)) for k in quay.SUMMER_SLOPE}
    drawn, src = quay.READ, os.path.join(C.ROOT, "src" + C.sheet_settings.SUFFIX)

    def read(name):                                              # この案が描かないシート（舗装など）は src/ から読む
        path = drawn(name)
        return path if os.path.isfile(path) else os.path.join(src, name)
    quay.READ = read
    fire, inner = cfg.get("fire"), cfg.get("inner")
    if fire:
        import apron_vehicles
        _fire(fire, R, apron_vehicles)
    if inner:
        import ropeway_models
        _inner(inner, ropeway_models)
