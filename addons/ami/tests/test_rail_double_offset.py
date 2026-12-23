"""1 マス複線（#1103）の車両の寄せの値（catalog.RAIL_DOUBLE_OFFSET。遊ぶ人に伝える値）と、描いた線路の位置が合うか（#1158）。
src/ の直線のセルを比べる。複線の外側の半分は、在来線の 1 本の線路の絵を、線路に直角に寄せの値の分だけ左右へずらした物と同じになる。
値だけを変えて描き直していない・描く側が値を使わなくなった、のどちらでも落ちる。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest

import numpy as np

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))  # ingame/catalog.py ではなく、こちらの catalog を読む
import catalog  # noqa: E402
from check_lib import CELL, SCALE, SRC, TRANSPARENT, cell_of, read_dats, read_rows  # noqa: E402

# 直線のキー → 線路に沿って変わらない座標 u = x + k * y の k（画面で、南北の線路は右上がり、東西は右下がり）
STRAIGHTS = {"image[ns][0]": 2, "image[ew][0]": -2}
SEARCH = range(12 * SCALE, 41 * SCALE)  # ずれ（u の画素）を探す範囲
CORE = 6 * SCALE   # 線路の中心の近く（もう 1 本の道床と重なる）は比べない


def profile(obj, key, k):
    """直線のセルの、u ごとの明るさの平均（u → 値）。画素の少ない端は除く"""
    sheet, row, col = cell_of(obj["keys"][key])
    rows = read_rows(os.path.join(SRC, sheet + ".png"), (row + 1) * CELL)[2]
    cell = np.array([np.frombuffer(bytes(rows[y][col * CELL * 3:(col + 1) * CELL * 3]), np.uint8)
                     for y in range(row * CELL, (row + 1) * CELL)]).reshape(CELL, CELL, 3).astype(float)
    ys, xs = np.nonzero(~np.all(cell == TRANSPARENT, axis=2))
    lum = cell[ys, xs] @ (0.299, 0.587, 0.114)
    u = xs + k * ys
    count = np.bincount(u - u.min())
    total = np.bincount(u - u.min(), lum)
    return {int(u.min()) + i: total[i] / n for i, n in enumerate(count) if n > 20 * SCALE}


class RailDoubleOffsetTest(unittest.TestCase):
    def test_tracks_are_drawn_at_the_vehicle_offset(self):
        objs = {o["name"]: o for o in read_dats(SRC)}
        single, double = objs["ami_rail_ballast"], objs[catalog.RAIL_DOUBLE]
        # 寄せは 1/64 マス。画面の横へは 64 * 寄せ / 64 画素（128px の座標）、u ではその 2 倍
        want = 2 * SCALE * catalog.RAIL_DOUBLE_OFFSET
        for key, k in STRAIGHTS.items():
            one, two = profile(single, key, k), profile(double, key, k)
            center = (min(one) + max(one)) / 2

            def error(shift):
                diffs = []
                for u, v in one.items():
                    if abs(u - center) > CORE:
                        moved = u - shift if u < center else u + shift
                        if moved in two:
                            diffs.append(abs(two[moved] - v))
                return sum(diffs) / len(diffs) if len(diffs) > len(one) / 2 else float("inf")

            with self.subTest(key=key):
                best = min(SEARCH, key=error)
                self.assertLessEqual(abs(best - want), SCALE,
                                     f"{catalog.RAIL_DOUBLE} の線路の寄せが絵では {best / (2 * SCALE):.1f}（catalog.RAIL_DOUBLE_OFFSET は "
                                     f"{catalog.RAIL_DOUBLE_OFFSET}。u のずれ {best}、期待 {want}）")


if __name__ == "__main__":
    unittest.main()
