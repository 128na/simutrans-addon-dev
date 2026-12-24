"""跨座式モノレールの部品（軌道桁と、高架の柱・腕）。TRACK_PROFILES の "track_parts"・"cell_fills"・"snow_skin" に渡す
（共通の描画の道具 sheetlib の一部。tools/README.md）。

手本は iss の跨座式モノレール（refs の iss/src/way/monorail/straddle.dat と、配布物の straddle_g.png・straddle_e_<版>.png）:
    - 地上の版: 桁だけ。桁の下面は地面、上面は地面から約 0.7（画面で桁の帯の高さ 11px）、幅は約 0.85。
      跨座式の車両（pak128.japan の車両）は、車体の下端が地面の高さに描かれ、裾が桁を隠す
    - 高架の版（front・center・back）: 桁がタイルを出入りする辺ごとに、その辺の角に柱を立て、柱の頭から辺の中点の桁の下へ腕を渡す。
      front は手前（南・東）の側の角、back は奥（北・西）の側の角、center は両側の角。行き止まりは桁の端にも同じ腕と柱
      （AMI の桁の端は、タイルの中心でなくタイルの端の側。_to_end_wall・beam_pier_paths。#1137）
AMI では、柱をタイルの角ちょうどでなく、タイルの内側に面を合わせて立てる（門型の橋脚 PIER_GATE_* と同じ。タイルの角に立てると、
絵がタイルの持ち分で切られて柱が半分になる）。隣のタイルの柱と背中合わせになり、2 本で 1 本の太い柱に見える。
高架の桁は、上面を地上と同じ高さにしたまま、下へ深くする（iss の高架の桁は地上と同じ断面。AMI は実物の桁の高さに寄せた）。
"""
import math
from dataclasses import replace

from mathutils import Vector

from sheet_dims import UNIT_M, dim

from .core import H, SCALE, TILE, Part, box, merge, sweep, tiled_concrete_material
from .track_parts import _edge_reach, to_end_wall_shape
from .wall_parts import ELEV_STEPS, PIER_FOOT, WALL_W

# ---------------------------------------------------------------- 寸法（部品の 1 単位 ≈ 9px。高さ 1 単位 ≈ 7.8px）
MONO_BEAM_W = dim("monorail.beam_w", 0.85)  # 桁の幅（iss の地上の桁の画面の帯から測った値）
MONO_BEAM_TOP = dim("monorail.beam_top", 0.7)  # 桁の上面の高さ（way の高さから。iss の地上の桁は地面からこの高さまで）
MONO_ELEV_BEAM_D = dim("monorail.elev_beam_d", 1.6)  # 高架の桁の深さ（上面から。下面は way の高さより MONO_BEAM_TOP − これ だけ下）
MONO_TOP_T = 0.02         # 桁の上面の板（雪の絵で雪にする面）の厚み
MONO_POST = dim("monorail.post", 0.7)  # 高架の柱の太さ（正方形の 1 辺）。隣のタイルの柱と背中合わせになる
MONO_POST_U = dim("monorail.post_u", TILE / 2 - MONO_POST / 2)  # 柱の中心の横位置（経路の中心から。指定が無ければ柱の面をタイルの横の辺に合わせる）
MONO_ARM_D = dim("monorail.arm_d", 0.6)  # 腕（柱の頭から桁の下へ渡す梁）の深さ
MONO_ARM_EMBED = 0.1      # 腕の上面を桁の下面より上へ食い込ませる高さ（桁に隠れる）
# 門型の柱（描き分けのキー mono_gate。#525）。値は pak256 の規格（脚 12.0〜12.9m、梁の下面は地面から 7.6m）
MONO_GATE_INNER = dim("monorail.gate_inner", 12.0 / UNIT_M)  # 脚の内の面の、経路の中心からの距離
MONO_GATE_INNER_DIAG = dim("monorail.gate_inner_diag", 8.0 / UNIT_M)  # 斜め（桁に直交する向き）の門の、脚の内の面の距離。タイルに収める
MONO_GATE_POST = dim("monorail.gate_post", 0.9 / UNIT_M)     # 脚の太さ（正方形の 1 辺。梁の沿う向きの幅も同じ）
MONO_GATE_BEAM_BOT = dim("monorail.gate_beam_bottom", 7.6 / UNIT_M)  # 梁の下面の高さ（地面から）。上面は桁の下面に食い込む
# 跨座式の桁の持ち分を上へ広げる行数（桁の上面は地面から 0.72 = 画面で約 6px。余りを含む。#375）
MONO_RISE = 24 * SCALE
# 跨座式の桁を辺より長く残す余白（TALL_PAD より小さい）。0.15 だと角で端面が約 1px 外へ出て、0 だと継ぎ目に薄い点が出た（2026-11-27、#375）
MONO_TALL_PAD = 0.05

