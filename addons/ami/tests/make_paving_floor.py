"""test_building_paving.py の「舗装でない画素は変わらない」の元データを作り直す（#1597）。

使い方（addons/ami で）: python -X utf8 tests/make_paving_floor.py <舗装の無いシートがあるコミット> <下見の画像を置くフォルダ> [--write]
--write なしは下見の画像だけを書く。赤が、コミットの絵と今の src の絵の違う画素（舗装してよい所になる）。
違う画素はすべて許されるので、屋根・壁・物に赤が無いことを目で見てから --write でマスクと指紋を tests/data/ に書く。
舗装の無い絵は、sheetlib の tile_paving.lay の先頭で一時的に `return np.zeros(brick.shape, bool)` にして描いてコミットする。
舗装済みの絵のコミットを渡すと中止する。
"""
import hashlib
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import test_building_paving as T  # noqa: E402


def old_sheet(base, name):
    return np.array(Image.open(io.BytesIO(subprocess.check_output(
        ["git", "show", f"{base}:addons/ami/src/{name}.png"]))).convert("RGBA"))


def paved(im, name):
    """歩道の画素が下限に届く升があれば、舗装済みの絵"""
    for season, row in enumerate(T.ROWS):
        field, own = T.laid(row)
        r = T.SEASON_ROWS.get(name, (0, 1))[season]
        for c, low in enumerate(T.LEAST[name][season]):
            cell = im[r * T.CELL:(r + 1) * T.CELL, c * T.CELL:(c + 1) * T.CELL, :3]
            if low and ((cell == field).all(-1) & own).sum() >= low:
                return True
    return False


def main(base, out, write=""):
    hashes = {}
    for name in sorted(T.LEAST):
        old = old_sheet(base, name)
        if paved(old, name):
            sys.exit(f"{base} の {name} は舗装済み。舗装の無い絵のコミットを渡す")
        new = T.rgba(name)
        mask = (old != new).any(-1)
        if write == "--write":
            Image.fromarray(mask).save(T.mask_path(name), optimize=True)
        hashes[name] = T.outside_sha(old, mask)
        show = new[..., :3].copy()
        show[mask] = (show[mask] // 3 + (170, 0, 0)).astype(np.uint8)
        Image.fromarray(show).save(os.path.join(out, name + "_floor.png"))
        print(name, int(mask.sum()))
    if write != "--write":
        return
    with open(T.HASHES, "w", encoding="utf-8", newline="\n") as f:
        json.dump(hashes, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
