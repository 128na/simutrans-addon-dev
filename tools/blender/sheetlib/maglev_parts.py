"""リニア（maglev）の部品（超電導の床・ガイド、常電導の T 字の桁、チューブ式の床とチューブの骨組み。#371）。
TRACK_PROFILES の "track_parts"・"cell_fills"・"snow_skin" に渡す（共通の描画の道具 sheetlib の一部。tools/README.md）。

手本は iss のリニア（refs の iss/src/way/maglev/・way-object/maglev/linear_guide.dat と、配布物の合成済みの絵）と、チューブ式は
marine_express（refs の marine_express_1.1。ユーザーのアドオン、WTFPL）。超電導の寸法は配布物の東西のセルを縦に走査して測り、
常電導の桁とチューブの太さは、AMI のシートを手本と同じ倍率で並べて合わせた（タイルの 1 辺は 10 単位）:
    - 超電導（guideway）: 床と防音壁（壁の高さ 1.9）は way の絵。U 字の側壁（厚さ 0.3、高さ 0.4、壁の中心の間 1.56）は
      ガイドの way-object（電化を兼ねる）。AMI では床を線路の基盤の版の上に置き、防音壁は線路の側壁の位置で高さだけ変える（render.py）
    - 常電導（beam）: T 字の桁（上の幅 1.7、高さ 0.4）。高架の版は桁を下へ深くし、柱と腕は跨座式モノレールと同じ並び（monorail_parts。行き止まりだけ延ばした桁の端へ移す。beam_pier_paths）
    - チューブ式（tube）: 床と中央の溝の way（版と側壁は線路の基盤の版と同じ）と、重ねるチューブの way-object（径 6.4）。
      手本のチューブは透ける輪だが、AMI のシートは 2 値（cells.make_sheet の alpha=False）なので、ガラスの殻と輪の 2 層を描いて重ねる（アドオンの合成。AMI は addons/ami/blender/tube_glass.py。軌道と平行な縦の枠は無い。#443）
"""
import math

from mathutils import Vector

from .core import PATH_EXT, SCALE, TILE, Part, along, box, merge, sweep, tiled_concrete_material
from .monorail_parts import MONO_POST, MONO_SNOW_RGB, _near_sign, mono_concrete
from .track_parts import _edge_reach, to_edge_shape
from .wall_parts import WALL_W

# ---------------------------------------------------------------- 超電導の床（way の track_parts）
MAG_FLOOR_U = 2.15        # 床の半幅（線路の側壁の内側 WALL_U まで）
MAG_FLOOR_T = 0.06        # 床の板の厚み（路盤の面から）
MAG_TROUGH_U = 0.63       # 車両の走る溝の半幅（ガイドの側壁の内側まで）
MAG_WALL_H = 1.9          # 防音壁の高さ（iss の壁の高さ。線路の側壁 WALL_H 1.2 より高い）。笠木の帯の高さは render.py の MAG_WALL_BANDS（この値を超えないことを assert で見る）
MAG_WALL_RISE = 18 * SCALE  # 防音壁の持ち分を上へ広げる行数（壁の高さ 約 15px と余り。線路の WALL_RISE は 11）

MAG_TROUGH_RGB = (0.46, 0.46, 0.45)
_M_MAG_TROUGH = lambda: tiled_concrete_material("mag_trough", MAG_TROUGH_RGB, 0.08, 3.0, rough=0.9)  # noqa: E731


def _mag_slab(u, z0, z1):
    def shape(path, k):
        return sweep(path, [(-u * k, z0), (u * k, z0), (u * k, z1), (-u * k, z1)])
    return shape


def _strips(u0, u1, z0, z1):
    """経路の両側の帯（横 u0〜u1、高さ z0〜z1）"""
    def shape(path, k):
        return merge([sweep(path, [(s * u0 * k, z0), (s * u1 * k, z0), (s * u1 * k, z1), (s * u0 * k, z1)][::s]) for s in (1, -1)])
    return shape


MAG_STRIP = (0.63, 1.45, 0.06, 0.12)  # 溝の両脇の桁の帯（横の内・外、高さの下・上。#373。iss の床と桁の 2 色）


