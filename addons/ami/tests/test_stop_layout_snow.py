"""配置が 16 を超える停留所の dat は、配置 16 に季節 1（雪）の行を持つ（#1315）。

本家は配置の数を 16 に縮め、カーソルと道具の絵を「2 + 配置の数」番目の子、つまり配置 16 のタイルの 3 つ目の子から引く。
タイルの子は季節ごとに 2 つ（奥・手前）なので、雪の行が無いと 3 つ目が無く、起動の途中で落ちる。
"""
import unittest
from pathlib import Path

ADDON = Path(__file__).resolve().parents[1]


def objects(path):
    """dat の中の物ごとに、キー（小文字）と値の表を返す。物の区切りは - で始まる行。"""
    dat = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("-"):
            yield dat
            dat = {}
        elif "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            dat[key.strip().lower()] = value.strip()
    yield dat


class StopLayoutSnowTest(unittest.TestCase):
    def test_layout_16_has_a_snow_row(self):
        for folder in ("src", "src256"):
            checked = 0
            for path in sorted((ADDON / folder).glob("*.dat")):
                for dat in objects(path):
                    if dat.get("type") != "stop":
                        continue
                    dims = dat.get("dims", "").split(",")
                    if len(dims) < 3 or int(dims[2]) <= 16:
                        continue
                    checked += 1
                    with self.subTest(folder=folder, name=dat.get("name")):
                        self.assertIn("backimage[16][0][0][0][0][1]", dat)
            # 対象が 1 つも見つからないのは、読み方か置き場が変わったとき
            self.assertGreater(checked, 0, folder)


if __name__ == "__main__":
    unittest.main()
