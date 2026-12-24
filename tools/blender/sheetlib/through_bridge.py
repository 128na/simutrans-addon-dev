"""下路トラスの橋（#1329）: 線路の両脇に立つ主構の形と、奥・手前の 2 枚の層。共通の描画の道具 sheetlib の一部。

台は bridge_parts の bridge_dress のまま使い、平らな升の床はまくらぎと桁が見える床に替えて、外側に主構を足す。
入口は truss_bridge_sheet（橋のシート）と strip_supports（橋の中間に敷く、壁も柱も無い架線）。
- 奥の主構は back の絵（床・車両の向こう）、手前の主構と上の横材は front の絵（車両・架線の手前）に描く。
  本体は front を、車両 → way-object → 橋の順に描く（dataobj/objlist.cc の display_obj_fg は並びの後ろから）
- シートは、track_sheet が書く橋のシート（夏 4 行・雪 4 行）の下に、同じ並びの front の 8 行を足した 16 行
- 中間の升は 1 枚の絵のくり返しなので、形は 1 升で閉じる。支点（下の格点）は升の中心に置く（橋脚は 4 升おきで、下に橋脚の無い升もある）
- 端の升は、支点（端柱の足元・桁の端）を、坂の面が桁の下端に届く所まで寄せ、地面から立つ台で受ける。
  桁の来る側の升の境に、線路の壁の終わりを受けるコンクリートの親柱を立てる（壁は way-object で、橋の中間には敷かない）
座標は bridge_parts と同じ（s は橋に沿う向き、u は横、z は床の上面から。1 単位 = 画面の横 6.4px・縦の高さ 7.84px）。
"""
from dataclasses import dataclass

import bpy
import numpy as np

from . import cells as K
from . import concrete_parts as C
from .bridge_parts import Girder, _Frame, bridge_dress
from .core import CELL, H, LAYOUT, SNOW_SKIN, THIN_ALPHA, TILE, TRANSPARENT, TRACK_PROFILES, Vector, datum_move
from .wall_parts import WALL_H, WALL_U, WALL_W

HALF = TILE / 2
END = HALF + 0.08  # 主構を升の境から外へ延ばす長さ。境で止めると、両側の升とも半分しか覆わない画素が抜けて点になった
PX = 1 / 6.4      # 画面の横 1px
SNAP = PX / 2     # 奇数 px の幅の縦の部材を、画素の境にそろえるずらし
# 主構の外と内の面。架線の柱（中心から 2.26、太さ 0.35）と同じ面に置く: 壁の外（2.5〜2.81）に置くと、手前の柱が垂直材のすぐ横に並んで二重に見えた
OUT, INN = 16 * PX, 13 * PX
WALL_OUT = WALL_U + WALL_W + 0.01  # 線路の壁の外の面
LOW = -Girder().depth        # 桁の下端
SNOW_ROW, FRONT_ROW = 4, 8   # 行 0〜3 が夏の back、4〜7 が雪の back、8〜15 が同じ並びの front


@dataclass(frozen=True)
class Truss:
    """下路トラス（曲弦でない、垂直材つきのワーレン）。上の格点は升の境、下の格点は升の中心"""
    # 上弦材。架線の柱の頭 5.2（catenary_parts の CAT_POLE_TOP）を越える高さで、手前の上弦材が画面でトロリ線・ちょう架線
    # （3.0〜3.6）に重ならない所（横 2.26 の差が画面の縦 14px に当たる）
    top: tuple = (6.0, 6.5)
    chord: float = 0.32         # 下弦材の上端。床の縁を兼ねる（床の上へ 2px 出す）
    post: float = 3 * PX        # 垂直材の幅
    diag: float = 0.62          # 斜材の、橋に沿う向きの幅
    strut: float = 0.46         # 上の横材の幅