# ---------------------------------------------------------------- 色（打ち放しのコンクリートのまだらと汚し）
# 第 1 弾の高架の躯体・橋脚・壁（中性の灰 0.56〜0.60）と見分けるため、汚し（#154）を掛ける。ユーザーが案 A＋C を選んだ（2026-11-22。
# 見比べた案の絵の pak は削除した（34189c81 の addons/ami/rounds/ami_weather_calib.pak）。案を描いた道具 weather_calib.py は #351 で消した。a15b576 にある）:
#   A 色味: 桁と柱を少し暖かい灰（MONO_TINT）にし、柱を桁より暗くする（8%。差は #569 で広げた。下の MONO_BEAM_RGB・MONO_PIER_RGB）
#   C 地際の汚れ: 柱・腕を、柱の下端（地面より PIER_FOOT 下）から MONO_GRIME_SPAN の高さまで、下ほど暗くする（下端で 1 − MONO_GRIME 倍）
# まだら（±MONO_AMP、粒 MONO_GRAIN）は sheetlib の tiled_concrete_material（タイルの 1 辺を周期にした模様）で作る
# 桁と柱の見分け（#569。2026-12-09、ユーザーが案 A を選んだ・判断 295。リニアの高架の柱も一緒に変える・判断 296）:
# 明るさの差だけでは桁と柱が混ざって見えたので、桁を明るく、柱を暗くして差を広げた（桁 0.60 → 0.72、柱 0.497 → 0.40。色味は同じ）
MONO_BEAM_RGB = (0.72, 0.72, 0.70)
MONO_PIER_RGB = (0.40, 0.40, 0.385)
MONO_TINT = (1.04, 1.00, 0.92)
MONO_AMP = 0.067
MONO_GRAIN = 4.0
MONO_GRIME = 0.45
MONO_GRIME_SPAN = 3.5   # 部品の座標（高さ 1 単位 ≈ 7.8px）
MONO_SNOW_RGB = (0.92, 0.94, 0.97)


def mono_concrete(name, rgb, ground=None, grime_flat=False):
    """モノレールのコンクリートの材質を返す関数。ground（柱の下端の高さ）を渡すと地際の汚れを掛ける。
    grime_flat は汚れの高さを坂を当てる前の高さにする（tiled_concrete_material）"""
    grime = {} if ground is None else dict(grime=MONO_GRIME, grime_z=(ground, ground + MONO_GRIME_SPAN), grime_flat=grime_flat)
    return lambda: tiled_concrete_material(name, rgb, MONO_AMP, MONO_GRAIN, rough=0.9, tint=MONO_TINT, **grime)


_M_MONO_BEAM = mono_concrete("mono_beam", MONO_BEAM_RGB)
_M_MONO_TOP = mono_concrete("mono_top", MONO_BEAM_RGB)
# 高架の柱の材質（片側の柱と門型で同じ。地際の汚れは、柱の下端 = 地面より PIER_FOOT 下 から）
_M_MONO_PIER = mono_concrete("mono_pier", MONO_PIER_RGB, ground=-ELEV_STEPS * H - PIER_FOOT)

# 手前（画面の下）の向き。南（−y）と東（+x）が手前
_FRONT = Vector((1, -1))


def _beam_shape(z0):
    def shape(path, k):
        u = MONO_BEAM_W / 2 * k
        return sweep(path, [(-u, z0), (u, z0), (u, MONO_BEAM_TOP), (-u, MONO_BEAM_TOP)])
    return shape


def _top_shape(path, k):
    u = MONO_BEAM_W / 2 * k
    return sweep(path, [(-u, MONO_BEAM_TOP), (u, MONO_BEAM_TOP), (u, MONO_BEAM_TOP + MONO_TOP_T), (-u, MONO_BEAM_TOP + MONO_TOP_T)])


def monorail_parts(z0=0.0):
    """桁の部品。z0 は桁の下面の高さ（地上の版は 0、高架の版は MONO_BEAM_TOP − MONO_ELEV_BEAM_D）。
    どれも走行面（rail）の基準面に乗せる（分岐の絵で、分岐の経路の桁が描かれる）。
    高さのある部品（tall）にして、タイルの辺で切り、各タイルが自分の桁を地面より上まで描く（#375）。地面より高い桁を、奥のタイルが
    手前の隣の分まで延ばして描くと、隣との向きが違う並び（直角の曲がりの角、曲がりが続く所、T字・十字の隣）で、桁の端が出たり段が
    できたりする。行き止まりは、常電導の桁と同じ所までタイルの端の側へ延ばす（#1137）。横幅の扱いは "bed"（斜めは 1/√2）: 斜めと直線がタイルの辺で同じ幅の断面になる。thin は、半分だけ覆われた縁の画素を残す"""
    return (
        Part("mono_beam", "rail", "bed", _M_MONO_BEAM, to_end_wall_shape(_beam_shape(z0)), tall=True, thin=True),
        Part("mono_top", "rail", "bed", _M_MONO_TOP, to_end_wall_shape(_top_shape), tall=True, thin=True),
    )


def _snow_top(base, name):
    """柱の雪の材質: 夏の材質（base）の写しで、上を向いた面（坂で傾いた面も含む）だけを雪の色にする。側面は夏と同じ（#560・#1245）"""
    import bpy

    found = bpy.data.materials.get(name)
    if found:
        return found
    mat = base().copy()
    mat.name = name
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    color = nodes["Principled BSDF"].inputs["Base Color"]
    normal = nodes.new("ShaderNodeSeparateXYZ")
    links.new(nodes.new("ShaderNodeNewGeometry").outputs["Normal"], normal.inputs["Vector"])
    up = nodes.new("ShaderNodeMath")
    up.operation = "GREATER_THAN"
    up.inputs[1].default_value = 0.9
    links.new(normal.outputs["Z"], up.inputs[0])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    links.new(up.outputs[0], mix.inputs["Factor"])
    links.new(color.links[0].from_socket, mix.inputs[6])  # A（夏の色）
    mix.inputs[7].default_value = (*MONO_SNOW_RGB, 1)  # B（雪の色）
    links.new(mix.outputs[2], color)
    return mat


