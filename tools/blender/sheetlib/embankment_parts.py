"""盛土の way（sheetlib の embankment_sheet）と建物（embankment_building）で共通の、法枠の向きと上の平らな面（共通の描画の道具 sheetlib の一部。tools/README.md。AMI #1352）。

法枠の線は、斜面の水平線（同じ高さの線）と、斜面を下る線にそろえる。東西南北へ下る面はタイルの辺に平行な枠、45 度へ下る面（角・閉じた斜め）は 45 度回した枠で（way の 2 段の坂は 45 度へ下るが、平らな所と向きをそろえて辺に平行。#1396）、
水平の枠はどちらも高さ H / 2 おきに来るので、面の折れ目でも隣のタイルとの境でも線がつながる。
"""
import numpy as np
from mathutils import Vector

from .core import H, TILE, make_material, material, mesh_object
from .road_parts import CURB_W

# 法面の材質（呼ぶ側の mat_skin が名前で法枠に替える。素の色は芝）。枠の軸が違うだけで、色・幅・粒は同じ物を渡す
EMBANKMENT_MAT = ("embankment", (0.16, 0.30, 0.07))   # 枠がタイルの辺に平行（東西南北へ下る面と、縦の面）
EMBANKMENT_DIAG_MAT = ("embankment_diag", EMBANKMENT_MAT[1])   # 枠を 45 度回す（北東・南西へ下る面。#852）
EMBANKMENT_DIAG_MIRROR_MAT = ("embankment_diag_mirror", EMBANKMENT_MAT[1])   # 同じく、軸が東西に鏡（北西・南東へ下る面。#852）


def align_lattice(ob):
    """法面の形 ob（材質は EMBANKMENT_MAT の 1 つ。坂を当てた後に呼ぶ）の、45 度の向きへ下る面（角）の材質を、枠を 45 度回した物に替える。
    way の坂のセルは呼ぶ側が渡さない（2 段の坂は 45 度へ下るが、平らな所・1 段の坂と枠の向きをそろえる。#1396）。建物の坂の脇の面（下る向きは辺から約 26 度）は、枠をタイルの辺（道路の縁）に平行なままにする: 水平線に厳密に合わせると、
    坂のタイルだけ枠の向きが変わり、前後の平らなタイルと線が折れて継ぎ接ぎに見えた。縦の面・平らな面も替えない"""
    me = ob.data
    slots = {}
    for poly in me.polygons:
        nx, ny, nz = poly.normal
        if nz < 0.2 or min(abs(nx), abs(ny)) < 0.9 * max(abs(nx), abs(ny)) or abs(nx) < 1e-3:   # 隣へ延ばした縁の点で面が少し傾く（_emb_solid）ので 0.9
            continue
        spec = EMBANKMENT_DIAG_MAT if nx * ny > 0 else EMBANKMENT_DIAG_MIRROR_MAT
        if spec[0] not in slots:
            slots[spec[0]] = len(me.materials)
            me.materials.append(material(*spec))
        poly.material_index = slots[spec[0]]


def clip_poly(poly, g):
    """多角形 poly（点は (x, y) か (x, y, z)）を g(p) >= 0 の側だけ残す"""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, b = g(p), g(q)
        if a >= 0:
            out.append(p)
        if a > 0 > b or a < 0 < b:
            t = a / (a - b)
            out.append(tuple(c + (d - c) * t for c, d in zip(p, q)))
    return out


def paved_top(tops, top, paving, curb):
    """上端（top 段）の平らな面を歩道の見た目にする（#1172）: 法面との境から幅 CURB_W を縁石、残りを敷石にする。tops は (境の一次式, 多角形) の一覧で、
    一次式の値（段）が top に等しい線が法面との境。法面の無い面（箱の上）は一次式を None にし、全部を敷石にする。
    隣のマスとの境には縁を引かない（並べた上の面がつながる）。
    高さは、多角形の点が z を持てばその高さ（隣へ延ばした縁の点は少し下がる。側面の上の辺とそろい、輪郭が変わらない）、無ければ上端"""
    half = TILE / 2
    for name, spec, part in (("top_curb", curb, -1), ("top_paving", paving, 1)):
        verts, faces = [], []
        for f, poly in tops:
            if f is None:
                piece = poly if part > 0 else []
            else:
                # f は一次式なので、勾配の大きさで割ると境の直線からの距離になる
                grad = np.hypot(f((1, 0)) - f((0, 0)), f((0, 1)) - f((0, 0)))
                piece = clip_poly(poly, lambda p: part * ((f(p) - top) / grad - CURB_W))
            if len(piece) >= 3:
                faces.append(tuple(range(len(verts), len(verts) + len(piece))))
                verts += [Vector((p[0], p[1], p[2] if len(p) > 2 else H * top)) for p in piece]
        if not faces:
            continue
        # まだらの粒の大きさは物の外形で決まるので、使わない頂点を四隅に足して、歩道の敷石の板とおおよそ同じ 1 タイルの大きさにする
        verts += [Vector((x, y, H * top)) for x in (-half, half) for y in (-half, half)]
        mesh_object(name, verts, faces, make_material(spec, name))