@dataclass(frozen=True)
class Newel:
    """橋の両端の親柱。線路の壁の端を受ける、壁より太く高いコンクリートの柱。u は壁を挟む (内, 外)、cap は笠石の高さ"""
    length: float = 6 * PX
    u: tuple = (WALL_U - 0.17, WALL_OUT + 0.10)
    top: float = WALL_H + 0.45
    cap: float = 2 * C.PX_Z
    reach: float = 3 * PX       # 奥の親柱を、升の境から橋の側へ出す長さ
    lip: float = 0.08           # 笠石の張り出し


def _mat(name, rgb, f=1.0, snow=False):
    """鋼の材質。snow: 上を向いた面に雪を載せる"""
    return C.surface(name + ("_snow" if snow else ""), C.plain(tuple(min(0.95, c * f) for c in rgb)), C.snow() if snow else None, rough=0.7)


def _bar(a, b, w):
    """(s, z) の a から b への帯。w は橋に沿う向きの幅"""
    return [(a[0] - w / 2, a[1]), (a[0] + w / 2, a[1]), (b[0] + w / 2, b[1]), (b[0] - w / 2, b[1])]


def _clip(ring, lo, hi):
    """多角形を lo <= s <= hi に切る（升の境で止める）"""
    for lim, keep in ((lo, lambda s: s >= lo), (hi, lambda s: s <= hi)):
        out = []
        for p, q in zip(ring, ring[1:] + ring[:1]):
            if keep(p[0]):
                out.append(p)
            if keep(p[0]) != keep(q[0]):
                t = (lim - p[0]) / (q[0] - p[0])
                out.append((lim, p[1] + (q[1] - p[1]) * t))
        ring = out
    return ring


class _Side:
    """1 枚の主構を組む道具。k は u の符号"""

    def __init__(self, f, k):
        self.f, self.k, self.parts = f, k, {}

    def ring(self, mat, ring, a=INN, b=OUT, hi=END):
        ring = _clip(ring, -END, hi)
        if len(ring) >= 3:
            self.parts.setdefault(mat, []).append(self.f.slab(ring, tuple(sorted((self.k * a, self.k * b)))))

    def rect(self, mat, s, z, a=INN, b=OUT, hi=END):
        self.ring(mat, [(s[0], z[0]), (s[1], z[0]), (s[1], z[1]), (s[0], z[1])], a, b, hi)

    def done(self):
        for i, (mat, parts) in enumerate(self.parts.items()):
            self.f.add(f"through_{i}", parts, mat)


FLOOR = (0.075, 0.062, 0.055)       # 開いた床の、まくらぎの下の陰
# 橋まくらぎ（木）。砕石の上のコンクリートのまくらぎ（0.62）のままでは、暗い床との差が強く、1px ごとの白黒でちらついた
SLEEPER = (0.25, 0.20, 0.155)
# 雪の床。まくらぎは描かず、まくらぎの幅に積もった雪の板にする: 2px おきのまくらぎは、色の差を無くしても間の影で細かい縞になった
FLOOR_SNOW, TRACK_SNOW = (0.66, 0.69, 0.75), (0.90, 0.90, 0.96)
STONES = ("ballast", "near_", "rust", "oil")  # 床から外す部品の名前の頭（砕石と、その上の汚れ）


def _materials(name, rgb, snow):
    """橋 1 種の材質（夏か雪）"""
    m = {k: _mat(f"{name}_{k}", rgb, f, snow and k in ("body", "strut", "beam"))
         for k, f in (("body", 1.0), ("dark", 0.38), ("strut", 1.3), ("beam", 0.75))}
    m["brace"] = _mat(f"{name}_brace", rgb)  # 斜材は雪を載せない（傾いた面が白い帯になり、形が消える）
    m["stone"] = C.surface(f"{name}_foot", C.plain(C.CONCRETE_PIER))
    top = C.snow() if snow else None
    m["newel"] = C.surface(f"{name}_newel{snow}", C.plain(C.CONCRETE_PIER), top)
    m["line"] = C.surface(f"{name}_newel_line", C.plain(tuple(c * 0.55 for c in C.CONCRETE_PIER)))
    m["cap"] = C.surface(f"{name}_newel_cap{snow}", C.plain(C.CONCRETE_COPING), top)
    m["sleeper"] = C.surface(f"{name}_sleeper{snow}", C.snow(TRACK_SNOW) if snow else C.plain(SLEEPER))
    m["floor"] = C.surface(f"{name}_floor{snow}", C.plain(FLOOR_SNOW if snow else FLOOR))
    return m


