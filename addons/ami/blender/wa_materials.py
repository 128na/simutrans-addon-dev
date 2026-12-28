"""和の建物の材質の「部材ごとの違い」（#1737）: 木・板壁・瓦・漆喰・石に、1 本・1 枚ごとの小さな色の差と、古びを足す。

wa_parts で描く建物は、質感の組 Look を渡す（渡さなければ元の材質のまま）:
    wa_parts.sheet(name, size, build, Look(tile=0.7))
社殿・手水舎（shrine.py）は、白木の明るさを残すため、日焼けと濡れを付けず（age=0）、木口（grain）と板の継ぎ目を見せる。足湯・やぐら（onsen.py）は物ごとに濃さを変える（#1747）。
自前の流れで描く塀と門（temple_wall.py・temple_gate.py）は、材質を作る関数を wall_…・member・roof_tile などで包む。
ロープウェイの駅・吊り橋・変電設備・送電線の坑口（#1750）は、作った物を 1 つずつ coat に渡す。木・漆喰・石の濃さは建物と同じで、コンクリートと折板屋根はここだけの材。

作り: 元の材質（station_parts・station_house・wa_parts など）を写し、元の色に倍率を掛けた「wd_…」の名前の材質を作る。
元の材質は書き換えないので、同じ材質を使う駅舎・社殿には効かない。形も変えない（色だけ）ので、輪郭・灯る画素・特別な色はそのまま。
部材の番号・長さの向き・瓦の列などは、形から求めて頂点に持たせる。乱数は形の位置から決めるので、描くたびに同じで、どの向きから見ても同じ部材が同じ色になる。

座標はモデルの単位（1 = 横 6.4px、高さ 7.8px）。濃さは画面の見た目（sRGB）の割合で書く。pak の色は 8 段きざみなので、木（100 前後）では 0.08 より小さい差は消える。

描き方（精細化のラウンド 1 で選んだ組。wood=1,along=1,plank=1,age=2,tile=1,course=2,roof=1,plaster=1,stone=1）:
    木     1 本ごとに明るさと赤みが少し違う。長い材に緩いむら。根元の濡れは高さがそろわず、手すり・桁は日に焼けて灰色に寄る
    板     幅の違う板と暗い境（縁の床板も）
    瓦     1 枚ごとの小さい濃淡、1 段ごとに上が暗く下が明るい、棟の下が暗く軒先が明るい
    漆喰   軒下からの雨だれと薄い腰の汚れ。広い面（Look.wall）は、等倍で読める濃さにする
    石     目地と、石 1 つごとの濃淡
屋根の葺き方と雪（ラウンド 2 #1747 で選んだ組。bark=1,copper=1,snow=1）。屋根を作る関数が Dressed.roof で「屋根のどこか」を渡した部品に付ける:
    檜皮   細かい段が少しうねり、1 束ごとにわずかに濃さが違う。軒先は明るい角と暗い切り口
    銅板   一文字葺き: 横の継ぎ目の細い線と、互い違いの 1 枚ごとの緑の差。旅館の桟のある屋根（wa_copper）は、縦の筋を残して継ぎ目を弱める
    雪     白いまま、葺き材の段の下の縁だけが青く透ける
経緯と案の評価は docs/records/2026-12-28_ami-wa-refine-round1.md と …-round2.md（屋根）。次のラウンドは、今の本番を土台にした round_wa.py を足して始める。
"""
import contextlib
import functools
import random
import zlib
from typing import NamedTuple

import bpy
import numpy as np
from sheetlib import station_parts as P
from sheetlib.core import LAYOUT, SLOPE_DZ, TILE
from sheetlib.depot_model import Model


class Look(NamedTuple):
    """建物ごとの質感の濃さ（1 = ラウンド 1 の濃さ）"""
    wood: float = 1.0            # 木の 1 本ごとの差。1 より大きいと、長い手すりの横木を継いだ材ごとに分ける
    plank: float = 1.0           # 板の明るさの差と境
    tile: float = 1.0            # 瓦の濃淡（1 枚ごと・段・棟の下と軒先）
    wall: float = 0.0            # 漆喰の広い面の、雨だれと腰の汚れ（0 = 小さい面と同じ薄さ）
    tan: float = 0.0             # 上の階ほど日に焼けて灰色に寄る量
    block: float = 0.0           # 石の目地が形にある物の、目地の間隔（0 = 目地も描く。負 = 目地の無い、くり抜いた 1 つの石）
    age: float = 1.0             # 木の、根元の濡れと日焼け
    drift: float = 1.0           # 長い材の緩いむら
    grain: float = 0.0           # 横に寝た材の端の、木口の暗さ
    kinds: tuple = ("wood", "board", "deck", "clean", "stave", "tile", "cap", "plaster", "stone", "bark", "cut", "copper", "ribbed", "snow")      # 質感を付ける材
    course: float = 0.0          # 石積みの 1 段の高さ。段ごとに縦の目地をずらす（0 = 1 段の切石で、目地はどの石も同じ位置。coat だけ）
    calm: bool = False           # 明るい木の 1 本だけが黄色く浮かないように、明るい側と赤い側の差を抑える（coat だけ）
    top: bool = True             # コンクリートの上の面にも、むらとしみを付ける（雪が載る絵では False。coat だけ）
    fold: tuple = ()             # 折板屋根の (筋の並ぶ軸, 1 枚の幅, 屋根の長さ)（coat だけ）

    @property
    def key(self):
        more = [f"{v:g}" for v in (self.course, *self.fold) if v] + ([] if self.top else ["wall"]) + (["calm"] if self.calm else [])
        return "_".join([f"{v * 100:.0f}" for v in self[:9]] + more)


_KINDS = (("tile", ("st_kawara",)), ("board", ("wa_board", "wa_koshi", "sh_wood_md", "onsen_gable", "onsen_grey_deck", "onsen_vat")), ("deck", ("te_deck", "sh_deck")),
          ("stave", ("onsen_tub",)), ("plaster", ("st_cream", "te_plaster", "wa_bengara", "wa_ochre")),
          ("wood", ("st_wood_dk", "wa_sash", "wa_rail", "wa_floor", "te_deck_edge", "te_eaves", "sh_wood", "onsen_cedar", "onsen_grey_wood")), ("clean", ("onsen_hinoki",)),
          ("stone", ("ek_stone", "sh_stone", "te_stone_lt", "te_step_top", "te_step_edge", "bf_riser", "onsen_granite", "onsen_rock")))
