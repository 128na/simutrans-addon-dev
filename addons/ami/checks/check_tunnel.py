"""坑口の奥の絵と手前の絵の分け方の検査（#546）。check.sh が呼ぶ。Python の標準ライブラリだけで動く。

    python -X utf8 checks/check_tunnel.py [src のディレクトリ]

坑口のシート（dat が obj=tunnel の backimage・frontimage で指すセル）は、奥の絵が坑口の全体で、手前の絵はそのうち車両に覆いかぶさる所
（tools/README.md の tunnel_sheet の clearance）。次の 8 つを見る。
- 坑口の手前の辺の画素（EDGE）と、口が奥を向く坑口の丘の側の隅の画素（CORNER。#1215）が、奥の絵か手前の絵で塗ってある（128 だけ。#649）
- 手前の絵の塗った画素は、同じ向き・季節の奥の絵でも塗ってある（躯体が手前の絵にしか無い = 分けていない作りに戻ると落ちる）
- 口の面が手前を向く向き（backimage[n]・[w]）では、車両の空間より奥に見える躯体の画素（BEHIND）が、手前の絵で透明・奥の絵で塗ってある
  （手前の絵が躯体の全部に戻ると落ちる）
- 隣どうしに並べた坑口がつながる絵（向きの後に l・r・m の付くキー。#1102）は、catalog.BROAD_TUNNELS のトンネルに夏・雪とも 4 組そろっていて、
  ほかのトンネルには無い（makeobj は 1 つでもあると 4 組を読む）
- 坑口の外側の柱と側面（PILLAR）が、隣に坑口のある側では手前の絵に無く、無い側にはある（l・r・m の取り違えや、境に柱が残ると落ちる）
- 広い坑口の、口の面が手前を向く向きの奥の絵で、先に描かれる隣の列の地面（NEIGHBOUR）が透明（塗ると、隣の列の車両がマスの境で縦に切れる）
- 広い坑口の道路の m の手前の絵に、中の柱の奥の側（MIDDLE）がある（無いと、奥の側の車線の車両が柱の上に描かれる）
- 広い坑口の道路の雪の l・r の奥の絵で、隣のある側の路肩（INNER）が路面の色（雪が残ると、列の間に雪の帯が出る）
送電線の坑口（waytype=power。#1523）は見ない: 車両が通らず、絵は手前の絵 1 枚で、奥は空のセル（blender/power_portal.py）。
CHECK_SKIP_MISSING=1 は、シートの無い物を飛ばす。
"""
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib・catalog
import catalog  # noqa: E402
from check_lib import CELL, SCALE, SRC, cell_of, drop_missing, fmt, opaque_mask, read_dats, read_rows  # noqa: E402

# 128 のセルの中の画素の位置。分けると手前の絵から抜ける画素（21 枚の夏・雪で共通の所）から選んだ。256 は 2 倍の位置
BEHIND = {"n": ((68, 125), (75, 122), (81, 116), (86, 116)), "w": ((170, 115), (175, 120), (184, 124), (188, 124))}
# 坑口の手前の辺の画素。奥か手前の絵で塗ってある（欠けると地面が見えて 1 画素の線になる。#649）。n・w は口の下辺、s・e は覆いの手前の辺。
# 128 だけで見る（256 の位置は確かめていない）
EDGE = {"n": ((82, 137), (101, 146)), "s": ((96, 112), (135, 127)), "e": ((157, 112), (110, 127)), "w": ((171, 138), (153, 146))}
# 口が奥を向く坑口の、丘の側の辺の端の画素。透明だと、升の境ごとに坂の地面が 1 画素見える（雪で黒い点。#1215）
CORNER = {"s": ((64, 96),), "e": ((191, 96),)}
EDGE_SHARED = {"e": ((110, 127),)}  # 南の隣（l の側）との境の画素。隣に坑口があれば、隣の屋根の絵が塗る（#1102）
# 広い坑口（#1102）: キーの添字 → 隣に坑口のある側。+1 は口の高い側の向きを時計回りに 90 度回した側（本体の obj/tunnel.cc の calc_image の gr_l）
BROAD = {"": (), "l": (1,), "r": (-1,), "m": (1, -1)}
# 手前の絵の、外側の柱・側面の画素（(向き, 側) → 位置）。対象の 13 枚の夏・雪で共通の所から選んだ。s の +1 と e の -1 はカメラの裏で見えない
PILLAR = {("n", 1): ((136, 140), (145, 135)), ("n", -1): ((69, 108), (67, 112)), ("s", -1): ((180, 117), (178, 122)),
          ("e", 1): ((75, 117), (91, 122)), ("w", 1): ((186, 108), (190, 112)), ("w", -1): ((119, 140), (115, 133))}
BEHIND_SIDE = {"n": -1, "w": 1}  # BEHIND の柱のある側。本体が自分より先に描く隣（画面の奥）の側でもある
# 次の 3 つは、直す前と後の絵で違う画素のうち、対象の夏・雪で共通の所から選んだ（#1102）。256 の絵では確かめていない
NEIGHBOUR = {"n": ((72, 111), (68, 115)), "w": ((183, 111), (187, 115))}  # 先に描かれる隣の列の地面
MIDDLE = {"n": ((101, 122), (101, 126)), "w": ((154, 122), (154, 126))}  # 道路の m の柱の、奥の側の車線の車両に重なる所
INNER = {("n", 1): ((131, 152), (133, 153)), ("n", -1): ((84, 118), (77, 122)),  # 道路の、隣のある側の路肩（(向き, 側) → 位置）
         ("w", 1): ((171, 118), (178, 122)), ("w", -1): ((124, 152), (122, 153))}
