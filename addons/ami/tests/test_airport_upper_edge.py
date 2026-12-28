"""大型空港の棟（#1768）の舗装が、升の奥の 2 辺でエプロンの絵と同じ行まであるか（src の PNG）。

building_ground() は奥の辺がエプロンより 1px 低く、舗装をそこで切ると、隣のエプロンとの境に草が点線に出る。
地方空港の建物（#1692）は対象にしない（#1768 では既存の絵を変えない）。
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "checks"), os.path.join(ROOT, "blender")]
from check_lib import CELL, SRC, cell_of, offset_of, opaque_mask, read_dats, read_rows  # noqa: E402

PREFIXES = ("ami_airport_concourse", "ami_airport_terminal_hall")


def upper_row(x):
    """pak128 の座標で、列 x のエプロンの絵のいちばん上の行（ami_apron の絵と同じ）"""
    return 95 - x // 2 if x < 64 else 64 + (x - 64) // 2


class UpperEdge(unittest.TestCase):
    def test_paving_reaches_apron_edge(self):
        sheets, bad, checked = {}, [], 0
        for o in read_dats(SRC):
            if not o["name"].startswith(PREFIXES):
                continue
            for key, value in o["keys"].items():
                if not key.startswith("backimage["):
                    continue
                sheet, r, c = cell_of(value)
                if sheet not in sheets:
                    path = os.path.join(SRC, sheet + ".png")
                    sheets[sheet] = read_rows(path, read_rows(path, 1)[1])[2]
                dx, dy = offset_of(value)
                mask = [opaque_mask(sheets[sheet][r * CELL + y - dy][c * CELL * 3:(c + 1) * CELL * 3]) for y in range(64, 97)]
                # 1 升の棟は端の行が全部不透明。中央棟は奥の升が透けるので、下の行がある列だけを見る
                hall = o["name"] == "ami_airport_terminal_hall"
                miss = [x for x in range(128) if not mask[upper_row(x) - 64][x - dx] and (not hall or mask[upper_row(x) - 63][x - dx])]
                if miss:
                    bad.append(f"{o['name']} {key}: 列 {miss[:4]}（{len(miss)} 画素）")
                checked += 1
        self.assertGreater(checked, 0)
        self.assertEqual(bad, [], "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
