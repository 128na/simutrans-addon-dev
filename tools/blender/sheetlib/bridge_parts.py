"""線路・道路の橋の桁と、端の台の桁座、橋脚の頭（#1220）。共通の描画の道具 sheetlib の一部。

描き分けに rail_bridge・road_bridge の戻り値を重ねたときだけ使われる（渡さなければ今までと同じ絵）。
- 平らなセル: 床の板を縁の厚みまで薄くし、その下に、床の縁より引っ込んだ鋼の桁（下フランジと縦の補剛材つき）を渡す。
  橋脚の頭も、このセルに描く（橋脚の絵は本体が 1 段ずつ積むので、頭を描くと段ごとに出る）
- 端の坂（ramp）・坂から始まる端（start）: コンクリートの台。桁の来る側の上の角を L 字に欠き、小さい支承を置いて、桁の端を乗せる。
  桁は坂に沿わせず水平のまま入れ、床の板に当たる所で上を切る
寸法は描く単位（1 単位 = 画面の横 6.4px・縦の高さ 7.84px）。s は橋に沿う向き、u は横（中心から）、z は床の上面からの高さ。
"""
from dataclasses import dataclass

import bmesh
import bpy

from . import concrete_parts as C
from .core import TILE, Vector, boolean, datum_move, merge, mesh_object
from .wall_parts import _M_PIER

DARK_STEEL = (0.07, 0.07, 0.08)  # 支承


@dataclass(frozen=True)
class Girder:
    """桁と桁座の寸法。depth は、2 段の高さの橋の下を通る架線のトロリ線に当たらない深さ: 床の高さ 2H = 4.08 から
    トロリ線の上端 3.09（catenary_parts の CAT_WIRE_Z + CAT_WIRE_H）を引いた 0.99 より浅くし、高架の床の下端
    （BASE_H + ELEV_BODY_D）とそろえた。橋脚の頭の縦の面の下端（depth + head[0] = 0.96）も 0.99 に収まる"""
    depth: float = 0.60     # 床の上面から桁の下端まで（5px）
    lip: float = 0.13       # 床の縁の厚み（床の上面から。1px）
    inset: float = 0.08     # 桁の面が床の縁から引っ込む量（床の縁の影が落ちる）
    flange: float = 0.14    # 下フランジの高さ（1px 強）
    pitch: float = 2.5      # 補剛材の間隔（16px。タイルの 1 辺の約数）
    stiff: float = 0.32     # 補剛材の幅（2px）
    seat: float = 1.1       # 台の L 字の欠きの、橋に沿う長さ（7px）
    tail: float = 0.7       # 欠きへ入る桁の長さ（2 段の坂で、桁の上の角が床の上に出ない長さ）
    bearing: tuple = (0.5, 0.25)  # 支承の長さと高さ（3 × 2px）
    head: tuple = (0.36, 0.95)  # 橋脚の頭の、縦の面の高さと、柱へすぼまる所までの高さ（桁の下端から。斜めの面が画面で見える傾きにする）


PAD = 0.05  # 桁をタイルの辺から外へ延ばす長さ。CLIP_PAD だと、隣の台の面にかぶさって見えた


