"""都市型の上屋つきの低いホーム 2 物（#1451。AMI の ami_rail_platform_canopy_folded・ami_rail_platform_canopy_skylight）の屋根・柱・灯り。

folded は折板の平屋根（白い縁）、skylight は外へ上がる勾配と明かり取りの帯。床・影・床の光・小物・112 配置・シートの並びは station_canopy.py の物を使い、
Look で屋根・柱・灯りだけを差し替える。色は station_parts.py の CITY_…。

座標は station_canopy.py と同じ（x = 線路に沿う向き、u = 線路の中心からの距離、z = 上。1 = 画面の高さ 7.8px）。
島式では、向かい合う 2 つの屋根がタイルの境（u = 5）で 1 枚に見えるようにする: 奥のホームの屋根は、縁を付けずに境の先へ延ばし、手前のホームの屋根の外の縁を覆う。
"""
from dataclasses import dataclass, field

from . import station_canopy as S
from . import station_parts as P
from .core import H
from .depot_model import _prism, flat
from .rail_platform import SEAM_EXT, _clip

UN, UF = 3.10, 5.00      # 線路の側の軒・外の軒（タイルの境）
POST_U = 4.0             # 柱の列（線路の中心から）
Z0 = 2.18                # 屋根の下の面
END_IN = 0.15            # 手前のホームの白い縁を、カメラに見える側の端で止める量（屋根はタイルの境の先へ同じだけ重なるので、隣のマスが隠す）
LAP_X = 5.10             # 奥のホームの屋根の境の先を、画面の左右の角で止める所（箱の外へ出る画素を減らす）
BEVEL = 1.8              # 小口を隠すときに、下の辺を内へ引く量（上の面からの深さの倍数。カメラの見下ろす角度では 1.22 より大きければ見えない）
END_W = 0.27             # 切れた端の縁の幅


@dataclass(frozen=True)
class Style:
    """1 物の形。高さと幅の単位は座標と同じ"""
    z1: float                # 屋根の上の面（線路の側の軒）
    slope: float             # 外へ上がる勾配
    roof: tuple              # 材質: 屋根・筋・縁・柱
    rib: tuple
    edge: tuple
    post: tuple
    pitch: float             # 筋の間隔・幅・出
    rib_w: float
    rib_h: float
    rim: float               # 縁の上の面の幅: 線路の側（奥のホーム・手前のホーム）・外の側
    rim_far: float
    rim_out: float
    reach: float             # 奥のホームの屋根を境の先へ重ねる量
    lamps: tuple             # 軒下の灯り [(x の始め, 終わり)]
    diag_ribs: dict          # 斜めの筋: 見え方 → (1 マスの本数, 幅)
    diag_lamps: tuple
    edge_shade: tuple = None     # 南北の線路で見える、日陰を向く軒の縁
    edge_snow: tuple = None
    tail: bool = False           # 手前のホームの外の縁を END_IN で止め、残りを屋根の色で埋める（白い縁が島式の屋根の真ん中の下に浮かないように）
    glass: tuple = None          # 明かり取り（夏・雪）と、その範囲
    sky: tuple = None
    diag_sky: float = 0.0        # 斜めの明かり取りの半分の幅
    diag_eave: float = 0.0       # 斜めの屋根の軒・棟を z1 から上げる量
    diag_ridge: float = 0.0
    diag_rim: dict = field(default_factory=dict)     # 斜めの縁の幅: 見え方 → 幅


FOLDED = Style(z1=2.42, slope=0.0, roof=P.CITY_FOLDED_ROOF, rib=P.CITY_FOLDED_RIB, edge=P.CITY_FOLDED_EDGE, post=P.CITY_FOLDED_POST,
               pitch=10 / 12, rib_w=0.36, rib_h=0.07, rim=0.16, rim_far=0.27, rim_out=0.22, reach=0.44, lamps=((-1.5, 1.5),),
               diag_ribs={"v": (8, 0.44), "far": (12, 0.25), "near": (12, 0.25)}, diag_lamps=((-1.05, 1.05),),
               edge_shade=P.CITY_FOLDED_EDGE_SHADE, edge_snow=P.CITY_FOLDED_EDGE_SNOW, tail=True, diag_rim={"v": 0.20, "far": 0.16, "near": 0.22})
