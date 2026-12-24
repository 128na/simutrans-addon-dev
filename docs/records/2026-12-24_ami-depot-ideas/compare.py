"""見比べの画像を作る（#1219）。python3 compare.py <シートの置き場> <出力の置き場>

compare_<線路・道路>_1x・3x.png  今の絵と案 A〜C（入口が手前・裏、雪、夜の光る所、8 段の色）
others_1x・3x.png                残り 5 種の今の絵と案
turns_<線路・道路>_2x.png        案 A〜C の 4 つの向き（夏）、turns_others_2x.png は残り 5 種
夜の絵は、普通の色を本体の夜の式で暗くし、光る色を夜の色に替えた合成（ゲームの画面ではない）。"""
import os
import sys

from sheets import SRC, load, scene, table

JP = {"rail": "線路", "road": "道路", "tram": "路面軌道", "narrow": "狭軌", "monorail": "モノレール", "maglev": "リニア", "canal": "運河"}
OTHERS = ("tram", "narrow", "monorail", "maglev", "canal")
VIEWS = (("夏", 0, {}), ("夏・裏", 2, {}), ("雪", 0, dict(snow=1)), ("雪・裏", 2, dict(snow=1)), ("夜", 0, dict(night=True)),
         ("夜・裏", 2, dict(night=True)), ("8 段の色", 0, dict(eight=True)))


def main(src, out):
    def now(k):
        return load(os.path.join(SRC, f"ami_{k}_depot.png"))

    def idea(n):
        return load(os.path.join(src, n + ".png"))

    for k in ("rail", "road"):
        cols = [now(k)] + [idea(f"{k}_{c}") for c in "abc"]
        heads = [f"{JP[k]} 今"] + [f"案{c}" for c in "ABC"]
        rows = [(name, [scene(k, s, lay, **kw) for s in cols]) for name, lay, kw in VIEWS]
        for scale in (1, 3):
            table(rows, heads, scale, os.path.join(out, f"compare_{k}_{scale}x.png"))
        rows = [(f"案{c}", [scene(k, idea(f"{k}_{c}"), lay) for lay in range(4)]) for c in "abc"]
        table([(n.upper(), p) for n, p in rows], ["口=南", "口=東", "口=北", "口=西"], 2, os.path.join(out, f"turns_{k}_2x.png"))
    rows = [("今・夏", [scene(k, now(k), 0) for k in OTHERS])]
    rows += [("案・" + name, [scene(k, idea(k + "_a"), lay, **kw) for k in OTHERS]) for name, lay, kw in VIEWS]
    for scale in (1, 3):
        table(rows, [JP[k] for k in OTHERS], scale, os.path.join(out, f"others_{scale}x.png"))
    table([(JP[k], [scene(k, idea(k + "_a"), lay) for lay in range(4)]) for k in OTHERS], ["口=南", "口=東", "口=北", "口=西"], 2,
          os.path.join(out, "turns_others_2x.png"))


if __name__ == "__main__":
    main(*sys.argv[1:3])
