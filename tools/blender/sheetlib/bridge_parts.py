"""線路・道路の橋の桁と、端の台の桁座（#1220）。共通の描画の道具 sheetlib の一部。

描き分けに rail_bridge・road_bridge の戻り値を重ねたときだけ使われる（渡さなければ今までと同じ絵）。
- 平らなセル: 床の板を縁の厚みまで薄くし、その下に鋼の桁（明るい青の面と、下端の暗い線）を切れ目なく渡す
- 端の坂（ramp）・坂から始まる端（start）: コンクリートの台。桁の来る側の上の角を L 字に欠き、小さい支承を置いて、桁の端を乗せる。
  桁は坂に沿わせず水平のまま入れ、端は縦にまっすぐ切る
橋の柱の頭と基礎は描かない（柱の絵は本体が 1 段ずつ積むので段ごとに出る。床の絵に描くと、道具で柱を消しても残る）。
寸法は描く単位（1 単位 = 画面の横 6.4px・縦の高さ 7.84px）。s は橋に沿う向き、u は横（中心から）、z は床の上面からの高さ。
"""
from dataclasses import dataclass

import bmesh
import bpy

from . import concrete_parts as C
from .core import H, TILE, Vector, boolean, datum_move, merge, mesh_object
from .wall_parts import _M_PIER, BASE_H, ELEV_BODY_D


@dataclass(frozen=True)
class Girder:
    """桁と桁座の寸法。depth は高架の床の下端と同じ（高架とつながる）。2 段の高さの橋の下を通る架線のトロリ線に当たらないよう、
    床の高さ 2H = 4.08 からトロリ線の上端 3.09（catenary_parts の CAT_WIRE_Z + CAT_WIRE_H）を引いた 0.99 より浅くする"""
    depth: float = BASE_H + ELEV_BODY_D  # 床の上面から桁の下端まで（既定で 0.60 = 5px）
    lip: float = 0.13       # 床の縁の厚み（床の上面から。1px）
    flange: float = 0.14    # 桁の下端の暗い線の高さ（1px 強）
    seat: float = 0.8       # 台の L 字の欠きの、橋に沿う長さ（5px）
    tail: float = 0.35      # 欠きへ入る桁の長さ（2px）。長いと、2 段の坂では床の板が下がって桁の端が斜めに尖る
    bearing: tuple = (0.32, 0.25)  # 支承の長さと高さ（2 × 2px）


PAD = 0.05  # 桁をタイルの辺から外へ延ばす長さ。CLIP_PAD だと、隣の台の面にかぶさって見えた


def _outward(ob):
    """面の向きを外へそろえる（裏返っていると、削る形にしたときに欠けない）"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _lower_foot(ob, drop):
    """下の面の頂点を drop だけ下げる（下を向いた面）。橋の端の坂の台は、下の面が地面の高さちょうどだと下の縁の画素が半分も覆われず、
    欠けて舗装に挟まれた地面の草がのぞいた（AMI #1885。壁の wall_foot〔#1287〕と同じ仕組み）。はみ出した分は持ち分（地面の菱形）が切る"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    for v in {v for f in bm.faces if f.normal.z < -0.5 for v in f.verts}:
        v.co.z -= drop
    bm.to_mesh(ob.data)
    bm.free()


class _Frame:
    """橋に沿う座標（s・u・z）で形を作る道具。d は s の正の向き"""

    def __init__(self, obs, d, move):
        self.obs, self.d = obs, Vector((d.x, d.y, 0)).normalized()
        self.n = Vector((self.d.y, -self.d.x, 0))
        self.side = self.n * Vector(move).dot(self.n) if move is not None else Vector((0, 0, 0))  # 基準面の動きのうち、横の分だけ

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
        self.obs.append(ob)  # どの部品もタイルから PAD までしか出ないので clip_to_tile は要らない


def _sides(a, b):
    return [tuple(sorted((k * a, k * b))) for k in (-1, 1)]