ROAD_MAX = 100  # 路面の画素の RGB の上限（雪の路肩は 150 以上）


def painted(rows, row, col):
    """セルの塗った画素が 1 の bytes（左上から行の順で CELL * CELL）"""
    return b"".join(opaque_mask(rows[row * CELL + y][col * CELL * 3:(col + 1) * CELL * 3]) for y in range(CELL))


def has(mask, pt):
    return mask[pt[1] * CELL + pt[0]] == 1


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else SRC
    tunnels, skipped = drop_missing(src, [o for o in read_dats(src) if o["obj"] == "tunnel" and o["waytype"] != "power"])
    errors, sheets, pairs = [], {}, 0
    for o in tunnels:
        want = {f"{kind}[{d}{b}][{season}]" for kind in ("frontimage", "backimage") for d in "nsew" for season in (0, 1)
                for b in (BROAD if o["name"] in catalog.BROAD_TUNNELS else ("",))}
        have = {k for k in o["keys"] if k.startswith(("frontimage[", "backimage["))}
        if want != have:
            errors.append(f"{o['name']}: 坑口の絵のキーが違う（足りない {sorted(want - have)}・余り {sorted(have - want)}）")
            continue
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
            short = [cell for cell in (front, back) if len(sheets[cell[0]]) < (cell[1] + 1) * CELL]
            if short:
                errors.append(f"{o['name']}: {key} のセル {fmt(short[0])} が、シートの行の外（シートを描き直していない）")
                continue
            f = painted(sheets[front[0]], front[1], front[2])
            b = painted(sheets[back[0]], back[1], back[2])
            pairs += 1
            front_only = (int.from_bytes(f, "big") & ~int.from_bytes(b, "big")).to_bytes(len(f), "big").count(1)
            if front_only:
                errors.append(f"{o['name']}: {key} {fmt(front)} の {front_only} 画素が、奥の絵 {fmt(back)} に無い")
            face, sides = key[len("frontimage[")], BROAD[key[len("frontimage[") + 1:].split("]")[0]]
            missing = [pt for pt in EDGE.get(face, ()) + CORNER.get(face, ()) if SCALE == 1 and not has(f, pt) and not has(b, pt) and not (pt in EDGE_SHARED.get(face, ()) and 1 in sides)]
            if missing:
                errors.append(f"{o['name']}: {key} の向きで、手前の辺か丘の側の隅の画素 {missing} が、奥の絵 {fmt(back)} でも手前の絵 {fmt(front)} でも透明")
            for side in (1, -1):
                points = [(x * SCALE, y * SCALE) for x, y in PILLAR.get((face, side), ())]
                wrong = [pt for pt in points if has(f, pt) == (side in sides)]
                if wrong:
                    errors.append(f"{o['name']}: {key} の手前の絵 {fmt(front)} の画素 {wrong} に、"
                                  + ("隣に坑口のある側の柱が残っている" if side in sides else "外側の柱が無い"))
            points = [(x * SCALE, y * SCALE) for x, y in BEHIND.get(face, ()) if BEHIND_SIDE[face] not in sides]
            wrong = [pt for pt in points if has(f, pt) or not has(b, pt)]
            if wrong:
                errors.append(f"{o['name']}: {key} の向きで、車両より奥の画素 {wrong} が、手前の絵で透明・奥の絵で塗り、になっていない")
            if not sides:
                continue
            at = lambda pts: [(x * SCALE, y * SCALE) for x, y in pts]
            if BEHIND_SIDE.get(face) in sides:
                wrong = [pt for pt in at(NEIGHBOUR[face]) if has(b, pt)]
                if wrong:
                    errors.append(f"{o['name']}: {key} の奥の絵 {fmt(back)} の画素 {wrong} に、先に描かれる隣の列の地面が残っている（隣の列の車両が切れる）")
            if o["name"] not in catalog.BROAD_ROAD_TUNNELS or face not in BEHIND_SIDE:
                continue
            if len(sides) == 2:
                wrong = [pt for pt in at(MIDDLE[face]) if not has(f, pt)]
                if wrong:
                    errors.append(f"{o['name']}: {key} の手前の絵 {fmt(front)} の画素 {wrong} に、中の柱の奥の側が無い（奥の側の車線の車両が柱の上に出る）")
            elif key.endswith("[1]"):
                rows, top, left = sheets[back[0]], back[1] * CELL, back[2] * CELL * 3
                wrong = [(x, y) for x, y in at(INNER[face, sides[0]]) if max(rows[top + y][left + x * 3:left + x * 3 + 3]) > ROAD_MAX]
                if wrong:
                    errors.append(f"{o['name']}: {key} の奥の絵 {fmt(back)} の画素 {wrong} が路面の色でない（隣のある側に路肩の雪が残っている）")
    if not tunnels or not pairs:
        errors.append(f"坑口の dat が見つからない: {src}")
    for e in errors:
        print(e)
    if errors:
        raise SystemExit(f"坑口の奥と手前の絵の検査で {len(errors)} 件")
    print(f"坑口の奥と手前の絵の検査は通った（{len(tunnels)} 物・{pairs} 組・飛ばした {skipped} 物）")


if __name__ == "__main__":
    main()