def guideway_parts(floor, strip):
    """超電導の way の床: 防音壁の間の板と、車両の走る溝の暗い帯。路盤の面（bed）の基準面に乗せる（基盤・防音壁と同じ）。
    floor は床の材質、strip は溝の両脇の桁の帯の材質（値は呼ぶ側のアドオンが持つ。render.py）"""
    return (
        Part("mag_floor", "bed", "bed", floor, to_edge_shape(_mag_slab(MAG_FLOOR_U, 0.0, MAG_FLOOR_T))),
        Part("mag_trough", "bed", "bed", _M_MAG_TROUGH, to_edge_shape(_mag_slab(MAG_TROUGH_U, MAG_FLOOR_T, MAG_FLOOR_T + 0.004))),
        Part("mag_bedstrip", "bed", "bed", strip, to_edge_shape(_strips(*MAG_STRIP))),
    )


# 雪の絵: 床の板と溝を雪にする（防音壁は線路の壁と同じく夏と同じ）
MAG_SNOW = ("mag_snow", MONO_SNOW_RGB, 0.9)
GUIDEWAY_SNOW_SKIN = {"mag_floor": MAG_SNOW, "mag_trough": ("mag_snow_trough", (0.80, 0.84, 0.90), 0.9)}

# ---------------------------------------------------------------- 超電導のガイド（way-object の track_parts）
GUIDE_IN, GUIDE_OUT = 0.63, 0.93   # 側壁の内側・外側の面（経路から。壁の厚さ 0.3、中心の間 1.56）
GUIDE_H = 0.4                      # 側壁の高さ（床の上面から）
COIL_T = 0.025                     # 側壁の内側の面のコイルの板の厚み
COIL_Z = (0.08, 0.34)              # コイルの板の高さの範囲（床の上面から）
GUIDE_RISE = 11 * SCALE            # 持ち分を上へ広げる行数（側壁の高さ 約 4px と余り。線路の WALL_RISE と同じ）

_M_COIL = ("mag_coil", (0.12, 0.13, 0.16), 0.5, 0.4)   # 浮上・案内のコイル（暗い紺の灰）


def _sides(path, near):
    """経路の手前（near）か奥の側（sweep の u の符号の一覧）。手前と奥の決まらない向き（経路が画面の縦）は両側とも奥"""
    s = _near_sign(path)
    return [s if near else -s] if s else ([] if near else [1, -1])


def _guide_side(near, u0, u1, z0, z1):
    """経路の手前（near）か奥の側（_sides）の、u0〜u1・z0〜z1 の帯"""
    def shape(path, k):
        path = _to_end_wall(path)[0]
        geo = [sweep(path, [(g * u0 * k, z0), (g * u1 * k, z0), (g * u1 * k, z1), (g * u0 * k, z1)][::g])
               for g in _sides(path, near)]
        return merge(geo) if geo else None
    return shape


def _coil_plates(near, pitch, length):
    """コイルを、経路に pitch おきの長さ length の板で作る（#373。iss のガイドの内側の面の並び）"""
    def shape(path, k):
        z, h = MAG_FLOOR_T + sum(COIL_Z) / 2, COIL_Z[1] - COIL_Z[0]
        path, added = _to_end_wall(path)
        # 延ばした行き止まりは、元の始点（タイルの中心）から pitch の倍数の所に板が来るようにする（直線の板の並びとそろう）
        first = PATH_EXT % pitch if added is None else added % pitch
        geo = [box(p.x + g * (GUIDE_IN - 0.02) * k * math.sin(a), p.y - g * (GUIDE_IN - 0.02) * k * math.cos(a), z, length, 0.05, h, rot=a)
               for g in _sides(path, near) for p, a in along(path, pitch, first)]
        return merge(geo) if geo else None
    return shape


def _to_end_wall(path):
    """行き止まりの経路（始点がタイルの中）の始点を、超電導の way の端の壁の内側の面の位置まで延ばす。(経路, 延ばした後の始点から元の始点まで) を返す。
    ガイドは超電導の床と防音壁に重ねるので、タイルの中心で止めると端の壁の手前で途切れて見える。常電導の桁も、ガイドを重ねるので同じ所まで
    延ばす（#684）。ほかの経路はそのまま (経路, None)"""
    e = _edge_reach(path)
    if e is None:
        return path, None
    reach, d = e
    return [path[0] - d * (reach - WALL_W)] + list(path), reach - WALL_W