def bridge_dress(g, steel, edge, datum, name, foot=0.0, skirt=0.0):
    """描き分けの "bridge_dress" に渡す関数を作る
    g: Girder。steel: 鋼の色。edge: 床の縁の横位置（壁の外の面）。datum: 床の基準面。name: 材質の名前の頭。foot: 端の坂の台の下の面を下げる高さ（_lower_foot）。
    skirt: 端の坂の台の、橋の下を向く端の面の下にだけ垂らす裾の高さ。線路の台はタイルの内側に側面があるので、下の面を全部下げると輪郭が変わる"""
    shade = lambda f: tuple(min(0.95, c * f) for c in steel)
    web = C.surface(f"{name}_br_web", C.plain(shade(1.15)), rough=0.7)
    line = C.surface(f"{name}_br_line", C.plain(shade(0.30)), rough=0.7)
    bearing = C.surface(f"{name}_br_bearing", C.plain(tuple(c * 0.4 for c in C.CONCRETE_PIER)))  # 台と同じ系統の暗い灰
    block_mat = C.surface(f"{name}_br_abutment", C.formwork(C.CONCRETE_PIER, panel=2.5, tone=0.03, line=0.14))

    def girder(f, s, z, top):
        """桁。s: 範囲。z: 床の上面の高さ。top(s): 桁の上端の高さ。面は床の縁とそろえる（引っ込めると縁の陰に隠れる）"""
        low, mid = z - g.depth, z - g.depth + g.flange
        f.add("br_web", [f.slab([(s[0], mid), (s[1], mid), (s[1], top(s[1])), (s[0], top(s[0]))], u) for u in _sides(edge - 0.3, edge)], web)
        f.add("br_line", [f.bar(s, u, (low, mid)) for u in _sides(edge - 0.3, edge)], line)

    def span(obs, d):
        for ob in obs:
            if ob.name.startswith("base"):  # 床の板を縁の厚みまで薄くする
                for v in ob.data.vertices:
                    v.co.z = max(v.co.z, -g.lip)
        half = TILE / 2
        girder(_Frame(obs, d, datum_move(datum)), (-half - PAD, half + PAD), 0.0, lambda s: -g.lip)

    def abutment(obs, d, height):
        """height(s): 端のセルの床の上面の高さ。d は桁の来る側を向く"""
        f, half = _Frame(obs, d, datum_move(datum)), TILE / 2
        deck = height(half)
        top = lambda s: height(min(s, half)) - g.lip
        low = deck - g.depth
        floor, back, out = low - g.bearing[1], half - g.seat, half + 2
        ring = [(back, floor), (out, floor), (out, top(half)), (half, top(half)), (back, top(back))]
        cutter = _outward(mesh_object("br_cut", *f.slab(ring, (-edge - 2, edge + 2)), block_mat()))
        if skirt:
            for ob in [ob for ob in obs if ob.get("pname") == "rampbody"]:
                along = [(v.co.dot(f.d), v.co.dot(f.n) - f.side.dot(f.n), v.co.z) for v in ob.data.vertices]
                s_end = max(a[0] for a in along)
                ends = [a for a in along if a[0] > s_end - 0.01]
                us, low_z = [a[1] for a in ends], min(a[2] for a in ends)
                f.add("br_skirt", [f.bar((s_end - 0.05, s_end), (min(us), max(us)), (low_z - skirt, low_z + 0.01))], block_mat)
        for ob in obs:
            if foot and ob.get("pname") == "rampbody":
                _lower_foot(ob, foot)
            block = ob.get("pname") == "rampbody" or ob.name.startswith("startbody")
            if block:
                ob.data.materials[0] = block_mat()
            if block or ob.name.startswith("base"):
                boolean(ob, cutter, use_self=False)
        bpy.data.objects.remove(cutter, do_unlink=True)
        t = half - g.tail
        girder(f, (t, half + PAD), deck, top)
        f.add("br_bearing", [f.bar((t, t + g.bearing[0]), u, (floor, low)) for u in _sides(edge - 0.3, edge)], bearing)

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
# 橋の柱の (横切る長さ, 沿う長さ)。線路は橋を横切る壁の形で、前の箱の柱（3.84 × 1.6）に収まる。道路は床がタイルいっぱいなので全幅の壁
RAIL_PIER, ROAD_PIER = (3.84, 1.2), (9.1, 1.6)


def _bridge(edge, pier, datum, px_per_z, name, foot=0.0, skirt=0.0):
    g = Girder()
    return {"bridge_dress": bridge_dress(g, C.STEEL_BLUE, edge, datum, name, foot, skirt),
            "lower": int(g.depth * px_per_z) + 3, "pier_box": (*pier, _M_PIER)}


def rail_bridge(edge, datum, px_per_z):
    """線路の橋の描き分けに重ねる設定。edge: 壁の外の面の横位置。datum: 床の基準面。px_per_z: 高さ 1 の画面の px"""
    return _bridge(edge, RAIL_PIER, datum, px_per_z, "rail", skirt=H / 8)  # 線路は道路より 1px 上に描くので 2px


def road_bridge(edge, datum, px_per_z):
    """道路の橋の描き分けに重ねる設定。引数は rail_bridge と同じ"""
    return _bridge(edge, ROAD_PIER, datum, px_per_z, "road", H / 16)
