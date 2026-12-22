"""路面電車の低床ホーム（building の stop、waytype=tram_track。AMI の ami_tram_platform*。#1092。見本）のシート。

配置（layout）・シートの並び・表面の描き方は在来線のホーム（rail_platform.py）と同じで、寸法（TRAM_PLATFORM_SPECS）だけを変える。
違いは 2 つ:
  - タイルの中心の位置は ROAD_CY（路面軌道は道路と同じ高さに描く。在来線のホームの GROUND_CY より 1px 下）
  - 曲線の物（…_curve）は、配置 16〜47 を直角カーブの弧に沿わせる。本体は直角カーブと斜めを同じ配置にするので、別の建物にして使い分ける

曲線の形（回す前）: 線路の中心は、タイルの角を中心にした半径 TILE / 2 の弧（sheetlib.py の arc_ne・arc_sw と同じ）。
    ne（ビット 0 = 0。北と東の辺を結ぶ。中心は北東の角）: 右岸は弧の内側（半径 5 - u）
    sw（ビット 0 = 1。西と南の辺を結ぶ。中心は南西の角）: 右岸は弧の外側（半径 5 + u）
u は直線と同じ線路の中心からの距離なので、縁・黄色の線・外の縁は、タイルの辺で直線のホームと同じ点を同じ向きで通る。
弧に沿う位置は k（0 = 上の端の辺、1 = 下の端の辺）で表す。端の切り口とスロープは、線路の側の縁に沿って測った長さで置く。
車両は弧でなく 2 辺の中点を結ぶ弦を走る（本体の simvehicle.cc の get_screen_offset）ので、弧の中ほどで内側のホームにかぶり、外側のホームから離れる。
"""
import math

from mathutils import Vector

from . import rail_platform as _rp
from .cells import ROAD_CY
from .core import H, TILE, brick_material, material, mesh_object


def _spec(u0, z_px):
    # slope_drop 0: 外の縁がタイルの辺に無いので、底を下げる点と下げない点が 1 本の辺に混じり、二段の坂の下の辺に 1px の段が出た
    # diag_cull: 斜めのつながる端で、躯体の内側の面が箱の六角形（checks/check_depot.py）の外へ 1px 出た
    return _rp.PlatformSpec(u0=u0, u1=3.25, z=z_px * H / 16, line_u0=u0 + 0.30, line_u1=u0 + 0.58, ramp_l=1.2, joint_d=0.02,
                            slope_drop=0.0, diag_cull=True, center_y=ROAD_CY)


# 外の縁 3.25 は、AMI の道路の路側の白線（中心 3.37・幅 0.15）のすぐ内（2 案とも同じ）
TRAM_PLATFORM_SPECS = {
    "a": _spec(0.85, 3),   # 車体（半幅 約 0.61。広い物で 0.77）に寄せ、床の縁の帯（0.87〜1.05）を隠す。高さは低床車の扉の下端
    "b": _spec(1.0, 4),    # 床の縁（TRAM_BED_U = 1.05）のすぐ内（在来線のホームと同じ）。縁の帯が見える。高さは低床車と旧型車の間。
                           # 1.05 では、床の縁との境に地面が 1px おきに透けた
}

_STEP = 1.5   # 弧を刻む角度（度）