def _gate_snow_material():
    """跨座式・常電導の柱の雪の材質（門型の梁の上面・片側の脚と腕の上面）"""
    return _snow_top(_M_MONO_PIER, "mono_gate_snow")


# 雪の絵（TRACK_PROFILES の "snow_skin"）: 桁の上面の板と、柱（門型の梁 mono_gate_pier・片側の脚と腕 mono_pier）の上面を雪にする（#560・#1245）
MONO_PIER_SNOW_SKIN = {"mono_gate_pier": _gate_snow_material, "mono_pier": _gate_snow_material}
MONO_SNOW_SKIN = {"mono_top": ("mono_snow", MONO_SNOW_RGB, 0.9), **MONO_PIER_SNOW_SKIN}


def _near(path, q, tol=0.3):
    """点 q が折れ線 path の近く（tol 以内）にあるか"""
    for a, b in zip(path, path[1:]):
        d = b - a
        t = max(0.0, min(1.0, (q - a).dot(d) / d.length_squared)) if d.length_squared else 0.0
        if (a + d * t - q).length <= tol:
            return True
    return False


def _supports(paths):
    """腕を渡す所: (桁の上の点, 桁に沿う外向きの向き) の一覧。桁がタイルを出入りする辺の中点と、タイルの中で終わる桁の端"""
    half = TILE / 2
    out = []
    for o in (Vector((0, 1)), Vector((0, -1)), Vector((1, 0)), Vector((-1, 0))):
        if any(_near(p, o * half) for p in paths):
            out.append((o * half, o))
    inside = lambda q: max(abs(q.x), abs(q.y)) < half - 0.1
    for p in paths:
        for end, nxt in ((p[0], p[1]), (p[-1], p[-2])):
            if inside(end):
                out.append((Vector((end.x, end.y)), Vector((end.x - nxt.x, end.y - nxt.y)).normalized()))
    return out


def beam_pier_paths(paths):
    """行き止まりの、柱を立てる所を決める経路（モノレールと常電導。#724・#1137）。桁はタイルの中心より先へ延びるので（_to_end_wall）、
    柱と腕も、タイルの中心から延ばした桁の端へ移す。柱の外の面を桁の端にそろえる。
    経路が 1 本の行き止まりだけで、ほかのセルは paths をそのまま返す"""
    e = _edge_reach(paths[0]) if len(paths) == 1 else None
    if e is None:
        return paths
    reach, d = e
    return [[paths[0][0] - d * (reach - WALL_W - MONO_POST / 2)] + list(paths[0])]


def _pier_geometry(paths, side, z_beam):
    """柱と腕の形。side は front・back・center（柱を立てる側）、z_beam は桁の下面の高さ"""
    half = TILE / 2
    arm_top = z_beam + MONO_ARM_EMBED
    arm_bot = arm_top - MONO_ARM_D
    post_bot = -ELEV_STEPS * H - PIER_FOOT
    p = MONO_POST
    posts, arms = {}, []
    for q, o in _supports(paths):
        q, o = Vector((q.x, q.y)), Vector((o.x, o.y))
        t = Vector((-o.y, o.x))
        # 辺の上の腕は、タイルの内側へ柱の太さの半分だけ下げた線の上（隣のタイルの腕と背中合わせ）。タイルの中の端はその位置
        on_edge = abs(abs(q.dot(o)) - half) < 0.01
        line = q - o * (p / 2) if on_edge else q
        for s in (1, -1):
            front = (t * s).dot(_FRONT) > 0
            if side != "center" and front != (side == "front"):
                continue
            # 柱は、腕の線の上で、横位置 MONO_POST_U（既定はタイルの横の辺に面を合わせる。t の向きの位置が s × MONO_POST_U）
            c = line + t * (s * MONO_POST_U - line.dot(t))
            key = (round(c.x, 3), round(c.y, 3))
            posts[key] = c
            mid = (c + line) / 2
            length = (c - line).length + p / 2
            rot = math.atan2(t.y, t.x)
            arms.append(box(mid.x, mid.y, (arm_top + arm_bot) / 2, length, p, arm_top - arm_bot, rot=rot))
    geo = [box(c.x, c.y, (arm_top + post_bot) / 2, p, p, arm_top - post_bot) for c in posts.values()]
    return merge(geo + arms) if geo or arms else None


