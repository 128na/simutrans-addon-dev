"""iss の元データ（Illustrator の .ai。PDF 互換で保存したもの）を PNG に描き出す。

PyMuPDF が要る（リポジトリには入れない）。入れ方と癖は docs/reference/iss-ai-source.md。
  pip install --target <一時フォルダ>/pylib pymupdf
  set PYLIB=<一時フォルダ>/pylib

使い方（python -X utf8 で流す）:
  iss_ai_render.py <.ai のパス> <出力 PNG> [--scale 1.0] [--clip x0,y0,x1,y1] [--page 0] [--bg 90,100,110]
  iss_ai_render.py <.ai のパス> --info        # アートボード・パス数・色・レイヤー（OCG）を出す
アートボードの外（ペーストボード）は描かない。--clip の座標はアートボード（ページ）の座標（左上が 0,0）。
"""
import argparse
import collections
import os
import sys

if os.environ.get("PYLIB"):
    sys.path.insert(0, os.environ["PYLIB"])
import pymupdf  # noqa: E402
from PIL import Image  # noqa: E402


def info(path):
    d = pymupdf.open(path)
    print("pages:", d.page_count)
    print("layers(OCG):", {k: (v["name"], v["on"]) for k, v in d.get_ocgs().items()})
    for i in range(d.page_count):
        pg = d[i]
        dr = pg.get_drawings()
        c = collections.Counter()
        for p in dr:
            f = p.get("fill")
            c[tuple(round(x, 2) for x in f) if f else None] += 1
        inside = sum(1 for p in dr if p["rect"].intersects(pg.rect))
        print(f"page {i}: {pg.rect.width:.0f}x{pg.rect.height:.0f} paths={len(dr)} (artboard内 {inside})")
        for k, v in c.most_common(8):
            print("   fill", k, v)


def render(path, out, scale, clip, page, bg):
    d = pymupdf.open(path)
    pg = d[page]
    kw = {"matrix": pymupdf.Matrix(scale, scale), "alpha": True}
    if clip:
        kw["clip"] = pymupdf.Rect(*clip)
    pix = pg.get_pixmap(**kw)
    im = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
    canvas = Image.new("RGBA", im.size, (*bg, 255))
    canvas.alpha_composite(im)  # 白い線は透明背景に描かれているので、暗い背景に重ねて見る
    canvas.convert("RGB").save(out)
    print(out, im.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ai")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--clip")
    ap.add_argument("--page", type=int, default=0)
    ap.add_argument("--bg", default="90,100,110")
    ap.add_argument("--info", action="store_true")
    a = ap.parse_args()
    if a.info:
        info(a.ai)
        return
    if not a.out:
        ap.error("出力 PNG を指定する")
    clip = tuple(float(x) for x in a.clip.split(",")) if a.clip else None
    render(a.ai, a.out, a.scale, clip, a.page, tuple(int(x) for x in a.bg.split(",")))


if __name__ == "__main__":
    main()
