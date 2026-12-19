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

# parts の opt（精細化のラウンド #933 の口。blender/refine/round_tunnelwall.py が渡す）。既定は今の本番の値で、opt を渡さなければ絵は変わらない。
#   *_skin: 材質の作り方の辞書（_skin。None は上の CONC・SEG・LIGHT・DARK・JOINT）。wall は壁の本体（開削の壁、シールドの輪と分岐の殻）、
#     light は縁石・梁・柱、cap は開削の笠木、joint はシールドの継ぎ目の下地
#   post_pitch・post_half・post_depth: 開削の柱の間隔・長さの半分・奥行き。beam: 梁を作るか。beam_out・beam_h: 梁の出・高さ
#   seg_gap: シールドの輪の継ぎ目の隙間（直線の輪と分岐の殻の両方）。seg_split: 輪を周の向きに分ける数（0 は分けない。直線の輪だけ）。
#     seg_split_gap: 周の向きの継ぎ目の隙間（弧の長さ）
#   lamp: 照明の列の辞書（_lamps。None は作らない）
OPT_DEFAULT = dict(wall_skin=None, light_skin=None, cap_skin=None, joint_skin=None,
                   post_pitch=POST_PITCH, post_half=0.28, post_depth=0.35, beam=True, beam_out=0.45, beam_h=0.5,
                   seg_gap=SEG_GAP, seg_split=0, seg_split_gap=0.12, lamp=None)


def _skin(spec, cull=False):
    """opt の材質の辞書 → 材質を作る関数。kind は tiled（R.tiled_concrete_material）・noisy（R.noisy_material。rgb を中心に ±amp）・
    plain（R.material）。emit を渡すと、どの kind でも rgb の色で光らせる（暗い所での底上げ）。名前は辞書から作り、本番の材質と分ける"""
    kw = dict(spec)
    kind, rgb, emit = kw.pop("kind"), tuple(kw.pop("rgb")), kw.pop("emit", 0.0)
    name = "ami_tun_r_" + format(abs(hash(repr(sorted(spec.items())) + str(cull))) % 10 ** 10, "010d")

    def make():
        if kind == "tiled":
            m = R.tiled_concrete_material(name, rgb, **kw)
        elif kind == "noisy":
            rest = {k: v for k, v in kw.items() if k != "amp"}
            m = R.noisy_material(name, tuple(x * (1 - kw["amp"]) for x in rgb), tuple(min(1.0, x * (1 + kw["amp"])) for x in rgb), **rest)
        else:
            m = R.material(name, rgb, **kw)
        if emit:
            bsdf = m.node_tree.nodes["Principled BSDF"]
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
            bsdf.inputs["Emission Strength"].default_value = emit
        m.use_backface_culling = cull
        return m
    return make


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


def _posts(s, u, z0, z1, depth=0.35, half_len=0.28, pitch=None, inset=0.0):
    """開削の柱（区間の中ほどに 1 本ずつ）。pitch は間隔（None は POST_PITCH）、inset は内側の面から内へずらす量（柱に付ける照明）"""
    def shape(path, k):
        marks, step = _marks(path, POST_PITCH if pitch is None else pitch)
        total = sum(_lengths(path))
        pieces = []
        for m in marks:
            c = m + step / 2
            if not half_len <= c <= total - half_len:
                continue
            p = _point(path, c)
            d = _point(path, c + 0.05) - _point(path, c - 0.05)
            d = d.normalized()
            n = core.Vector((d.y, -d.x)).to_3d() * (s * (u - inset - depth / 2) * k)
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


def _arc(u, zc, k, grow, a1, a0=None, n=25):
    """シールドの断面の弧: 中心（経路の上、高さ zc）の弧を、床（a0 を渡せばその角度）から角度 a1 まで。横だけ倍率 k（斜めでも高さは直線と同じ）"""
    radius = math.hypot(u, zc)
    if a0 is None:
        a0 = -math.atan2(zc, u)
    pts = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / (n - 1)
        pts.append(((radius + grow) * math.cos(a) * k, zc + (radius + grow) * math.sin(a)))
    return pts


def _segments(s, u, zc, gap=None, split=0, split_gap=0.12):
    """上まで覆う輪: 内側の面だけの開いた面を、継ぎ目をあけて区間に分ける。gap は継ぎ目の隙間（None は SEG_GAP）。
    split が 1 より大きければ、弧を周の向きにも split 個に分け、弧の長さ split_gap の隙間をあける（下地がのぞく）"""
    gap = SEG_GAP if gap is None else gap

    def shape(path, k):
        marks, step = _marks(path, SEG_PITCH)
        if split > 1:
            a0, radius = -math.atan2(zc, u), math.hypot(u, zc)
            da, ga = (math.pi / 2 - a0) / split, split_gap / radius
            profiles = [_arc(u, zc, k, 0.0, a0 + da * (i + 1) - (ga / 2 if i < split - 1 else 0.0),
                             a0 + da * i + (ga / 2 if i else 0.0), n=9) for i in range(split)]
        else:
            profiles = [_arc(u, zc, k, 0.0, math.pi / 2)]
        pieces = [_surface(p, profile, s) for p in
                  (_piece(path, m + gap / 2, m + step - gap / 2) for m in marks) if p for profile in profiles]
        return _merge(pieces)
    return _far(_bent(shape, u + 0.5), s)


def _lamp_band(s, u, zc, a0, a1, inset):
    """シールドの弧の上の帯（照明の帯）: 角度 a0〜a1 の弧を、内側の面から inset だけ内に出した開いた面"""
    def shape(path, k):
        return _surface(path, _arc(u, zc, k, -inset, a1, a0, n=4), s)
    return _far(_bent(shape, u + 0.5), s)