class _Arc:
    def __init__(self, base, connected):
        self.inner = base % 2 == 0
        self.c = TILE / 2 if self.inner else -TILE / 2
        self.a0, self.a1 = (180.0, 270.0) if self.inner else (90.0, 0.0)
        self.connected = connected

    def radius(self, u):
        return TILE / 2 - u if self.inner else TILE / 2 + u

    def point(self, u, k):
        """線路の中心から u、位置 k の点。k が 0〜1 の外は、辺から外へまっすぐ SEAM_EXT だけ延ばした端"""
        kc = min(1.0, max(0.0, k))
        a = math.radians(self.a0 + (self.a1 - self.a0) * kc)
        r = self.radius(u)
        x, y = self.c + r * math.cos(a), self.c + r * math.sin(a)
        if k != kc:
            s = _rp.SEAM_EXT * (1 if k > 1 else -1) * (1 if self.a1 > self.a0 else -1)
            x, y = x - math.sin(a) * s, y + math.cos(a) * s
        return x, y

    def stations(self, k0, k1):
        """k0〜k1 を刻んだ位置。つながる端（k0 = 0・k1 = 1）は辺の外の点を足す"""
        n = max(1, math.ceil((k1 - k0) * 90 / _STEP))
        ks = [k0 + (k1 - k0) * i / n for i in range(n + 1)]
        if k0 <= 0 and self.connected["minus"]:
            ks.insert(0, -1.0)
        if k1 >= 1 and self.connected["plus"]:
            ks.append(2.0)
        return ks

    def strip(self, u0, u1, k0, k1, top, bottom):
        """u0〜u1・k0〜k1 の帯の立体 (頂点, 面, 頂点ごとの (u, k))。top(k)・bottom(k) は高さ。つながる端の面は作らない"""
        ks = self.stations(k0, k1)
        verts, faces, tags = [], [], []
        for k in ks:
            kc = min(1.0, max(0.0, k))
            for u, z in ((u0, bottom(kc)), (u1, bottom(kc)), (u1, top(kc)), (u0, top(kc))):
                verts.append(Vector((*self.point(u, k), z)))
                tags.append((u, k))
        for i in range(len(ks) - 1):
            a, b = 4 * i, 4 * (i + 1)
            faces += [(a + j, a + (j + 1) % 4, b + (j + 1) % 4, b + j) for j in range(4)]
        if ks[0] >= 0:
            faces.append((3, 2, 1, 0))
        if ks[-1] <= 1:
            e = 4 * (len(ks) - 1)
            faces.append((e, e + 1, e + 2, e + 3))
        # 面の表を外へそろえる（裏面を描かない材質のため）: 上面の帯（j = 2）の向きで見る
        p, q, r = (verts[i] for i in faces[2][:3])
        if (q - p).cross(r - p).z < 0:
            faces = [f[::-1] for f in faces]
        return verts, faces, tags


def _merge(parts):
    verts, faces, tags = [], [], []
    for v, f, t in parts:
        n = len(verts)
        verts += v
        faces += [tuple(i + n for i in face) for face in f]
        tags += t
    return verts, faces, tags


def _arc_deck_material(snow, detail):
    """上面の材質。ブロック目地は、弧に沿う座標（UV）で敷く（直線のホームは物の座標）"""
    spec = detail.get("deck_mat")
    if snow or not spec or spec[0] != "brick":
        return _rp._deck_material(snow)
    m = brick_material("tram_platform_deck_arc", spec[1], spec[2], spec[3])
    nt = m.node_tree
    tc = next(n for n in nt.nodes if n.type == "TEX_COORD")
    br = next(n for n in nt.nodes if n.type == "TEX_BRICK")
    nt.links.new(tc.outputs["UV"], br.inputs["Vector"])
    return m


