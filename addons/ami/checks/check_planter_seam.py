"""中央分離帯の植栽つきの壁（ami_wall_road_<版>_planter と _light）の、画面で横向きの斜めの継ぎ目の検査（#1293）。check.sh が呼ぶ。Blender は使わない。

    python -X utf8 checks/check_planter_seam.py [src のディレクトリ]

横向きの斜めは diagonal[nw] の升と diagonal[se] の升が交互に並び、se は nw より画面で右へ 64px・上へ 32px にずれる。2 つの升の奥と手前の絵を重ねた
128px の 1 周期で、生け垣の行と影の帯の行のどの列にも絵があること（空くと下の路面と白線が点で見える）を見る。
pak128 の絵（src/）だけを見る（256 の絵は git に無い。直しは 256 にも掛けている）。
"""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib
from check_lib import TRANSPARENT, cell_of, read_dats, read_rows  # noqa: E402

# 版 → (生け垣の行, 影の帯の行)。nw の升の座標（セルの画素）
ROWS = {"front": (range(93, 98), range(101, 103)), "center": (range(93, 98), range(101, 103)), "back": (range(122, 128), range(130, 133))}
NAMES = [f"ami_wall_road_{v}_planter{s}" for v in ROWS for s in ("", "_light")]
KEYS = [f"{layer}diagonal[{d}]" for layer in ("back", "front") for d in ("nw", "se")]


def main(src):
    errors, checked = [], 0
    objs = {o["name"]: o for o in read_dats(src) if o["name"] in NAMES}
    for name in NAMES:
        o = objs.get(name)
        if o is None:
            errors.append(f"{name}: dat が無い")
            continue
        path = os.path.join(src, name + ".png")
        width, _, rows = read_rows(path, read_rows(path, 1)[1])
        cells = []
        for key in KEYS:
            value = o["keys"].get(key)
            if value:
                sheet, r, c = cell_of(value)
                assert sheet == name, f"{name}: {key} がほかのシートを指す"
                cells.append((key, r, c))

        def painted(r, c, x, y):
            i = 3 * (c * 256 + x)
            return tuple(rows[r * 256 + y][i:i + 3]) != TRANSPARENT

        hedge, shadow = ROWS[name.split("_")[3]]
        for what, ys in (("生け垣", hedge), ("影の帯", shadow)):
            for y in ys:
                # 画面の列 x（0〜127）: nw の升はセルの 64 + x、se の升はセルの 64 + (x - 64) % 128。se の行は nw の行 + 32
                gaps = [x for x in range(128) if not any(
                    painted(r, c, 64 + x, y) if "[nw]" in key else painted(r, c, 64 + (x - 64) % 128, y + 32)
                    for key, r, c in cells)]
                checked += 1
                if gaps:
                    errors.append(f"{name}: 横向きの斜めの{what}の行 {y} に空きがある（列 {gaps[:8]}。下の路面が点で見える。#1293）")
    for e in errors:
        print(e)
    if errors:
        print(f"[check_planter_seam] {len(errors)} 件")
        return 1
    print(f"[check_planter_seam] {len(NAMES)} 物の横向きの斜めの {checked} 行に空きが無い")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")))
