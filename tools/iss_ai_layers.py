"""iss の .ai を Illustrator で書き出した物（参照資料のフォルダ iss_ai_layers/<名前>/）を、Illustrator なしで読む。

書き出しは tools/illustrator/export_iss_ai.ps1。読み方と癖は docs/reference/iss-ai-source.md の 6 章。
PyMuPDF と Pillow が要る（リポジトリには入れない）:
  pip install --target <一時フォルダ>/pylib pymupdf
  set PYLIB=<一時フォルダ>/pylib

使い方（python -X utf8 で流す）:
  iss_ai_layers.py tree  <書き出しのフォルダ>                     # レイヤーの木（名前・表示・物の数・範囲）
  iss_ai_layers.py find  <iss_ai_layers のフォルダ> <文字列>      # 名前に文字列を含むレイヤーを全ファイルから探す
  iss_ai_layers.py render <書き出しのフォルダ> <出力 PNG> --layers 0-3,0-5 [--scale 2] [--bg 90,100,110]
      指定したレイヤー（path。tree の左の番号）の PDF を、同じ座標で重ねて描く。白い線は暗い背景で見える。
      --layers は layer_<path>.pdf の path。重ねる順は指定の順（後が上）。
範囲はドキュメント座標（pt。y は上が大きい）。tree の bounds は [左, 上, 右, 下]。
"""
import argparse
import json
import os
import sys

if os.environ.get("PYLIB"):
    sys.path.insert(0, os.environ["PYLIB"])


def load_tree(folder):
    with open(os.path.join(folder, "tree.json"), encoding="utf-8") as f:
        return json.load(f)


def walk(nodes, depth=0, eff=True):
    """(深さ, ノード) を順に返す。n["eff"] は、祖先もすべて表示のときだけ True（実際に画面に出るか）。"""
    for n in nodes:
        n["eff"] = eff and n["visible"]
        yield depth, n
        yield from walk(n["children"], depth + 1, n["eff"])


def fmt_bounds(b):
    if not b:
        return "-"
    return "[" + ", ".join(f"{v:.0f}" for v in b) + "]"


def cmd_tree(a):
    t = load_tree(a.folder)
    tot = t["totals"]
    print(f"{os.path.basename(os.path.normpath(a.folder))}: layers={tot['layers']} paths={tot['pathItems']} "
          f"groups={tot['groupItems']} compound={tot['compoundPathItems']} text={tot['textFrames']} "
          f"symbols={tot['symbolItems']} raster={tot['rasterItems']} placed={tot['placedItems']}")
    for ab in t["artboards"]:
        print("  artboard", ab["name"], fmt_bounds(ab["rect"]))
    for depth, n in walk(t["layers"]):
        # 自身のフラグが表示でも、祖先が隠しなら画面には出ない（実効は隠し）
        vis = "表示" if n["eff"] else ("隠し" if not n["visible"] else "隠し(親が隠し)")
        cnt = " ".join(f"{k}={v}" for k, v in n["own_counts"].items())
        print(f"{'  ' * depth}{n['path']:>5} {n['name']} [{vis}] 自身{n['own_items']} 配下{n['total_items']} "
              f"{fmt_bounds(n['own_bounds'])} {cnt}")
    for e in t.get("errors", []):
        print("  ERROR", e)


def cmd_find(a):
    for d in sorted(os.listdir(a.root)):
        tp = os.path.join(a.root, d, "tree.json")
        if not os.path.exists(tp):
            continue
        for _, n in walk(load_tree(os.path.join(a.root, d))["layers"]):
            if a.text in n["name"]:
                print(f"{d}\t{n['path']}\t{n['name']}\t{'表示' if n['eff'] else '隠し'}\t自身{n['own_items']}")


def cmd_render(a):
    import pymupdf
    from PIL import Image
    t = load_tree(a.folder)
    nodes = {n["path"]: n for _, n in walk(t["layers"])}
    paths = [p.strip() for p in a.layers.split(",") if p.strip()]
    # 各レイヤーの PDF は、そのレイヤーの範囲に合わせたアートボード（余白 2pt）で書いてある。
    # artboard_rect（左, 上, 右, 下。y は上が大きい）で、全体の座標に置く。
    items = []
    x0 = y0 = 1e18
    x1 = y1 = -1e18
    for p in paths:
        n = nodes[p]
        if "export" not in n:
            sys.exit(f"レイヤー {p}（{n['name']}）は自身の物が無く、絵が無い。サブレイヤーを指定する（tree で見る）")
        r = n["export"]["artboard_rect"]
        items.append((p, r))
        x0, x1 = min(x0, r[0]), max(x1, r[2])
        y0, y1 = min(y0, -r[1]), max(y1, -r[3])
    s = a.scale
    W, H = int(round((x1 - x0) * s)), int(round((y1 - y0) * s))
    bg = tuple(int(v) for v in a.bg.split(","))
    canvas = Image.new("RGBA", (W, H), (*bg, 255))
    for p, r in items:
        doc = pymupdf.open(os.path.join(a.folder, f"layer_{p}.pdf"))
        pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(s, s), alpha=True)
        im = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
        canvas.alpha_composite(im, (int(round((r[0] - x0) * s)), int(round((-r[1] - y0) * s))))
    canvas.convert("RGB").save(a.out)
    print(a.out, canvas.size, "原点（左上）= ドキュメント座標", (x0, -y0))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("tree")
    p.add_argument("folder")
    p.set_defaults(fn=cmd_tree)
    p = sub.add_parser("find")
    p.add_argument("root")
    p.add_argument("text")
    p.set_defaults(fn=cmd_find)
    p = sub.add_parser("render")
    p.add_argument("folder")
    p.add_argument("out")
    p.add_argument("--layers", required=True)
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--bg", default="90,100,110")
    p.set_defaults(fn=cmd_render)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
