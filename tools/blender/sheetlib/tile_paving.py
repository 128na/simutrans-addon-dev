"""建物の地面の舗装を、歩道 ami_sidewalk_tile の全つながり（nsew）の升の画素にする（#1597）。

建物の絵の舗装は、歩道とは別の色の板を別の描き方で作っていたので、隣に並べると明るい板に見えた。色の元を歩道のシートの 1 か所にするため、
建物の絵を描いた後で、舗装の画素だけを「歩道を敷き詰めた時の画面の画素」に置き換える。建物の影は、影の無い床との明るさの比で残す。
歩道の敷石は地面より 2px 高く描かれるので、同じ画素を写すと、隣の歩道と目地がつながる。
"""
import os
import numpy as np
import bpy

from .cells import load_rgba8, render_cell
from .core import CELL, SCALE, TRANSPARENT

SIDEWALK_SHEET = "ami_sidewalk_tile.png"
CELL_ROWS, CELL_COL = {"brick": 3, "snow": 7}, 9   # dat の image[nsew][0] = ami_sidewalk_tile.3.9（雪は .7.9）
SIDEWALK_DY = 64 * SCALE                           # 歩道の升は、建物の升より 64px 上に置かれる（dat の位置の差 -32 と -96）
PAVING_ROLES = ("brick", "brick_b", "brick_joint")  # 舗装の役。雪の地面は snow_ground
FLOOR_Z = 0.1                                      # 舗装とみなす高さの上限（世界の座標。自転車に積もる雪などは含めない）
SHADOW_MIN, SHADOW_NONE = 0.6, 0.97                # 影の濃さの下限と、影が無いとみなす明るさの比
BRIGHT = 500                                       # 敷石でない明るさ（RGB の和。日なたの敷石は約 420）


