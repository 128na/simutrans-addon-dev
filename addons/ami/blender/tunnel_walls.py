"""トンネルの内壁の way-object（#688）: 開削（箱形。柱と梁）とシールド（上まで覆う輪）の部品と、描き分けの登録。

地下表示では、本体はトンネルの絵を描かず、way と way-object の絵と車両を描く。内壁は、カメラから遠い側の壁だけを
way-object の奥の絵（backimage。車両より先に描かれる）にする。壁の組み立て（分岐の口の削り・坂・斜め・奥の側の選び方）は、
地上の壁の way-object と同じ sheetlib の仕組みを使い、部品だけを差し替える（group "tunwall"。地上の壁の group "wall" は使わない
ので、行き止まりの端の壁は作られない）。

寸法は経路の中心から内側の面まで u、そこからの張り出し（負が内側）で書く。"""
import math

import sheetlib as R
from sheetlib import core

U_RAIL, U_ROAD = R.WALL_U + 0.30, R.EXPWY_WALL_U  # 内側の面（線路は側壁より少し外: 架線の柱が内側に立つ）
BOX_H_RAIL, BOX_H_ROAD = 3.6, 3.8
SHIELD_ZC_RAIL, SHIELD_ZC_ROAD = 1.2, 0.6         # 輪の中心の高さ
POST_PITCH = core.TILE / 4
SEG_PITCH, SEG_GAP = core.TILE / 6, 0.16
CHAMBER_ANGLE = math.radians(50)                  # 分岐の版の弧の上端（カメラの仰角で、内側の面が裏に回る角度）
CORRIDOR_TOP = 8.0                                # 分岐の口を削る型の上端（どの内壁より高く）
THICK = 0.32


def _concrete(name, cull=False):
    def make():
        m = R.tiled_concrete_material(name, (0.60, 0.60, 0.58), amp=0.10, grain=5.0, stain=0.07, stain_scale=0.35)
        m.use_backface_culling = cull
        return m
    return make


def _plain(name, rgb, cull=False):
    def make():
        m = R.material(name, rgb)
        m.use_backface_culling = cull
        return m
    return make


CONC = _concrete("ami_tun_conc")
SEG = _concrete("ami_tun_seg", cull=True)
LIGHT = _plain("ami_tun_light", (0.70, 0.70, 0.68))
DARK = _plain("ami_tun_dark", (0.22, 0.22, 0.21))
JOINT = _plain("ami_tun_joint", (0.22, 0.22, 0.21), cull=True)


def _merge(pieces):
    verts, faces = [], []
    for v, f in pieces:
        n = len(verts)
        verts += v
        faces += [tuple(i + n for i in face) for face in f]
    return (verts, faces) if faces else None


def _lengths(path):
    return [(path[i + 1] - path[i]).length for i in range(len(path) - 1)]


def _point(path, d):
    acc = 0.0
    lens = _lengths(path)
    for i, L in enumerate(lens):
        if acc + L >= d or i == len(lens) - 1:
            return path[i].lerp(path[i + 1], (d - acc) / L if L else 0.0)
        acc += L


def _in_tile(path):
    """経路のうちタイルの中にある区間（始点からの距離の組）"""
    total, half = sum(_lengths(path)), core.TILE / 2 + 1e-3
    inside = [d for d in (min(total, i * 0.05) for i in range(int(total / 0.05) + 2))
              if max(abs(_point(path, d).x), abs(_point(path, d).y)) <= half]
    return (inside[0], inside[-1]) if inside else (0.0, total)


def _marks(path, pitch):
    """タイルの中の区間を pitch に近い間隔で割り、(区切りの始点の距離の並び, 間隔)。タイルの外へも同じ間隔で続ける"""
    a, b = _in_tile(path)
    n = max(1, round((b - a) / pitch))
    step = (b - a) / n
    first = a - math.ceil(a / step) * step
    total = sum(_lengths(path))
    out, d = [], first
    while d < total - 1e-3:
        out.append(d)
        d += step
    return out, step


def _piece(path, a, b):
    """経路の a〜b の区間（途中の頂点を含む折れ線）"""
    total = sum(_lengths(path))
    a, b = max(0.0, a), min(total, b)
    if b - a < 1e-3:
        return None
    pts, acc = [_point(path, a)], 0.0
    for i, L in enumerate(_lengths(path)):
        acc += L
        if a + 1e-3 < acc < b - 1e-3:
            pts.append(path[i + 1])
    pts.append(_point(path, b))
    return pts