# 屋根の葺き材と雪。名前の全体で引く（軒・棟の「_dk」などは元の材質のまま）
_ROOFS = {"sh_bark": "bark", "sh_bark_edge": "cut", "sh_copper": "copper", "wa_copper": "ribbed", "wa_copper_rib": "ribbed", "wa_copper_cap": "cap", "sh_snow": "snow", P.SNOW[1]: "snow"}
STAVES = 18                      # 桶の側板の数（onsen.tub の円柱の面の数と同じ）
LONG = 1.1                       # これより長い部材だけ、長手方向の濃淡を付ける（窓の桟・束には付けない）
SPLICE = 2.5                     # 手すりの長い横木を継ぐ間隔（束 2 本ごと）
FOOT = 0.52                      # 瓦 1 枚の、流れに沿った長さ（水平の長さ。画面で約 4px）
SPAN = 26.0                      # 板の並びの表が覆う幅（-13〜13）
WIDE, TALL = 2.4, 0.9            # 漆喰の広い面: 横の幅と、高さの平均がこれより大きい
MUD = (0.33, 0.27, 0.19)         # 泥はね
SNOW_SHADE = (0.60, 0.69, 0.82)  # 屋根の雪の陰（青み。灰に寄せない）
SNOW_GLOW = 0.08                 # 屋根の雪の発光。日陰の流れが灰に沈まない強さ（shrine_parts の SNOW と同じ）
PITCH = 0.625                    # 屋根の横の位置を数える幅（wa_parts の瓦の列と同じ）


def kind(spec):
    name = spec[1]
    if name.startswith("st_kawara_cap"):
        return "cap"
    if name in _ROOFS:
        return _ROOFS[name]
    best = [(len(p), k) for k, ps in _KINDS for p in ps if name.startswith(p)]
    return max(best)[1] if best and spec[0] in ("flat", "mottled") and not (spec[0] == "flat" and spec[4]) else None


# ---------------------------------------------------------------- 形から求める値
class Slope:
    """瓦の 1 つの面: 流れの軸・登る向き・下と上の端・筋の並び。むくりのある屋根（車寄せ）は両側へ下る面として扱う"""

    def __init__(self, geo):
        vs = np.array([tuple(v) for v in geo[0]])
        total, both = np.zeros(2), np.zeros(2)
        for f in geo[1]:
            p = vs[list(f)]
            n = np.cross(p, np.roll(p, -1, 0)).sum(0) / 2
            size = np.linalg.norm(n)
            if size > 1e-9 and 0.2 < abs(n[2]) / size < 0.985:
                total += n[:2] * np.sign(n[2])               # 上の面でも下の面でも、下る向き
                both += abs(n[:2])
        self.ok = both.sum() > 1e-6
        self.axis = int(both[1] > both[0])
        self.lo, self.hi = vs.min(0), vs.max(0)
        self.mid = (self.lo + self.hi)[self.axis] / 2
        down = total[self.axis]
        self.sign = 0 if abs(down) < 0.3 * both[self.axis] else (-1 if down > 0 else 1)
        self.us = []
        self.lower = self.upper = True                      # 下の端が軒か・上の端が棟か壁か（下と上の屋根のつなぎ目では False）

    def climb(self, p):
        """登る向きの座標（下の端・上の端の値は span）"""
        q = p[..., self.axis]
        return q * self.sign if self.sign else -abs(q - self.mid)

    def span(self):
        a, b = self.lo[self.axis], self.hi[self.axis]
        return (a, b) if self.sign > 0 else (-b, -a) if self.sign < 0 else (-(b - a) / 2, 0.0)

    def columns(self):
        us = sorted(self.us)
        gaps = [b - a for a, b in zip(us, us[1:]) if b - a > 0.2]
        return (us[0], float(np.median(gaps))) if gaps else (0.0, 0.7)


def _join(slopes):
    """入母屋の下の屋根と上の屋根のつなぎ目を、軒・棟として扱わない"""
    for a in slopes:
        for b in slopes:
            if a is b or not a.sign or (a.axis, a.sign) != (b.axis, b.sign) or abs(a.span()[0] - b.span()[1]) > 0.4 or abs(a.lo[2] - b.hi[2]) > 0.45:
                continue
            u = 1 - a.axis
            if min(a.hi[u], b.hi[u]) - max(a.lo[u], b.lo[u]) > 0.5:
                a.lower = b.upper = False


def _rand(name, vs):
    """部材の位置で決まる 3 つの乱数（向きと季節が変わっても同じ）"""
    key = f"{name.replace('_shade', '')}:" + ",".join(f"{round(float(v) * 20)}" for v in (*vs.min(0), *vs.max(0)))
    rnd = random.Random(zlib.crc32(key.encode()))
    return rnd.random(), rnd.random(), rnd.random()


class Dressed(Model):
    """部品の入れ物。dress で、物の材質を部材ごとの違いのある材質に替える"""

    def __init__(self, snow, shape, look):
        super().__init__(snow, shape)
        self.look = look
        self.slopes, self.of, self.last = [], {}, None
        self.solids = None
        self.face, self.faces = None, {}

    @contextlib.contextmanager
    def roof_surface(self, face):
        """この中で足した部品は、檜皮・銅板・雪の屋根の面。face(角の座標, 面の法線) → (軒から棟へ登る道のり, 横の位置, 軒から, 棟から)"""
        self.face = face
        yield
        self.face = None

    def add(self, tag, mat, *geos):
        super().add(tag, mat, *geos)
        if self.face:
            self.faces.update((id(g), self.face) for g in geos)
        if kind(mat) not in ("tile", "ribbed"):
            return
        for g in geos:                                      # 瓦の筋は、直前に置いた面の上にある
            s = Slope(g)
            if not s.ok:
                continue
            if "_rib" not in mat[1]:
                self.last = s
                self.slopes.append(s)
            elif self.last is None:
                continue
            else:
                u = 1 - self.last.axis
                if s.hi[u] - s.lo[u] < 0.5:
                    self.last.us.append(float(s.lo[u] + s.hi[u]) / 2)
            self.of[id(g)] = self.last

    def dress(self, ob, spec, geos):
        what = kind(spec)
        if what not in self.look.kinds or LAYOUT:
            return
        if what == "snow" and not any(id(g) in self.faces for g in geos):
            return
        if self.snow and spec[1].startswith("wa_copper"):   # 雪の縁からのぞくだけなので、元の色のまま
            return
        if self.solids is None:                             # 部品がそろってから 1 回だけ
            _join(self.slopes)
            boxes = [np.array([tuple(v) for v in g[0]]) for (tag, mat), gs in self.parts.items() if tag != "ghost" and kind(mat) != "plaster" for g in gs]
            self.solids = np.array([(vs.min(0), vs.max(0)) for vs in boxes])
        _attributes(ob, spec, geos, self.of, self.solids if what == "plaster" and self.look.wall else None)
        if what in ("bark", "copper", "snow"):
            _place(ob, geos, self.faces)
        ob.data.materials[0] = _material(spec, what, self.look)