SKYLIGHT = Style(z1=2.38, slope=0.18, roof=P.CITY_SKYLIGHT_ROOF, rib=P.CITY_SKYLIGHT_RIB, edge=P.CITY_SKYLIGHT_EDGE, post=P.CITY_SKYLIGHT_POST,
                 pitch=1.25, rib_w=0.18, rib_h=0.03, rim=0.14, rim_far=0.14, rim_out=0.12, reach=0.32, lamps=((-1.55, -0.25), (0.25, 1.55)),
                 diag_ribs={"v": (4, 0.24), "far": (8, 0.13), "near": (8, 0.13)}, diag_lamps=((-1.10, -0.18), (0.18, 1.10)),
                 glass=(P.CITY_SKYLIGHT_GLASS, P.CITY_SKYLIGHT_GLASS_SNOW), sky=(3.72, 4.32), diag_sky=0.17, diag_eave=0.06, diag_ridge=0.14,
                 diag_rim={"v": 0.12, "far": 0.14, "near": 0.14})
SNOW_T = 0.10            # 屋根の雪の厚み


# ---------------------------------------------------------------- 平地の直線と坂
class Roof:
    """屋根 1 続き。断面は線路の側から外へ slope で上がる（0 は平ら）"""

    def __init__(self, k, st, x0, x1, end0, end1, bevel=False, lap_x=LAP_X):
        """bevel = カメラに見える側の端の小口を、下ほど内へ引いて隠すか。lap_x = 境の先を止める所"""
        self.k, self.st, self.x0, self.x1, self.bevel, self.lap_x = k, st, x0, x1, bevel, lap_x
        top = SNOW_T if k.snow else 0.0
        near = k.side < 0                               # 手前のホーム。線路の側の縁は屋根の向こうの端になり、細いと明るい画素が飛び飛びになる
        z1, rim = st.z1, st.rim_far if near else st.rim
        roof = P.SNOW if k.snow else st.roof
        edge = _edge(k, st, k.vx < 0)
        # カメラに見える側の端（東西の線路では東、南北では南）が続くときだけ。切れる端は、縁を外の角まで通す（島式の 2 つの屋根の縁がつながるように）
        cut = END_IN if near and st.tail and not (end1 if k.vx > 0 else end0) else 0
        c0, c1 = (0, cut) if k.vx > 0 else (cut, 0)
        if cut and k.vx < 0:                            # 南北では、南の小口の外の角を欠く。残すと、相対式の軒の下にマスごとに暗い 1px が出る（南の隣のマスの縁より 1px 低い）
            self.slab(st.roof, UN + 0.02, UF - st.rim_out - 0.02, Z0 + 0.02, z1 - 0.005, x0, x0 + cut + 0.01)
            self.slab(st.roof, UN + 0.02, UF - 0.02, Z0 + 0.02, z1 - 0.005, x0 + cut, x1)
        else:
            self.slab(st.roof, UN + 0.02, UF - 0.02, Z0 + 0.02, z1 - 0.005, x0, x1)
        self.slab(roof, UN + rim, UF - st.rim_out, z1 - 0.02, z1 + top, x0, x1)
        self.slab(edge, UN, UN + rim, Z0, z1 + 0.01, x0, x1)
        if near:
            self.slab(edge, UF - st.rim_out, UF, Z0, z1 + 0.01, x0 + c0, x1 - c1)
        else:                                           # 縁を付けず、屋根の面のまま境の先へ延ばす
            self.slab(roof, UF - st.rim_out - 0.01, UF, z1 - 0.02, z1 + top, x0, x1)
            self.lap(roof, z1 + top, x0, x1)
        for x, end in ((x0, end0), (x1, end1)):         # 切れた端の縁
            if end:
                self.slab(edge, UN, UF, Z0, z1 + 0.012, *sorted((x, x + (END_W if x == x0 else -END_W))))
        if cut:
            self.tail(x0, x1)
        for x in S.ticks(x0 + (0.2 if end0 else -1), x1 - (0.2 if end1 else -1), st.pitch, 0.5):
            a, b = max(x - st.rib_w / 2, x0), min(x + st.rib_w / 2, x1)
            if b > a:
                h = top + (0.012 if k.snow else st.rib_h)
                mat = P.SNOW_LOW if k.snow else st.rib
                self.slab(mat, UN + rim, UF - (st.rim_out if near else 0), z1 - 0.02, z1 + h, a, b)
                if not near:                            # 筋も境の先まで続ける（島式の真ん中で途切れて線に見えないように）
                    self.lap(mat, z1 + h, a, b)
        if st.glass:                                    # 明かり取りの帯。雪は滑り落ちて、帯だけ残る
            self.slab(st.glass[k.snow], *st.sky, z1, z1 + top + 0.035, x0 + (0.5 if end0 else 0), x1 - (0.5 if end1 else 0))

    def z(self, u):
        return self.st.slope * (u - UN)

    def slab(self, mat, u0, u1, z0, z1, x0, x1):
        a, b = self.z(u0), self.z(u1)
        pts = [(u0, z0 + a), (u1, z0 + b), (u1, z1 + b), (u0, z1 + a)]
        ew = self.k.vx > 0
        if self.bevel and mat != self.st.edge and (x1 == self.x1 if ew else x0 == self.x0):
            # 引く量は雪を含めた上の面から測る（板ごとに測ると、雪の下の縁の奥に屋根の板の上の面が暗く見える）
            k, crest = self.k, self.st.z1 + (SNOW_T if self.k.snow else 0.0)
            inset = [BEVEL * max(crest - z, 0.0) for z in (z0, z0, z1, z1)]
            k.add(mat, _prism([(x0 + k.dx + (0 if ew else d), k.side * u, z) for (u, z), d in zip(pts, inset)],
                              [(x1 + k.dx - (d if ew else 0), k.side * u, z) for (u, z), d in zip(pts, inset)]))
        else:
            self.k.along(mat, pts, x0, x1)

    def lap(self, mat, z, x0, x1):
        """境の先。勾配のある屋根では、相手の屋根の面に沿って下がる（棟の包み）"""
        lim = self.lap_x
        x0, x1 = (x0, min(x1, lim)) if self.k.vx > 0 else (max(x0, -lim), x1)
        if x1 <= x0:
            return
        a, b, r = self.z(UF), self.z(UF) - self.st.slope * self.st.reach, self.st.reach
        self.k.along(mat, [(UF, z + a - 0.05), (UF + r, z + b - 0.05), (UF + r, z + b + 0.004), (UF, z + a)], x0, x1)

    def tail(self, x0, x1):
        """白い縁を止めた残りを、屋根の色で埋める。続きのマスの端にも付ける（低いホームに続く所では、端のビットが無いまま屋根が切れる）"""
        st, ew = self.st, self.k.vx > 0
        at = (x1 - END_IN - 0.01, x1) if ew else (x0, x0 + END_IN + 0.01)
        self.slab(st.roof, UF - st.rim_out - 0.02, UF - 0.01, Z0 + (0.02 if ew else 0.20), st.z1 - 0.005, *at)
        # 外の面は日が当たって小口より明るくなるので、小口と同じ明るさに見える暗い色の薄い板を張る（南北では日陰なので弱く）
        dark = flat(f"st_city_folded_tail_{'ew' if ew else 'ns'}", tuple(c * (0.36 if ew else 0.75) for c in st.roof[2]), 0.7)
        if self.k.snow and self.k.warp:                  # 坂の境では上の面も見える
            self.slab(P.SNOW, UF - st.rim_out - 0.02, UF, st.z1 - 0.02, st.z1 + SNOW_T, *at)
        self.slab(dark, UF - 0.03, UF, Z0 + (0.09 if ew else 0.20), st.z1 - (0.03 if ew else 0.01), *at)