def _gate_frames(paths, ends=False):
    """門を立てる所: (桁の真下の点, 桁に沿う向き) の一覧。
    直線と行き止まり（出る辺が 1 つか、向かい合う 2 つ）はタイルの中央に 1 つ。曲がり（斜め）・T字・十字は規格に決まりが無い。
    ends が真なら、直線（向かい合う 2 辺。坂も）は中央でなく両端に 1 つずつ（辺から脚の太さの半分だけ内。隣のタイルの門と
    背中合わせになる。#550）。行き止まりと単独のタイルは中央のまま。
    曲がり（隣り合う 2 辺）は、2 つの辺の中点を結ぶ線（斜めの桁の向き）の中央に、桁に直交する門を毎タイル 1 つ置く
    （斜めは向きがそろう。曲がりの角にも短い門が立つ。脚の内は MONO_GATE_INNER_DIAG。_gate_geometry）。
    T字・十字などは、出る辺の 1 つ（北・西・東・南の順）に、辺から脚の太さの半分だけ内へ 1 つ"""
    half = TILE / 2
    supports = _supports(paths)
    edges = [(q, o) for q, o in supports if abs(abs(q.dot(o)) - half) < 0.01]
    straight = len(edges) == 2 and edges[0][1].dot(edges[1][1]) < -0.5
    if straight and ends:
        return [(q - o * (MONO_GATE_POST / 2), o) for q, o in edges]
    if len(edges) < 2 or straight:
        return [(Vector((0, 0)), (edges or supports)[0][1])] if supports else []
    if len(edges) == 2 and abs(edges[0][1].dot(edges[1][1])) <= 0.5:
        (q1, _), (q2, _) = edges
        return [((q1 + q2) / 2, (q2 - q1).normalized())]
    q, o = min(edges,key=lambda e: [(0, 1), (-1, 0), (1, 0), (0, -1)].index((round(e[1].x), round(e[1].y))))
    return [(q - o * (MONO_GATE_POST / 2), o)]


def _gate_geometry(c, o, z_beam):
    """門 1 つの形: 桁の両側の脚（地面の下 PIER_FOOT から梁の上面まで）と梁を、П 形の断面を桁に沿う向き o へ押し出した 1 つの閉じた形にする
    （脚と梁の箱を重ねて 1 つの物にすると、タイルの切り抜きの Boolean が脚と梁を消した。重ねないこと。#525）"""
    top = z_beam + MONO_ARM_EMBED
    ground = -ELEV_STEPS * H
    beam_bot = ground + MONO_GATE_BEAM_BOT
    post_bot = ground - PIER_FOOT
    # 斜めの向き（桁に直交する門）は、脚がタイルの中に収まるよう狭い値（タイルの中央から角までは約 9.3m で、規格の 12.0m は収まらない）
    inner = MONO_GATE_INNER_DIAG if abs(o.x) > 0.1 and abs(o.y) > 0.1 else MONO_GATE_INNER
    a, b = inner, inner + MONO_GATE_POST
    o = Vector((o.x, o.y, 0))
    t = Vector((-o.y, o.x, 0))
    c = Vector((c.x, c.y, 0))
    shape = [(-b, post_bot), (-a, post_bot), (-a, beam_bot), (a, beam_bot), (a, post_bot), (b, post_bot), (b, top), (-b, top)]
    n = len(shape)
    verts = [c + o * (s * MONO_GATE_POST / 2) + t * u + Vector((0, 0, z)) for s in (-1, 1) for u, z in shape]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return verts, faces


def monorail_gate_fills(z_beam=None, ends=False):
    """高架の版の門型の柱（TRACK_PROFILES の "cell_fills"。描き分けのキー mono_gate が使う。#525）。
    z_beam は桁の下面の高さ（無ければ跨座式の高架の桁）。ends は直線の門を両端に置く（キー mono_gate_ends。#550）"""
    if z_beam is None:
        z_beam = MONO_BEAM_TOP - MONO_ELEV_BEAM_D

    def maker(i):
        # 門は 1 つずつ別の物にする（i 番目の門が無いセルは作らない）
        def make(paths):
            # キーが無いときは前と同じ呼び方（_gate_frames を差し替えている側が壊れないように）
            frames = _gate_frames(paths, True) if ends else _gate_frames(paths)
            if i >= len(frames):
                return None
            geo = _gate_geometry(*frames[i], z_beam)
            return lambda path, k: geo
        return make
    # 部品の名前は片側の柱（mono_pier）と分ける: 雪の絵の差し替え（MONO_SNOW_SKIN）は部品の名前で引く
    return tuple((Part("mono_gate_pier", "rail", "gauge", _M_MONO_PIER, None), maker(i)) for i in range(2 if ends else 1))


def monorail_pier_fills(side, z_beam=None, pier_paths=None):
    """高架の版の柱と腕（TRACK_PROFILES の "cell_fills"）。セルの全部の経路から、桁が出入りする辺と端を求めて作る。
    z_beam は腕を渡す桁の下面の高さ（無ければ跨座式の高架の桁 MONO_BEAM_TOP − MONO_ELEV_BEAM_D。リニアの桁は maglev_parts が渡す。#371）。
    pier_paths は柱を立てる所を決める経路の一覧を作り替える関数（行き止まりの beam_pier_paths。#724・#1137）"""
    if z_beam is None:
        z_beam = MONO_BEAM_TOP - MONO_ELEV_BEAM_D

    def make(paths):
        geo = _pier_geometry(pier_paths(paths) if pier_paths else paths, side, z_beam)
        return None if geo is None else (lambda path, k: geo)
    return ((Part("mono_pier", "rail", "gauge", _M_MONO_PIER, None), make),)