def coat(ob, spec, geos, what, look, make=P.make, solids=None, foot=None, eave=None):
    """wa_parts を通らない物 1 つ（geos をまとめた物）の材質を、質感のある材質に替える。
    what は木 wood・マスをまたぐ横木 beam・板張り board・1 枚ずつ形のある床板 plank・漆喰 plaster・石 stone・コンクリート concrete・折板 fold、
    make は組 spec から元の材質を作る関数、foot は (x, y) → 木の柱が立つ高さ、eave は雨だれの始まる高さ（渡さなければ部品の上の端）"""
    if not LAYOUT:
        _attributes(ob, spec, geos, {}, solids, foot, eave)
        ob.data.materials[0] = _material(spec, what, look, make)


def _wall_base(p, along, solids):
    """漆喰の面 p の、見えている下の端の高さ。腰板・土台に隠れた分を除く"""
    lo, hi = p.min(0), p.max(0)
    a, b, n = solids[:, 0], solids[:, 1], 1 - along
    cover = np.minimum(b[:, along], hi[along]) - np.maximum(a[:, along], lo[along])
    on = (cover > 0.6 * (hi[along] - lo[along])) & (a[:, n] < lo[n] + 0.15) & (b[:, n] > hi[n] - 0.15) & (a[:, 2] < lo[2] + 0.15) & (b[:, 2] < hi[2] - 0.5)
    return max(lo[2], b[on, 2].max()) if on.any() else lo[2]


def _attributes(ob, spec, geos, slope_of, solids=None, foot=None, eave=None):
    """面の角ごとの値: wd_r = 乱数 3 つ / wd_s = 長手の位置・長さ・面に沿う横の位置 / wd_h = 下からの高さ・上からの深さ・地面に立つか /
    wd_t = 瓦の列・登る位置・筋か / wd_e = 軒からの距離・棟からの距離・横に寝た部材か / wd_c = 中心からの x・y と、縁に沿う位置 /
    wd_w = 漆喰の広い面の、見えている下の端からの高さ・広い面か（solids を渡したとき） / wd_x = 横に寝た材の端の面（木口）か。
    foot・eave は coat の説明のとおり"""
    me = ob.data
    n = len(me.loops)
    vi = np.empty(n, int)
    me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    owner = np.repeat(np.arange(len(geos)), [len(g[0]) for g in geos])
    out = {k: np.zeros((n, 3), np.float32) for k in "rshtecwx"}
    info = []
    base = 0
    for g in geos:
        vs = co[base:base + len(g[0])]
        base += len(g[0])
        d = np.ptp(vs, 0)
        info.append((vs, vs.min(0), vs.max(0), int(d.argmax()), _rand(spec[1], vs), slope_of.get(id(g))))
    for poly in me.polygons:
        ls = np.arange(poly.loop_start, poly.loop_start + poly.loop_total)
        p = co[vi[ls]]
        vs, lo, hi, ax, r, slope = info[owner[vi[ls[0]]]]
        nx, ny, nz = (abs(c) for c in poly.normal)
        along = ax if nz > 0.7 and ax < 2 else (1 if nx > ny else 0)      # 面に沿う横の軸
        out["r"][ls] = r
        out["s"][ls, 0], out["s"][ls, 1], out["s"][ls, 2] = p[:, ax] - lo[ax], hi[ax] - lo[ax], p[:, along]
        out["h"][ls, 0], out["h"][ls, 1], out["h"][ls, 2] = p[:, 2] - lo[2], hi[2] - p[:, 2], float(lo[2] < 0.72 and hi[2] - lo[2] > 0.7)
        out["e"][ls, 2] = float(ax < 2)
        out["x"][ls, 0] = float(ax < 2 and hi[ax] - lo[ax] > 0.8 and abs(poly.normal[ax]) > 0.9)
        c = (lo + hi) / 2
        if foot is not None:
            out["h"][ls, 2] = float(ax == 2 and lo[2] - foot(c[0], c[1]) < 0.72 and hi[2] - lo[2] > 0.7)
        if eave is not None:
            out["h"][ls, 1] = eave - p[:, 2]
        out["c"][ls, 0], out["c"][ls, 1] = p[:, 0] - c[0], p[:, 1] - c[1]
        out["c"][ls, 2] = (hi - lo)[0] / 2 - (hi - lo)[1] / 2
        if solids is not None and nz < 0.3 and np.ptp(p[:, along]) > WIDE and poly.area > TALL * np.ptp(p[:, along]):
            out["w"][ls, 0], out["w"][ls, 1] = p[:, 2] - _wall_base(p, along, solids), 1
        out["e"][ls, :2] = 9
        if slope is not None:
            g0, step = slope.columns()
            u = p[:, 1 - slope.axis]
            narrow = "_rib" in spec[1] and np.ptp(vs[:, 1 - slope.axis]) < 0.5
            out["t"][ls, 0] = round((float(u.mean()) - g0) / step) + 200.5 if narrow else (u - g0) / step + 50
            v = slope.climb(p)
            out["t"][ls, 1], out["t"][ls, 2] = v + 40, float(narrow)
            a, b = slope.span()
            if slope.lower:
                out["e"][ls, 0] = v - a
            if slope.upper:
                out["e"][ls, 1] = b - v
    for k, a in out.items():
        me.attributes.new("wd_" + k, "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", a.ravel())


