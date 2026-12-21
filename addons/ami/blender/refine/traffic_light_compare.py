"""信号機の精細化のラウンド（#1065）の、案の比べ画像と選ぶ画面の入力を作る（Blender を使わない。Pillow と numpy）。

アドオンのディレクトリ（addons/ami）で、案を描いた後（combine.py traffic_light か render_parallel.py で round1_<観点>_<案>/src/ ができた後）に:

    python -X utf8 blender/refine/traffic_light_compare.py [出力の置き場]   # 既定 work/rounds/traffic_light/pick/

作る物（観点ごと）:
    <観点>_x<倍>.png   土台と案を行に、セル（左側通行の番号 0 を直線の道路の上・番号 6 を十字の上、右側通行用の番号 4 を十字の上、
                       左側通行の番号 6 の組 2〔東西が黄〕）を列に並べ、最近傍で拡大した物。昼と夜の 2 段
    <観点>_scene.png   十字路（中心に信号機、4 つの腕に直線の道路）に置いた絵を、等倍と 3 倍で。左側通行・右側通行用 × 昼・夜
    stats.json         案ごとの、土台と違う画素の数・差の中央値（2 物のシートのアイコン・カーソルの行を除く）
    pick.json・pick_img/  pick_sheet.py の入力（画像は原寸。拡大は道具がする）
夜の絵: 本体の夜（暗さ 4。docs/reference/way-addon.md の 8.2.2）のとおり、夜に光る色（core.SPECIAL）の画素はそのまま、
ほかの画素は赤・緑を 0.75^4、青を 0.83^4 倍にする（地面・道路も同じ）。
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import round_traffic_light as M  # noqa: E402

FAM = "traffic_light"
CELL = 256
KEY = (0xE7, 0xFF, 0xFF)
GRASS = (0x5B, 0x7F, 0x3A)
ROAD = "ami_road_general"
ROAD_NS, ROAD_EW, ROAD_X = (0, 2), (0, 3), (3, 9)
TL, TL_RHD = M.TL, M.TL_RHD
LIGHTS = {(0xFF, 0x21, 0x1D), (0xFF, 0xFF, 0x53), (0x01, 0xDD, 0x01)}   # 信号機が使う夜に光る色（core.SPECIAL の light_*）
FONT = "C:/Windows/Fonts/meiryo.ttc"
ZOOM = 6
# 比べるセル: (名前, シート, 組, 番号, 下に敷く道路のセル)
CELLS = (("左 番号0 直線 青", TL, 0, 0, ROAD_NS), ("左 番号6 十字 青", TL, 0, 6, ROAD_X),
         ("右 番号4 十字 青", TL_RHD, 0, 4, ROAD_X), ("左 番号6 十字 黄", TL, 2, 6, ROAD_X))


def font(size):
    return ImageFont.truetype(FONT, size)


def sheet_path(vid, cid, name):
    if cid == "0":
        return os.path.join(ROOT, "src", name + ".png")
    return os.path.join(ROOT, "work", "rounds", FAM, f"round{M.ROUND}_{vid}_{cid}", "src", name + ".png")


_cache = {}


def load(path):
    if path not in _cache:
        a = np.asarray(Image.open(path).convert("RGB")).copy()
        alpha = np.where((a == KEY).all(-1), 0, 255).astype(np.uint8)
        _cache[path] = np.dstack([a, alpha])
    return _cache[path]


def cell(path, r, c):
    return load(path)[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]


def compose(layers, size, origin=(0, 0)):
    """layers = [(RGBA 配列, (x, y))] を草の上に下から重ねる"""
    out = Image.new("RGBA", size, GRASS + (255,))
    for arr, (x, y) in layers:
        out.alpha_composite(Image.fromarray(arr, "RGBA"), (x + origin[0], y + origin[1]))
    return np.asarray(out.convert("RGB")).copy()


def night(rgb):
    out = rgb.astype(np.float64)
    lit = np.zeros(rgb.shape[:2], bool)
    for c in LIGHTS:
        lit |= (rgb == c).all(-1)
    out[..., 0] *= 0.75 ** 4
    out[..., 1] *= 0.75 ** 4
    out[..., 2] *= 0.83 ** 4
    out = np.floor(out).astype(np.uint8)
    out[lit] = rgb[lit]
    return out


def bbox_union(vid_cases):
    """セルごとに、全部の案の信号機の画素の外接（余白 3）"""
    boxes = {}
    for _, sheet, g, k, _ in CELLS:
        ys, xs = [], []
        for vid, cid in vid_cases:
            a = cell(sheet_path(vid, cid, sheet), g, k)[..., 3] > 0
            yy, xx = np.where(a)
            ys += [yy.min(), yy.max()]
            xs += [xx.min(), xx.max()]
        boxes[(sheet, g, k)] = (max(min(xs) - 3, 0), max(min(ys) - 3, 0), min(max(xs) + 4, CELL), min(max(ys) + 4, CELL))
    return boxes


def cell_view(vid, cid, sheet, g, k, road, box):
    road_c = cell(os.path.join(ROOT, "src", ROAD + ".png"), *road)
    rgb = compose([(road_c, (0, 0)), (cell(sheet_path(vid, cid, sheet), g, k), (0, 0))], (CELL, CELL))
    x0, y0, x1, y1 = box
    return rgb[y0:y1, x0:x1]


# 十字路: 中心のタイルと 4 つの腕（pak128 の画面でタイルの幅 128。北は (+64,-32)、東は (+64,+32)、南は (-64,+32)、西は (-64,-32)）
_ARMS = (((64, -32), ROAD_NS), ((-64, -32), ROAD_EW), ((64, 32), ROAD_EW), ((-64, 32), ROAD_NS))   # 北・西（奥）→ 東・南（手前）


def scene(vid, cid, rhd, g=0):
    road = os.path.join(ROOT, "src", ROAD + ".png")
    sheet = sheet_path(vid, cid, TL_RHD if rhd else TL)
    back, front = (5, 4) if rhd else (7, 6)   # 十字: 奥（車両の下）と前（車両の上）。way-addon.md の 13.3
    layers = [(cell(road, *rc), (x, y)) for (x, y), rc in _ARMS[:2]]
    layers += [(cell(road, *ROAD_X), (0, 0))]
    layers += [(cell(road, *rc), (x, y)) for (x, y), rc in _ARMS[2:]]
    layers += [(cell(sheet, g, back), (0, 0)), (cell(sheet, g, front), (0, 0))]
    full = compose(layers, (CELL + 128, CELL + 64), (64, 32))
    return full[48:CELL - 16, 96:CELL + 32]   # 柱の上端から十字の手前の角まで（腕の道路は途中で切る）


def zoom(rgb, s):
    return np.asarray(Image.fromarray(rgb).resize((rgb.shape[1] * s, rgb.shape[0] * s), Image.NEAREST))


def stats(vid, cid):
    """土台との差: 2 物のシートの、アイコン・カーソルの行（行 4）を除く"""
    total, diffs = 0, []
    for name in (TL, TL_RHD):
        a = load(sheet_path(vid, "0", name))[:4 * CELL].astype(int)
        b = load(sheet_path(vid, cid, name))[:4 * CELL].astype(int)
        d = np.abs(a - b).max(-1)
        m = d > 0
        total += int(m.sum())
        diffs += d[m].tolist()
    per = total / (2 * 32)
    return {"changed": total, "per_cell": round(per, 1), "median": float(np.median(diffs)) if diffs else 0.0,
            "max": int(max(diffs)) if diffs else 0}


def label_panel(img, text, f, pad=4, bg=(255, 255, 255)):
    w = img.width
    h = f.size + 2 * pad + 4
    out = Image.new("RGB", (max(w, 10), img.height + h), bg)
    ImageDraw.Draw(out).text((pad, pad), text, fill=(0, 0, 0), font=f)
    out.paste(img, (0, h))
    return out


def grid(rows, gap=6, bg=(255, 255, 255)):
    """rows = [[PIL.Image, …], …] を並べる"""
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


def main(out, docs=None):
    os.makedirs(os.path.join(out, "pick_img"), exist_ok=True)
    if docs:
        os.makedirs(docs, exist_ok=True)
    all_cases = [(v, c) for v, leaf in M.LEAVES.items() for c in ("0", *leaf["cases"])]
    boxes = bbox_union(all_cases)
    f_head, f_small = font(22), font(15)
    st = {}
    aspects = []
    for vid, leaf in M.LEAVES.items():
        cids = ("0", *leaf["cases"])
        rows_day, rows_night, rows_scene = [], [], []
        images = {}
        for cid in cids:
            name = "変えない（土台）" if cid == "0" else f"{cid}: {leaf['cases'][cid][0]}"
            if cid != "0":
                st[f"{vid}_{cid}"] = s = stats(vid, cid)
                name += f"  違う画素 {s['changed']}（1 セル平均 {s['per_cell']}）・差の中央値 {s['median']:.0f}"
            views = [(lab, cell_view(vid, cid, sh, g, k, road, boxes[(sh, g, k)])) for lab, sh, g, k, road in CELLS]
            day = [label_panel(Image.fromarray(zoom(v, ZOOM)), lab, f_small) for lab, v in views]
            nig = [label_panel(Image.fromarray(zoom(night(v), ZOOM)), lab + " 夜", f_small, bg=(200, 200, 210)) for lab, v in views]
            rows_day.append([label_panel(grid([day]), name, f_head)])
            rows_night.append([label_panel(grid([nig]), name, f_head)])
            sc = {(rhd, nt): (night if nt else (lambda x: x))(scene(vid, cid, rhd)) for rhd in (False, True) for nt in (False, True)}
            one = grid([[label_panel(Image.fromarray(sc[(r, n)]), ("右" if r else "左") + (" 夜" if n else " 昼"), f_small)
                         for r in (False, True) for n in (False, True)]])
            three = grid([[label_panel(Image.fromarray(zoom(sc[(r, n)], 3)), ("右" if r else "左") + (" 夜" if n else " 昼") + " 3倍", f_small)
                           for r in (False, True) for n in (False, True)]])
            rows_scene.append([label_panel(grid([[one], [three]]), name + "（十字路。等倍と 3 倍）", f_head)])
            # 選ぶ画面の画像（原寸）: セルの帯（昼・夜）と十字路（昼・夜、左右）
            hmax = max(v.shape[0] for _, v in views)
            strip = np.concatenate([np.pad(v, ((0, hmax - v.shape[0]), (0, 2), (0, 0)), constant_values=255) for _, v in views], axis=1)
            nstrip = np.concatenate([np.pad(night(v), ((0, hmax - v.shape[0]), (0, 2), (0, 0)), constant_values=255) for _, v in views], axis=1)
            sc_strip = np.concatenate([np.pad(sc[(r, n)], ((0, 0), (0, 2), (0, 0)), constant_values=255)
                                       for r in (False, True) for n in (False, True)], axis=1)
            imgs = {}
            for key, arr in (("cell", strip), ("cellnight", nstrip), ("scene", sc_strip)):
                p = os.path.join("pick_img", f"{vid}_{cid}_{key}.png")
                Image.fromarray(arr).save(os.path.join(out, p))
                imgs[key] = p
            images[cid] = imgs
        if docs:   # 記録に付ける小さめの画像: 十字の 2 セル（左 6・右 4）を 4 倍。点灯の観点は夜も
            rows = []
            for cid in cids:
                name = "変えない（土台）" if cid == "0" else f"{cid}: {leaf['cases'][cid][0]}"
                vs = [(lab, cell_view(vid, cid, sh, g, k, road, boxes[(sh, g, k)])) for lab, sh, g, k, road in CELLS[1:3]]
                ps = [label_panel(Image.fromarray(zoom(v, 4)), lab, f_small) for lab, v in vs]
                if vid == "glow":
                    ps += [label_panel(Image.fromarray(zoom(night(v), 4)), lab + " 夜", f_small, bg=(200, 200, 210)) for lab, v in vs]
                rows.append([label_panel(grid([ps]), name, f_head)])
            grid(rows).save(os.path.join(docs, f"{vid}-x4.png"), optimize=True)
        x = grid(rows_day + rows_night)
        x.save(os.path.join(out, f"{vid}_x{ZOOM}.png"))
        grid(rows_scene).save(os.path.join(out, f"{vid}_scene.png"))
        aspect = {"id": vid, "label": leaf["label"], "note": leaf.get("note", ""), "why": leaf.get("why", ""), "base": images["0"],
                  "options": [{"id": c, "label": leaf["cases"][c][0], "images": images[c]} for c in leaf["cases"]]}
        if "recommend" in leaf:
            aspect["recommend"] = leaf["recommend"]
        aspects.append(aspect)
    data = {"title": "信号機のラウンド 1（#1065）", "scale": 3, "transparent": "#e7ffff", "background": "#5b7f3a",
            "axes": [{"id": "view", "label": "見本", "values": [
                {"id": "cell", "label": "セル（昼）", "scale": 3},
                {"id": "cellnight", "label": "セル（夜）", "scale": 3},
                {"id": "scene", "label": "十字路（左昼・左夜・右昼・右夜）", "scale": 2}]}],
            "aspects": aspects}
    with open(os.path.join(out, "pick.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, "stats.json"), "w", encoding="utf8", newline="\n") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    for k, v in st.items():
        print(k, v)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(prog="traffic_light_compare.py")
    ap.add_argument("out", nargs="?", default=os.path.join(ROOT, "work", "rounds", FAM, "pick"))
    ap.add_argument("--docs", help="記録に付ける 4 倍の画像（観点ごとに 1 枚）の置き場")
    ap.add_argument("--dropped", action="store_true", help="LEAVES から外した案（DROPPED）も並べる（落とした理由を見せる画像）")
    a = ap.parse_args()
    if a.dropped:
        for v, cases in M.DROPPED.items():
            M.LEAVES[v]["cases"].update(cases)
    main(a.out, a.docs)