def _steel_deck(obs, f, m, snow):
    """平らな橋の床を、鉄橋の開いた床にする: 砕石とコンクリートの板をやめ、鋼の縦桁・横桁にまくらぎを直に載せる"""
    for ob in [ob for ob in obs if (ob.get("pname") or "").startswith(STONES)]:
        obs.remove(ob)
        bpy.data.objects.remove(ob, do_unlink=True)
    for ob in obs:
        if ob.name.startswith("base"):
            ob.data.materials[0] = m["floor"]()
    sleepers = next(ob for ob in obs if ob.get("pname") == "sleeper")
    sleepers.data.materials[0] = m["sleeper"]()
    if snow:
        half = max(abs((v.co - f.side).dot(f.n)) for v in sleepers.data.vertices)
        top = max(v.co.z for v in sleepers.data.vertices)
        obs.remove(sleepers)
        bpy.data.objects.remove(sleepers, do_unlink=True)
        # 持ち分の外まで延ばす（升の境で止めると、端の暗い面が 1px の線で出た）
        f.add("through_snow", [f.bar((-HALF - 1, HALF + 1), (-half, half), (-0.1, top))], m["sleeper"])
    f.add("through_stringer", [f.bar((-END, END), (k * 0.54 - 0.16, k * 0.54 + 0.16), (-0.1, 0.06)) for k in (-1, 1)], m["dark"])
    w = PX  # 横桁の幅の半分
    if snow:  # 横桁は雪の下。描くと、板の脇の影が横桁ごとに切れて点線になった
        return
    f.add("through_beam", [f.bar(s, tuple(sorted((k * 1.0, k * INN))), (-0.1, 0.06)) for k in (-1, 1)
                           for s in ((-2.5 - w, -2.5 + w), (SNAP - w, SNAP + w), (2.5 - w, 2.5 + w), (-END, -HALF + w), (HALF - w, END))], m["beam"])


def _newel(side, z0, near, m, t, n=Newel()):
    """升の境（s = HALF）で終わる線路の壁の端を受ける親柱。z0 は床の上面の高さ。
    奥の親柱は壁の絵（way-object）が上に重なるので、壁の先へ n.reach 出して、壁の端の面を隠す。
    手前の親柱は升の境で止める（出すと、隣の升の車両が上に重なる）"""
    a, b = HALF - n.length, HALF + (0.0 if near else n.reach)
    end = b + n.lip
    neck = z0 + n.top - n.cap
    side.rect(m["newel"], (a, HALF), (z0 + LOW, neck), *n.u)
    if not near:
        side.rect(m["newel"], (HALF - 0.01, b), (z0 + t.chord, neck), *n.u, hi=end)
    side.rect(m["line"], (a - 0.01, b + 0.01), (neck - C.PX_Z, neck), n.u[0] - 0.01, n.u[1] + 0.01, hi=end)  # 笠石の下の影
    side.rect(m["cap"], (a - n.lip, end), (neck, z0 + n.top), n.u[0] - n.lip, n.u[1] + n.lip, hi=end)