# ================================================================ 懸垂式モノレール（#116）
# 手本は iss の懸垂式（refs の iss/src/way/monorail/suspended.dat と、配布物の suspended_g_<版>_rear/surface.png・suspended_e_<版>_*.png）:
#     - 地上の版（system_type=0）・高架の版（system_type=1）とも、way の絵に柱を持つ（別の柱の物は無い）。版は柱の側で front・center・back
#     - 桁は空中にあり、吊られた車両が桁の下を走る。iss の地上の桁は、下面が地面から約 25px、上面が約 35px、柱の頭（梁の上）が約 37〜40px
#     - 柱は、桁がタイルを出入りする辺ごとに、その辺の角に立つ。柱の頭から桁の上へ梁を渡す（center は両側の柱で門型）
#     - 高架の版は、同じ形の柱を下の地面まで延ばす
# AMI では、跨座式の高架の柱（_supports・_pier_geometry）と同じ並びで、梁を桁の上に渡す。柱はタイルの内側に面を合わせて立てる（跨座式と同じ）。
# 手前の側（南・東）の柱と梁は手前の絵（frontimage。車両の後に描く）、桁と奥の側の柱・梁は奥の絵に描く（iss の rear・surface と同じ分け方）。
# 桁の高さ: 最初は iss の地上の桁（下面 約 25px・上面 約 35px）に合わせたが、ユーザーが渡した懸垂式の車両（Higashiyama_1A）を
# 走らせると、屋根の吊り具の先と桁の下面の間が約 3px 空いた（pak128 の Schwebebahn は桁の下面が車両の屋根に接する）。
# 桁を 0.4（約 3px）下げて、吊り具が桁に届くようにした（2026-11-22。#116 の PR の画面）
SUSP_BEAM_BOT = dim("monorail.susp_beam_bottom", 2.8)  # 桁の下面の高さ（way の高さから。約 22px）
SUSP_BEAM_TOP = dim("monorail.susp_beam_top", 4.1)  # 桁の上面の高さ（約 32px）
# 桁の断面は I 形の鋼桁（#568。2026-12-09、ユーザーが案 c を選んだ・判断 306）。上の板・細いウェブ・下の走行面の板で、
# 跨座式のコンクリートの四角い桁を吊った形と見分けられる。桁の下面・上面の高さ（上の 2 つ）は変えない（車両の吊り具が届く高さ）。
# 案 a（箱桁 + 下のスリット）・案 b（逆 U 字の鋼桁）は、見分けが小さい・桁の内側が上から見えない、で選ばれなかった
SUSP_FLANGE_TOP_W = 1.3   # 上の板の幅
SUSP_FLANGE_TOP_T = 0.3   # 上の板の厚み（桁の上面から下へ）
SUSP_WEB_W = 0.28         # ウェブ（上下の板をつなぐ縦の板）の幅
SUSP_FLANGE_BOT_W = 0.9   # 下の走行面の板の幅
SUSP_FLANGE_BOT_T = 0.3   # 下の板の厚み（桁の下面から上へ）
SUSP_BEAM_RGB = (0.40, 0.42, 0.45)  # 桁の色（鋼。上面の板だけは雪の絵のためコンクリートの色のまま）
SUSP_ARM_D = 0.6          # 梁の深さ（桁の上に載る。柱の頭は桁の上面 + これ − 食い込み。約 36px）
SUSP_RISE = 50 * SCALE            # 持ち分を上へ広げる行数（柱の頭 約 39px と余り）

_M_SUSP_BEAM = mono_concrete("susp_beam", SUSP_BEAM_RGB)
_M_SUSP_TOP = mono_concrete("susp_top", MONO_BEAM_RGB)


def _susp_section(top=SUSP_BEAM_TOP):
    """I 形の断面の輪郭（u = 桁の中心線からの横、z = way の高さからの高さ。反時計回りの 12 点）。top は上面の高さ"""
    hb, hw, ht = SUSP_FLANGE_BOT_W / 2, SUSP_WEB_W / 2, SUSP_FLANGE_TOP_W / 2
    z1, z2 = SUSP_BEAM_BOT + SUSP_FLANGE_BOT_T, top - SUSP_FLANGE_TOP_T
    return ((-hb, SUSP_BEAM_BOT), (hb, SUSP_BEAM_BOT), (hb, z1), (hw, z1), (hw, z2), (ht, z2),
            (ht, top), (-ht, top), (-ht, z2), (-hw, z2), (-hw, z1), (-hb, z1))


def _susp_beam_shape(path, k):
    # 断面は 1 本の輪郭を押し出す（箱を並べて結合すると、面で接した所がタイルで切る処理で壊れて側面が消えた。#568 の試し）
    return sweep(path, [(u * k, z) for u, z in _susp_section()])


def _susp_top_shape(path, k):
    u = SUSP_FLANGE_TOP_W / 2 * k
    return sweep(path, [(-u, SUSP_BEAM_TOP), (u, SUSP_BEAM_TOP), (u, SUSP_BEAM_TOP + MONO_TOP_T), (-u, SUSP_BEAM_TOP + MONO_TOP_T)])


def suspended_parts():
    """懸垂式の桁の部品（高さのある部品。奥の絵に描く）。桁の斜めの幅を直線にそろえる（跨座式と同じ width="bed"。角で端面が外へ出ないよう
    thin も付ける。#373）。行き止まりは跨座式と同じ所まで延ばす（#1137）。走行面（rail）の基準面に乗せる（分岐の絵で、分岐の経路の桁が描かれる）"""
    return (
        Part("susp_beam", "rail", "bed", _M_SUSP_BEAM, to_end_wall_shape(_susp_beam_shape), tall=True, thin=True),
        Part("susp_top", "rail", "bed", _M_SUSP_TOP, to_end_wall_shape(_susp_top_shape), tall=True, thin=True),
    )



