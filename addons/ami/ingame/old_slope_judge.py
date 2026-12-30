"""坂の way の中にのぞく地面の画素を数える（ingame/old_slope_check.sh。#1961）。

使い方（アドオンのディレクトリで）: python -X utf8 ingame/old_slope_judge.py <地形だけの画面のフォルダ> <way を敷いた画面のフォルダ> <印を付けた画像のフォルダ>

2 枚の同じ位置の画面を比べ、違う画素を way、同じ画素を地面とする。地面の画素のうち、同じ列の上と下の 2px 以内の両方に way の画素があるもの
（way の中の 1〜2px のすき間）を数える。[slope] <画面> <数> を出し、印（赤）を付けた画像を書く。画面が 1 枚も無ければ終了コード 1。
"""
import pathlib
import sys

from PIL import Image, ImageChops

GAP = 2
TOP, BOTTOM = 40, 40  # 画面の上下の道具の列と状態の行を除く


def gaps(bare, laid):
    w, h = bare.size
    diff = ImageChops.difference(bare.convert("RGB"), laid.convert("RGB"))
    px = diff.load()
    way = [[px[x, y] != (0, 0, 0) for y in range(h)] for x in range(w)]
    out = []
    for x in range(w):
        col = way[x]
        for y in range(TOP, h - BOTTOM):
            if not col[y] and any(col[y - k] for k in range(1, GAP + 1)) and any(col[y + k] for k in range(1, GAP + 1)):
                out.append((x, y))
    return out


def main():
    ground, laid, out = map(pathlib.Path, sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=True)
    names = sorted(p.name for p in laid.glob("*.png") if (ground / p.name).exists())
    for name in names:
        a, b = Image.open(ground / name), Image.open(laid / name).convert("RGB")
        found = gaps(a, b)
        for p in found:
            b.putpixel(p, (255, 0, 0))
        b.save(out / name)
        print(f"[slope] {name[:-4]} {len(found)}")
    return 0 if names else 1


if __name__ == "__main__":
    sys.exit(main())