def _bent(shape, ext):
    """L 字のカーブ（MiterPath の 3 点）では、柱やセグメントを経路の道のりに沿って置くと、角で反対側の車道にはみ出す。
    2 本の直線に分けて作り、角の二等分線で留め継ぎにする（線より先の頂点は線の上へ寄せ、丸ごと先の面の集まりは捨てる）。
    ext は角の外側を閉じるために直線を角の先へ延ばす長さ"""
    def bent(path, k):
        if not isinstance(path, core.MiterPath) or len(path) != 3:
            return shape(path, k)
        a, c, b = path
        d0, d1 = (c - a).normalized(), (b - c).normalized()
        pieces = []
        for leg, d, toward, sign in (([a, c + d0 * ext], d0, d1, 1), ([c - d1 * ext, b], d1, -d0, -1)):
            made = shape(leg, k)
            if not made:
                continue
            verts, faces = made
            out, past = [], []
            for v in verts:
                v = core.Vector(v)
                flat = v.to_2d() - c.to_2d()
                over = sign * flat.dot(d.to_2d()) + flat.dot(toward.to_2d())
                past.append(over > 1e-4)
                if over > 1e-4:
                    v = v - d.to_3d() * (sign * over)
                out.append(v)
            faces = [f for f in faces if not all(past[i] for i in f)]
            pieces.append((out, faces))
        return _merge(pieces)
    return bent


def _far(shape, s):
    """奥を向く壁だけを作る（内壁は奥の絵しか使わない）。カメラは南東（+x, -y）にある。s の側の壁の向きは s*(t.y, -t.x) なので、
    s*(t.x+t.y) が正なら手前。壁の版の選び方（select_walls）は物ごとに奥か手前かを決めるので、手前の壁も作ると、分岐・十字では
    通り道で削った手前の切れ端が、カーブでは手前の脚が、奥の絵に入った（角の細い縦の線・路面を隠す壁）"""
    def far(path, k):
        v = [s * ((b - a).normalized().x + (b - a).normalized().y) for a, b in zip(path, path[1:])]
        if min(v) > 1e-3:
            return None
        if max(v) <= 1e-3:
            return shape(path, k)
        if isinstance(path, core.MiterPath):  # L 字: 手前の脚の頂点を角の二等分線へ寄せ、丸ごと先の面を捨てる
            made = shape(path, k)
            if not made:
                return made
            a, c, b = path
            keep, other = (a, b) if v[0] < 0 else (b, a)
            d = (other - c).normalized()      # 手前の脚の向き
            toward = (keep - c).normalized()  # 残す脚の向き
            out, past = [], []
            for p in made[0]:
                p = core.Vector(p)
                flat = p.to_2d() - c.to_2d()
                over = flat.dot(d.to_2d()) - flat.dot(toward.to_2d())
                past.append(over > 1e-4)
                if over > 1e-4:
                    p = p - d.to_3d() * over
                out.append(p)
            faces = [f for f in made[1] if not all(past[i] for i in f)]
            return (out, faces) if faces else None
        idx = [i for i, x in enumerate(v) if x <= 1e-3]
        return shape(path[idx[0]:idx[-1] + 2], k)
    return far


def _strip(s, u, o0, o1, z0, z1):
    """経路に沿う角材。内側の面 u から o0〜o1（外向きが正）、高さ z0〜z1"""
    def shape(path, k):
        u0, u1 = s * (u + o0) * k, s * (u + o1) * k
        return core.sweep(path, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)][::s])
    return _far(shape, s)


def _posts(s, u, z0, z1, depth=0.35, half_len=0.28):
    def shape(path, k):
        marks, step = _marks(path, POST_PITCH)
        total = sum(_lengths(path))
        pieces = []
        for m in marks:
            c = m + step / 2
            if not half_len <= c <= total - half_len:
                continue
            p = _point(path, c)
            d = _point(path, c + 0.05) - _point(path, c - 0.05)
            d = d.normalized()
            n = core.Vector((d.y, -d.x)).to_3d() * (s * (u - depth / 2) * k)
            pieces.append(core.box(p.x + n.x, p.y + n.y, (z0 + z1) / 2, half_len * 2, depth, z1 - z0,
                                   rot=math.atan2(d.y, d.x)))
        return _merge(pieces)
    return _far(_bent(shape, u + 0.5), s)