SUSP_SNOW_GROUP = "susp_snow"  # 雪の絵だけで作る部品のまとまり（TRACK_PROFILES の "snow_groups"）
SUSP_SNOW_CAP = 0.002          # 梁の雪の板の厚み（外形が変わらない薄さ）


def _susp_geometry(paths, side, post_bot, near, cap=False):
    """柱と梁の形のうち、手前の側（near が真）か奥の側（偽）の分。side は front・back・center（柱を立てる側）。
    行き止まりの柱と梁は、延ばした桁の端に立てる（beam_pier_paths。#1137）"""
    half = TILE / 2
    arm_bot = SUSP_BEAM_TOP - MONO_ARM_EMBED
    arm_top = arm_bot + SUSP_ARM_D
    p = MONO_POST
    posts, arms = {}, []
    for q, o in _supports(beam_pier_paths(paths)):
        q, o = Vector((q.x, q.y)), Vector((o.x, o.y))
        t = Vector((-o.y, o.x))
        on_edge = abs(abs(q.dot(o)) - half) < 0.01
        line = q - o * (p / 2) if on_edge else q
        # 奥の側の辺（北・西）の柱と梁は、タイルの外へ残す幅だけ外へ出す。背中合わせの隣の柱の側面が 1px 見えて筋になった（#659）。
        # MONO_TALL_PAD より外へ出すと、タイルで切る Boolean が重なった柱と梁を消す
        if on_edge and o.dot(_FRONT) < 0:
            line += o * MONO_TALL_PAD
        for s in (1, -1):
            front = (t * s).dot(_FRONT) > 0
            if side != "center" and front != (side == "front"):
                continue
            if front != near:
                continue
            c = line + t * (s * MONO_POST_U - line.dot(t))
            posts[(round(c.x, 3), round(c.y, 3))] = c
            mid = (c + line) / 2
            length = (c - line).length + p / 2
            arms.append((mid.x, mid.y, length, math.atan2(t.y, t.x), t * s))  # 終わりは、梁の外の端（柱の側）の向き
    geo = [box(c.x, c.y, (arm_top + post_bot) / 2, p, p, arm_top - post_bot) for c in posts.values()]
    if cap:  # 雪の絵: 梁の上面にだけ重ねる薄い板。柱の内側の面で止める（外の端から p × 3/4 削る。_susp_diagonal）
        # 柱の中にも見えない薄い板を入れて、外形の範囲を柱と梁の形にそろえる。手前の絵と奥の絵の振り分けは部品の範囲の中心で決まり
        # （near_camera）、梁の板だけだと、梁が奥の絵のときに雪の板が手前の絵に入った
        cut = p * 3 / 4
        geo = [box(c.x, c.y, arm_bot, p, p, SUSP_SNOW_CAP) for c in posts.values()]
        geo += [box(a - d.x * cut / 2, b - d.y * cut / 2, arm_top + SUSP_SNOW_CAP / 2, length - cut, p, SUSP_SNOW_CAP, rot=rot)
                for a, b, length, rot, d in arms]
        return merge(geo) if geo else None
    geo += [box(a, b, (arm_top + arm_bot) / 2, length, p, arm_top - arm_bot, rot=rot) for a, b, length, rot, _ in arms]
    return merge(geo) if geo else None


def _susp_pier_material(elevated):
    """懸垂式の柱と梁の材質。地上と高架で柱の下端が違うので、材質を分ける（地際の汚れの高さ）"""
    post_bot = (-ELEV_STEPS * H if elevated else 0.0) - PIER_FOOT
    return mono_concrete(f"susp_pier{'_elev' if elevated else ''}", MONO_PIER_RGB, ground=post_bot)


def _susp_snow_pier(elevated):
    """上を向いた面だけ雪にした柱と梁の材質（描く時に作る）"""
    return lambda: _snow_top(_susp_pier_material(elevated), f"susp_snow_pier{'_elev' if elevated else ''}")


def suspended_snow_skin(elevated=False):
    """懸垂式の雪の絵（TRACK_PROFILES の "snow_skin"）: 桁の上面の板と、柱・梁の上面を雪にする。側面と桁の脇は夏と同じ（#1258）。
    高架の center の奥の側の斜めのセルは、材質でなく雪だけの板にする（suspended_pier_fills）"""
    pier = _susp_snow_pier(elevated)
    return {"susp_top": ("susp_snow", MONO_SNOW_RGB, 0.9), "susp_pier_front": pier, "susp_pier_back": pier}


def _susp_diagonal(paths):
    """斜めのセル（経路がどれも斜めの直線）。L 字の角も同じセルの絵を使う（dat の image と diagonal が同じ）。
    直線・行き止まり・坂と、直線の経路が混じる T字・十字は偽"""
    return all(abs(p[-1].x - p[0].x) > 0.1 and abs(p[-1].y - p[0].y) > 0.1 for p in paths)


