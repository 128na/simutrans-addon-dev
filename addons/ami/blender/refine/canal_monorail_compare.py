"""水路の踏切と跨座式モノレールの精細化のラウンド（#1067）の、案の比べ画像と選ぶ画面の入力を作る（Blender を使わない。Pillow と numpy）。

アドオンのディレクトリ（addons/ami）で、案を描いた後（combine.py canal_crossing・combine.py monorail_straddle で
work/rounds/<系統>/round1_<観点>_<案>/src/ ができた後）に:

    python -X utf8 blender/refine/canal_monorail_compare.py [出力の置き場] [--docs 記録の画像の置き場]   # 既定 work/rounds/canal_monorail/pick/

作る物（観点ごと）:
    <観点>_cells_x<倍>.png  土台と案を行に、セル（閉じた絵は奥と手前を重ねた 1 枚）を列に並べ、最近傍で拡大した物。夏と雪の 2 段
    <観点>_scene.png        運河（pak128 の canal_030）と隣の道路・線路のタイルに置いた絵（水路の踏切）、地上の直線・高架の 3 版との
                            つなぎ目・坑口（モノレール）を、等倍と 3 倍で。夏と雪
    stats.json             案ごとの、土台と違う画素の数・差の中央値と、不透明な画素の形（透過色でない画素）の差
    pick.json・pick_img/    pick_sheet.py の入力（画像は原寸。拡大は道具がする）
置き方は本体の描く順（下の way の絵 → 踏切・坑口の奥の絵 → 手前の絵）と、dat のオフセット（AMI のセルは -64,-32、pak128 の運河の
セルは 0,0）に合わせた。タイル (x, y) の画面の位置は ((x − y)·64, (x + y)·32 − z·16)。地面は一色（夏 #5b7f3a、雪はゲームの雪の地面の
多い色 228,228,242）で、草・雪の地面の絵は敷いていない。
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import round_canal_crossing as CCM  # noqa: E402
import round_monorail_straddle as MOM  # noqa: E402

CELL = 256
KEY = (0xE7, 0xFF, 0xFF)
GROUND = {"temperate": (0x5B, 0x7F, 0x3A), "snow": (228, 228, 242)}
FONT = "C:/Windows/Fonts/meiryo.ttc"


def _find_refs(rel):
    """隣の refs/（リポジトリの親のフォルダ。worktree ではさらに上）の中のファイル"""
    d = ROOT
    while True:
        p = os.path.join(d, "refs", *rel)
        if os.path.isfile(p):
            return p
        up = os.path.dirname(d)
        if up == d:
            raise SystemExit(f"refs の {'/'.join(rel)} が見つからない")
        d = up


PAK128_CANAL = _find_refs(("pak128", "infrastructure", "water_all", "canal_030.png"))
CANAL_CELLS = {("ns", False): (1, 5), ("ew", False): (1, 6), ("ns", True): (5, 5), ("ew", True): (5, 6)}   # canal_030.dat の Image[NS]/[EW]
WAY_CELLS = {("ns", False): (0, 2), ("ew", False): (0, 3), ("ns", True): (4, 2), ("ew", True): (4, 3)}     # AMI の way の dat の image[ns]/[ew]
FAMS = {"canal_crossing": CCM, "monorail_straddle": MOM}
# 比べない所: アイコン・カーソルのセル（src/ の物は blender/icons.py が後から書いた絵）
SKIP_CELLS = {MOM.G: {(0, 0), (0, 1)}, MOM.T: {(0, 0), (0, 1)}}


def font(size):
    return ImageFont.truetype(FONT, size)


_cache = {}


def load(path):
    """シートを RGBA に（透過色を透明に）"""
    if path not in _cache:
        a = np.asarray(Image.open(path).convert("RGB")).copy()
        alpha = np.where((a == KEY).all(-1), 0, 255).astype(np.uint8)
        _cache[path] = np.dstack([a, alpha])
    return _cache[path]


def sheet_path(fam, vid, cid, name):
    mod = FAMS[fam]
    if cid != "0" and name in mod.LEAVES[vid]["targets"]:
        return os.path.join(ROOT, "work", "rounds", fam, f"round{mod.ROUND}_{vid}_{cid}", "src", name + ".png")
    return os.path.join(ROOT, "src", name + ".png")


def cell(path, r, c, size=CELL):
    return load(path)[r * size:(r + 1) * size, c * size:(c + 1) * size]


def compose(layers, ground):
    """layers = [(RGBA, (x, y))] を地面の色の上に下から重ねる。全部が入る大きさにして、(画像, 原点のずれ) を返す"""
    x0 = min(x for _, (x, y) in layers)
    y0 = min(y for _, (x, y) in layers)
    x1 = max(x + a.shape[1] for a, (x, y) in layers)
    y1 = max(y + a.shape[0] for a, (x, y) in layers)
    out = Image.new("RGBA", (x1 - x0, y1 - y0), ground + (255,))
    for arr, (x, y) in layers:
        out.alpha_composite(Image.fromarray(arr, "RGBA"), (x - x0, y - y0))
    return np.asarray(out.convert("RGB")).copy(), (x0, y0)


def tile_xy(x, y, z=0):
    return (x - y) * 64, (x + y) * 32 - z * 16


def zoom(rgb, s):
    return np.asarray(Image.fromarray(rgb).resize((rgb.shape[1] * s, rgb.shape[0] * s), Image.NEAREST))


def crop_content(rgb, ground, pad=4):
    """地面の色でない画素の外接で切る"""
    m = (rgb != np.array(ground, np.uint8)).any(-1)
    ys, xs = np.where(m)
    return rgb[max(ys.min() - pad, 0):ys.max() + pad + 1, max(xs.min() - pad, 0):xs.max() + pad + 1]


# ---------------------------------------------------------------- 水路の踏切
ROAD_WAY = {CCM.RAIL_SHEET: "ami_rail_ballast", "ami_crossing_canal_road_local": "ami_road_local",
            "ami_crossing_canal_road_general": "ami_road_general", "ami_crossing_canal_road_expressway": "ami_road_expressway"}
CC_COLS = {("ns", False): 0, ("ns", True): 1, ("ew", False): 2, ("ew", True): 3}


def cc_tile(fam, vid, cid, sheet, d, closed, snow):
    """踏切の 1 タイルの (奥, 手前)。手前は開いた絵では空"""
    p = sheet_path(fam, vid, cid, sheet)
    r = 2 if snow else 0
    c = CC_COLS[(d, closed)]
    return cell(p, r, c), cell(p, r + 1, c)


def cc_cell(fam, vid, cid, sheet, d, closed, snow):
    """セルの見本: 奥の絵と手前の絵を重ねた 256 四方（透過色は地面の色で塗らず、比べの絵で地面の色に置く）"""
    back, front = cc_tile(fam, vid, cid, sheet, d, closed, snow)
    rgb, _ = compose([(back, (0, 0)), (front, (0, 0))], GROUND["snow" if snow else "temperate"])
    return rgb


def cc_scene(fam, vid, cid, sheet, d, closed, snow):
    """運河に置いた踏切: 中心のタイルに踏切、運河の向きに pak128 の canal_030 を 2 枚ずつ、道路・線路の向きに AMI の直線を 1 枚ずつ"""
    canal_png = PAK128_CANAL
    way = os.path.join(ROOT, "src", ROAD_WAY[sheet] + ".png")
    cd = "ew" if d == "ns" else "ns"   # 運河の向き
    canal_c = cell(canal_png, *CANAL_CELLS[(cd, snow)], size=128)
    way_c = cell(way, *WAY_CELLS[(d, snow)])
    if d == "ns":   # 線路・道路は南北（y）、運河は東西（x）
        canal_t = [(-2, 0), (-1, 0), (1, 0), (2, 0)]
        way_t = [(0, -1), (0, 1)]
    else:
        canal_t = [(0, -2), (0, -1), (0, 1), (0, 2)]
        way_t = [(-1, 0), (1, 0)]
    back, front = cc_tile(fam, vid, cid, sheet, d, closed, snow)
    tiles = sorted(canal_t + way_t + [(0, 0)], key=lambda t: (t[0] + t[1], t[0]))
    layers = []
    for t in tiles:
        x, y = tile_xy(*t)
        if t in canal_t or t == (0, 0):
            layers.append((canal_c, (x, y)))
        if t in way_t or t == (0, 0):
            layers.append((way_c, (x - 64, y - 32)))
        if t == (0, 0):
            layers.append((back, (x - 64, y - 32)))
    layers.append((front, (-64, -32)))
    g = GROUND["snow" if snow else "temperate"]
    rgb, _ = compose(layers, g)
    return crop_content(rgb, g)


# ---------------------------------------------------------------- 跨座式モノレール
ELEVS = ("front", "center", "back")


def mo_ground_scene(vid, cid, snow):
    """地上の直線 3 枚（南北）と、東西の直線 3 枚"""
    p = sheet_path("monorail_straddle", vid, cid, MOM.G)
    off = 4 if snow else 0
    ns, ew = cell(p, 0 + off, 2), cell(p, 0 + off, 3)
    layers = [(ns, (tile_xy(0, y)[0] - 64, tile_xy(0, y)[1] - 32)) for y in (-1, 0, 1)]
    layers += [(ew, (tile_xy(x, 3)[0] - 64, tile_xy(x, 3)[1] - 32)) for x in (-1, 0, 1)]
    g = GROUND["snow" if snow else "temperate"]
    rgb, _ = compose(sorted(layers, key=lambda l: (l[1][1], l[1][0])), g)
    return crop_content(rgb, g)


def mo_joint_scene(vid, cid, snow, elev):
    """地上の直線 (0, 1) → 地上の坂（北が上がる。imageup[12] = セル (1, 0)）(0, 0) → 高架の直線 (0, −1)・(0, −2)（1 段上）"""
    p = sheet_path("monorail_straddle", vid, cid, MOM.G)
    e = os.path.join(ROOT, "src", f"ami_monorail_straddle_elev_{elev}.png")
    off = 4 if snow else 0
    layers = []
    for (x, y, z), img in (((0, -2, 1), cell(e, off, 2)), ((0, -1, 1), cell(e, off, 2)), ((0, 0, 0), cell(p, 1 + off, 0)),
                           ((0, 1, 0), cell(p, off, 2))):
        sx, sy = tile_xy(x, y, z)
        layers.append((img, (sx - 64, sy - 32)))
    g = GROUND["snow" if snow else "temperate"]
    rgb, _ = compose(layers, g)
    return crop_content(rgb, g)


def mo_tunnel_scene(vid, cid, snow, mouth):
    """坑口（n: 口が南を向く、w: 口が東を向く）と、口の前の地上の直線 2 枚"""
    t = sheet_path("monorail_straddle", vid, cid, MOM.T)
    p = sheet_path("monorail_straddle", vid, cid, MOM.G)
    r = 2 if snow else 0
    col = {"n": 2, "w": 5}[mouth]
    way = cell(p, 4 if snow else 0, 2 if mouth == "n" else 3)
    out = [(0, 1), (0, 2)] if mouth == "n" else [(1, 0), (2, 0)]
    layers = [(cell(t, r, col), (-64, -32))]
    for tx, ty in out:
        sx, sy = tile_xy(tx, ty)
        layers.append((way, (sx - 64, sy - 32)))
    layers.append((cell(t, r + 1, col), (-64, -32)))
    g = GROUND["snow" if snow else "temperate"]
    rgb, _ = compose(layers, g)
    return crop_content(rgb, g)


def mo_cell(vid, cid, sheet, r, c, snow):
    rgb, _ = compose([(cell(sheet_path("monorail_straddle", vid, cid, sheet), r, c), (0, 0))], GROUND["snow" if snow else "temperate"])
    return rgb


# ---------------------------------------------------------------- 観点ごとの見本
FAINT_MEDIAN = 8   # 変わった画素の差の中央値がこれ未満で形が同じなら、等倍では「変えない」と見分けにくい（目で見た目安）


def opt_note(leaf, c, v):
    """選ぶ画面の案の注記: 案ごとの評価（LEAVES の evals）と、変わった画素の数・差の中央値・形の差"""
    out = [leaf.get("evals", {}).get(c, "")]
    if v:
        faint = v["median"] < FAINT_MEDIAN and v["shape_px"] == 0
        out.append(("等倍では「変えない」と見分けにくい。" if faint else "")
                   + f"変わった画素 {v['changed']}・差の中央値 {v['median']:.0f}・外形の差 {v['shape_px']} 画素（{v['cells']} セル）")
    return "\n".join(x for x in out if x)


def views(fam, vid):
    """{季節: ([(名前, セルの関数(cid) → RGB)], [(名前, 場面の関数(cid) → RGB)])}"""
    return {"snow" if snow else "temperate": _views(fam, vid, snow) for snow in (False, True)}


def _views(fam, vid, snow):
    """1 つの季節の見本（snow はこの関数の引数に固定する。ループの変数を lambda が後から読むと、全部が最後の季節になった）"""
    cells, scenes = [], []
    if fam == "canal_crossing":
        gen, rail = "ami_crossing_canal_road_general", CCM.RAIL_SHEET
        if vid == "A2":
            sheets = list(CCM.ROAD_SHEETS)
            cells = [(f"{s.split('_')[-1]} 南北 閉", (lambda c, s=s: cc_cell(fam, vid, c, s, "ns", True, snow))) for s in sheets]
            cells.append(("general 東西 閉", lambda c: cc_cell(fam, vid, c, gen, "ew", True, snow)))
            scene_sheets = (gen, "ami_crossing_canal_road_expressway")
        elif vid == "A5":
            cells = [(f"線路 {d} {'閉' if cl else '開'}", (lambda c, d=d, cl=cl: cc_cell(fam, vid, c, rail, d, cl, snow)))
                     for d in ("ns", "ew") for cl in (False, True)]
            scene_sheets = (rail,)
        else:
            cells = [(f"{'道路' if s == gen else '線路'} {d} {'閉' if cl else '開'}",
                      (lambda c, s=s, d=d, cl=cl: cc_cell(fam, vid, c, s, d, cl, snow)))
                     for s in (gen, rail) for d, cl in (("ns", False), ("ns", True), ("ew", True))]
            scene_sheets = (gen, rail)
        for s in scene_sheets:
            kind = {gen: "一般道路", rail: "線路", "ami_crossing_canal_road_expressway": "高速道路"}[s]
            for d in ("ns", "ew"):
                for cl in (False, True):
                    scenes.append((f"{kind} {'南北' if d == 'ns' else '東西'} {'閉' if cl else '開'}",
                                   (lambda c, s=s, d=d, cl=cl: cc_scene(fam, vid, c, s, d, cl, snow))))
    else:
        off = 4 if snow else 0
        cells = [("直線 南北", lambda c: mo_cell(vid, c, MOM.G, off, 2, snow)),
                 ("坂", lambda c: mo_cell(vid, c, MOM.G, off + 1, 0, snow)),
                 ("斜め", lambda c: mo_cell(vid, c, MOM.G, off + 2, 2, snow)),
                 ("十字", lambda c: mo_cell(vid, c, MOM.G, off + 3, 9, snow))]
        scenes = [("地上の直線", lambda c: mo_ground_scene(vid, c, snow))]
        scenes += [(f"地上→坂→高架 {e}", (lambda c, e=e: mo_joint_scene(vid, c, snow, e))) for e in ELEVS]
        scenes += [(f"坑口 {m}", (lambda c, m=m: mo_tunnel_scene(vid, c, snow, m))) for m in ("n", "w")]
    return cells, scenes


def bbox_cells(fam, vid, cids, cells):
    """セルの見本ごとに、全部の案の物の画素の外接（余白 4）"""
    boxes = []
    for i, (_, fn) in enumerate(cells):
        ys, xs = [], []
        for c in cids:
            rgb = fn(c)
            g = rgb[0, 0]
            m = (rgb != g).any(-1)
            yy, xx = np.where(m)
            ys += [yy.min(), yy.max()]
            xs += [xx.min(), xx.max()]
        boxes.append((max(min(xs) - 4, 0), max(min(ys) - 4, 0), min(max(xs) + 5, CELL), min(max(ys) + 5, CELL)))
    return boxes


def stats(fam, vid, cid):
    """土台と案の差（その観点の対象の全シート。アイコン・カーソルのセルは除く）: 違う画素の数・差の中央値と、不透明な画素の形の差"""
    total, diffs, shape, shape_cells, cells_n = 0, [], 0, [], 0
    for name in FAMS[fam].LEAVES[vid]["targets"]:
        a = load(os.path.join(ROOT, "src", name + ".png"))
        b = load(sheet_path(fam, vid, cid, name))
        assert a.shape == b.shape, name
        for r in range(a.shape[0] // CELL):
            for c in range(a.shape[1] // CELL):
                if (r, c) in SKIP_CELLS.get(name, ()):
                    continue
                ca, cb = a[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL], b[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
                if not ca[..., 3].any() and not cb[..., 3].any():
                    continue
                cells_n += 1
                d = np.abs(ca[..., :3].astype(int) - cb[..., :3].astype(int)).max(-1)
                d[(ca[..., 3] == 0) & (cb[..., 3] == 0)] = 0
                m = (d > 0) | (ca[..., 3] != cb[..., 3])
                total += int(m.sum())
                diffs += d[m].tolist()
                s = int((ca[..., 3] != cb[..., 3]).sum())
                if s:
                    shape += s
                    shape_cells.append(f"{name.replace('ami_', '')}({r},{c}):{s}")
    return {"changed": total, "cells": cells_n, "median": float(np.median(diffs)) if diffs else 0.0,
            "max": int(max(diffs)) if diffs else 0, "shape_px": shape, "shape_cells": shape_cells}


def label_panel(img, text, f, pad=4, bg=(255, 255, 255)):
    h = f.size + 2 * pad + 4
    out = Image.new("RGB", (max(img.width, int(f.getlength(text)) + 2 * pad), img.height + h), bg)
    ImageDraw.Draw(out).text((pad, pad), text, fill=(0, 0, 0), font=f)
    out.paste(img, (0, h))
    return out


def grid(rows, gap=6, bg=(255, 255, 255)):
    widths = [max(r[i].width for r in rows if i < len(r)) for i in range(max(len(r) for r in rows))]
    heights = [max(im.height for im in r) for r in rows]
    out = Image.new("RGB", (sum(widths) + gap * (len(widths) + 1), sum(heights) + gap * (len(rows) + 1)), bg)
    y = gap
    for r, h in zip(rows, heights):
        x = gap
        for i, im in enumerate(r):
            out.paste(im, (x, y))
            x += widths[i] + gap
        y += h + gap
    return out


def tiles(arrs, per_row, bg=255):
    """場面を per_row 枚ずつの行に並べた 1 枚"""
    rows = [strip(arrs[i:i + per_row], bg) for i in range(0, len(arrs), per_row)]
    w = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 3), (0, w - r.shape[1]), (0, 0)), constant_values=bg) for r in rows]
    return np.concatenate(rows, axis=0)


def strip(arrs, bg=255):
    hmax = max(a.shape[0] for a in arrs)
    return np.concatenate([np.pad(a, ((0, hmax - a.shape[0]), (0, 3), (0, 0)), constant_values=bg) for a in arrs], axis=1)


def case_name(leaf, cid):
    return "変えない（土台）" if cid == "0" else f"{cid}: {leaf['cases'][cid][0]}"


def main(out, docs=None, zoom_cells=6):
    os.makedirs(os.path.join(out, "pick_img"), exist_ok=True)
    if docs:
        os.makedirs(docs, exist_ok=True)
    f_head, f_small = font(22), font(15)
    st, aspects = {}, []
    for fam, mod in FAMS.items():
        for vid, leaf in mod.LEAVES.items():
            cids = ("0", *leaf["cases"])
            vs = views(fam, vid)
            images = {c: {} for c in cids}
            rows_cells, rows_scene = {s: [] for s in vs}, {s: [] for s in vs}
            for c in cids:
                if c != "0":
                    st[f"{vid}_{c}"] = stats(fam, vid, c)
            for season, (cells, scenes) in vs.items():
                boxes = bbox_cells(fam, vid, cids, cells)
                for c in cids:
                    name = case_name(leaf, c)
                    if c != "0":
                        s = st[f"{vid}_{c}"]
                        name += f"  違う画素 {s['changed']}（{s['cells']} セル）・差の中央値 {s['median']:.0f}・形の差 {s['shape_px']}"
                    cs = [fn(c)[y0:y1, x0:x1] for (_, fn), (x0, y0, x1, y1) in zip(cells, boxes)]
                    sc = [fn(c) for _, fn in scenes]
                    lab = "雪" if season == "snow" else "夏"
                    rows_cells[season].append([label_panel(grid([[label_panel(Image.fromarray(zoom(a, zoom_cells)), f"{n}（{lab}）", f_small)
                                                                   for (n, _), a in zip(cells, cs)]]), name, f_head)])
                    per = 4 if fam == "canal_crossing" else 3
                    one = grid([[label_panel(Image.fromarray(a), n, f_small) for (n, _), a in list(zip(scenes, sc))[i:i + per]]
                                for i in range(0, len(sc), per)])
                    three = grid([[label_panel(Image.fromarray(zoom(a, 3)), n + " 3倍", f_small) for (n, _), a in list(zip(scenes, sc))[i:i + per]]
                                  for i in range(0, len(sc), per)])
                    rows_scene[season].append([label_panel(grid([[one], [three]]), f"{name}（{lab}。等倍と 3 倍）", f_head)])
                    for key, arr in (("cells", strip(cs)), ("scene", tiles(sc, per))):
                        p = os.path.join("pick_img", f"{vid}_{c}_{season}_{key}.png")
                        Image.fromarray(arr).save(os.path.join(out, p))
                        images[c][f"{season}/{key}"] = p
                        if key == "scene":
                            images[c][f"{season}/scene3"] = p
            grid(rows_cells["temperate"] + rows_cells["snow"]).save(os.path.join(out, f"{vid}_cells_x{zoom_cells}.png"))
            grid(rows_scene["temperate"] + rows_scene["snow"]).save(os.path.join(out, f"{vid}_scene.png"))
            if docs:   # 記録に付ける画像: セルを 4 倍（夏と雪）
                rows = []
                for season, (cells, _) in vs.items():
                    boxes = bbox_cells(fam, vid, cids, cells)
                    for c in cids:
                        cs = [fn(c)[y0:y1, x0:x1] for (_, fn), (x0, y0, x1, y1) in zip(cells, boxes)]
                        lab = "雪" if season == "snow" else "夏"
                        rows.append([label_panel(grid([[label_panel(Image.fromarray(zoom(a, 4)), n, f_small) for (n, _), a in zip(cells, cs)]]),
                                                 f"{case_name(leaf, c)}（{lab}）", f_head)])
                grid(rows).save(os.path.join(docs, f"{vid}-x4.png"), optimize=True)
            aspect = {"id": vid, "label": f"{vid} {leaf['label']}", "note": leaf.get("note", ""), "why": leaf.get("why", ""),
                      "base": images["0"],
                      "options": [{"id": c, "label": leaf["cases"][c][0], "images": images[c], "note": opt_note(leaf, c, st.get(f"{vid}_{c}"))}
                                  for c in leaf["cases"]]}
            if "recommend" in leaf:
                aspect["recommend"] = leaf["recommend"]
            aspects.append(aspect)
    data = {"title": "水路の踏切・跨座式モノレールのラウンド 1（#1067）", "scale": 3, "transparent": "#e7ffff", "background": "#5b7f3a",
            "axes": [{"id": "season", "label": "気候", "values": [
                {"id": "temperate", "label": "夏", "background": "#5b7f3a"},
                {"id": "snow", "label": "雪", "background": "#e4e4f2"}]},
                {"id": "view", "label": "見本", "values": [
                    {"id": "cells", "label": "セル（6 倍）", "scale": 6},
                    {"id": "scene", "label": "運河・隣のタイルに置いた絵（等倍）", "scale": 1},
                    {"id": "scene3", "label": "運河・隣のタイルに置いた絵（3 倍）", "scale": 3}]}],
            "aspects": aspects}
    with open(os.path.join(out, "pick.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "stats.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    for k, v in st.items():
        print(k, {x: y for x, y in v.items() if x != "shape_cells"}, "形の差のセル:", v["shape_cells"][:8], "…" if len(v["shape_cells"]) > 8 else "")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="canal_monorail_compare.py")
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "work", "rounds", "canal_monorail", "pick"))
    ap.add_argument("--docs", help="記録に付ける 4 倍の画像（観点ごとに 1 枚）の置き場")
    a = ap.parse_args()
    main(a.out, a.docs)