def _truss(f, k, near, end, deck, s0, ground, m, t=Truss()):
    """主構 1 枚と、手前の層（near）なら上の横材。k は u の符号。end が真なら端の升（s0 から s = +5 へ立ち上がる端柱）"""
    side = _Side(f, k)
    z = lambda v: deck + v
    body, dark = m["body"], m["dark"]
    mid = (t.top[0] + t.top[1]) / 2
    a = WALL_OUT if end else INN  # 台の升では、壁の外の面で止める（床の上にのぞくと、奥の壁の足元に赤い線が出た）
    lo = s0 - 0.5 if end else -END
    side.rect(body, (lo, END), (z(LOW + 0.14), z(t.chord)), a)
    side.rect(dark, (lo, END), (z(LOW), z(LOW + 0.14)), a)
    for e in ([HALF] if end else [-HALF, HALF]):
        side.ring(m["brace"], _bar((s0 if end else 0.0, z(0)), (e, z(mid)), t.diag * (1.25 if end else 1.0)), a)
        g, h = (0.3, 0.1) if end else (1.1, 0.55)  # 上の格点の板。端では端柱の外へ出さない
        side.ring(body, [(e - g, z(t.top[0])), (e + 1.1, z(t.top[0])), (e + 0.55, z(t.top[0] - 0.55)), (e - h, z(t.top[0] - 0.55))])
    if end:
        side.rect(body, (HALF - 0.3, END), (z(t.top[0]), z(t.top[1])))
        a, b, top = s0 - 0.75, s0 + 0.75, deck + LOW  # 支点を受ける台（地面から桁の下端まで）
        side.ring(m["stone"], [(a, ground(a)), (b, ground(b)), (b, top), (a, top)], INN - 0.1, OUT + 0.12)
        _newel(side, deck, near, m, t)
    else:
        side.rect(body, (-END, END), (z(t.top[0]), z(t.top[1])))
        side.rect(body, (SNAP - t.post / 2, SNAP + t.post / 2), (z(0), z(t.top[0])))
        side.ring(body, [(-1.1, z(t.chord)), (1.1, z(t.chord)), (0.6, z(t.chord + 0.6)), (-0.6, z(t.chord + 0.6))])  # 下の格点の板
    side.done()
    if not near:
        return
    # 上の横材（手前の層だけ。車両と架線の上を渡る）
    w = t.strut / 2
    bars = [f.bar((HALF - w, HALF), (-INN, INN), (z(t.top[0]), z(t.top[1])))]
    if end:  # 橋門構: 端の横材の下を板でふさぎ、せいを高く見せる
        bars.append(f.bar((HALF - w, HALF - w + 0.2), (-INN, INN), (z(t.top[0] - 0.75), z(t.top[0] + 0.05))))
    else:
        bars += [f.bar(s, (-INN, INN), (z(t.top[0]), z(t.top[1]))) for s in ((-HALF, -HALF + w), (-w, w))]
    f.add("through_strut", bars, m["strut"])


def _cell_of(end, d, steps, snow):
    """シートの (行, 列)。track_sheet の橋のセルと同じ並び"""
    top = SNOW_ROW if snow else 0
    if not end:
        return top, {"n": 2, "e": 3}[d]
    row, order = {"ramp": (1, "nwse"), "start": (3, "nsew")}[end]
    return top + row, order.index(d) + (5 if steps == 2 else 0)


def _render_layer(name, show, hold):
    """場面のうち show だけを描いた RGBA。hold の物に隠れる所は抜く（壁は基盤を切るために置いてあるだけで、絵に出ないので渡さない）"""
    meshes = [ob for ob in bpy.context.scene.objects if ob.type == "MESH"]
    saved = [(ob, ob.hide_render) for ob in meshes]
    for ob in meshes:
        ob.hide_render = ob not in show and ob not in hold
        ob.is_holdout = ob in hold
    im = K.load_rgba8(K.render_cell(name)).copy()
    K.cut_alpha(im, THIN_ALPHA)
    for ob, hide in saved:
        ob.is_holdout, ob.hide_render = False, hide
    return im


def _is_snow(obs, prof):
    """雪の絵の升か: 床の板（base）が、描き分けの雪の材質か。橋の台・床の材質を替える前に見る（SHEET_LAYOUT の色では見分けられない）"""
    base = next(ob for ob in obs if ob.name.startswith("base"))
    return base.data.materials[0].name == prof.get("snow_skin", {}).get("base", SNOW_SKIN["base"])[0]


