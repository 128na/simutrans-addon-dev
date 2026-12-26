"""駅の上屋・駅舎・跨線橋（#1330）の dat のキーが指すセルと値の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く。上屋は 112 配置で、列 = layout % 16、行 = 季節 * 8 + layout // 16（#1354）。ほかの列は layout。
駅舎は奥の絵だけで、行 0 = 夏・1 = 雪。跨線橋は全部の layout に奥と手前があり、行 0・1 = 夏の奥・手前、行 2・3 = 雪の奥・手前。
"""
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
from catalog import RAIL_CANOPIES, RAIL_FOOTBRIDGES, RAIL_STAIR_PLATFORMS  # noqa: E402

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
from platform_layout import base_across, platform_orbits, rot  # noqa: E402

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d+)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)


def text_of(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return f.read()


class StationDat(unittest.TestCase):
    def check(self, name, layouts, want, lines):
        text = text_of(name)
        got = {(m[0], int(m[1]), int(m[2])): (m[3], int(m[4]), int(m[5])) for m in LINE.findall(text)}
        self.assertEqual(got, {k: (name, *v) for k, v in want.items()})
        for line in (f"dims=1,1,{layouts}", "waytype=track", "enables_pax=1", "enables_post=1", "level=2", "maintenance=3600", *lines):
            self.assertIn(line + "\n", text)

    def test_canopy(self):
        # 平地（0〜15）と坂（48〜111）はビット 3 が手前の絵、斜め（16〜47）は奥の絵。横の斜めの手前の側（40〜47）と、二段の坂の 96〜103 は、
        # 奥の絵のほかに手前の絵もある（列は同じで、季節ごとの 8 行目。0 から数えて 7）
        want = {("frontimage" if la & 8 and not 16 <= la < 48 else "backimage", la, s): (8 * s + la // 16, la % 16) for la in range(112) for s in (0, 1)}
        want.update({("frontimage", la, s): (8 * s + 7, la % 16) for la in (*range(40, 48), *range(96, 104)) for s in (0, 1)})
        self.assertEqual(len(want), 2 * (112 + 16))
        # 床の光（#1419）: 1 枚だけの配置に、もう片方の絵が付く（行 16 から、季節ごとに 7 行）。灯具の無い斜めの角の三角には無い
        lit = [*range(16), *range(17, 24, 2), *range(24, 32, 2), *range(32, 40, 2), *range(48, 96), *range(104, 112)]
        want.update({("backimage" if ("frontimage", la, s) in want else "frontimage", la, s): (16 + 7 * s + la // 16, la % 16) for la in lit for s in (0, 1)})
        self.assertEqual(len(want), 2 * (112 + 16 + 84))
        for name in RAIL_CANOPIES:
            with self.subTest(name):
                self.check(name, 112, want, ("type=stop", "cost=120000", "noconstruction=1"))

    def test_canopy_light_holes(self):
        """床が手前の絵の配置（平地と坂のビット 3）で、床を抜いて光を置いた画素の下には、奥の絵の床がある（無いと、床に下の地面が覗く。#1419）"""
        for name in RAIL_CANOPIES:
            a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
            size = 256
            cell = lambda row, col: a[row * size:(row + 1) * size, col * size:(col + 1) * size]  # noqa: E731
            lights = 0
            for la in (la for la in (*range(16), *range(48, 96), *range(104, 112)) if la & 8):
                for s in (0, 1):
                    light = (cell(8 * s + la // 16, la % 16)[..., 3] > 0) & (cell(8 * s + la // 16, la % 16)[..., 3] < 255)
                    under = cell(16 + 7 * s + la // 16, la % 16)
                    bare = (under[..., 3] < 255) | (under[..., :3] == (231, 255, 255)).all(axis=2)
                    self.assertEqual(int((light & bare).sum()), 0, f"layout {la} 季節 {s}")
                    lights += int(light.any())
            self.assertEqual(lights, 2 * 40)

    def test_canopy_light_clear_of_trains(self):
        """灯具のある配置には、夏も雪も光の画素があり、どれも線路の中心から 1.75 以上離れている（手前の絵なので、近いと停まった車両にかぶる。#1419）"""
        for name in RAIL_CANOPIES:
            a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
            orbits = platform_orbits()
            for la in (*range(16), *range(17, 24, 2), *range(24, 32, 2), *range(32, 40, 2), *range(41, 48, 2), *range(48, 112)):
                for s in (0, 1):
                    if 40 <= la < 48 or 96 <= la < 104:      # 奥と手前に分ける配置は、手前の絵に描き足す
                        row = 8 * s + 7
                    else:                                    # 床が手前の絵の配置はその絵に、ほかは光だけの行に置く
                        row = 8 * s + la // 16 if la & 8 and not 16 <= la < 48 else 16 + 7 * s + la // 16
                    c = a[row * 256:row * 256 + 256, la % 16 * 256:la % 16 * 256 + 256]
                    yy, xx = np.nonzero((c[..., 3] > 0) & (c[..., 3] < 255) & (c[..., :3] == 77).all(axis=2))
                    self.assertGreater(len(yy), 0, f"layout {la} 季節 {s}")
                    # 画素 → 床の面（高さ 5px、坂は高い端で 16・32px 上がる）の世界の座標。x + y が画面の右、x - y が下
                    right, down = (xx + 0.5 - 128) / 6.4, 0.0
                    rise = 0 if la < 48 else 16 if la < 80 else 32
                    sign = 1 if (la & 0xF0 in (48, 80)) == bool(la & 1) else -1
                    for _ in range(40):
                        along = (right + down) / 2 if la & 1 else (right - down) / 2
                        down = (yy + 0.5 - 186 + rise * (5 + sign * along) / 10) / 3.2
                    base, turns = orbits[la]
                    ax, ay = rot(base_across(base), turns)
                    away = (right + down) / 2 * ax + (right - down) / 2 * ay + (5 / 2 ** 0.5 if 16 <= la < 48 else 0)    # 斜めの線路は、タイルの中心から外れている
                    self.assertGreaterEqual(away.min(), 1.75, f"layout {la} 季節 {s}")

    def test_city_canopy_values(self):
        """都市型の 2 物の dat は、名前（とシートの名前）のほかは赤さびの上屋と同じ（値段・維持費・性能・年代。#1451）"""
        wood = text_of(RAIL_CANOPIES[0])
        for name, tag in zip(RAIL_CANOPIES[1:], ("folded", "skylight")):
            with self.subTest(name):
                self.assertEqual(text_of(name).replace("canopy_" + tag, "canopy"), wood)

    def test_stair_platform_values(self):
        """階段・エスカレーターの物の dat は、名前（とシートの名前）のほかは同じ屋根の都市型の上屋と同じ（#1452）"""
        for name, (kind, roof) in RAIL_STAIR_PLATFORMS.items():
            with self.subTest(name):
                self.assertEqual(text_of(name).replace(f"{kind}_{roof}", f"canopy_{roof}"), text_of(f"ami_rail_platform_canopy_{roof}"))

    def test_stair_platform_pixels(self):
        """階段・エスカレーターの絵は平地の直線（配置 0〜15）だけが都市型の上屋と違い、斜め・坂（16〜111）の画素は同じ（#1452）"""
        def cells(name):
            a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
            return {(r, c): a[r * 256:r * 256 + 256, c * 256:c * 256 + 256] for r in range(a.shape[0] // 256) for c in range(16)}
        for name, (_kind, roof) in RAIL_STAIR_PLATFORMS.items():
            with self.subTest(name):
                got, plain = cells(name), cells(f"ami_rail_platform_canopy_{roof}")
                self.assertEqual(set(got), set(plain))
                # 平地の直線の絵と床の光のセル（シートの最後の行のアイコン・カーソルは比べない）
                flat = {(row, la) for s in (0, 1) for row in (8 * s, 16 + 7 * s) for la in range(16)}
                drawn = {(row, c) for row, c in got if row < 16 + 14}
                for key in sorted(drawn - flat):
                    self.assertTrue((got[key] == plain[key]).all(), f"cell {key}")
                for la in range(16):
                    for s in (0, 1):
                        keys = ((8 * s, la), (16 + 7 * s, la))
                        self.assertFalse(all((got[k] == plain[k]).all() for k in keys), f"layout {la} 季節 {s} に開口が無い")

    def test_station(self):
        want = {("backimage", la, s): (s, la) for la in range(4) for s in (0, 1)}
        self.check("ami_rail_station", 4, want, ("type=extension", "cost=100000"))

    def test_station_building(self):
        """都市の駅の建物（#1455・#1467）: 1 マスごとに奥の絵（夏・雪）と、光のあるマスの手前の絵。値は 1 マスあたり（種類 → 横, 縦, level, 費用, 維持費）"""
        for kind, (w, h, level, cost, maintenance) in {"glass": (2, 1, 4, 200000, 7200), "vault": (2, 1, 4, 200000, 7200), "colonnade": (1, 1, 4, 200000, 7200),
                                                       "block": (2, 2, 6, 300000, 10800), "slab": (4, 1, 7, 350000, 12600), "tower": (2, 1, 6, 300000, 10800)}.items():
            text = text_of(f"ami_rail_station_{kind}")
            cells = re.findall(r"^(backimage|frontimage)\[(\d)\]\[(\d)\]\[(\d)\]\[0\]\[0\]\[(\d)\]=\w+\.(\d+)\.(\d+),-64,-96$", text, re.M)
            back = {(int(la), int(y), int(x), int(s)): (int(r), int(c)) for k, la, y, x, s, r, c in cells if k == "backimage"}
            # 入口が東西の向き（奇数の layout）は、大きさの縦横が入れ替わる。列は layout ごとに、マスを順に詰める
            want = {}
            for la in range(4):
                lw, lh = (h, w) if la % 2 else (w, h)
                for i, (x, y) in enumerate((x, y) for y in range(lh) for x in range(lw)):
                    want.update({(la, y, x, s): (s, la * w * h + i) for s in (0, 1)})
            self.assertEqual(back, want, kind)
            # 足元の光（手前の絵）は、奥の絵の 2 行下。ガラスの入口が西の向きの、入口の無い側のマスと、2×2 のいちばん奥のマスだけ無い
            front = {(int(la), int(y), int(x), int(s)): (int(r), int(c)) for k, la, y, x, s, r, c in cells if k == "frontimage"}
            dark = {(la, 0, 0, s) for la in {"glass": (3,), "block": range(4)}.get(kind, ()) for s in (0, 1)}
            self.assertEqual(front, {k: (r + 2, c) for k, (r, c) in want.items() if k not in dark}, kind)
            for line in (f"dims={w},{h},4", "type=extension", "waytype=track", "intro_year=1960", f"level={level}", f"cost={cost}", f"maintenance={maintenance}",
                         "enables_pax=1", "enables_post=1"):
                self.assertIn(line + "\n", text, kind)

    def test_footbridge(self):
        want = {(key, la, s): (2 * s + front, la) for la in range(16) for s in (0, 1) for front, key in enumerate(("backimage", "frontimage"))}
        for name in ("ami_rail_footbridge", "ami_rail_footbridge_reverse"):  # 逆向き（#1379）は絵だけが違う
            self.check(name, 16, want, ("type=stop", "cost=120000", "noconstruction=1"))

    def test_reverse_way(self):
        """逆向きの物は way=-1 で描く（取り違えると、今の物と同じ絵になる。#1379）"""
        self.assertEqual(RAIL_FOOTBRIDGES, {"ami_rail_footbridge": 1, "ami_rail_footbridge_reverse": -1})

    def test_reverse_values(self):
        """逆向きの dat は、名前（とシートの名前）のほかは今の物と同じ（値段・維持費・性能・年代。#1379）"""
        self.assertEqual(text_of("ami_rail_footbridge_reverse").replace("footbridge_reverse", "footbridge"), text_of("ami_rail_footbridge"))


if __name__ == "__main__":
    unittest.main()