def _edge(k, st, shade):
    return st.edge_snow if k.snow and st.edge_snow else st.edge_shade if shade and st.edge_shade else st.edge


def _canopy(st, k, kind, ext, slope=None):
    """平地の直線か坂の 1 マス。柱は x = ±2.5、端のマスは最初の柱のすぐ先で屋根を止める"""
    x0, x1 = S.span(kind, ext, 3.0 if kind == "single" else -2.0)
    end0, end1 = kind in ("single", "west"), kind in ("single", "east")
    top = "all" if slope is None else "roof"             # 平地は組を分けない（station_canopy.py と同じ）
    k.warp, k.layer = slope and slope.along, top
    low = slope is not None and k.side > 0 and slope.high_plus != (k.vx > 0)     # 奥のホームで、カメラに見える側の端が低い坂
    # 二段の坂では屋根が手前の絵（platform_layout.canopy_split の "roof"）で、低い側の隣の屋根より後に描かれ、小口が 1px の暗い線で残る
    bevel = low and slope.rise > 1.5 * H
    lap_x = LAP_X - ((0.15 if k.vx > 0 else 0.07) if low else 0)     # 低い側の角は箱の外へ出やすい。南北は、短くしすぎると手前のホームの縁の角が点で残る
    roof = Roof(k, st, x0, x1, end0, end1, bevel, lap_x)
    if bevel:                                            # 引いた所から日が差して床の影が欠けるので、低い端だけ、引かない板を奥の絵の側に置く（手前の絵の屋根に隠れる）
        k.layer = "all"
        a, b = (x1 - 1.0, x1 - 0.01) if k.vx > 0 else (x0 + 0.01, x0 + 1.0)
        roof.slab(st.roof, UN + 0.30, UF - 0.02, Z0 + 0.02, st.z1 - 0.03, a, b)
        k.layer = top
    head = Z0 + roof.z(POST_U)
    for x in S.ticks(x0, x1, 5, 0.5):
        k.warp, k.layer = slope and S._shift(slope.lift(x), sink=0.35), "all"
        k.box(S.FOOT, x - 0.27, x + 0.27, POST_U - 0.27, POST_U + 0.27, S.Z, S.Z + 0.14)
        k.box(st.post, x - 0.17, x + 0.17, POST_U - 0.17, POST_U + 0.17, S.Z + 0.14, head + 0.05)
        k.warp, k.layer = slope and slope.along, top
        roof.slab(st.post, UN + 0.25, UF - 0.25, Z0 - 0.20, Z0 + 0.03, x - 0.13, x + 0.13)      # 柱の頭の、線路に直角の梁
    if kind in ("mid", "single"):                        # 灯り（カメラに近い軒の下）。端のマスの屋根は短いので付けない
        near, inward = (UN, 1) if k.side > 0 else (UF, -1)
        zl = Z0 + roof.z(near)
        c = 0.4 * k.vx if kind == "single" else 0.0      # 自動販売機の光る窓と離す
        for a, b in st.lamps:
            k.box(S.LAMP, c + a, c + b, near + inward * 0.05, near + inward * 0.30, zl - 0.32, zl - 0.04)
        k.lights.append((c, S.POOL_ROOF))
    k.warp, k.layer = None, "all"
    S._fittings(k, kind, slope, POST_U, x1, st.post)