def _place(ob, geos, faces):
    """Dressed.roof で渡された屋根の座標を、面の角に持たせる: wd_t = 横（瓦の列と同じ数え方）・登り・屋根の面か / wd_e = 軒から・棟から"""
    me = ob.data
    n = len(me.loops)
    owner = np.repeat(np.arange(len(geos)), [len(g[0]) for g in geos])
    t, e = np.zeros((n, 3), np.float32), np.full((n, 3), 9, np.float32)
    for poly in me.polygons:
        ls, vs = list(poly.loop_indices), list(poly.vertices)
        face = faces.get(id(geos[owner[vs[0]]]))
        if face is None:
            continue
        climb, across, eave, ridge = face(np.array([me.vertices[v].co for v in vs]), poly.normal)
        t[ls, 0], t[ls, 1], t[ls, 2] = across / PITCH + 50, climb + 40, 1
        e[ls, 0], e[ls, 1] = eave, ridge
    for name, a in (("wd_t", t), ("wd_e", e)):
        me.attributes[name].data.foreach_set("vector", a.ravel())


# ---------------------------------------------------------------- 板の並びの表
def _strip(name, seed, widths, gap, depth, tone):
    """幅のふぞろいな板の並びを、横長の画像にする。R = 板の明るさ（0.5 が元の色）・G = 境の濃さ・B = 板の乱数"""
    if name in bpy.data.images:
        return bpy.data.images[name]
    n = 4096
    rnd = random.Random(seed)
    px = np.zeros((n, 4), np.float32)
    px[:, 0], px[:, 3] = 0.5, 1
    at = lambda u: int(np.clip((u + SPAN / 2) / SPAN * n, 0, n))
    u, last = -SPAN / 2, 0.0
    while u < SPAN / 2:
        w = rnd.uniform(*widths)
        t = rnd.uniform(-1, 1)
        if abs(t - last) < 0.45:                            # 隣の板と同じ明るさにしない
            t = last + 0.6 if last < 0 else last - 0.6
        last = t
        px[at(u):at(u + w)] = (0.5 + 0.5 * tone * t, 0, rnd.random(), 1)
        g = rnd.uniform(*gap)
        px[at(u + w - g):at(u + w), 1] = rnd.uniform(*depth)
        u += w
    im = bpy.data.images.new(name, n, 1, alpha=True, float_buffer=True, is_data=True)
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(px.ravel())
    im.update()
    return im


# ---------------------------------------------------------------- 材質
class Nodes:
    """材質の計算を式で書くための小さい道具"""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.bsdf = self.nt.nodes["Principled BSDF"]

    def new(self, kind, **props):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, v, sock):
        if hasattr(v, "is_output"):
            self.nt.links.new(v, sock)
        else:
            sock.default_value = v

    def op(self, kind, *args, clamp=False):
        n = self.new("Math", operation=kind, use_clamp=clamp)
        for v, s in zip(args, n.inputs):
            self.put(v, s)
        return n.outputs[0]

    def add(self, a, b): return self.op("ADD", a, b)
    def sub(self, a, b): return self.op("SUBTRACT", a, b)
    def mul(self, a, b): return self.op("MULTIPLY", a, b)
    def less(self, a, b): return self.op("LESS_THAN", a, b)
    def more(self, a, b): return self.op("GREATER_THAN", a, b)

    def ramp(self, v, a, b):
        """v が a で 0、b で 1（a > b でもよい）"""
        return self.op("MULTIPLY", self.sub(v, a), 1.0 / (b - a), clamp=True)

    def attr(self, name):
        n = self.new("Attribute", attribute_name="wd_" + name)
        s = self.new("SeparateXYZ")
        self.nt.links.new(n.outputs["Vector"], s.inputs[0])
        return s.outputs

    def vec(self, *v):
        n = self.new("CombineXYZ")
        for x, s in zip(v, n.inputs):
            self.put(x, s)
        return n.outputs[0]

    def noise(self, *v, detail=1.0):
        n = self.new("TexNoise", noise_dimensions="3D")
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detail
        self.put(self.vec(*v), n.inputs["Vector"])
        return n.outputs["Fac"]

    def hash(self, *v):
        n = self.new("TexWhiteNoise", noise_dimensions="3D")
        self.put(self.vec(*v), n.inputs["Vector"])
        s = self.new("SeparateColor")
        self.nt.links.new(n.outputs["Color"], s.inputs[0])
        return s.outputs

    def strip(self, image, u):
        n = self.new("TexImage", image=image, interpolation="Linear", extension="EXTEND")
        self.put(self.vec(self.add(self.mul(u, 1 / SPAN), 0.5), 0.5, 0.0), n.inputs["Vector"])
        s = self.new("SeparateColor")
        self.nt.links.new(n.outputs["Color"], s.inputs[0])
        return s.outputs


class Paint:
    """元の色に、明るさの割合（見た目の割合の和）と、灰色・緑への寄せを重ねる"""

    def __init__(self, n):
        self.n, self.light, self.mixes, self.red = n, None, [], 0.0

    def shade(self, v):
        """見た目の明るさに足す割合（-0.1 = 1 割暗く）"""
        self.light = v if self.light is None else self.n.add(self.light, v)

    def finish(self):
        n = self.n
        sock = n.bsdf.inputs["Base Color"]
        col = sock.links[0].from_socket if sock.links else tuple(sock.default_value)
        for fac, rgb, gain in self.mixes:                   # rgb = None なら、同じ明るさの灰色（gain 倍）へ
            if rgb is None:
                bw = n.new("RGBToBW")
                n.put(col, bw.inputs[0])
                g = n.mul(bw.outputs[0], gain)
                rgb = n.vec(n.mul(g, 1.06), g, n.mul(g, 0.90))
            col = self._mix("MIX", fac, col, rgb)
        if self.light is not None:
            k = n.op("POWER", n.op("MAXIMUM", n.add(self.light, 1.0), 0.2), 2.2)
            r = n.add(self.red, 1.0)
            col = self._mix("MULTIPLY", 1.0, col, n.vec(n.mul(k, r), k, n.op("DIVIDE", k, r)))
        n.put(col, sock)
        if n.bsdf.inputs["Emission Strength"].default_value > 0:
            n.put(col, n.bsdf.inputs["Emission Color"])

    def _mix(self, blend, fac, a, b):
        m = self.n.new("Mix", data_type="RGBA", blend_type=blend)
        self.n.put(fac, m.inputs["Factor"])
        for v, s in ((a, m.inputs[6]), (b, m.inputs[7])):
            self.n.put((*v, 1.0) if isinstance(v, tuple) and len(v) == 3 else v, s)
        return m.outputs[2]


