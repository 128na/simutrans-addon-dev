"""傷んだ路面（#1517）のひびが、道の外と路肩の雪の上に出ないこと（#1607）。どの道路にも重ねるひび（#1674）の決まり。

傷んだ路面で見るのは草の無い 2 枚（草の版のひびは同じ作り）。下地は一般道路のシートで、ひびは暗い画素。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

from test_sidewalk_weeds import AMI, ROUNDING_PIXELS, STUBS, TOOLS, sheet, specials

CELL = 256
DARK = 56       # ひびと、その下の縁の明るさの上限（worn_road.LIP）
ASPHALT = 52    # 一般道路の舗装の明るさの上限
SNOW = 90       # これより明るい下地は雪とそのぼかし
SHEETS = ("ami_mark_worn_light", "ami_mark_worn_heavy")
SEE_THROUGH = ("ami_mark_cracks_light", "ami_mark_cracks_heavy")
CRACK_REACH = 2.5       # どの道路にも重ねるひびを置く、道の中心からの距離（pak128 の細い道の半幅より内）
CRACK_END_REACH = 2.0   # 行き止まりで、道のつながらない側へ出てよい距離


def load_worn_road():
    with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
        import worn_road
    return worn_road


def rgba(name):
    return np.array(Image.open(os.path.join(AMI, "src", name + ".png")).convert("RGBA")).astype(int)


def cell(img, row, col):
    return img[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]


class WornRoadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import catalog
        cls.catalog = catalog
        cls.worn = load_worn_road()
        cls.ref = sheet(catalog.ROAD_WEAR_SOURCE)
        cls.key = np.array(cls.worn.KEY)
        cls.drawn = {}

    def generated(self, name):
        """いまのコードで描いたシート"""
        if name not in self.drawn:
            wear = self.catalog.ROAD_WEARS[name]
            ref = self.ref.astype(np.uint8)
            out = self.worn.make_sheet(wear.wear, wear.weeds, ref, specials(), wear.see_through)
            self.drawn[name] = out[..., :4 if wear.see_through else 3].astype(int)
        return self.drawn[name]

    def far(self, pos):
        """セルの画素の、道の中心からの距離"""
        kind, arg, slope = self.worn.JOBS[pos]
        return self.worn.road_distance(kind, arg, *self.worn.ground(slope))

    def cracks(self, out, base):
        """ひびの画素: 舗装の上に、下地より目立つ暗い色で塗った所"""
        painted = (out != self.key).any(-1) & (out.max(-1) <= DARK)
        # 下地が舗装の画素だけ。舗装の縁のぼかしを暗くするのは、薄れた白線の塗り（ひびではない）
        return painted & (base.mean(-1) <= ASPHALT) & (np.abs(out - base).max(-1) > 8)

    def test_cracks_stop_before_the_snow(self):
        rows = self.worn.N.SNOW_ROWS
        for name in SHEETS:
            out = sheet(name)
            for (row, col), (kind, _, _) in self.worn.JOBS.items():
                if kind == "single":
                    continue
                base = cell(self.ref, row + rows, col)
                # 道の中心の白線も明るいので、中心から離れた明るい画素だけを雪とする
                snow = (base != self.key).any(-1) & (base.mean(-1) > SNOW) & (self.far((row, col)) > 1.5)
                near = snow.copy()
                for dy in range(-2, 3):                                # 雪から縦 2px・横 6px は描かない
                    for dx in range(-6, 7):
                        near |= np.roll(snow, (dy, dx), (0, 1))
                crack = self.cracks(cell(out, row + rows, col), base)
                self.assertEqual(int((crack & near).sum()), 0, f"{name} {(row + rows, col)} {kind}: ひびが雪の際に出る")

    def test_single_tile_cracks_stay_on_straight_and_cross_roads(self):
        """1 マスの絵は下の道の形が分からない。雪の絵はひびを描かず、夏の絵は直線 2 つと十字のどれに重ねても舗装の外へ出ない。

        コミットしたシートと、いまのコードで描いたシートの両方を見る（1 マスの絵の差は、下の全体の比べの許容より小さい）。
        """
        rows = self.worn.N.SNOW_ROWS
        pos = {(kind, arg): p for p, (kind, arg, slope) in self.worn.JOBS.items() if slope is None}
        single = next(p for (kind, _), p in pos.items() if kind == "single")
        roads = [pos["straight", "ns"], pos["straight", "ew"], pos["junction", "nsew"]]
        for name in SHEETS:
            for source, out in (("コミットした絵", sheet(name)), ("いまのコード", self.generated(name))):
                snowy = cell(out, single[0] + rows, single[1])
                self.assertFalse((snowy != self.key).any(), f"{name} {source}: 雪の 1 マスの絵に何か描いている")
                on = (cell(out, *single) != self.key).any(-1)
                self.assertTrue(on.any(), name)
                for row, col in roads:
                    base = cell(self.ref, row, col)
                    inside = (base != self.key).any(-1) & ((base.mean(-1) <= ASPHALT) | (self.far((row, col)) < 2.5))
                    self.assertEqual(int((on & ~inside).sum()), 0, f"{name} {source} 道={(row, col)}")

    def test_see_through_cracks_are_translucent_and_stay_near_the_center(self):
        """どの道路にも重ねる版（#1674）は、黒と灰の半透明だけを、道の中心から REACH の内に描く。雪の 1 マスの絵は空"""
        rows = self.worn.N.SNOW_ROWS
        colors = {(0, 0, 0), self.worn.GLINT}
        for name in SEE_THROUGH:
            out = self.generated(name)
            for (row, col), (kind, arg, slope) in self.worn.JOBS.items():
                if (row, col) in ((0, 0), (0, 1)):
                    continue                                           # アイコンとカーソルは icons.py が描く
                x, y = self.worn.ground(slope)
                for snowy in (False, True):
                    pic = cell(out, row + rows * snowy, col)
                    on = (pic[..., :3] != self.key).any(-1)
                    if not snowy:
                        self.assertTrue(on.any(), f"{name} {(row, col)} {kind}: 夏の絵に何も描いていない")
                    where = f"{name} {(row, col)} {kind} snowy={snowy}"
                    if snowy and kind == "single":
                        self.assertFalse(on.any(), where)
                        continue
                    self.assertTrue((pic[on][:, 3] < 255).all(), where)
                    self.assertLessEqual({tuple(c) for c in pic[on][:, :3].tolist()}, colors, where)
                    self.assertFalse((on & (self.far((row, col)) >= CRACK_REACH)).any(), where)
                    if kind == "end":
                        beyond = {"n": y <= -CRACK_END_REACH, "s": y >= CRACK_END_REACH, "e": x <= -CRACK_END_REACH, "w": x >= CRACK_END_REACH}[arg]
                        self.assertFalse((on & beyond).any(), where)

    def test_see_through_cracks_fade_on_snow(self):
        """雪の絵は夏の半分より薄く、路肩の雪の際には描かない"""
        rows = self.worn.N.SNOW_ROWS
        level = lambda pic, on: (31 - (255 - pic[..., 3][on] - 3) // 8).max()
        for name in SEE_THROUGH:
            out = self.generated(name)
            for (row, col), (kind, _, _) in self.worn.JOBS.items():
                if kind == "single" or (row, col) in ((0, 0), (0, 1)):
                    continue
                summer, winter = cell(out, row, col), cell(out, row + rows, col)
                on = (winter[..., :3] != self.key).any(-1)
                if not on.any():
                    continue
                where = f"{name} {(row, col)} {kind}"
                self.assertLessEqual(level(winter, on), level(summer, (summer[..., :3] != self.key).any(-1)) // 2 + 1, where)
                base = cell(self.ref, row + rows, col)
                snow = (base != self.key).any(-1) & (base.mean(-1) > SNOW) & (self.far((row, col)) > 1.5)
                near = snow.copy()
                for dy in range(-1, 2):
                    for dx in range(-3, 4):
                        near |= np.roll(snow, (dy, dx), (0, 1))
                self.assertFalse((on & near).any(), f"{where}: ひびが雪の際に出る")

    def test_committed_sheets_match_the_current_code(self):
        """worn_road.py を直して描き直し忘れると落ちる。アイコンとカーソルは icons.py が描くので比べない"""
        for name in self.catalog.ROAD_WEARS:
            out = self.generated(name)
            committed = rgba(name) if name in SEE_THROUGH else sheet(name)
            diff = (out != committed).any(-1)
            diff[:CELL, :2 * CELL] = False
            self.assertLessEqual(int(diff.sum()), ROUNDING_PIXELS, f"{name}: 描き直すと画素が変わる")


if __name__ == "__main__":
    unittest.main()
