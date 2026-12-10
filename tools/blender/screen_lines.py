"""ゲームの画面から、細い暗い縦の筋を拾う（直す前と後の画面から、新しく出た筋を出す。#428）。

使い方（Python と numpy・Pillow。Blender は要らない）:
    python -X utf8 tools/blender/screen_lines.py 前.png 後.png [--min-height 12] [--out 出力のフォルダ]
    python -X utf8 tools/blender/screen_lines.py 前のフォルダ 後のフォルダ    … 同じ名前の PNG どうしを比べる
    python -X utf8 tools/blender/screen_lines.py 画面.png                      … 1 枚だけ。見つかった筋を全部出す
    python -X utf8 tools/blender/screen_lines.py --self-test

筋: 灰色の暗い画素（明るさが --black より上で --bright より下）が横に --max-width 画素まで並び、その左右の隣が
暗い灰色でない（明るい壁・床か草）列が、縦に --min-height 以上続くもの。
**出るのは候補で、支柱や橋脚の縁も拾う。画像（--out）を開いて目で確かめる。**
前を渡すと「前の同じ位置（横 2・縦 4 画素以内）に無い筋」を「新しい」として出す。直す前からある筋も要るときは --all。
フォルダの比べで片方にしか無い画面があると、注意を出して終了コード 1 で終わる。

座標は、--crop で切り出し --scale で縮めた後の画像の左上から。画面を拡大して貼り合わせた画像（記録の比べの図など）は、
--crop で 1 枚分を切り出し、--scale に拡大の倍率を渡して元の画素に戻し、上下の帯を除かないように --margin 0,0 にする。
128 の等倍は --min-height 12、256 は 24 を目安にする。
"""
import argparse
import contextlib
import io
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw


def ints(text, n, what):
    """「a,b,…」を n 個の整数にする（argparse の type 用）"""
    try:
        v = [int(t) for t in text.split(",")]
    except ValueError:
        v = []
    if len(v) != n:
        raise argparse.ArgumentTypeError(f"{what} は整数 {n} 個をカンマで区切る: {text}")
    return tuple(v)