def _copy(mat, name, paint):
    """材質 mat を写し、paint(Nodes, Paint) で色を重ねた材質 name を返す"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = mat.copy()
    mat.name = name
    n = Nodes(mat)
    p = Paint(n)
    paint(n, p)
    p.finish()
    return mat


def _material(spec, what, look, make=P.make):
    def paint(n, p):
        if what == "clean":
            _clean(n, p, look)
        elif what in ("wood", "board", "deck"):
            _wood(n, p, what, look, spec[1] == "wa_rail")
        elif what == "stave":
            _staves(n, p, look)
        elif what == "beam":
            _wood(n, p, what, look, False, zlib.crc32(spec[1].encode()) % 97)
        elif what == "plank":
            _plank(n, p, look.plank)
        elif what == "concrete":
            _concrete(n, p, look.top)
        elif what == "fold":
            _fold(n, p, *look.fold)
        elif what in ("tile", "cap"):
            _tile(n, p, what, look.tile, "_rib" in spec[1])
        elif what == "plaster":
            _plaster(n, p, look.wall)
        elif what == "stone":
            _stone(n, p, look.block, look.course)
        elif what in ("copper", "ribbed"):
            _copper(n, p, what == "ribbed", "_rib" in spec[1])
        else:
            {"bark": _bark, "cut": _bark_cut, "snow": _roof_snow}[what](n, p)
    return _copy(make(spec), f"wd_{spec[1]}_{look.key}", paint)


def _world(n):
    s = n.new("SeparateXYZ")
    n.nt.links.new(n.new("NewGeometry").outputs["Position"], s.inputs[0])
    return s.outputs


def _facing(n):
    """(南＝日の当たる縦の面か, 上を向いた面か)。回した後の世界の向きで決める"""
    s = n.new("SeparateXYZ")
    n.nt.links.new(n.new("NewGeometry").outputs["Normal"], s.inputs[0])
    return n.ramp(s.outputs[1], -0.3, -0.8), n.ramp(s.outputs[2], 0.4, 0.8)


def _wood(n, p, what, look, rail, seed=0.0):
    """beam は、隣のマスへ続く横木: 柱と柱の間（SPLICE）ごとに色を変え、色もむらもマスの境でつながる（180 度回したマスとも）"""
    r, s, h, e = n.attr("r"), n.attr("s"), n.attr("h"), n.attr("e")
    member = r[0]
    if what == "beam":
        q = n.hash(n.op("FLOORED_MODULO", n.op("FLOOR", n.mul(n.add(s[2], SPLICE / 2), 1 / SPLICE)), TILE / SPLICE), seed, 2.5)
        p.shade(n.mul(n.sub(q[0], 0.5), 0.34 * look.wood))
        p.red = n.mul(n.sub(q[1], 0.5), 0.12 * look.wood)
        t = n.mul(s[2], 2 * np.pi / TILE)
        p.shade(n.mul(n.sub(n.noise(n.mul(n.op("COSINE", t), 1.2), n.mul(n.op("SINE", t), 1.2), seed), 0.5), 0.62))
    elif what == "wood":
        a, b = r[0], r[1]
        if rail and look.wood > 1:                          # 長い横木は、継いだ材ごと
            q = n.hash(n.add(n.op("FLOOR", n.mul(s[0], 1 / SPLICE)), 0.5), n.mul(r[0], 99.0), 2.5)
            long = n.more(s[1], SPLICE)
            a, b = (n.add(n.mul(v, n.sub(1.0, long)), n.mul(w, long)) for v, w in ((a, q[0]), (b, q[1])))
        if look.calm:
            a, b = n.op("MINIMUM", a, 0.62), n.op("MINIMUM", b, 0.5)
        p.shade(n.mul(n.sub(a, 0.5 - 0.12 * (look.wood - 1)), 0.34 * look.wood))      # 差を広げる分、全体が黒く寄らないように少し持ち上げる
        p.red = n.mul(n.sub(b, 0.5), 0.12 * look.wood)
        v = n.noise(n.mul(s[0], 0.75), n.mul(r[1], 90.0), n.mul(r[2], 90.0))
        p.shade(n.mul(n.mul(n.sub(v, 0.5), 0.62 * look.drift), n.ramp(s[1], LONG - 0.3, LONG + 0.3)))
    else:
        c = n.attr("c")
        u = s[2]
        if what == "deck":                                  # 縁の床板は、壁から外へ向けて張る（隅は斜めに分ける）
            side = n.more(n.sub(n.op("ABSOLUTE", c[1]), n.op("ABSOLUTE", c[0])), n.mul(c[2], -1.0))
            u = n.add(n.mul(side, c[0]), n.mul(n.sub(1.0, side), c[1]))
        tone, gap, member = n.strip(_strip("wd_planks", 1737, (0.46, 0.80), (0.10, 0.17), (0.16, 0.34), 1.0), u)
        p.shade(n.mul(n.sub(tone, 0.5), 0.15 * look.plank))
        p.shade(n.mul(gap, (-1.0 if what == "board" else -0.75) * look.plank))
    if look.grain:
        p.shade(n.mul(n.attr("x")[0], -0.20 * look.grain))
    if what == "deck":
        return
    south, up = _facing(n)
    top = n.add(0.18, n.mul(member, 0.62))                  # 根元の濡れ
    p.shade(n.mul(n.mul(n.ramp(n.sub(h[0], top), 0.08, -0.14), h[2]), -0.24 * look.age))
    if what in ("wood", "beam"):
        p.mixes.append((n.mul(n.mul(e[2], n.op("MAXIMUM", n.mul(south, 0.7), up)), 0.55 * look.age), None, 1.30))
    if look.tan:                                            # 1 階の庇より上から、少しずつ
        p.mixes.append((n.mul(n.ramp(_world(n)[2], 2.2, 7.4), look.tan), None, 1.36))


def _clean(n, p, look):
    """よく拭かれた檜: 板 1 枚ずつの差だけ（濡れ・日焼け・むらを付けない）。元が明るい色なので、差は暗い側へ取る（明るい側へ振れた板は、浮いて見える）"""
    r = n.attr("r")
    p.shade(n.mul(n.sub(r[0], 0.83), 0.18 * look.wood))
    p.red = n.mul(n.sub(r[1], 0.5), 0.06 * look.wood)
    p.shade(n.mul(n.attr("x")[0], -0.20 * look.grain))      # 木口


def _staves(n, p, look):
    """桶の側板: 円柱の面 1 つが板 1 枚"""
    c = n.attr("c")
    a = n.add(n.mul(n.op("ARCTAN2", c[1], c[0]), STAVES / (2 * np.pi)), STAVES)
    p.shade(n.mul(n.sub(n.hash(n.add(n.op("FLOOR", a), 0.5), 0.5, 9.5)[0], 0.5), 0.34 * look.wood))
    p.shade(n.mul(n.less(n.op("FRACT", a), 0.24), -0.20))


def _plank(n, p, k):
    """1 枚ずつ形のある床板（橋に渡した板。幅の向きは y）: 明るさの差と、片側の縁の、濃さと幅のふぞろいな暗い境。板の幅が違って見える"""
    r, c = n.attr("r"), n.attr("c")
    p.shade(n.mul(n.sub(r[0], 0.5), 0.15 * k))
    edge = n.sub(0.27, n.add(0.03, n.mul(r[1], 0.14)))
    p.shade(n.mul(n.mul(n.more(c[1], edge), n.add(0.16, n.mul(r[2], 0.18))), -0.75 * k))


def _tile(n, p, what, k, rib):
    r, s = n.attr("r"), n.attr("s")
    if what == "cap":                                       # 棟・軒先: 冠瓦 1 枚（約 4px）ごと
        v = n.hash(n.op("FLOOR", n.mul(s[0], 1 / 0.6)), n.mul(r[0], 99.0), 0.5)
        p.shade(n.mul(n.sub(v[0], 0.5), 0.14 * k))
        return
    t, e = n.attr("t"), n.attr("e")
    v = n.add(n.mul(t[1], 1 / FOOT), n.mul(t[2], 0.5))      # 丸瓦の継ぎ目は、平瓦と半分ずらす
    _tiles(n, p, n.op("FLOOR", t[0]), v, e[0], e[1], k)


def _tiles(n, p, column, v, eave, ridge, k):
    """瓦 1 枚ごとの濃淡と段。v は登る位置（1 枚 = 1）、eave・ridge は軒先・棟からの水平の距離"""
    q = n.hash(n.add(column, 0.5), n.add(n.op("FLOOR", v), 0.5), 0.5)
    p.shade(n.mul(n.sub(n.mul(n.add(q[0], q[1]), 0.5), 0.5), 0.27 * k))
    p.shade(n.mul(n.sub(0.5, n.op("FRACT", v)), 0.17 * k))
    p.shade(n.mul(n.ramp(ridge, 1.15, 0.15), -0.17 * k))
    p.shade(n.mul(n.ramp(eave, 0.60, 0.10), 0.12 * k))


def _plaster(n, p, wall):
    s, h = n.attr("s"), n.attr("h")
    cell = n.op("FLOOR", n.mul(s[2], 1 / 0.17))             # 約 1px の筋。4 本に 1 本だけ垂れる
    q = n.hash(n.add(cell, 0.5), 0.5, 7.5)
    length = n.add(0.55, n.mul(q[1], 1.0))
    below = n.more(h[1], -0.01)                             # 雨だれの始まる高さ（coat の eave）より下だけ
    fall = n.mul(n.ramp(n.op("DIVIDE", h[1], length), 1.0, 0.45), below)
    thin = n.add(n.mul(n.mul(n.less(q[0], 0.26), fall), n.add(-0.08, n.mul(q[2], -0.07))), n.mul(n.ramp(h[0], 0.55, 0.15), -0.06))
    if not wall:
        p.shade(thin)
        return
    w = n.attr("w")                                         # 広い面: 筋は所々に固まり、長さがふぞろい。腰の汚れは泥の色で、高さがうねる
    p.shade(n.mul(thin, n.sub(1.0, w[1])))
    share = n.add(0.12, n.mul(n.ramp(n.noise(n.mul(s[2], 0.62), 4.5, 1.5), 0.44, 0.62), 0.50))
    length = n.add(0.75, n.mul(n.mul(q[1], q[1]), 1.7))
    fall = n.mul(n.ramp(n.op("DIVIDE", h[1], length), 1.0, 0.35), below)
    p.shade(n.mul(n.mul(n.mul(n.less(q[0], share), fall), n.add(-0.13, n.mul(q[2], -0.12))), n.mul(w[1], wall)))
    top = n.add(0.18, n.mul(n.noise(n.mul(s[2], 1.1), 1.5, 2.5), 0.75))
    p.mixes.append((n.mul(n.mul(n.ramp(n.sub(w[0], top), 0.22, -0.40), w[1]), 0.42 * wall), MUD, 1.0))


def _stone(n, p, block, course=0.0):
    r, s = n.attr("r"), n.attr("s")
    p.shade(n.mul(n.sub(r[0], 0.5), 0.08))
    if block < 0:                                           # 手水鉢: 石肌の緩いむらと、下の端の湿り
        h = n.attr("h")
        v = n.noise(n.mul(s[2], 1.5), n.mul(h[0], 2.2), n.mul(r[1], 50.0))
        p.shade(n.mul(n.sub(v, 0.5), 0.55))
        p.shade(n.mul(n.ramp(h[0], 0.34, 0.06), -0.12))
        return
    if block:
        q = n.hash(n.add(n.op("FLOOR", n.mul(s[2], 1 / block)), 0.5), n.mul(r[1], 99.0), 3.5)
        p.shade(n.mul(n.mul(n.sub(q[0], 0.5), 0.20), n.more(s[1], 1.8)))
        return
    u = s[2]
    big = n.more(s[1], 1.8)
    if course:                                              # 段と部品ごとに縦の目地をずらし、段の境に横の目地
        v = n.mul(n.attr("h")[0], 1 / course)
        row = n.op("FLOOR", v)
        u = n.add(n.mul(u, 0.7), n.add(n.sub(n.mul(row, 3.7), 4.0), n.mul(r[1], 4.0)))
        p.shade(n.mul(n.mul(n.more(row, 0.5), n.less(n.op("FRACT", v), 0.13 / course)), n.mul(big, -0.24)))
    tone, gap, _ = n.strip(_strip("wd_blocks", 909, (0.95, 1.55), (0.13, 0.17), (0.20, 0.32), 1.0), u)
    p.shade(n.mul(n.mul(n.sub(tone, 0.5), 0.15), big))
    p.shade(n.mul(n.mul(gap, big), -1.0))


# ---------------------------------------------------------------- 檜皮・銅板・雪の屋根（#1747）。登り 0.14 ≒ 1px
def _eaves(n, p, e, ridge):
    """棟の下が暗く、軒先が明るい（瓦と同じ）"""
    p.shade(n.mul(n.ramp(e[1], 1.15, 0.15), ridge))
    p.shade(n.mul(n.ramp(e[0], 0.80, 0.25), 0.08))


def _bark(n, p):
    t, e = n.attr("t"), n.attr("e")
    v = n.add(n.mul(t[1], 1 / 0.40), n.mul(n.noise(n.mul(t[0], 0.55), n.mul(t[1], 0.8), 3.5), 0.9))      # 段は約 3px
    row = n.op("FLOOR", v)
    p.shade(n.mul(n.sub(0.5, n.op("FRACT", v)), 0.26))
    q = n.hash(n.add(n.op("FLOOR", n.add(n.mul(t[0], 0.55), n.mul(row, 0.37))), 0.5), n.add(row, 0.5), 4.5)
    p.shade(n.mul(n.sub(q[0], 0.5), 0.17))
    _eaves(n, p, e, -0.14)
    p.shade(n.mul(n.mul(n.more(e[0], 0.16), n.less(e[0], 0.38)), 0.16))      # 軒先の明るい角と、その下の切り口
    p.shade(n.mul(n.less(e[0], 0.16), -0.30))


def _bark_cut(n, p):
    """檜皮の軒の切り口: 重ねた皮の層。下ほど暗い"""
    h, s = n.attr("h"), n.attr("s")
    f = n.op("DIVIDE", h[0], n.op("MAXIMUM", n.add(h[0], h[1]), 0.01))
    p.shade(n.mul(n.ramp(f, 0.62, 0.40), -0.24))
    p.shade(n.mul(n.sub(n.noise(n.mul(s[2], 1.6), 1.5, 2.5), 0.5), 0.35))


def _copper(n, p, ribbed, rib):
    """銅板 1 枚（横 約 7px・登り 約 4px）ごとの緑の差と、横の継ぎ目。ribbed は桟のある屋根、rib はその桟"""
    t, e = n.attr("t"), n.attr("e")
    v = n.mul(t[1], 1 / 0.56)
    row = n.op("FLOOR", v)
    w = n.add(n.mul(n.sub(t[0], 150.5) if rib else t[0], 1 / 1.9), n.mul(n.op("FLOORED_MODULO", row, 2.0), 0.5))
    q = n.hash(n.add(n.op("FLOOR", w), 0.5), n.add(row, 0.5), 8.5)
    p.shade(n.mul(n.less(n.op("FRACT", v), 0.26), -0.08 if ribbed else -0.15))
    p.shade(n.mul(n.less(n.op("FRACT", w), 0.13), -0.06))
    p.shade(n.mul(n.sub(q[0], 0.5), 0.10 if ribbed else 0.15))
    p.red = n.mul(n.sub(q[1], 0.5), 0.10)
    if rib:                                                 # 桟の暗さを半分にする（元のままだと、横の継ぎ目と重なって鱗に見える）
        p.shade(0.08)
    _eaves(n, p, e, -0.12)


def _roof_snow(n, p):
    """葺き材の段（登り 約 5px）の下の縁に青い陰。段の濃さは所々で薄れる。屋根でない雪（基壇の上など）は元のまま"""
    t = n.attr("t")
    glow = n.bsdf.inputs["Emission Strength"]
    if not glow.default_value:
        glow.default_value = SNOW_GLOW
        n.put(n.mul(t[2], SNOW_GLOW), glow)
    v = n.add(n.mul(t[1], 1 / 0.72), n.mul(n.noise(n.mul(t[0], 0.45), n.mul(t[1], 0.6), 7.5), 0.18))
    deep = n.ramp(n.noise(n.mul(t[0], 0.5), n.mul(t[1], 0.9), 2.5), 0.30, 0.62)
    k = n.mul(n.mul(n.ramp(n.op("FRACT", v), 0.50, 0.05), n.add(0.45, n.mul(deep, 0.55))), 0.70)
    p.mixes.append((n.mul(k, t[2]), SNOW_SHADE, 1.0))


def _concrete(n, p, top):
    """打ち放しのコンクリート（#1750。等倍で気づくくらいの弱さ）: 緩いむらと約 4px のまだら、上の端からの薄い雨だれ、地際の汚れ、広い面に型枠の継ぎ目。
    上の面（屋上）は、むらと、水のたまった跡の薄いしみ"""
    r, s, h, c = n.attr("r"), n.attr("s"), n.attr("h"), n.attr("c")
    south, up = _facing(n)
    side = n.sub(1.0, up)
    u, z, f = s[2], _world(n)[2], n.mul(south, 7.0)
    wall = n.add(n.mul(n.sub(n.noise(n.mul(u, 0.7), n.mul(z, 0.9), f), 0.5), 0.34),
                 n.mul(n.sub(n.noise(n.mul(u, 2.5), n.mul(z, 2.5), n.add(f, 3.3), detail=2.0), 0.5), 0.24))
    q = n.hash(n.add(n.op("FLOOR", n.mul(u, 1 / 0.31)), 0.5), n.mul(r[1], 99.0), 7.5)      # 筋は約 2px 幅
    fall = n.ramp(n.op("DIVIDE", h[1], n.add(0.5, n.mul(q[1], 1.4))), 1.0, 0.3)
    wall = n.add(wall, n.mul(n.mul(n.less(q[0], 0.28), fall), n.add(-0.05, n.mul(q[2], -0.05))))
    rise = n.add(0.35, n.mul(n.noise(n.mul(u, 1.1), 1.5, f), 0.7))
    wall = n.add(wall, n.mul(n.mul(n.ramp(n.sub(h[0], rise), 0.25, -0.35), h[2]), -0.11))
    at = n.op("FRACT", n.mul(n.add(u, TILE / 8), 4 / TILE))
    wall = n.add(wall, n.mul(n.mul(n.less(at, 0.16 * 4 / TILE), n.more(s[1], 3.0)), -0.11))
    p.shade(n.mul(wall, side))
    if top:
        x, y = c[0], c[1]
        flat = n.add(n.mul(n.sub(n.noise(n.mul(x, 0.8), n.mul(y, 0.8), 2.2), 0.5), 0.28),
                     n.mul(n.sub(n.noise(n.mul(x, 2.5), n.mul(y, 2.5), 6.1, detail=2.0), 0.5), 0.26))
        flat = n.add(flat, n.mul(n.ramp(n.noise(n.mul(x, 0.9), n.mul(y, 0.9), 9.4), 0.52, 0.62), -0.06))
        p.shade(n.mul(flat, up))


def _fold(n, p, axis, pitch, length):
    """塗装した折板屋根（#1750 の案 B）: 1 枚ごとのごく弱い明るさの差と、軒先と継ぎ目の薄い色あせ。pitch が 0 なら、継ぎ目の山 1 本"""
    r, h, c = n.attr("r"), n.attr("h"), n.attr("c")
    fade = n.mul(n.ramp(h[0], 1.0, 0.25), 0.8)
    if pitch:
        v = n.mul(n.add(c[int(axis)], length / 2), 1 / pitch)
        p.shade(n.mul(n.sub(n.hash(n.add(n.op("FLOOR", v), 0.5), 0.5, 4.5)[0], 0.5), 0.20))
        t = n.mul(n.op("FRACT", v), pitch)                  # 山（幅 0.28）の両脇の約 1px
        near = n.op("MAXIMUM", n.less(t, 0.46), n.more(t, pitch - 0.18))
        fade = n.op("MAXIMUM", fade, n.mul(near, 0.55))
    else:
        p.shade(n.mul(n.sub(r[0], 0.5), 0.08))
    p.shade(n.mul(fade, 0.13))
    p.mixes.append((n.mul(fade, 0.20), None, 1.0))