def suspended_pier_fills(side, elevated=False):
    """懸垂式の柱と梁（TRACK_PROFILES の "cell_fills"）。手前の側の分は Part.front（手前の絵）、奥の側の分は奥の絵。
    elevated なら、柱を高架の下の地面まで延ばす"""
    post_bot = (-ELEV_STEPS * H if elevated else 0.0) - PIER_FOOT
    pier = _susp_pier_material(elevated)

    cap = _susp_snow_pier(elevated)

    def maker(near, kind):
        def make(paths):
            # 高架の center の奥の側の斜めのセルは、柱の頭まで雪にすると、手前のタイルの奥の絵として後から描かれた雪が、奥の
            # タイルの柱の前に白い点で見えた。そのセルだけ、柱と梁は雪の材質にせず（diag）、梁の内側にだけ板を重ねる（snowcap）
            capped = elevated and side == "center" and not near and _susp_diagonal(paths)
            if capped != (kind != "pier"):
                return None
            geo = _susp_geometry(paths, side, post_bot, near, kind == "snowcap")
            return None if geo is None else (lambda path, k: geo)
        return make

    def part(kind, near, mat, group="body"):
        return Part(f"susp_{kind}_{'front' if near else 'back'}", "rail", "gauge", mat, None, group=group, tall=True, front=near)
    # 柱と梁は 1 つの形のまま（分けると夏の絵が変わる）
    return tuple((part("pier", near, pier), maker(near, "pier")) for near in (False, True)) + (
        (part("diag", False, pier), maker(False, "diag")),
        (part("snowcap", False, cap, SUSP_SNOW_GROUP), maker(False, "snowcap")))

# ---------------------------------------------------------------- モノレールの電化の way-object（給電レールと碍子。#116）
# 電車のモノレールの車両（ユーザーが渡した Higashiyama_1A など）は、電化した way でしか走らない。電化は own_waytype=electrified_track の
# way-object で付ける（本体の weg_t の IS_ELECTRIFIED）。物は方式ごとに 2 つ（2026-11-22、進捗管理の決定。#116）:
#   ami_monorail_power（跨座式用）: 桁の両の側面に給電レールと碍子
#   ami_monorail_suspended_power（懸垂式用）: 桁の下の板の縁（下面の両脇）に給電レールと、柱の所ごとに碍子
# way-object の絵は way の高さを基準に描かれ、桁の高さは方式で違うので、見た目が合うのはそれぞれの方式の way の上だけ（README）。
# 手前の側のレール・碍子は手前の絵（frontimage。車両の後に描く）、奥の側は奥の絵。桁は holdout（透明に描いて、後ろを隠す）で置き、
# 桁の向こうの奥のレールを隠す（way の絵の桁の上に、奥のレールが描かれないように）。画面で手前と奥の決まらない向き（経路が _FRONT に沿う）の
# レールは、両側とも奥の絵に描く
POWER_RAIL_W = 0.1        # 給電レールの横幅（画面で約 1px）
POWER_RAIL_H = 0.16       # 給電レールの高さ
POWER_INS = (0.16, 0.18, 0.26)  # 碍子（経路に沿う長さ・横幅・高さ）
POWER_INS_IN = 0.35       # 碍子をタイルの辺の中点からタイルの内へ寄せる量（辺ちょうどだと持ち分で半分に切られる）
POWER_STRADDLE_Z = 0.28   # 跨座式: 給電レールの下面の高さ（桁の側面の中ほど。桁の上面は MONO_BEAM_TOP）
POWER_SUSP_DROP = 0.04    # 懸垂式: 給電レールを桁の下面より下げる量（下面の縁にぶら下げる）
POWER_RISE = SUSP_RISE    # 持ち分を上へ広げる行数（懸垂式の桁の高さまで）

_M_POWER_RAIL = ("power_rail", (0.16, 0.16, 0.17), 0.5, 0.6)       # 鋼の給電レール（暗い灰色）
_M_POWER_INS = ("power_insulator", (0.86, 0.84, 0.76), 0.4, 0.0)   # 磁器の碍子（白に近い象牙色）


def _holdout():
    import bpy
    m = bpy.data.materials.get("power_beam_holdout")
    if m is None:
        m = bpy.data.materials.new("power_beam_holdout")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        ho = nt.nodes.new("ShaderNodeHoldout")
        nt.links.new(ho.outputs[0], out.inputs["Surface"])
    return m