def load(path, crop=None, scale=1):
    """画面の画像を RGB の配列にする。crop は元の画像の x0,y0,x1,y1。scale 倍に拡大した画像は、scale 画素おきに取る"""
    im = Image.open(path).convert("RGB")
    if crop:
        x0, y0, x1, y1 = crop
        if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height):
            raise SystemExit(f"--crop {crop} が画像 {path}（{im.width}x{im.height}）の外")
        im = im.crop(crop)
    a = np.array(im)
    if scale > 1:
        a = a[scale // 2::scale, scale // 2::scale]
    return a


def streaks(rgb, min_height=12, max_width=4, bright=135, black=50, margin=(40, 25)):
    """筋の候補 [(x, y0, y1, 幅)]（y1 は筋の次の行）。margin は上下の道具の帯（ツールバー・状態行）の行数"""
    top, bottom = margin
    im = rgb[top:rgb.shape[0] - bottom].astype(int)
    if im.shape[0] <= 0:
        raise SystemExit(f"--margin {margin} を除くと画像（高さ {rgb.shape[0]}）に行が残らない")
    gray = (np.abs(im[..., 0] - im[..., 1]) < 14) & (np.abs(im[..., 1] - im[..., 2]) < 18)
    mean = im.mean(-1)
    dark = gray & (mean < bright) & (mean > black)
    h, w = dark.shape
    mark = np.zeros_like(dark)
    for width in range(1, max_width + 1):
        if w - width - 1 <= 0:
            break
        run = dark[:, :w - width + 1].copy()
        for i in range(1, width):
            run &= dark[:, i:w - width + 1 + i]
        mark[:, 1:w - width] |= run[:, 1:w - width] & ~dark[:, :w - width - 1] & ~dark[:, 1 + width:]
    padded = np.zeros((h + 2, w), np.int8)
    padded[1:-1] = mark
    step = np.diff(padded, axis=0).T
    starts, ends = np.argwhere(step == 1), np.argwhere(step == -1)  # [x, y] の順に並ぶ
    out = []
    for (x, y0), (_, y1) in zip(starts, ends):
        if y1 - y0 < min_height:
            continue
        mid, width = (y0 + y1) // 2, 0
        while x + width < w and dark[mid, x + width]:
            width += 1
        out.append((int(x), int(y0) + top, int(y1) + top, width))
    return out


def new_streaks(before, after):
    """後の筋のうち、前の同じ位置（横 2・縦 4 画素以内）に無いもの"""
    return [s for s in after
            if not any(abs(s[0] - m[0]) <= 2 and not (s[2] + 4 < m[1] or m[2] + 4 < s[1]) for m in before)]


def in_rect(found, rect):
    if not rect:
        return found
    x0, y0, x1, y1 = rect
    return [s for s in found if x0 <= s[0] < x1 and s[1] < y1 and s[2] > y0]


def sheet_of_candidates(path, before, after, found, zoom=6):
    """候補ごとの切り抜き（左が前、右が後。後に赤い枠）を縦に並べて 1 枚に書く。前が無ければ後だけ"""
    rows = []
    if len(found) > 30:
        print(f"注意: {os.path.basename(path)} には候補 {len(found)} 本のうち上から 30 本だけを描いた（--rect で絞る）")
    for x, y0, y1, width in found[:30]:
        box = (x - 16, y0 - 8, x + width + 16, y1 + 8)
        parts = []
        for rgb, mark in ((before, False), (after, True)):
            if rgb is None:
                continue
            im = Image.fromarray(rgb).crop(box)
            im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
            if mark:
                ImageDraw.Draw(im).rectangle(((16 - 2) * zoom, 6 * zoom, (16 + width + 2) * zoom - 1, (y1 - y0 + 10) * zoom - 1),
                                             outline=(255, 0, 0))
            parts.append(im)
        row = Image.new("RGB", (sum(p.width for p in parts) + 8 * (len(parts) - 1), parts[0].height), (255, 0, 255))
        for i, p in enumerate(parts):
            row.paste(p, (i * (p.width + 8), 0))
        rows.append(row)
    canvas = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 8 for r in rows) - 8), (255, 0, 255))
    y = 0
    for r in rows:
        canvas.paste(r, (0, y))
        y += r.height + 8
    canvas.save(path)


def pairs_of(images):
    """([(名前, 前の path か None, 後の path)], 片方にしか無くて比べない名前の数)"""
    if len(images) == 1:
        a, b = None, images[0]
    else:
        a, b = images
    if os.path.isdir(b):
        if a is not None and not os.path.isdir(a):
            raise SystemExit("前と後は、どちらもファイルかどちらもフォルダにする")
        names = sorted(n for n in os.listdir(b) if n.lower().endswith(".png"))
        unpaired = 0
        if a is not None:
            befores = sorted(n for n in os.listdir(a) if n.lower().endswith(".png"))
            for label, only in (("前", [n for n in names if n not in befores]), ("後", [n for n in befores if n not in names])):
                if only:
                    other = "後" if label == "前" else "前"
                    print(f"注意: {label}に無いので比べない（{other}だけにある）: {len(only)} 枚（{only[0]} など）")
                    unpaired += len(only)
            names = [n for n in names if n in befores]
        if not names:
            raise SystemExit("比べる PNG が無い")
        return [(n, os.path.join(a, n) if a else None, os.path.join(b, n)) for n in names], unpaired
    for p in (a, b):
        if p is not None and not os.path.isfile(p):
            raise SystemExit(f"画像が無い: {p}")
    return [(os.path.basename(b), a, b)], 0