def _lamp_spots(s, u, zc, ang, pitch, half_len, size, inset):
    """シールドの弧の上の灯具: 角度 ang の位置に、pitch おき（区間の中ほど）に小さな箱（経路の向きに half_len*2、断面 size 四方）"""
    def shape(path, k):
        marks, step = _marks(path, pitch)
        total = sum(_lengths(path))
        radius = math.hypot(u, zc) - inset - size / 2
        x, z = radius * math.cos(ang), zc + radius * math.sin(ang)
        pieces = []
        for m in marks:
            c = m + step / 2
            if not half_len <= c <= total - half_len:
                continue
            p = _point(path, c)
            d = (_point(path, c + 0.05) - _point(path, c - 0.05)).normalized()
            n = core.Vector((d.y, -d.x)).to_3d() * (s * x * k)
            pieces.append(core.box(p.x + n.x, p.y + n.y, z, half_len * 2, size, size, rot=math.atan2(d.y, d.x)))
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


def parts(kind, road, opt=None):
    """内壁の部品の組。名前 wallL・wallR は壁の本体（架線の梁を壁の外で止める削りが、この名前で側を決める）。
    ほかの部品は tun_<L|R>_…。corridor は部品の内側の端（分岐の口で、重なる経路の同じ部品を削り合わないように）。
    opt は精細化のラウンドの差分（OPT_DEFAULT のキー。渡さなければ今の本番の部品）"""
    bad = set(opt or {}) - set(OPT_DEFAULT)
    assert not bad, f"tunnel_walls.parts の知らない opt: {sorted(bad)}"
    o = dict(OPT_DEFAULT, **(opt or {}))
    conc, seg = (CONC, SEG) if o["wall_skin"] is None else (_skin(o["wall_skin"]), _skin(o["wall_skin"], cull=True))
    light = LIGHT if o["light_skin"] is None else _skin(o["light_skin"])
    dark = DARK if o["cap_skin"] is None else _skin(o["cap_skin"])
    joint = JOINT if o["joint_skin"] is None else _skin(o["joint_skin"], cull=True)
    lamp = o["lamp"]
    u = U_ROAD if road else U_RAIL
    width = "lane" if road else "bed"
    out = []
    for side, s in (("L", -1), ("R", 1)):
        if kind == "box":
            h = BOX_H_ROAD if road else BOX_H_RAIL
            pd, bo, bh = o["post_depth"], o["beam_out"], o["beam_h"]
            out += [
                seen_part(f"wall{side}", width, conc, _strip(s, u, 0.0, 0.30, 0.0, h), u),
                seen_part(f"tun_{side}_kerb", width, light, _strip(s, u, -0.25, 0.0, 0.0, 0.35), u - 0.25),
                seen_part(f"tun_{side}_cap", width, dark, _strip(s, u, -0.02, THICK, h, h + 0.22), u - 0.02),
            ]
            if o["beam"]:
                out.append(seen_part(f"tun_{side}_beam", width, light, _strip(s, u, -bo, 0.0, h - bh, h), u - bo))
            out.append(seen_part(f"tun_{side}_posts", width, light,
                                 _posts(s, u, 0.35, h - (bh - 0.05 if o["beam"] else 0.0), depth=pd, half_len=o["post_half"],
                                        pitch=o["post_pitch"]), u - pd))
            if lamp:
                lm = _skin(lamp["skin"])
                z, sz = lamp["z"] * h, lamp["size"]
                if lamp["kind"] == "strip":  # 柱の前を通る連続の帯
                    inset = pd + 0.02
                    out.append(seen_part(f"tun_{side}_lamp", width, lm, _strip(s, u, -inset - sz, -inset, z, z + sz), u - inset - sz))
                else:  # 柱の内側の面に付ける灯具
                    out.append(seen_part(f"tun_{side}_lamp", width, lm,
                                         _posts(s, u, z, z + sz, depth=sz, half_len=lamp["half_len"], pitch=lamp["pitch"], inset=pd),
                                         u - pd - sz))
        else:
            zc = SHIELD_ZC_ROAD if road else SHIELD_ZC_RAIL
            gap = o["seg_gap"]
            out += [
                _part(f"wall{side}", width, seg, _segments(s, u, zc, gap, o["seg_split"], o["seg_split_gap"]), 0.0,
                      junction=_part(f"wall{side}", width, conc, _shell(s, u, zc, 0.0, 0.08, gap), u)),
                _part(f"tun_{side}_joint", width, joint, _backing(s, u, zc), 0.0,
                      junction=_part(f"tun_{side}_joint", width, joint, _shell(s, u, zc, 0.09, 0.2, 0.0), u)),
            ]
            out.append(seen_part(f"tun_{side}_kerb", width, light, _strip(s, u, -0.30, 0.0, 0.0, 0.3), u - 0.30))
            if lamp:
                lm = _skin(lamp["skin"])
                ang = math.radians(lamp["angle"])
                if lamp["kind"] == "strip":
                    span = lamp["size"] / math.hypot(u, zc)
                    shape = _lamp_band(s, u, zc, ang, ang + span, 0.03)
                else:
                    shape = _lamp_spots(s, u, zc, ang, lamp["pitch"], lamp["half_len"], lamp["size"], 0.02)
                # 分岐・十字の版は殻の形が違う（弧を 50 度で止める）ので、照明は作らない
                out.append(_part(f"tun_{side}_lamp", width, lm, shape, 0.0, junction=_part(f"tun_{side}_lamp", width, lm, lambda p, k: None, u)))
    return tuple(out)


def register(catalog, profile_of, opt=None):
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
                            groups=groups, parts=parts(kind, False, opt), rise=R.CAT_RISE)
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
                                         parts=parts(kind, True, opt), rise=R.CAT_RISE, curve=shape)