def _surface(path, profile, s):
    """開いた断面の線 profile=[(経路からの距離, 高さ)] を経路に沿って押し出した面。面の表は経路の上の軸（内側）を向く"""
    rings = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        n = core.Vector((t.y, -t.x)).to_3d()
        base = core.Vector((p.x, p.y, 0))
        rings.append([base + n * (s * u) + core.Vector((0, 0, z)) for u, z in profile])
    k = len(profile)
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(len(rings) - 1):
        axis = (core.Vector((path[i].x, path[i].y, 1.5)) + core.Vector((path[i + 1].x, path[i + 1].y, 1.5))) / 2
        for j in range(k - 1):
            f = [i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j]
            a, b, c = verts[f[0]], verts[f[1]], verts[f[2]]
            if (b - a).cross(c - a).dot(axis - a) < 0:
                f.reverse()
            faces.append(tuple(f))
    return verts, faces


def _arc(u, zc, k, grow, a1):
    """シールドの断面の弧: 中心（経路の上、高さ zc）の弧を、床から角度 a1 まで。横だけ倍率 k（斜めでも高さは直線と同じ）"""
    radius = math.hypot(u, zc)
    a0 = -math.atan2(zc, u)
    pts = []
    for i in range(25):
        a = a0 + (a1 - a0) * i / 24
        pts.append(((radius + grow) * math.cos(a) * k, zc + (radius + grow) * math.sin(a)))
    return pts


def _segments(s, u, zc):
    """上まで覆う輪: 内側の面だけの開いた面を、継ぎ目をあけて区間に分ける"""
    def shape(path, k):
        marks, step = _marks(path, SEG_PITCH)
        profile = _arc(u, zc, k, 0.0, math.pi / 2)
        pieces = [_surface(p, profile, s) for p in
                  (_piece(path, m + SEG_GAP / 2, m + step - SEG_GAP / 2) for m in marks) if p]
        return _merge(pieces)
    return _far(_bent(shape, u + 0.5), s)


def _backing(s, u, zc):
    """セグメントの継ぎ目にのぞく暗い下地"""
    def shape(path, k):
        return _surface(path, _arc(u, zc, k, 0.06, math.pi / 2), s)
    return _far(_bent(shape, u + 0.5), s)


def _seen(shape):
    """分岐・十字の版: 北東〜南西の斜めの経路は作らない。壁も縁石も真横を向き、角に細い縦の線だけが残る"""
    def seen(path, k):
        d = path[-1] - path[0]
        if len(path) == 2 and abs(d.x + d.y) < 1e-3:
            return None
        return shape(path, k)
    return seen


def _shell(s, u, zc, g0, g1, gap):
    """分岐・十字の版: 隣のタイルの輪と同じ弧を、厚み（弧の外へ g0〜g1）のある閉じた形にする（開いた面は分岐の口の削りが壊れた）。
    真上に立てると、角に残る短い壁が、内へ丸まる隣の輪より上へ突き出た。弧は CHAMBER_ANGLE で止める（それより上は、隣の輪も
    内側の面が裏になって見えない。上まで作ると外側の面が屋根に見え、分岐の枝にもかかる）。gap があれば区間に分ける"""
    def shape(path, k):
        inner = _arc(u, zc, k, g0, CHAMBER_ANGLE)
        outer = _arc(u, zc, k, g1, CHAMBER_ANGLE)
        profile = [(s * x, z) for x, z in inner + outer[::-1]]
        if not gap:
            return core.sweep(path, profile[::s])
        marks, step = _marks(path, SEG_PITCH)
        return _merge([core.sweep(p, profile[::s]) for p in
                       (_piece(path, m + gap / 2, m + step - gap / 2) for m in marks) if p])
    return _seen(_far(shape, s))


def _part(name, width, mat, shape, corridor, **kw):
    # 道路は分岐の口で、後の経路の部品をタイルの端まで削る（thick は削る幅だけに使う）。内側の面がタイルの端に近く、枝に残るのは
    # 端の細い切れ端だけで、T字の手前の角にも縦線で出た。線路は枝に長い壁が残るので、部品の厚みのまま
    thick = max(THICK, core.TILE / 2 - corridor) if width == "lane" else THICK
    return core.Part(name, "bed", width, mat, R.to_edge_shape(shape), "tunwall", tall=True, corridor=corridor,
                     thick=thick, corridor_top=CORRIDOR_TOP, **kw)


