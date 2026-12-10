"""シートのセルをゲームの並びに重ねて画面に合わせ、画面の矩形の画素を描いたコマ（タイル・奥/手前）を数える（#428）。
筋やはみ出しが「どのコマの絵か」を確かめるのに使う。

使い方（Python と numpy・Pillow。Blender は要らない。パスは今の場所から。アドオンのディレクトリで流す想定）:
    python -X utf8 ../../tools/blender/screen_cells.py --screen 画面.png --sheet src/ami_maglev_guideway_single.png ^
        --tile w=5,1,0,3 --tile c=7,1,2,5 --tile n=7,2,0,2 --rect 1039,520,1043,537
    python -X utf8 tools/blender/screen_cells.py --self-test

--tile 名前=x,y,行,列 : タイルの座標（どこを原点にしてもよい。相対の位置だけを使う）と、そのタイルの奥の絵のセル（0 始まり）。
    手前の絵は行を --front-rows（既定 4）足したセル。0 なら手前の絵を重ねない。雪は雪の行を指定する。
--sheet [名前=]シート.png[+重ねるシート.png…] : 何個でも渡せる（直す前・後・試し）。位置は 1 つ目で合わせ、全部をその位置で数える。
    + でつなぐと、同じタイルに順に重ねる（way の上に壁の way-object など）。
--size 128|256 : pak の大きさ（タイルの画面の幅）。セルはその 2 倍。
位置合わせ: 重ねた絵と画面の画素が合う（RGB の差が 8 以下）割合がいちばん大きい所を、--rect の近くで探す。
    割合が低い（目安 0.5 未満）か、次の候補と近いときは、タイルの並びかシートが画面と違う。
    直線だけを並べると 1 タイルずれた所にも合うので、形の違うタイル（カーブ・端）を含める。--offset で固定もできる。
描く順は、全タイルの奥の絵を奥のタイルから、次に手前の絵を同じ順。高さの違うタイル（坂・高架と地面）は混ぜない。
画像を拡大して貼り合わせた図を画面にするときは、screen_lines.py と同じ --crop・--scale と --margin 0,0。
"""
import argparse
import os
import sys
import tempfile
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from screen_lines import ints, load  # noqa: E402
from sheet_rows import WAY_FRONT_ROW  # noqa: E402

KEY = (231, 255, 255)  # シートの透明の色
TOL = 8                # 同じ色とみなす RGB の差


def parse_tile(text):
    name, sep, rest = text.partition("=")
    if not sep:
        raise argparse.ArgumentTypeError(f"--tile は 名前=x,y,行,列: {text}")
    return (name,) + ints(rest, 4, "--tile の = の後")


def parse_sheet(text):
    name, sep, rest = text.partition("=")
    files = (rest if sep else name).split("+")
    return (name if sep else os.path.splitext(os.path.basename(files[0]))[0]), files


def read_sheet(path):
    """(RGB の配列, 描く画素のマスク)"""
    if not os.path.isfile(path):
        raise SystemExit(f"シートが無い: {path}")
    a = np.array(Image.open(path).convert("RGBA"))
    return a[..., :3], (a[..., :3] != KEY).any(-1) & (a[..., 3] > 0)