# ---------------------------------------------------------------- 斜め
# 屋根の範囲は今の上屋の斜め（station_canopy.DIAG。軒 3.10〜3.97）と同じ。閉じた斜めの 2 本の線路の真ん中（3.535）に対して、断面も対称にする
D = S.DIAG
D_MID = (D.un + D.uf) / 2


class DiagRoof:
    """斜めの屋根 1 マス。上から見た形（x, u）を、続く端の斜めの線で切ってから厚みを付ける"""

    def __init__(self, k, st, view, inner, cut0, cut1, x0, x1):
        self.k, self.st = k, st
        lo, hi = (S._diag_reach(D, inner, u, UF) for u in (D.un, D.uf))
        m = (hi - lo) / (D.uf - D.un)                    # 続く端の線: ±x = x1 + lo + m (u - un)
        self.ends = [(o, -m, abs(x) + lo - m * D.un) for o, x, cut in ((-1, x0, cut0), (1, x1, cut1)) if not cut]
        self.x0, self.x1 = x0 if cut0 else -20, x1 if cut1 else 20
        top, z1, rim = SNOW_T if k.snow else 0.0, st.z1, st.diag_rim[view]
        roof, edge = P.SNOW if k.snow else st.roof, _edge(k, st, False)
        back = view == "far"                             # 奥のホームの外の縁は、平地と同じく屋根の面のまま
        u1 = D.uf if back else D.uf - rim
        self.plate(st.roof, D.un + 0.02, D.uf - 0.02, Z0 + 0.02, z1 - 0.005)
        self.plate(roof, D.un + rim, u1, z1 - 0.02, z1 + top)
        self.plate(edge, D.un, D.un + rim, Z0, z1 + 0.01)
        if not back:
            self.plate(edge, D.uf - rim, D.uf, Z0, z1 + 0.01)
        for x, cut, o in ((x0, cut0, 1), (x1, cut1, -1)):
            if cut:
                self.plate(edge, D.un, D.uf, Z0, z1 + 0.012, *sorted((x, x + o * END_W)))
        n, w = st.diag_ribs[view]                        # 奥のホームの筋は外の縁の手前で止める（空を背にした輪郭が櫛の歯に見える）。
        # 画面の縦では出を浅くする（筋の側面が右の縁へ重なり、縁が飛び飛びに欠ける）
        for x in S._diag_ticks(x0 + 0.3 if cut0 else -2 * S.D_HALF, x1 - 0.3 if cut1 else 2 * S.D_HALF, 2 * S.D_HALF / n, 0.5):
            self.plate(P.SNOW_LOW if k.snow else st.rib, D.un + rim, u1 - (0.22 if back else 0), z1 - 0.02, z1 + top + (0.012 if k.snow or view == "v" else st.rib_h), x - w / 2, x + w / 2)
        if st.glass:
            self.plate(st.glass[k.snow], D_MID - st.diag_sky, D_MID + st.diag_sky, z1, z1 + top + 0.035, x0 + 0.5 if cut0 else None, x1 - 0.5 if cut1 else None)

    def z(self, u):
        st = self.st
        return st.diag_eave + (st.diag_ridge - st.diag_eave) * (1 - abs(u - D_MID) / (D.uf - D_MID))

    def plate(self, mat, u0, u1, z0, z1, x0=None, x1=None):
        x0, x1 = self.x0 if x0 is None else x0, self.x1 if x1 is None else x1
        spans = [(u0, u1)] if self.st.diag_ridge == self.st.diag_eave or not u0 < D_MID < u1 else [(u0, D_MID), (D_MID, u1)]
        for a, b in spans:
            poly = [(x0, a), (x1, a), (x1, b), (x0, b)]
            for o, m, d in self.ends:
                poly = _clip(poly, o, m, d)
            if len(poly) >= 3:
                self.k.add(mat, _prism([(x, u, z0 + self.z(u)) for x, u in poly], [(x, u, z1 + self.z(u)) for x, u in poly]))