def _build_arc(base, snow, spec):
    """曲線のホームの [物]（回す前。base は 16〜23）"""
    D = _rp.DETAIL
    open_minus, open_plus = bool(base & 2), bool(base & 4)
    arc = _Arc(base, {"minus": not open_minus, "plus": not open_plus})
    length = arc.radius(spec.u0) * math.pi / 2          # 線路の側の縁の長さ
    end, ramp = _rp.END_IN / length, spec.ramp_l / length
    b0 = end + ramp if open_minus else 0.0
    b1 = 1 - end - ramp if open_plus else 1.0
    skin = _rp.PLAT_SKIN_T
    zero = lambda k: 0.0
    const = lambda z: lambda k: z

    slab = [arc.strip(spec.u0, spec.u1, b0, b1, const(spec.z - skin), zero)]
    deck = [arc.strip(spec.u0, spec.u1, b0, b1, const(spec.z), const(spec.z - skin))]
    ribs, joints = [], []
    for is_open, k_low, k_high in ((open_minus, end, b0), (open_plus, 1 - end, b1)):
        if not is_open:
            continue
        frac = lambda k, lo=k_low, hi=k_high: min(1.0, max(0.0, (k - lo) / (hi - lo)))
        top = lambda k, f=frac: spec.z * f(k)
        under = lambda k, f=frac: (spec.z - skin) * f(k)
        lo, hi = sorted((k_low, k_high))
        slab.append(arc.strip(spec.u0, spec.u1, lo, hi, under, zero))
        cuts = []
        if not snow and "ramp_ribs" in D:
            pitch, width, _ = D["ramp_ribs"]
            n = max(1, int(spec.ramp_l / pitch))
            cuts = [(lo + ((i + 0.5) * spec.ramp_l / n - width / 2) / length, lo + ((i + 0.5) * spec.ramp_l / n + width / 2) / length) for i in range(n)]
        cur = lo
        for a, b in cuts:
            deck.append(arc.strip(spec.u0, spec.u1, cur, a, top, under))
            ribs.append(arc.strip(spec.u0, spec.u1, a, b, top, under))
            cur = b
        deck.append(arc.strip(spec.u0, spec.u1, cur, hi, top, under))
    if "face_joints" in D:   # 縁の面の縦の継ぎ目（直線と同じ間隔。辺の上に半分ずつ来るので、隣の直線の継ぎ目とそろう）
        pitch, width, _ = D["face_joints"]
        for edge, ua, ub in ((spec.u0, spec.u0 - 0.0008, spec.u0 + spec.joint_d), (spec.u1, spec.u1 - spec.joint_d, spec.u1 + 0.0008)):
            span = arc.radius(edge) * math.pi / 2
            n = max(1, round(span / pitch))
            for i in range(n + 1):
                a, b = max(b0, i / n - width / 2 / span), min(b1, i / n + width / 2 / span)
                if b - a > 1e-6:
                    joints.append(arc.strip(ua, ub, a, b, const(spec.z - skin - 0.02), const(0.15)))
    line = [arc.strip(spec.line_u0, spec.line_u1, b0, b1, const(spec.z + _rp.LINE_T), const(spec.z - 0.02))]

    slab_m, deck_m = _rp._mat(_rp._M_SLAB), _arc_deck_material(snow, D)
    for m in (slab_m, deck_m):
        m.use_backface_culling = True    # つながる端が開いているので、直線のホームと同じく裏面を描かない（#1085）
    out = []

    def add(name, parts, mat):
        if not parts:
            return None
        v, f, tags = _merge(parts)
        ob = mesh_object(name, v, f, mat)
        out.append(ob)
        return ob, tags
    add("platform_slab", slab, slab_m)
    ob, tags = add("platform_deck", deck, deck_m)
    # 目地の座標: 直線のホームの物の座標（x = -u、y = 線路に沿う位置。端の辺が ±5）に合わせる。長さは 2 段（Brick の 1 周期）の倍数に丸めて、両端の位相をそろえる
    period = 0.5 / D["deck_mat"][3] if D.get("deck_mat", ("",))[0] == "brick" else 1.0
    mid = arc.radius((spec.u0 + spec.u1) / 2) * math.pi / 2
    span = max(1, round(mid / period)) * period
    uv = ob.data.uv_layers.new(name="arc")
    for loop in ob.data.loops:
        u, k = tags[loop.vertex_index]
        kc = min(1.0, max(0.0, k))
        ext = 0.0 if k == kc else math.copysign(_rp.SEAM_EXT, k)
        uv.data[loop.index].uv = (-u, -TILE / 2 + kc * span + ext)
    add("platform_line", line, _rp._mat(_rp._M_LINE))
    if joints:
        rgb = D["face_joints"][2]
        add("platform_facejoint", joints, material(_rp._rgb_name("platform_fj", rgb), rgb, rough=0.9))
    if ribs:
        rgb = D["ramp_ribs"][2]
        add("platform_marks", ribs, material(_rp._rgb_name("platform_marks", rgb), rgb, rough=0.9))
    return out


def tram_platform_sheet(sheet, work, plan, curve):
    """路面電車のホームのシート。plan は TRAM_PLATFORM_SPECS の鍵、curve が真なら配置 16〜47 を弧に沿わせる"""
    _rp.platform_sheet(sheet, work, TRAM_PLATFORM_SPECS[plan], _build_arc if curve else None)
