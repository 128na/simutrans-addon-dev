"""坑口の奥の絵と手前の絵の分け方の検査（#546）。check.sh が呼ぶ。Python の標準ライブラリだけで動く。

    python -X utf8 check_tunnel.py [src のディレクトリ]

坑口のシート（dat が obj=tunnel の backimage・frontimage で指すセル）は、奥の絵が坑口の全体で、手前の絵はそのうち車両に覆いかぶさる所
（tools/README.md の tunnel_sheet の clearance）。次の 2 つを見る。
- 手前の絵の塗った画素は、同じ向き・季節の奥の絵でも塗ってある（躯体が手前の絵にしか無い = 分けていない作りに戻ると落ちる）
- 口の面が手前を向く向き（backimage[n]・[w]）では、奥の絵にだけある画素が MIN_BEHIND より多い
CHECK_SKIP_MISSING=1 は、シートの無い物を飛ばす。
"""
import os
import sys

from check_lib import CELL, SCALE, SRC, TRANSPARENT, cell_of, drop_missing, fmt, read_dats, read_rows

MIN_BEHIND = 100 * SCALE * SCALE  # 口の中の画素（床・奥の壁）。今の絵は 128 で数百以上
KEY = bytes(TRANSPARENT)


def painted(rows, row, col):
    out = set()
    for y in range(CELL):
        line = bytes(rows[row * CELL + y][col * CELL * 3:(col + 1) * CELL * 3])
        if line != KEY * CELL:
            out.update((x, y) for x in range(CELL) if line[x * 3:x * 3 + 3] != KEY)
    return out


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else SRC
    tunnels, skipped = drop_missing(src, [o for o in read_dats(src) if o["obj"] == "tunnel"])
    errors, sheets, pairs = [], {}, 0
    for o in tunnels:
        for key, value in o["keys"].items():
            if not key.startswith("frontimage["):
                continue
            front = cell_of(value)
            back = cell_of(o["keys"].get("back" + key[len("front"):], ""))
            if not front or not back:
                errors.append(f"{o['name']}: {key} か対の backimage がセルを指していない")
                continue
            for name in (front[0], back[0]):
                if name not in sheets:
                    sheets[name] = read_rows(os.path.join(src, name + ".png"), 1 << 20)[2]
            f = painted(sheets[front[0]], front[1], front[2])
            b = painted(sheets[back[0]], back[1], back[2])
            pairs += 1
            if f - b:
                errors.append(f"{o['name']}: {key} {fmt(front)} の {len(f - b)} 画素が、奥の絵 {fmt(back)} に無い")
            if key[len("frontimage["):].split("]")[0] in ("n", "w") and len(b - f) < MIN_BEHIND:
                errors.append(f"{o['name']}: {key} の向きで、奥の絵にだけある画素が {len(b - f)}（{MIN_BEHIND} 以上のはず）")
    if not tunnels or not pairs:
        errors.append(f"坑口の dat が見つからない: {src}")
    for e in errors:
        print(e)
    if errors:
        raise SystemExit(f"坑口の奥と手前の絵の検査で {len(errors)} 件")
    print(f"坑口の奥と手前の絵の検査は通った（{len(tunnels)} 物・{pairs} 組・飛ばした {skipped} 物）")


if __name__ == "__main__":
    main()