def compare(images, opt, crop=None, scale=1, rect=None, show_all=False, out=None):
    """画面ごとの筋を出す。({"pairs": 組の数, "before": 前の筋, "after": 後の筋, "new": 新しい筋}, 比べなかった枚数)"""
    pairs, unpaired = pairs_of(images)
    total = {"pairs": len(pairs), "before": 0, "after": 0, "new": 0}
    if out:
        os.makedirs(out, exist_ok=True)
    for name, pa, pb in pairs:
        after = load(pb, crop, scale)
        before = load(pa, crop, scale) if pa else None
        if before is not None and before.shape != after.shape:
            raise SystemExit(f"前と後の大きさが違う: {name} {before.shape[1::-1]} {after.shape[1::-1]}")
        if rect and not (0 <= rect[0] < rect[2] <= after.shape[1] and 0 <= rect[1] < rect[3] <= after.shape[0]):
            raise SystemExit(f"--rect {rect} が画像 {name}（{after.shape[1]}x{after.shape[0]}）の外か、逆向き")
        sa = in_rect(streaks(after, **opt), rect)
        sb = streaks(before, **opt) if before is not None else []  # 前は範囲で切らない（範囲の縁の筋を新しいと数えないように）
        new = new_streaks(sb, sa) if before is not None else sa
        total["before"] += len(in_rect(sb, rect))
        total["after"] += len(sa)
        total["new"] += len(new)
        show = sa if show_all else new
        for x, y0, y1, width in show:
            tag = "" if before is None else ("新しい " if (x, y0, y1, width) in new else "前にも ")
            print(f"{name}: {tag}x={x} y={y0}〜{y1 - 1} 高さ {y1 - y0} 幅 {width}")
        if out and show:
            sheet_of_candidates(os.path.join(out, os.path.splitext(name)[0] + "_lines.png"), before, after, show)
    return total, unpaired


def self_test():
    """明るい床に暗い灰色の筋を足した画像で、拾えること・拾わないことを確かめる"""
    base = np.full((120, 200, 3), 190, np.uint8)
    base[:, :60] = (90, 130, 60)  # 草
    one = base.copy()
    one[40:53, 100] = 80          # 幅 1・高さ 13
    two = one.copy()
    two[60:74, 140:142] = 90      # 幅 2・高さ 14
    wide = base.copy()
    wide[40:70, 100:105] = 80     # 幅 5 は筋でない
    opt = dict(margin=(0, 0))
    errors = []

    def want(label, got, expected):
        if got != expected:
            errors.append(f"{label}: {got}（期待 {expected}）")

    want("筋の無い画像", streaks(base, **opt), [])
    want("足した筋", streaks(one, **opt), [(100, 40, 53, 1)])
    want("高さが足りない", streaks(one, min_height=14, **opt), [])
    want("幅が広い", streaks(wide, **opt), [])
    want("新しい筋だけ", new_streaks(streaks(one, **opt), streaks(two, **opt)), [(140, 60, 74, 2)])
    want("同じ画像", new_streaks(streaks(two, **opt), streaks(two, **opt)), [])
    want("帯の下の座標", streaks(one, margin=(20, 10)), [(100, 40, 53, 1)])
    want("範囲の外", in_rect(streaks(two, **opt), (120, 0, 200, 120)), [(140, 60, 74, 2)])
    red, blue = base.copy(), base.copy()
    red[40:53, 100] = (120, 100, 100)   # 暗くても灰色でない（赤と緑の差）
    blue[40:53, 100] = (100, 100, 125)  # 同じく緑と青の差
    want("赤みの筋", streaks(red, **opt), [])
    want("青みの筋", streaks(blue, **opt), [])
    at = [(100, 40, 53, 1)]
    want("横に 2 ずれは同じ筋", new_streaks([(98, 40, 53, 1)], at), [])
    want("横に 3 ずれは新しい", new_streaks([(97, 40, 53, 1)], at), at)
    want("縦に 4 空くまで同じ筋", new_streaks([(100, 20, 36, 1)], at), [])
    want("縦に 5 空けば新しい", new_streaks([(100, 20, 35, 1)], at), at)
    with tempfile.TemporaryDirectory() as d:
        big = os.path.join(d, "big.png")
        Image.fromarray(one).resize((400, 240), Image.NEAREST).save(big)
        want("拡大した画像", streaks(load(big, scale=2), **opt), at)
        before, after = os.path.join(d, "before"), os.path.join(d, "after")
        for folder, files in ((before, {"x.png": one, "only_before.png": base}),
                              (after, {"x.png": two, "only_after.png": base})):
            os.makedirs(folder)
            for name, img in files.items():
                Image.fromarray(img).save(os.path.join(folder, name))
        with contextlib.redirect_stdout(io.StringIO()):
            got = compare([before, after], opt, out=os.path.join(d, "out"))
        want("フォルダの比べ", got, ({"pairs": 1, "before": 1, "after": 2, "new": 1}, 2))
        want("候補の図", os.path.isfile(os.path.join(d, "out", "x_lines.png")), True)
    if errors:
        sys.exit("[screen_lines] self-test 失敗: " + " / ".join(errors))
    print("[screen_lines] self-test ok")