class Composite:
    """タイルを並べて重ねた絵。rgb・who（-1 は何も描いていない）と、who の番号 → (タイル, 奥/手前, 重ねたシートの番号)"""

    def __init__(self, files, tiles, size, front_rows):
        cell = size * 2
        sheets = [read_sheet(f) for f in files]
        x0, y0 = tiles[0][1], tiles[0][2]
        pos = {t: (((t[1] - x0) - (t[2] - y0)) * size // 2, ((t[1] - x0) + (t[2] - y0)) * size // 4) for t in tiles}
        minx, miny = min(p[0] for p in pos.values()), min(p[1] for p in pos.values())
        w = max(p[0] for p in pos.values()) - minx + cell
        h = max(p[1] for p in pos.values()) - miny + cell
        self.origin = (-minx, -miny)  # 1 つ目のタイルのセルの左上の、canvas の中の位置
        self.rgb = np.zeros((h, w, 3), np.int16)
        self.who = np.full((h, w), -1, np.int32)
        self.labels = []
        layers = [("奥", 0)] + ([("手前", front_rows)] if front_rows else [])
        for layer, drow in layers:
            for t in sorted(tiles, key=lambda t: (t[1] + t[2], t[1])):
                name, _, _, row, col = t
                ox, oy = pos[t][0] - minx, pos[t][1] - miny
                for i, (rgb, mask) in enumerate(sheets):
                    ys, xs = slice((row + drow) * cell, (row + drow + 1) * cell), slice(col * cell, (col + 1) * cell)
                    if ys.stop > rgb.shape[0] or xs.stop > rgb.shape[1] or row + drow < 0 or col < 0:
                        raise SystemExit(f"セル（行 {row + drow}, 列 {col}）がシート {files[i]} の外（--size {size} のセルは {cell}px）")
                    m = mask[ys, xs]
                    self.rgb[oy:oy + cell, ox:ox + cell][m] = rgb[ys, xs][m]
                    self.who[oy:oy + cell, ox:ox + cell][m] = len(self.labels)
                    self.labels.append((name, layer, i))

    def samples(self, n):
        ys, xs = np.nonzero(self.who >= 0)
        if len(ys) == 0:
            raise SystemExit("重ねた絵に描く画素が無い（--tile の行・列を確かめる）")
        step = max(1, len(ys) // n)
        return xs[::step], ys[::step]


def scores(game, comp, xs, ys, dxs, dys, margin):
    """canvas の左上が画面の (dx, dy) のときの一致の割合。dys×dxs の配列（画面に載る画素が少なすぎる所は 0）"""
    h, w = game.shape[:2]
    top, bottom = margin[0], h - margin[1]
    want = comp.rgb[ys, xs]
    need = max(20, min(len(xs) // 4, 400))
    out = np.zeros((len(dys), len(dxs)))
    sy = ys[None, :] + np.asarray(dys)[:, None]
    oky = (sy >= top) & (sy < bottom)
    cy = np.clip(sy, 0, h - 1)
    for j, dx in enumerate(dxs):
        sx = xs + dx
        ok = oky & (sx >= 0) & (sx < w)
        same = (np.abs(game[cy, np.clip(sx, 0, w - 1)] - want).max(-1) <= TOL) & ok
        n = ok.sum(1)
        out[:, j] = np.where(n >= need, same.sum(1) / np.maximum(n, 1), 0)
    return out


def align(game, comp, rect, margin):
    """(一致の割合, dx, dy, 8px より離れた次の候補の割合)。矩形の中心に重ねた絵の枠がかかる範囲を探す"""
    cx, cy = (rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2
    h, w = comp.who.shape
    dxs, dys = list(range(cx - w, cx + 1)), list(range(cy - h, cy + 1))
    # 1px ずつ全部を、少ない画素で調べる（2px おきだと、細かい模様の絵は合う位置を飛び越す）
    coarse = scores(game, comp, *comp.samples(300), dxs, dys, margin)
    xs, ys = comp.samples(6000)
    found, cand = [], np.argsort(coarse, axis=None)[::-1]
    for k in cand:  # 上位（互いに 8px より離れたもの）の周りを、多い画素で調べ直す
        i, j = np.unravel_index(k, coarse.shape)
        if any(abs(dxs[j] - f[1]) <= 8 and abs(dys[i] - f[2]) <= 8 for f in found):
            continue
        fx, fy = list(range(dxs[j] - 2, dxs[j] + 3)), list(range(dys[i] - 2, dys[i] + 3))
        fine = scores(game, comp, xs, ys, fx, fy, margin)
        a, b = np.unravel_index(np.argmax(fine), fine.shape)
        found.append((float(fine[a, b]), fx[b], fy[a]))
        if len(found) >= 12:
            break
    found.sort(reverse=True)
    return found[0] + (found[1][0] if len(found) > 1 else 0.0,)


def attribute(game, comp, dx, dy, rect, dark):
    """矩形（dark があれば、画面の明るさがその値より暗い画素だけ）の画素ごとに、描いたコマを数える"""
    x0, y0, x1, y1 = rect
    sy, sx = np.mgrid[y0:y1, x0:x1]
    sx, sy = sx.ravel(), sy.ravel()
    if dark is not None:
        keep = game[sy, sx].mean(-1) < dark
        sx, sy = sx[keep], sy[keep]
    cx, cy = sx - dx, sy - dy
    inside = (cx >= 0) & (cx < comp.who.shape[1]) & (cy >= 0) & (cy < comp.who.shape[0])
    who = np.full(len(sx), -1)
    who[inside] = comp.who[cy[inside], cx[inside]]
    colors = np.zeros((len(sx), 3), int)
    colors[who >= 0] = comp.rgb[cy[who >= 0], cx[who >= 0]]
    same = int(((np.abs(game[sy, sx] - colors).max(-1) <= TOL) & (who >= 0)).sum())
    lum = float(colors[who >= 0].mean()) if (who >= 0).any() else 0.0
    return Counter(int(k) for k in who), same, lum, len(sx)


def label_of(comp, k, files):
    if k < 0:
        return "地面（どのコマも描いていない）"
    name, layer, i = comp.labels[k]
    return f"{name}/{layer}" + (f"/{os.path.basename(files[i])}" if len(files) > 1 else "")


PALETTE = [(255, 0, 0), (0, 0, 255), (255, 255, 0), (0, 255, 255), (255, 128, 0), (255, 0, 255), (0, 255, 0), (128, 0, 255),
           (255, 255, 255), (128, 128, 0), (0, 128, 128), (128, 0, 0)]


def picture(path, game, comp, dx, dy, rect, files, zoom=6, pad=24):
    """左から画面・重ねた絵・どのコマが描いたかの色分け（矩形の周りを拡大し、矩形に枠）。色の一覧を返す"""
    x0, y0, x1, y1 = rect[0] - pad, rect[1] - pad, rect[2] + pad, rect[3] + pad
    h, w = y1 - y0, x1 - x0
    shot = np.zeros((h, w, 3), np.uint8)
    drawn = np.zeros((h, w, 3), np.uint8)
    who = np.full((h, w), -1)
    for img, ox, oy, dst in ((game, 0, 0, shot), (comp.rgb, dx, dy, drawn), (comp.who, dx, dy, who)):
        ax0, ay0 = max(x0 - ox, 0), max(y0 - oy, 0)
        ax1, ay1 = min(x1 - ox, img.shape[1]), min(y1 - oy, img.shape[0])
        if ax1 > ax0 and ay1 > ay0:
            dst[ay0 + oy - y0:ay1 + oy - y0, ax0 + ox - x0:ax1 + ox - x0] = img[ay0:ay1, ax0:ax1]
    drawn[who < 0] = (90, 130, 60)
    colored = np.zeros((h, w, 3), np.uint8)
    used = sorted(set(who[who >= 0].tolist()))
    legend = []
    for n, k in enumerate(used):
        colored[who == k] = PALETTE[n % len(PALETTE)]
        legend.append((PALETTE[n % len(PALETTE)], label_of(comp, k, files)))
    canvas = Image.new("RGB", (w * zoom * 3 + 16, h * zoom), (255, 0, 255))
    for i, a in enumerate((shot, drawn, colored)):
        im = Image.fromarray(a).resize((w * zoom, h * zoom), Image.NEAREST)
        ImageDraw.Draw(im).rectangle((pad * zoom - 1, pad * zoom - 1, (w - pad) * zoom, (h - pad) * zoom), outline=(255, 255, 255))
        canvas.paste(im, (i * (w * zoom + 8), 0))
    canvas.save(path)
    return legend


def run(args):
    game = load(args.screen, args.crop, args.scale).astype(np.int16)
    x0, y0, x1, y1 = args.rect
    if not (0 <= x0 < x1 <= game.shape[1] and 0 <= y0 < y1 <= game.shape[0]):
        raise SystemExit(f"--rect {args.rect} が画面（{game.shape[1]}x{game.shape[0]}）の外")
    comps = [(name, files, Composite(files, args.tile, args.size, args.front_rows)) for name, files in args.sheet]
    first = comps[0][2]
    if args.offset:
        dx, dy = args.offset[0] - first.origin[0], args.offset[1] - first.origin[1]
        best, second = float(scores(game, first, *first.samples(6000), [dx], [dy], args.margin)[0, 0]), None
    else:
        best, dx, dy, second = align(game, first, args.rect, args.margin)
    print(f"位置 {dx + first.origin[0]},{dy + first.origin[1]}（1 つ目のタイルのセルの左上）一致の割合 {best:.3f}"
          + ("" if second is None else f"（次の候補 {second:.3f}）"))
    if best < 0.5:
        print("注意: 一致の割合が低い。タイルの並び・行と列・--size・シートが画面と合っているかを確かめる")
    for name, files, comp in comps:
        xs, ys = comp.samples(6000)
        ratio = float(scores(game, comp, xs, ys, [dx], [dy], args.margin)[0, 0])
        who, same, lum, total = attribute(game, comp, dx, dy, args.rect, args.dark)
        dark = "" if args.dark is None else f"（明るさ {args.dark} 未満）"
        print(f"== {name}: 一致の割合 {ratio:.3f}、矩形の画素 {total}{dark}、画面と同じ色 {same}、描いた色の明るさの平均 {lum:.0f}")
        for k, n in who.most_common():
            print(f"   {label_of(comp, k, files)}: {n}")
    if args.out:
        legend = picture(args.out, game, first, dx, dy, args.rect, args.sheet[0][1])
        print(f"図 {args.out}（左から画面・重ねた絵・コマの色分け。重ねた絵は {comps[0][0]}）")
        for color, label in legend:
            print(f"   色 {color}: {label}")


def self_test():
    """乱数の絵のシートから画面を作り、位置・コマの数え分け（奥・手前・地面）が合うことを確かめる"""
    errors = []
    rng = np.random.default_rng(0)
    for size in (128, 256):
        cell = size * 2
        with tempfile.TemporaryDirectory() as d:
            sheet = np.full((8 * cell, 2 * cell, 3), KEY, np.uint8)
            q = cell // 4
            for row, col in ((0, 0), (0, 1)):  # 奥の絵はセルの真ん中の四角
                sheet[row * cell + q:row * cell + 3 * q, col * cell + q:col * cell + 3 * q] = rng.integers(0, 200, (2 * q, 2 * q, 3))
            sheet[4 * cell + q:4 * cell + q + 10, q:q + 10] = (10, 20, 30)  # 1 つ目のタイルの手前の絵
            path = os.path.join(d, "s.png")
            Image.fromarray(sheet).save(path)
            tiles = [("a", 3, 3, 0, 0), ("b", 4, 3, 0, 1)]
            comp = Composite([path], tiles, size, 4)
            game = np.full((comp.who.shape[0] + 200, comp.who.shape[1] + 200, 3), (90, 130, 60), np.int16)
            ox, oy = 61, 87  # 画面の中の canvas の左上
            m = comp.who >= 0
            game[oy:oy + m.shape[0], ox:ox + m.shape[1]][m] = comp.rgb[m]
            ax, ay = ox + comp.origin[0] + q, oy + comp.origin[1] + q  # タイル a の絵の左上
            rect = (ax - 5, ay, ax + 10, ay + 10)
            best, dx, dy, _ = align(game, comp, rect, (40, 25))
            if (dx, dy) != (ox, oy) or best < 0.99:
                errors.append(f"{size}: 位置が {(dx, dy)} 一致 {best:.3f}（期待 {(ox, oy)}）")
            who, same, _, total = attribute(game, comp, ox, oy, rect, None)
            got = {label_of(comp, k, [path]): n for k, n in who.items()}
            want = {"a/手前": 100, "地面（どのコマも描いていない）": 50}
            if got != want or same != 100 or total != 150:
                errors.append(f"{size}: 数え {got} 同じ色 {same}/{total}（期待 {want}）")
            picture(os.path.join(d, "p.png"), game, comp, ox, oy, rect, [path])
    if errors:
        sys.exit("[screen_cells] self-test 失敗: " + " / ".join(errors))
    print("[screen_cells] self-test ok")


def main():
    ap = argparse.ArgumentParser(
        description="シートのセルをゲームの並びに重ねて画面に合わせ、矩形の画素を描いたコマ（タイル・奥/手前）を数える。",
        epilog="例: python -X utf8 ../../tools/blender/screen_cells.py --screen work/shot.png "
               "--sheet before=work/old.png --sheet after=src/way.png\n"
               "      --tile w=5,1,0,3 --tile c=7,1,2,5 --tile n=7,2,0,2 --rect 1039,520,1043,537 --dark 120 --out work/cells.png",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--screen", help="ゲームの画面の PNG")
    ap.add_argument("--sheet", action="append", type=parse_sheet, help="[名前=]シート[+重ねるシート]。何個でも")
    ap.add_argument("--tile", action="append", type=parse_tile, help="名前=x,y,行,列。並べるタイルの数だけ")
    ap.add_argument("--rect", type=lambda t: ints(t, 4, "--rect"), help="数える画面の矩形 x0,y0,x1,y1")
    ap.add_argument("--size", type=int, choices=(128, 256), default=128, help="pak の大きさ（既定 128）")
    ap.add_argument("--front-rows", type=int, default=WAY_FRONT_ROW, help=f"手前の絵の行のずらし（既定 {WAY_FRONT_ROW}。0 で無し）")
    ap.add_argument("--dark", type=int, help="画面の明るさがこの値より暗い画素だけを数える（筋の画素など）")
    ap.add_argument("--offset", type=lambda t: ints(t, 2, "--offset"), help="位置合わせをせず、1 つ目のタイルのセルの左上をここにする")
    ap.add_argument("--margin", type=lambda t: ints(t, 2, "--margin"), default=(40, 25),
                    help="位置合わせに使わない上下の行数（既定 40,25）")
    ap.add_argument("--crop", type=lambda t: ints(t, 4, "--crop"), help="画面を読む前に切り出す範囲（元の画像の画素）")
    ap.add_argument("--scale", type=int, default=1, help="画面の画像が拡大されている倍率（既定 1）")
    ap.add_argument("--out", help="画面・重ねた絵・色分けを並べた図を書く PNG")
    ap.add_argument("--self-test", action="store_true", help="作った画面で位置合わせと数え分けを確かめる")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    missing = [n for n in ("screen", "sheet", "tile", "rect") if not getattr(args, n)]
    if missing:
        ap.error("要る引数が無い: " + " ".join("--" + n for n in missing))
    run(args)


if __name__ == "__main__":
    main()