# ---------------------------------------------------------------- 塀と門（temple_wall.py・temple_gate.py）。材質を作る関数を包んで返す
def _wrap(tag):
    """paint(n, p, …) を、「材質を作る関数 make と引数」→「質感を足した材質を作る関数」にする"""
    def deco(paint):
        @functools.wraps(paint)
        def wrapped(make, *args):
            def made():
                mat = make()
                if LAYOUT:
                    return mat
                name = f"wd_{tag}_{mat.name}_" + "_".join(f"{a:g}" for a in args)
                done = _copy(mat, name, lambda n, p: paint(n, p, *args))
                done[SLOPE_DZ] = 1                          # 坂で持ち上げた量を、頂点に残してもらう（core.apply_slope）
                return done
            return made
        return wrapped
    return deco


def _height(n, base):
    """base からの高さ。坂の分は引く"""
    rise = n.new("Attribute", attribute_name=SLOPE_DZ)
    return n.sub(n.sub(_world(n)[2], rise.outputs["Fac"]), base)


def _slot(n, axis, count):
    """塀に沿う位置を、1 マスを count に割った番号（隣のマスと同じ並び）と、その中の位置 0〜1 にする"""
    v = n.mul(n.add(_world(n)[axis], TILE / 2), count / TILE)
    return n.op("FLOORED_MODULO", n.op("FLOOR", v), float(count)), n.op("FRACT", v)