def main():
    ap = argparse.ArgumentParser(
        description="ゲームの画面から細い暗い縦の筋の候補を拾う。支柱や橋脚の縁も拾うので、候補は画像を開いて目で確かめる。",
        epilog="例: python -X utf8 tools/blender/screen_lines.py work/before work/after --out work/lines\n"
               "    拡大して貼り合わせた図: … 図.png --crop 528,0,1048,440 --scale 2 --margin 0,0",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="*", help="前と後の画面（PNG かフォルダ）。1 つだけなら筋を全部出す")
    ap.add_argument("--min-height", type=int, default=12, help="筋の最小の高さ（画素。128 は 12、256 は 24 を目安。既定 12）")
    ap.add_argument("--max-width", type=int, default=4, help="筋の最大の幅（画素。既定 4）")
    ap.add_argument("--bright", type=int, default=135, help="暗いとみなす明るさの上（既定 135）")
    ap.add_argument("--black", type=int, default=50, help="これ以下の明るさは拾わない（黒い枠・字。既定 50）")
    ap.add_argument("--margin", type=lambda t: ints(t, 2, "--margin"), default=(40, 25),
                    help="上下の拾わない行数（ツールバー,状態行。既定 40,25）")
    ap.add_argument("--rect", type=lambda t: ints(t, 4, "--rect"), help="この範囲 x0,y0,x1,y1 にかかる筋だけを出す")
    ap.add_argument("--crop", type=lambda t: ints(t, 4, "--crop"), help="読む前に切り出す範囲 x0,y0,x1,y1（元の画像の画素）")
    ap.add_argument("--scale", type=int, default=1, help="画像が拡大されている倍率（この画素おきに取る。既定 1）")
    ap.add_argument("--all", action="store_true", help="前にもあった筋も出す（直す前からある筋を探すとき）")
    ap.add_argument("--out", help="候補の切り抜き（左が前、右が後）を書くフォルダ")
    ap.add_argument("--self-test", action="store_true", help="筋を足した画像で拾えることを確かめる")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if len(args.images) not in (1, 2):
        ap.error("画面は 1 つか 2 つ（前 後）")
    if args.scale < 1 or args.max_width < 1 or args.min_height < 1:
        ap.error("--scale・--max-width・--min-height は 1 以上")
    opt = dict(min_height=args.min_height, max_width=args.max_width, bright=args.bright, black=args.black,
               margin=args.margin)
    total, unpaired = compare(args.images, opt, args.crop, args.scale, args.rect, args.all, args.out)
    if len(args.images) == 2:
        print(f"[lines] {total['pairs']} 組。筋の数 前 {total['before']} 後 {total['after']}、前の同じ位置に無い筋 {total['new']}")
    else:
        print(f"[lines] {total['pairs']} 枚。筋の数 {total['after']}")
    if unpaired:
        sys.exit(f"[lines] 比べていない画面が {unpaired} 枚ある（上の注意）")


if __name__ == "__main__":
    main()