def _holdout_no_shadow():
    """カメラからだけ見える holdout。影も照り返しも変えないので、重ねて置いても、残る画素の色は変わらない"""
    import bpy
    m = bpy.data.materials.get("power_beam_holdout_no_shadow")
    if m is None:
        m = bpy.data.materials.new("power_beam_holdout_no_shadow")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, mix = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(nt.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
        nt.links.new(nt.nodes.new("ShaderNodeHoldout").outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def _near_sign(path):
    """経路の右（sweep の u の正）が手前なら 1、左が手前なら -1、決まらなければ 0"""
    d = Vector((path[-1].x - path[0].x, path[-1].y - path[0].y))
    if d.length < 1e-6:
        return 0
    d.normalize()
    dot = Vector((d.y, -d.x)).dot(_FRONT)
    return 0 if abs(dot) < 1e-3 else (1 if dot > 0 else -1)


def _power_spec(suspended):
    """方式ごとの (桁の半幅, 桁の下面, 桁の上面, レールの横の範囲 (内, 外), レールの高さの範囲 (下, 上))"""
    if suspended:
        u = SUSP_FLANGE_BOT_W / 2  # 給電レールは、下の走行面の板の縁にぶら下げる（#568）
        z1 = SUSP_BEAM_BOT - POWER_SUSP_DROP
        return u, SUSP_BEAM_BOT, SUSP_BEAM_TOP + MONO_TOP_T, (u - POWER_RAIL_W, u), (z1 - POWER_RAIL_H, z1 + POWER_SUSP_DROP)
    u = MONO_BEAM_W / 2
    return u, MONO_BEAM_TOP - MONO_ELEV_BEAM_D, MONO_BEAM_TOP + MONO_TOP_T, (u, u + POWER_RAIL_W), (POWER_STRADDLE_Z, POWER_STRADDLE_Z + POWER_RAIL_H)


def power_parts(suspended):
    """電化の way-object の部品（TRACK_PROFILES の "track_parts"）: 桁の holdout と、手前・奥の給電レール。
    行き止まりは桁と同じ所まで延ばす（#1137）。
    thin の部品は、render_layers が thin の部品だけで描き直して足すので、thin でない holdout では隠れない（#1145）。そこで、
    - 奥と決まる側のレールは thin にしない（桁に隠れて見えないので、描き直して足さない）
    - T字・十字と分岐の絵（Part.junction）だけ、影の出ない thin の holdout を奥・手前の両方の絵に足し、ほかの経路の桁の上の面を
      レールが横切らないようにする。経路が 1 本のセルに足すと、斜めの手前の碍子が 2px 欠ける"""
    _, zb, zt, (ui, uo), (z0, z1) = _power_spec(suspended)

    def beam(path, k):
        if suspended:  # 桁の形の holdout も I 形の断面（#568）
            return sweep(path, [(u * k, z) for u, z in _susp_section(zt)])
        u = _power_spec(suspended)[0] * k
        return sweep(path, [(-u, zb), (u, zb), (u, zt), (-u, zt)])

    def rail(*which):  # which: "near"（手前の側）・"far"（奥の側）・"both"（手前と奥の決まらない向きの両側）
        def shape(path, k):
            s = _near_sign(path)
            sides = [g for w, g in (("near", s), ("far", -s)) if w in which] if s else ([1, -1] if "both" in which else [])
            geo = [sweep(path, [(g * ui * k, z0), (g * uo * k, z0), (g * uo * k, z1), (g * ui * k, z1)][::g])
                   for g in sides]
            return merge(geo) if geo else None
        return shape

    def rail_part(name, *which, **kw):
        return Part(name, "rail", "gauge", _M_POWER_RAIL, to_end_wall_shape(rail(*which)), tall=True, **kw)

    def junction_hold(name, **kw):
        p = Part(name, "rail", "gauge", _holdout_no_shadow, to_end_wall_shape(beam), tall=True, thin=True, **kw)
        return replace(p, shape=lambda path, k: None, junction=p)
    hold = Part("power_beam_hold", "rail", "gauge", _holdout, to_end_wall_shape(beam), tall=True)
    front = rail_part("power_rail_front", "near", thin=True, front=True)
    return (
        hold,
        junction_hold("power_beam_hold_back"),
        junction_hold("power_beam_hold_front", front=True),
        rail_part("power_rail_far", "far"),
        rail_part("power_rail_back", "both", thin=True),
        front,
    )


def power_insulator_fills(suspended):
    """碍子（TRACK_PROFILES の "cell_fills"）。桁がタイルを出入りする辺の中点（と桁の端）から少し内の、桁の両脇に 1 つずつ。
    手前の側は手前の絵、奥の側は奥の絵（手前と奥の決まらない向きは両方とも奥）。
    行き止まりの桁の端では、桁の端に立つ柱の真ん中の所（beam_pier_paths の始点）に付ける（#1137）"""
    u, zb, _, (ui, uo), (z0, z1) = _power_spec(suspended)
    L, W, Hh = POWER_INS
    if suspended:  # 桁の下面から下へぶら下げる
        zc, off = zb - Hh / 2, u - W / 2
    else:  # 桁の側面から外へ出す（レールを支える）
        zc, off = (z0 + z1) / 2, u + W / 2

    def maker(near):
        def make(paths):
            geo = []
            pier_paths = beam_pier_paths(paths)
            for q, o in _supports(pier_paths):
                q, o = Vector((q.x, q.y)), Vector((o.x, o.y))
                t = Vector((-o.y, o.x))
                at_post = pier_paths is not paths and max(abs(q.x), abs(q.y)) < TILE / 2 - 0.01  # 行き止まりの桁の端
                c0 = q if at_post else q - o * POWER_INS_IN
                for s in (1, -1):
                    dot = (t * s).dot(_FRONT)
                    if (dot > 1e-3) != near:
                        continue
                    c = c0 + t * (s * off)
                    geo.append(box(c.x, c.y, zc, L, W, Hh, rot=math.atan2(o.y, o.x)))
            if not geo:
                return None
            g = merge(geo)
            return lambda path, k: g
        return make
    return tuple((Part(f"power_ins_{'front' if near else 'back'}", "rail", "gauge", _M_POWER_INS, None, tall=True, front=near), maker(near))
                 for near in (False, True))