def _truss_dress(prof, rgb, name, layers):
    """描き分けの "bridge_dress" に渡す関数。主構の層を描いて layers[((行, 列), 手前か)] に置く（床の絵には入れない）"""
    datum = prof["datums"]["bed"]
    base = bridge_dress(Girder(), rgb, WALL_U + WALL_W, datum, name)
    mats = {snow: _materials(name, rgb, snow) for snow in (False, True)}

    def dress(obs, path, end, slope, ground):
        snow = _is_snow(obs, prof)
        m = mats[snow]
        base(obs, path, end, slope, ground)
        d = (Vector(path[-1]) - Vector(path[0])).normalized()
        d = Vector((round(d.x), round(d.y), 0))
        deck, s0, soil, steps = 0.0, 0.0, None, 0
        if not end:
            d = Vector((abs(d.x), abs(d.y), 0))
            _steel_deck(obs, _Frame(obs, d, datum_move(datum)), m, snow)
        else:
            rise = slope if end == "ramp" else (lambda x, y: -ground(x, y))
            if rise(d.x * HALF, d.y * HALF) < rise(-d.x * HALF, -d.y * HALF):
                d = -d  # 桁の来る側を向く
            steps = round(rise(d.x * HALF, d.y * HALF) / H)
            if end == "ramp":
                deck, soil = slope(d.x * HALF, d.y * HALF), lambda s: 0.0
                s0 = max(0.0, HALF + TILE * LOW / deck)  # 坂の面が桁の下端に届く所
            else:
                soil = lambda s: ground(d.x * s, d.y * s)
        card = {(0, 1): "n", (0, -1): "s", (1, 0): "e", (-1, 0): "w"}[int(d.x), int(d.y)]
        cell = _cell_of(end, card, steps, snow)
        if LAYOUT and (cell, False) in layers:
            return  # 雪の絵を見分けられないので、主構は夏の絵だけ
        if (cell, False) in layers:
            raise SystemExit(f"[through_bridge] {name}: 同じセルを 2 度描いた: {cell}")
        sign = 1 if d.x + d.y > 0 else -1  # 手前（東・南）は、横向き n = (d.y, -d.x) のどちら側か
        for near in (False, True):
            got = []
            _truss(_Frame(got, d, datum_move(datum)), sign if near else -sign, near, bool(end), deck, s0, soil, m)
            layers[cell, near] = _render_layer(f"{name}_{'near' if near else 'far'}_{cell[0]}_{cell[1]}", got, () if near else [ob for ob in obs if not ob.get("tall")])
            for ob in got:
                bpy.data.objects.remove(ob, do_unlink=True)
    return dress


def truss_bridge_sheet(profile, bridge, sheet, rgb, pier):
    """下路トラスの橋のシート sheet を描く
    profile: 描いている間だけ登録する描き分けの名前。bridge: 元にする橋の描き分けの名前。rgb: 鋼の色。pier: 橋脚の (横切る長さ, 沿う長さ)"""
    from . import sheetlib as S  # sheetlib が先にこのパッケージの部品を読む
    prof, layers = TRACK_PROFILES[bridge], {}
    TRACK_PROFILES[profile] = dict(prof, sheet=sheet, pier_box=(*pier, prof["pier_box"][2]),
                                   bridge_dress=_truss_dress(prof, rgb, sheet, layers))
    S.track_sheet(profile)
    path = S.sheet_path(sheet + ".png")
    back = K.load_rgba8(path)[..., :3]
    out = np.concatenate([back, np.full((FRONT_ROW * CELL, back.shape[1], 3), TRANSPARENT, np.uint8)])
    for ((r, c), near), im in layers.items():
        r += FRONT_ROW if near else 0
        sl = (slice(r * CELL, (r + 1) * CELL), slice(c * CELL, (c + 1) * CELL))
        out[sl] = np.where(im[..., 3:] == 255, K.finalize(im)[0], out[sl])
    K.save_rgb(path, out)


def strip_supports(obs, *_):
    """架線つきの壁の描き分けの "bridge_dress" に渡すと、壁と柱を外す（梁の長さを壁で切った後に呼ばれる）。梁は主構の垂直材が受ける"""
    for ob in [ob for ob in obs if (ob.get("pname") or "").startswith(("wall", "endw", "cat_pole"))]:
        obs.remove(ob)
        bpy.data.objects.remove(ob, do_unlink=True)