@_wrap("strip")
def wall_strip(n, p, axis, count, amp, red):
    """1 マスに count 枚並ぶ瓦・板の、1 枚ごとの色"""
    q = n.hash(n.add(_slot(n, axis, count)[0], 0.5), 0.5, 5.5)
    p.shade(n.mul(n.sub(q[0], 0.5), amp))
    p.red = n.mul(n.sub(q[1], 0.5), red)


@_wrap("base")
def wall_base(n, p, axis, count):
    """塀の石の基礎: 目地と、石 1 つごとの濃淡"""
    k, at = _slot(n, axis, count)
    p.shade(n.mul(n.sub(n.hash(n.add(k, 0.5), 0.5, 6.5)[0], 0.5), 0.20))
    p.shade(n.mul(n.less(at, 0.16 * count / TILE), -0.22))


@_wrap("clay")
def wall_plaster(n, p, axis, base):
    """塀・門の白壁: 上塗りのむらと、下のほうの汚れ（ごく薄く）。むらは 1 マスで一回りするので、隣のマスとつながる"""
    a = n.mul(_world(n)[axis], 2 * np.pi / TILE)
    x, y = n.mul(n.op("COSINE", a), 1.9), n.mul(n.op("SINE", a), 1.9)
    h = _height(n, base)
    p.shade(n.mul(n.sub(n.noise(x, y, n.mul(h, 1.1)), 0.5), 0.20))
    top = n.add(0.12, n.mul(n.noise(x, n.add(y, 9.0), 3.5), 0.40))
    p.mixes.append((n.mul(n.ramp(n.sub(h, top), 0.12, -0.28), 0.24), MUD, 1.0))


