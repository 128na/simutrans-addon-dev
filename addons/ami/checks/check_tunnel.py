"""坑口の奥の絵と手前の絵の分け方の検査（#546）。check.sh が呼ぶ。Python の標準ライブラリだけで動く。

    python -X utf8 checks/check_tunnel.py [src のディレクトリ]

坑口のシート（dat が obj=tunnel の backimage・frontimage で指すセル）は、奥の絵が坑口の全体で、手前の絵はそのうち車両に覆いかぶさる所
（tools/README.md の tunnel_sheet の clearance）。次の 3 つを見る。
- 坑口の手前の辺の画素（EDGE）が、奥の絵か手前の絵で塗ってある（128 だけ。#649）
- 手前の絵の塗った画素は、同じ向き・季節の奥の絵でも塗ってある（躯体が手前の絵にしか無い = 分けていない作りに戻ると落ちる）
- 口の面が手前を向く向き（backimage[n]・[w]）では、車両の空間より奥に見える躯体の画素（BEHIND）が、手前の絵で透明・奥の絵で塗ってある
  （手前の絵が躯体の全部に戻ると落ちる）
CHECK_SKIP_MISSING=1 は、シートの無い物を飛ばす。
"""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib・catalog
from check_lib import CELL, SCALE, SRC, TRANSPARENT, cell_of, drop_missing, fmt, read_dats, read_rows  # noqa: E402

# 128 のセルの中の画素の位置。分けると手前の絵から抜ける画素（21 枚の夏・雪で共通の所）から選んだ。256 は 2 倍の位置
BEHIND = {"n": ((68, 125), (75, 122), (81, 116), (86, 116)), "w": ((170, 115), (175, 120), (184, 124), (188, 124))}
# 坑口の手前の辺の画素。奥か手前の絵で塗ってある（欠けると地面が見えて 1 画素の線になる。#649）。n・w は口の下辺、s・e は覆いの手前の辺。
# 128 だけで見る（256 の位置は確かめていない）
EDGE = {"n": ((82, 137), (101, 146)), "s": ((96, 112), (135, 127)), "e": ((157, 112), (110, 127)), "w": ((171, 138), (153, 146))}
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
            face = key[len("frontimage["):].split("]")[0]
            missing = [pt for pt in EDGE.get(face, ()) if SCALE == 1 and pt not in f and pt not in b]
            if missing:
                errors.append(f"{o['name']}: {key} の向きで、手前の辺の画素 {missing} が、奥の絵 {fmt(back)} でも手前の絵 {fmt(front)} でも透明")
            points = [(x * SCALE, y * SCALE) for x, y in BEHIND.get(face, ())]
            wrong = [pt for pt in points if pt in f or pt not in b]
            if wrong:
                errors.append(f"{o['name']}: {key} の向きで、車両より奥の画素 {wrong} が、手前の絵で透明・奥の絵で塗り、になっていない")
    if not tunnels or not pairs:
        errors.append(f"坑口の dat が見つからない: {src}")
    for e in errors:
        print(e)
    if errors:
        raise SystemExit(f"坑口の奥と手前の絵の検査で {len(errors)} 件")
    print(f"坑口の奥と手前の絵の検査は通った（{len(tunnels)} 物・{pairs} 組・飛ばした {skipped} 物）")


if __name__ == "__main__":
    main()