def _diag_canopy(st, k, view, inner, cut0, cut1, ext=SEAM_EXT):
    """斜め 1 マス。引数は station_canopy.py の _diag_canopy と同じ"""
    far = S.D_HALF + ext
    stop = 1.35 if inner else 1.75
    k.layer = "roof"
    roof = DiagRoof(k, st, view, inner, cut0, cut1, -stop if cut0 else -far, stop if cut1 else far)
    third, p = 2 * S.D_HALF / 3, D.post                  # 柱はどちらのマスでも同じ間隔
    for x in [0.0] if inner else [-1.15 if cut0 else -third, 1.15 if cut1 else third]:
        k.layer = "all"
        k.box(S.FOOT, x - 0.27, x + 0.27, p - 0.27, p + 0.27, S.Z, S.Z + 0.14)
        k.box(st.post, x - 0.17, x + 0.17, p - 0.17, p + 0.17, S.Z + 0.14, Z0 + roof.z(p) + 0.05)
        k.layer = "roof"
        roof.plate(st.post, D.un + 0.10, D.uf - 0.10, Z0 - 0.20, Z0 + 0.03, x - 0.13, x + 0.13)
    k.layer = "all"
    if inner:
        return
    near, inward = (D.uf, -1) if view == "near" else (D.un, 1)
    zl = Z0 + roof.z(near)
    for a, b in st.diag_lamps:
        k.box(S.LAMP, a, b, near + inward * 0.05, near + inward * 0.30, zl - 0.32, zl - 0.04)
    S._diag_fittings(k, D.un - 0.12, cut0, cut1)


class CityLook(S.Look):
    make = staticmethod(P.make)
    trim = True
    # 屋根の内の縁が今の上屋より 0.12 外なので、その分だけ床を屋根の下まで延ばす。手前の端は、マスの床の角と重なる所まで（1 行でも空くと、屋根の縁の外の列がそこだけ抜ける）
    peep = tuple((t - 0.5 if i == 0 else t, u + 0.35 if u > 3 else u) for i, (t, u) in enumerate(S.PEEP))

    def __init__(self, st):
        self.canopy = lambda *a: _canopy(st, *a)
        self.diag_canopy = lambda *a: _diag_canopy(st, *a)
        self.diag_shade = ((D.un, Z0), (D.uf, Z0), (D.uf, st.z1), (D.un, st.z1))


LOOKS = {"folded": CityLook(FOLDED), "skylight": CityLook(SKYLIGHT)}


def station_canopy_city_sheet(sheet, work, style):
    """都市型の上屋つきのホームのシート。style は LOOKS の名前。並びは station_canopy_sheet と同じ"""
    S.station_canopy_sheet(sheet, work, LOOKS[style])