def guide_parts(guide, coil):
    """guide は側壁の材質、coil はコイルの板の (間隔, 長さ)（値は呼ぶ側のアドオンが持つ。render.py）。
    ガイドの way-object の部品: U 字の側壁と内側のコイル。手前の側は手前の絵（frontimage）、奥の側は奥の絵。
    way-object の絵は way の高さを基準に描かれるので、床の上面（MAG_FLOOR_T）から立てる"""
    z0, z1 = MAG_FLOOR_T, MAG_FLOOR_T + GUIDE_H
    c0, c1 = MAG_FLOOR_T + COIL_Z[0], MAG_FLOOR_T + COIL_Z[1]
    out = []
    for near in (False, True):
        tag = "front" if near else "back"
        out.append(Part(f"mag_guide_{tag}", "bed", "bed", guide, _guide_side(near, GUIDE_IN, GUIDE_OUT, z0, z1), tall=True, front=near))
        out.append(Part(f"mag_coil_{tag}", "bed", "bed", _M_COIL, _coil_plates(near, *coil), tall=True, front=near, thin=True))
    return tuple(out)


# ---------------------------------------------------------------- 常電導（T 字の桁）
BEAM_TOP = 0.4            # 桁の上面の高さ（way の高さから）
BEAM_FLANGE_U = 0.85      # 上の板の半幅（上の幅 1.7。車両 marine_express の画像の幅 ≒ 1.66 に合わせた。#683。前は 1.2）
BEAM_FLANGE_T = 0.18      # 上の板の厚み
BEAM_WEB_U = 0.45         # 腹の半幅（板の幅に合わせて 0.3 から広げた。#683）
BEAM_ELEV_D = 1.6         # 高架の桁の深さ（上面から。跨座式の MONO_ELEV_BEAM_D と同じ）
TOP_T = 0.02              # 上面の板（雪の絵で雪にする面）の厚み
MAG_BEAM_RGB = (0.62, 0.62, 0.60)

_M_MAG_BEAM = mono_concrete("mag_beam", MAG_BEAM_RGB)


BEAM_EDGE = (0.68, 0.85, 0.421, 0.432)  # 上面の両縁の鋼の帯（横の内・外、高さの下・上。#373。iss の縁の青灰。帯の幅 0.17 は変えず外へ。#683）


def beam_pier_paths(paths):
    """常電導の高架の行き止まりは、柱を立てる経路を桁の端の側へ延ばす（monorail_pier_fills の pier_paths。#724）。
    桁はタイルの中心より先へ延びるので（_to_end_wall）、柱と腕をタイルの中心から延ばした桁の端へ移す。柱の外の面を桁の端にそろえる。
    経路が 1 本の行き止まりだけで、ほかのセルは変えない"""
    e = _edge_reach(paths[0]) if len(paths) == 1 else None
    if e is None:
        return paths
    reach, d = e
    return [[paths[0][0] - d * (reach - WALL_W - MONO_POST / 2)] + list(paths[0])]


def beam_parts(z0, top, edge):
    """top は上面の材質、edge は上面の両縁の帯の材質（値は呼ぶ側のアドオンが持つ。render.py）。
    常電導の T 字の桁。z0 は腹の下面の高さ（地上は 0、高架は BEAM_TOP − BEAM_ELEV_D）。走行面（rail）の基準面に乗せる"""
    fz = BEAM_TOP - BEAM_FLANGE_T

    # 行き止まりは、重ねたガイドと同じ所まで延ばす（タイルの中心で止めると、ガイドが桁の端より先に突き出る。#684）
    def ends(shape):
        return lambda path, k: shape(_to_end_wall(path)[0], k)

    return (
        Part("mag_beam_web", "rail", "gauge", _M_MAG_BEAM, ends(_mag_slab(BEAM_WEB_U, z0, fz))),
        Part("mag_beam", "rail", "gauge", _M_MAG_BEAM, ends(_mag_slab(BEAM_FLANGE_U, fz, BEAM_TOP))),
        Part("mag_beam_top", "rail", "gauge", top, ends(_mag_slab(BEAM_FLANGE_U, BEAM_TOP, BEAM_TOP + TOP_T))),
        Part("mag_beam_edge", "rail", "gauge", edge, ends(_strips(*BEAM_EDGE))),
    )


BEAM_SNOW_SKIN = {"mag_beam_top": MAG_SNOW}