@_wrap("wood")
def member(n, p, light, red):
    """門の木 1 本の色"""
    p.shade(light)
    p.red = red


def member_tone(*at):
    """部材の位置で決まる member の (明るさ, 赤み)。材質が増えすぎないように段にする"""
    rnd = random.Random(zlib.crc32(",".join(f"{v:.2f}" for v in at).encode()))
    return round(rnd.uniform(-0.17, 0.17) / 0.034) * 0.034, round(rnd.uniform(-0.05, 0.05) / 0.025) * 0.025


@_wrap("roof")
def roof_tile(n, p, column, eave, ridge, run, offset):
    """門の反り屋根の瓦の 1 列。段は高さで分ける。eave・ridge は軒・棟の高さ、run は軒から棟までの水平の長さ"""
    t = n.op("MULTIPLY", n.sub(_world(n)[2], eave), run / (ridge - eave))
    _tiles(n, p, float(column), n.add(n.mul(t, 1 / FOOT), 20 + offset), t, n.sub(run, t), 1.0)


@_wrap("cap")
def roof_cap(n, p):
    """棟・隅棟の冠瓦 1 枚ごと"""
    w = _world(n)
    q = n.hash(*(n.add(n.op("FLOOR", n.mul(w[i], 1 / 0.6)), 0.5) for i in (0, 1)), 8.5)
    p.shade(n.mul(n.sub(q[0], 0.5), 0.14))