def _outward(ob):
    """面の向きを外へそろえる（裏返っていると、削る形にしたときに欠けない）"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    return ob


class _Frame:
    """橋に沿う座標（s・u・z）で形を作る道具。d は s の正の向き"""

    def __init__(self, obs, d, move):
        self.obs, self.d = obs, Vector((d.x, d.y, 0)).normalized()
        self.n = Vector((self.d.y, -self.d.x, 0))
        move = Vector(move) if move is not None else Vector((0, 0, 0))
        self.side, self.along = self.n * move.dot(self.n), move.dot(self.d)  # 横の動きは全部の部品に、沿う向きの動きは橋脚の頭だけに使う

    def at(self, s, u, z):
        return self.d * s + self.n * u + self.side + Vector((0, 0, z))

    def bar(self, s, u, z):
        """s・u・z の (小, 大) の直方体"""
        return self.slab([(s[0], z[0]), (s[1], z[0]), (s[1], z[1]), (s[0], z[1])], u)

    def slab(self, ring, u):
        """縦の面の多角形 ring（(s, z) の並び）を、u の (小, 大) に押し出した形"""
        k = len(ring)
        verts = [self.at(s, v, z) for v in u for s, z in ring]
        return verts, [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(k + i, k + (i + 1) % k, (i + 1) % k, i) for i in range(k)]

    def add(self, name, parts, mat):
        ob = _outward(mesh_object(name, *merge(parts), mat()))
        ob["tall"] = False
        self.obs.append(ob)  # どの部品もタイルから PAD までしか出ないので clip_to_tile は要らない（掛けると、面の接した補剛材が消えた）


def _sides(a, b):
    return [tuple(sorted((k * a, k * b))) for k in (-1, 1)]


def bridge_dress(g, steel, edge, pier, datum, head_out, name):
    """描き分けの "bridge_dress" に渡す関数を作る
    g: Girder。steel: 鋼の色。edge: 床の縁の横位置（壁の外の面）。pier: 橋脚の (横切る長さ, 沿う長さ)
    datum: 床の基準面。head_out: 橋脚の頭が柱から片側へ張り出す長さ (横切る向き, 沿う向き)。name: 材質の名前の頭"""
    shade = lambda f: tuple(min(0.95, c * f) for c in steel)
    face = edge - g.inset
    web = C.surface(f"{name}_br_web", C.plain(shade(0.42)), rough=0.7)  # 床の縁の影の分も暗くし、補剛材を浮かせる
    light = C.surface(f"{name}_br_light", C.plain(shade(1.35)), rough=0.7)
    bearing = C.surface(f"{name}_br_bearing", C.plain(DARK_STEEL), rough=0.7)
    block_mat = C.surface(f"{name}_br_abutment", C.formwork(C.CONCRETE_PIER, panel=2.5, tone=0.03, line=0.14))
    head_mat = C.surface(f"{name}_br_head", C.formwork(C.CONCRETE_PIER, cloud=0.02))

    def girder(f, s, z, top, stiffs):
        """桁。s: 範囲。z: 床の上面の高さ。top(s): 桁の上端の高さ。stiffs: 補剛材の中心の s"""
        low = z - g.depth
        f.add("br_web", [f.slab([(s[0], low), (s[1], low), (s[1], top(s[1])), (s[0], top(s[0]))], u) for u in _sides(face - 0.2, face)], web)
        f.add("br_flange", [f.bar(s, u, (low, low + g.flange)) for u in _sides(face - 0.2, edge)]
              + [f.slab([(q - g.stiff / 2, low + g.flange), (q + g.stiff / 2, low + g.flange),
                         (q + g.stiff / 2, top(q + g.stiff / 2) - 0.02), (q - g.stiff / 2, top(q - g.stiff / 2) - 0.02)], u)
                 for u in _sides(face - 0.1, edge) for q in stiffs], light)

    def span(obs, d):
        for ob in obs:
            if ob.name.startswith("base"):  # 床の板を縁の厚みまで薄くする
                for v in ob.data.vertices:
                    v.co.z = max(v.co.z, -g.lip)
        f, half = _Frame(obs, d, datum_move(datum)), TILE / 2
        count = round(TILE / g.pitch)
        girder(f, (-half - PAD, half + PAD), 0.0, lambda s: -g.lip, [(i + 0.5) * g.pitch - half for i in range(count)])
        # 橋脚の頭（桁の下。高架の橋脚の頭と同じく、下が柱へすぼまる）
        (a, b), (oa, ob), (h, hh) = (pier[0] / 2, pier[1] / 2), head_out, g.head
        loops = [(b + ob, a + oa, 0.0), (b + ob, a + oa, h), (b, a, hh)]
        verts = [f.at(f.along + x * p, y * q, -g.depth - z) for p, q, z in loops for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        faces = [(0, 3, 2, 1), (8, 9, 10, 11)] + [(k + 4 + i, k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4) for k in (0, 4) for i in range(4)]
        f.add("br_head", [(verts, faces)], head_mat)

    def abutment(obs, d, height):
        """height(s): 端のセルの床の上面の高さ。d は桁の来る側を向く"""
        f, half = _Frame(obs, d, datum_move(datum)), TILE / 2
        deck = height(half)
        top = lambda s: height(min(s, half)) - g.lip
        low = deck - g.depth
        floor, back, out = low - g.bearing[1], half - g.seat, half + 2
        ring = [(back, floor), (out, floor), (out, top(half)), (half, top(half)), (back, top(back))]
        cutter = _outward(mesh_object("br_cut", *f.slab(ring, (-edge - 2, edge + 2)), block_mat()))
        for ob in obs:
            block = ob.get("pname") == "rampbody" or ob.name.startswith("startbody")
            if block:
                ob.data.materials[0] = block_mat()
            if block or ob.name.startswith("base"):
                boolean(ob, cutter, use_self=False)
        bpy.data.objects.remove(cutter, do_unlink=True)
        t = half - g.tail
        girder(f, (t, half + PAD), deck, lambda s: max(top(s), low + g.flange), [t + g.stiff / 2])
        f.add("br_bearing", [f.bar((t + 0.05, t + 0.05 + g.bearing[0]), u, (floor, low)) for u in _sides(face - 0.35, edge)], bearing)

    def dress(obs, path, end, slope, ground):
        """obs: 1 升の物の一覧（足し引きする）。end: None（平らな橋）・"ramp"・"start"
        slope・ground: 端の坂の高さと、坂から始まる端の地面の高さ（x, y の関数）"""
        for ob in [ob for ob in obs if ob.name.startswith("elev_body")]:  # 前の躯体・桁の帯
            obs.remove(ob)
            bpy.data.objects.remove(ob, do_unlink=True)
        d = (Vector(path[-1]) - Vector(path[0])).normalized()
        if not end:
            return span(obs, d)
        half = TILE / 2
        # 桁の来る側: 端の坂は高い側、坂から始まる端は地面の低い側
        rise = slope if end == "ramp" else (lambda x, y: -ground(x, y))
        if rise(d.x * half, d.y * half) < rise(-d.x * half, -d.y * half):
            d = -d
        abutment(obs, d, (lambda s: slope(d.x * s, d.y * s)) if end == "ramp" else (lambda s: 0.0))
    return dress


PILLAR = C.surface("bridge_pillar", C.pillar_color())  # 橋の柱の材質（1 段の絵を積んでも段の境が出ない）
RAIL_PIER, ROAD_PIER = (1.6, 1.2), (9.1, 1.6)  # 橋の柱の (横切る長さ, 沿う長さ)。道路は床がタイルいっぱいなので全幅の壁


def _bridge(edge, pier, datum, px_per_z, name, head_out):
    g = Girder()
    return {"bridge_dress": bridge_dress(g, C.STEEL_BLUE, edge, pier, datum, head_out, name),
            "lower": int((g.depth + g.head[1]) * px_per_z) + 3, "pier_box": (*pier, _M_PIER)}


def rail_bridge(edge, datum, px_per_z):
    """線路の橋の描き分けに重ねる設定。edge: 壁の外の面の横位置。datum: 床の基準面。px_per_z: 高さ 1 の画面の px
    頭は桁の下まで張り出す（床の縁から 1 引っ込むごとに画面で 6.4px 隠れるので、縁のすぐ内側まで出さないと見えない）"""
    return _bridge(edge, RAIL_PIER, datum, px_per_z, "rail", (edge - 0.06 - RAIL_PIER[0] / 2, 0.25))


def road_bridge(edge, datum, px_per_z):
    """道路の橋の描き分けに重ねる設定。柱が全幅の壁なので、頭は主に橋に沿う向きへ張り出す（道路の橋脚の PIER_OVERHANG と同じ）"""
    return _bridge(edge, ROAD_PIER, datum, px_per_z, "road", (0.25, 0.50))