# ---------------------------------------------------------------- チューブ式（床と溝の軌道、チューブの way-object）
# 手本は marine_express（ユーザーのアドオン。WTFPL）: 軌道は広い床と中央の溝 1 本で、版（single・back・center・front）は線路と同じ側壁。
# チューブは軌道に重ねる way-object（輪の骨組み）。高架の躯体と側壁は超電導・線路の基盤の版と同じ（render.py）
TUBE_GROOVE_U = 0.22      # 中央の溝の半幅
TUBE_R = 3.2              # チューブの半径（径 6.4。側壁（線路の側壁と同じ位置・高さ 1.2）を包む）
TUBE_ZC = 1.2             # チューブの中心の高さ（床の上面から。輪は床の上面より上だけを描く）
TUBE_RING_T = 0.22        # 輪の太さ（半径の向き）
TUBE_RING_W = 0.36        # 輪の太さ（経路に沿う向き。辺に立てるので、隣のタイルと半分ずつ 0.18 になる。0.24 だと半分の太さが約 1px で、辺の片側の輪が描画で落ちた）
TUBE_SEG = 8              # 輪の 1 側（床の上面の端から頂点まで）の分け数
TUBE_RISE = 48 * SCALE    # 持ち分を上へ広げる行数（チューブの頂点 約 35px と余り）

TUBE_CURB = (0.28, 0.95, 0.06, 0.24)  # 溝の両脇の低い桁（横の内・外、高さの下・上。#373。marine_express の中央の桁）


def tube_track_parts(floor, groove, curb):
    """チューブ式の way の床: 側壁の間の板と、中央の溝の暗い帯。路盤の面（bed）の基準面に乗せる（超電導の床と同じ）。
    floor・groove は床と溝の材質、curb は溝の両脇の低い桁の材質（値は呼ぶ側のアドオンが持つ。render.py）"""
    return (
        Part("mag_floor", "bed", "bed", floor, to_edge_shape(_mag_slab(MAG_FLOOR_U, 0.0, MAG_FLOOR_T))),
        Part("mag_tgroove", "bed", "bed", groove, to_edge_shape(_mag_slab(TUBE_GROOVE_U, MAG_FLOOR_T, MAG_FLOOR_T + 0.004))),
        Part("mag_tcurb", "bed", "bed", curb, to_edge_shape(_strips(*TUBE_CURB))),
    )


TUBE_SNOW_SKIN = {"mag_floor": MAG_SNOW, "mag_tgroove": ("mag_snow_groove", (0.80, 0.84, 0.90), 0.9)}


def _ring_angles():
    """輪の 1 側の角（水平から。下の端は床の上面の高さ、上の端は頂点 90°）"""
    a0 = math.degrees(math.asin(max(-1.0, -TUBE_ZC / TUBE_R)))
    return [a0 + (90.0 - a0) * i / TUBE_SEG for i in range(TUBE_SEG + 1)]


def _ring_half(p, ang, g, k):
    """経路の点 p（向き ang）の、側 g（1 は sweep の u の正）の半分の輪。断面は TUBE_RING_W × TUBE_RING_T の四角を、円に沿って押し出す"""
    d = Vector((math.cos(ang), math.sin(ang), 0.0))
    n = Vector((d.y, -d.x, 0.0))
    c = Vector((p.x, p.y, MAG_FLOOR_T + TUBE_ZC))
    rings = []
    for a in _ring_angles():
        r = math.radians(a)
        radial = n * (g * math.cos(r) * k) + Vector((0, 0, math.sin(r)))
        radial.normalize()
        pos = c + n * (g * TUBE_R * math.cos(r) * k) + Vector((0, 0, TUBE_R * math.sin(r)))
        w = d * (TUBE_RING_W / 2)
        t = radial * (TUBE_RING_T / 2)
        rings.append([pos - w - t, pos + w - t, pos + w + t, pos - w + t])
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(len(rings) - 1):
        for j in range(4):
            j2 = (j + 1) % 4
            faces.append((i * 4 + j, i * 4 + j2, (i + 1) * 4 + j2, (i + 1) * 4 + j))
    faces.append((3, 2, 1, 0))
    last = (len(rings) - 1) * 4
    faces.append((last, last + 1, last + 2, last + 3))
    # 面を外向きにする: 始めの蓋 (3, 2, 1, 0) の向きは −(d × 半径の向き)。それが進む向き（輪に沿う接線）の逆でなければ、全部の面を裏返す
    # （側 g が負だと鏡に映した形になり、裏返る。裏返った形はタイルで切るときに消える）
    tangent = sum(rings[1], Vector()) / 4 - sum(rings[0], Vector()) / 4
    rad0 = (rings[0][3] - rings[0][0]).normalized()
    if d.cross(rad0).dot(tangent) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return verts, faces