def seen_part(name, width, material, shape, corridor):
    """分岐・十字では _seen の経路だけを作る部品"""
    return _part(name, width, material, shape, corridor,
                 junction=_part(name, width, material, _seen(shape), corridor))


def parts(kind, road):
    """内壁の部品の組。名前 wallL・wallR は壁の本体（架線の梁を壁の外で止める削りが、この名前で側を決める）。
    ほかの部品は tun_<L|R>_…。corridor は部品の内側の端（分岐の口で、重なる経路の同じ部品を削り合わないように）"""
    u = U_ROAD if road else U_RAIL
    width = "lane" if road else "bed"
    out = []
    for side, s in (("L", -1), ("R", 1)):
        if kind == "box":
            h = BOX_H_ROAD if road else BOX_H_RAIL
            out += [
                seen_part(f"wall{side}", width, CONC, _strip(s, u, 0.0, 0.30, 0.0, h), u),
                seen_part(f"tun_{side}_kerb", width, LIGHT, _strip(s, u, -0.25, 0.0, 0.0, 0.35), u - 0.25),
                seen_part(f"tun_{side}_cap", width, DARK, _strip(s, u, -0.02, THICK, h, h + 0.22), u - 0.02),
                seen_part(f"tun_{side}_beam", width, LIGHT, _strip(s, u, -0.45, 0.0, h - 0.5, h), u - 0.45),
                seen_part(f"tun_{side}_posts", width, LIGHT, _posts(s, u, 0.35, h - 0.45), u - 0.35),
            ]
        else:
            zc = SHIELD_ZC_ROAD if road else SHIELD_ZC_RAIL
            out += [
                _part(f"wall{side}", width, SEG, _segments(s, u, zc), 0.0,
                      junction=_part(f"wall{side}", width, CONC, _shell(s, u, zc, 0.0, 0.08, SEG_GAP), u)),
                _part(f"tun_{side}_joint", width, JOINT, _backing(s, u, zc), 0.0,
                      junction=_part(f"tun_{side}_joint", width, JOINT, _shell(s, u, zc, 0.09, 0.2, 0.0), u)),
            ]
            out.append(seen_part(f"tun_{side}_kerb", width, LIGHT, _strip(s, u, -0.30, 0.0, 0.0, 0.3), u - 0.30))
    return tuple(out)


def register(catalog, profile_of):
    """描き分けを TRACK_PROFILES・ROAD_PROFILES に登録する。profile_of は線路の名前 → 描き分けの名前。
    線路は壁の way-object と同じ軌道（基盤の back の版。架線つきはその架線つきの版）を写し、道路は WALL_ROAD の back の壁を写す"""
    for kind in catalog.TUNNEL_WALL_KINDS:
        for track, old in ((catalog.WALL_TRACK, False), (catalog.WALL_TRACK_OLD, True)):
            base = profile_of(track.base("back"))
            for cat in (False, True):
                name = catalog.tunnel_wall_rail(kind, old, cat)
                src = R.TRACK_PROFILES[base + ("_catenary" if cat else "")]
                groups = ("body", "tunwall") + (("catenary", "catenary_support") if cat else ())
                prof = dict(src, sheet=f"{name}_way", wall_sheet=name, wall_only=True, snow=False, walls="back",
                            groups=groups, parts=parts(kind, False), rise=R.CAT_RISE)
                # 壁の版の差し替え（地上の壁の wallL・wallR・endw）は名前で当たるので外す（内壁の wallL・wallR まで差し替わる）
                prof["replace"] = {n: p for n, p in src.get("replace", {}).items() if n not in ("wallL", "wallR", "endw")}
                prof.pop("skin", None)
                prof.pop("mat_skin", None)
                R.TRACK_PROFILES[name] = prof
        src = R.ROAD_PROFILES["wall_road_back"]
        groups = tuple(g for g in src["groups"] if g != "wall") + ("tunwall",)
        for shape in (None, "arc", "ell"):  # カーブの形（無しは斜め。幹線道路・高速道路）
            name = catalog.tunnel_wall_road(kind, shape)
            R.ROAD_PROFILES[name] = dict(src, sheet=f"{name}_way", prefix=f"{name}_", wall_sheet=name, groups=groups,
                                         parts=parts(kind, True), rise=R.CAT_RISE, curve=shape)