def _material(brick, snow):
    name = f"tile_paving_id_{int(brick)}{int(snow)}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    geo, sep, lt, mul, em = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeVectorMath", "ShaderNodeEmission"))
    lt.operation, mul.operation = "LESS_THAN", "SCALE"
    lt.inputs[1].default_value = FLOOR_Z
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(sep.outputs[2], lt.inputs[0])
    mul.inputs[0].default_value = (float(brick), float(snow), 0.0)
    nt.links.new(lt.outputs[0], mul.inputs["Scale"])
    nt.links.new(mul.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def ids(name, obs, only=None):
    """(れんがの舗装が見えている画素, 雪の地面が見えている画素)。obs の材質を差し替えるので、絵を描いた後に呼ぶ。only はその物だけを映す"""
    for ob in obs:
        ob.hide_render = only is not None and ob not in only
        role = ob.name.split(".")[0].split("_", 1)[1]
        ob.data.materials[0] = _material(role in PAVING_ROLES, role == "snow_ground")
    scene = bpy.context.scene
    saved = scene.render.filter_size, scene.eevee.taa_render_samples
    scene.render.filter_size, scene.eevee.taa_render_samples = 0.01, 1
    path = render_cell(name)
    im = load_rgba8(path).copy()
    scene.render.filter_size, scene.eevee.taa_render_samples = saved
    os.remove(path)
    if os.path.exists(path[:-4] + "_mask.png"):
        os.remove(path[:-4] + "_mask.png")
    for ob in obs:
        ob.hide_render = False
    seen = im[..., 3] >= 128
    return seen & (im[..., 0] >= 128), seen & (im[..., 1] >= 128)


def cell(src_dir, season):
    """歩道の全つながりの升の (RGB, 敷石のある画素)"""
    sheet = load_rgba8(os.path.join(src_dir, SIDEWALK_SHEET))
    r, c = CELL_ROWS[season], CELL_COL
    rgb = sheet[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL, :3].copy()
    return rgb, (rgb != np.array(TRANSPARENT)).any(-1)


def _stamp(canvas, mask, rgb, op, y, x):
    """canvas の (y, x) に升を重ねる（はみ出す分は捨てる）"""
    h, w = canvas.shape[:2]
    y0, y1, x0, x1 = max(y, 0), min(y + CELL, h), max(x, 0), min(x + CELL, w)
    if y0 >= y1 or x0 >= x1:
        return
    part = op[y0 - y:y1 - y, x0 - x:x1 - x]
    canvas[y0:y1, x0:x1][part] = rgb[y0 - y:y1 - y, x0 - x:x1 - x][part]
    mask[y0:y1, x0:x1] |= part


def field(shape, src_dir, season, corner):
    """歩道を敷き詰めたときの画面の (RGB, 敷石のある画素)。corner は建物の升 1 つの左上（画像の座標）。奥の升から順に重ねる"""
    rgb, op = cell(src_dir, season)
    canvas, mask = np.zeros((*shape, 3), np.uint8), np.zeros(shape, bool)
    n = max(shape) // (32 * SCALE) + 4
    spots = [(corner[0] + SIDEWALK_DY + 32 * SCALE * (i + j), corner[1] + 64 * SCALE * (i - j)) for i in range(-n, n) for j in range(-n, n)]
    for y, x in sorted(spots):
        _stamp(canvas, mask, rgb, op, y, x)
    return canvas, mask


def lay(im, mask, src_dir, brick, snow, floor, corners, filled, under, raise_back=True):
    """絵 im（RGBA。その場で書き換える）の舗装の画素を、歩道の画素にする。mask は特殊色の番号の絵（置き換えた画素は 0）。
    brick・snow は ids の戻り値、floor は同じ物の影も建物も無い床だけの絵、corners は建物の各升の左上（画像の座標）。
    filled は描いた後に下地の色で埋めた画素、under はその色（れんが, 雪。RGB）。埋めた画素も舗装として置き換える。
    raise_back なら、敷地の奥の辺の舗装を歩道と同じ高さまで（2〜3px）上へ伸ばす（外形が決まっている絵は伸ばさない）。戻り値は置き換えた画素"""
    brick, snow = (pave | filled & (im[..., :3] == rgb).all(-1) for pave, rgb in zip((brick, snow), under))
    solid = im[..., 3] > 0
    brick = brick & (im[..., :3].astype(int).sum(-1) < BRIGHT)   # 雪や壁の色の画素（敷石の板の側面が番号の絵にだけ出る所）は敷石にしない
    for y, x in zip(*np.nonzero(filled)):                # 真上の舗装の色を写して埋めた画素も舗装（上から順に引き継ぐ）
        if y and not (brick[y, x] or snow[y, x]) and (im[y, x] == im[y - 1, x]).all():
            brick[y, x], snow[y, x] = brick[y - 1, x], snow[y - 1, x]
    cur = im[..., :3].astype(float).sum(-1)
    base = floor[..., :3].astype(float).sum(-1)
    ratio = np.where((floor[..., 3] > 0) & (base > 0), cur / np.maximum(base, 1), 1.0)
    ratio = np.where(ratio >= SHADOW_NONE, 1.0, np.clip(ratio, SHADOW_MIN, 1.0))[..., None]
    own = np.zeros(solid.shape, bool)                    # 升の歩道の敷石がある画素
    for y, x in corners:
        _stamp(np.zeros((*solid.shape, 3), np.uint8), own, *cell(src_dir, "brick"), y + SIDEWALK_DY, x)
    done = np.zeros(solid.shape, bool)
    for season, pave in (("brick", brick & solid), ("snow", snow & solid)):
        if not pave.any():
            continue
        rgb = field(solid.shape, src_dir, season, corners[0])[0]
        out = np.round(rgb * ratio).astype(np.uint8)
        up = np.zeros_like(pave)
        for n in range(1, 3 * SCALE + 1 if raise_back else 1):
            up |= np.roll(pave, -n, 0)
        up &= own & (im[..., 3] == 0)
        for n in range(3 * SCALE, 0, -1):                # 上へ伸ばす画素の影は、真下の舗装と同じ
            src = up & np.roll(pave, -n, 0)
            out[src] = np.round(rgb * np.roll(ratio, -n, 0))[src]
        both = pave | up
        im[both, :3], im[both, 3], mask[both] = out[both], 255, 0
        done |= both
    return done