def _tile_ends(path, half=TILE / 2):
    """タイルの中の経路の始点と終点（辺との交点）の (点, 向きの角) の 2 つ。タイルは辺 2 * half の四角。経路はタイルの外へ延ばしてある"""
    d = (path[-1] - path[0]).normalized()
    lo, hi = -1e9, 1e9
    for a in (0, 1):
        if abs(d[a]) > 1e-9:
            t0, t1 = (-half - path[0][a]) / d[a], (half - path[0][a]) / d[a]
            lo, hi = max(lo, min(t0, t1)), min(hi, max(t0, t1))
    ang = math.atan2(d.y, d.x)
    return [(path[0] + d * t, ang) for t in (lo, hi)]


def _tube_rings(near, skip_diag=False):
    """チューブの輪の、手前か奥の側の半分。輪はタイルの辺（腕の端）に立てる: 隣のタイルの輪と半分ずつで 1 本に見える（1 タイルに 1 本。
    #443、判断 153。手本の iss の marine と同じ）。斜めのタイルは辺の中点。輪の面は経路の向きに直角（_ring_half）。
    skip_diag は斜めの経路に輪を作らない（T字・十字で、斜めの枝の輪を除くとき）"""
    def shape(path, k):
        d = (path[-1] - path[0]).normalized()
        if skip_diag and abs(d.x) > 1e-3 and abs(d.y) > 1e-3:
            return None
        geo = [_ring_half(p, ang, g, k) for g in _sides(path, near) for p, ang in _tile_ends(path)]
        return merge(geo) if geo else None
    return shape


GLASS_T = 0.15            # ガラスの殻の厚み（薄いと、タイルで切る boolean が空になる）
GLASS_TOP_DEG = 88.0      # ガラスの殻の上の端の角。頂点（90°）まで届かせない（縦向きの斜めは両側の殻が頂点で接し、重なった面で boolean が空になる）


def _glass_half(near):
    """ガラスの殻: 輪と同じ円の、手前か奥の側の半分の薄い殻。床の上面の高さから頂点の手前まで"""
    angles = _ring_angles()[:-1] + [GLASS_TOP_DEG]

    def shape(path, k):
        geo = []
        for g in _sides(path, near):
            outer = [(g * TUBE_R * math.cos(math.radians(a)) * k, MAG_FLOOR_T + TUBE_ZC + TUBE_R * math.sin(math.radians(a))) for a in angles]
            inner = [(g * (TUBE_R - GLASS_T) * math.cos(math.radians(a)) * k, MAG_FLOOR_T + TUBE_ZC + (TUBE_R - GLASS_T) * math.sin(math.radians(a)))
                     for a in reversed(angles)]
            prof = outer + inner
            geo.append(sweep(path, prof if g > 0 else prof[::-1]))
        return merge(geo) if geo else None
    return shape


def tube_glass_parts(glass):
    """ガラスの殻の部品（チューブの way-object。半透明にするのはアドオンの合成。render.py の tube_cover_sheet）。
    輪と同じく、手前の側の半分は手前の絵（frontimage）、奥の側は奥の絵"""
    return tuple(Part(f"mag_tube_glass_{'front' if near else 'back'}", "bed", "bed", glass, _glass_half(near),
                      tall=True, front=near, thin=True)
                 for near in (False, True))


def tube_frame_parts(frame, skip_diag=False):
    """frame は輪の材質（値は呼ぶ側のアドオンが持つ。render.py）。チューブの way-object の部品: 輪だけ（軌道と平行な縦の枠は、
    ユーザーの判断 149 で外した。#443）。手前の側の半分は手前の絵（frontimage）、奥の側は奥の絵。床の上面から立てる（ガイドと同じ）。
    skip_diag は斜めの経路に輪を作らない（T字・十字の絵に使う）"""
    return tuple(Part(f"mag_tube_ring_{'front' if near else 'back'}", "bed", "bed", frame, _tube_rings(near, skip_diag),
                      tall=True, front=near, thin=True)
                 for near in (False, True))
