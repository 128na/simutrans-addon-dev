"""温泉街の橋（ami_sidewalk_bridge_*。#1505・#1594）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの列は 2 が南北の中間・3 が東西の中間、4〜7 が 2 段の坂の端・8〜11 が 1 段の坂の端・
12〜15 が 2 段の上り・16〜19 が 1 段の上り（向きは n・w・s・e の順）、行は 夏の奥・夏の手前・雪の奥・雪の手前。
値は issue #1505 の決定（反り橋 cost=8000・維持費 160、小橋 6000・120）。道路用の速さは里道の舗装の 30。絵は歩道用と別の、床の広いシート（#1564）。
長さは反り橋が 1 マス（max_length=2）、木の小橋が 3 マスまで（max_length=4）（#1594）。前の版の高架の道は、同じ名前・アイコン無しで残す。
"""
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))
for folder in ("blender", "checks"):
    sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", folder))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
BRIDGE_LINE = re.compile(r"^(back|front)(image2?|start2?|ramp2?)\[([nswe]+)\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
WAY_LINE = re.compile(r"^(image|frontimage)\[([-nsew]+)\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
RIBI_NS = ("-", "n", "s", "ns", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew")
RIBI_EW = ("e", "w", "ew")
BRIDGES = {"ami_sidewalk_bridge_arch": (8000, 160, 2), "ami_sidewalk_bridge_wood": (6000, 120, 4)}
END_COLUMNS = {"start2": 4, "start": 8, "ramp2": 12, "ramp": 16}


def read(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return f.read()


def opaque_pixels(name):
    """シートの橋の中間の絵（列 2・3、行 0〜3）のセルごとの、透けていない画素の数（半透明の影は数えない）"""
    with Image.open(os.path.join(SRC, name + ".png")) as im:
        rgba = im.convert("RGBA")
    size = rgba.height // 4
    out = {}
    for row in range(4):
        for column in (2, 3):
            px = np.asarray(rgba.crop((column * size, row * size, (column + 1) * size, (row + 1) * size)))
            key = (px[..., :3] == (231, 255, 255)).all(-1)
            out[row, column] = int(((px[..., 3] == 255) & ~key).sum())
    return out


def names():
    for base, values in BRIDGES.items():
        for name, waytype, speed in ((base, "water", 1), (base + "_road", "road", 30)):
            yield name, waytype, speed, values


class OnsenBridgeDat(unittest.TestCase):
    def test_bridge_values_and_images(self):
        for name, waytype, speed, (cost, maintenance, length) in names():
            text = read(name)
            for line in ("obj=bridge", f"waytype={waytype}", f"cost={cost}", f"maintenance={maintenance}", f"topspeed={speed}",
                         f"max_length={length}", "pillar_distance=0", f"icon=> {name}.0.0", f"cursor={name}.0.1,-64,-40"):
                self.assertIn(line + "\n", text, name)
            got = {(m[0], m[1], m[2], int(m[3])): (m[4], int(m[5]), int(m[6])) for m in BRIDGE_LINE.findall(text)}
            want = {}
            for season in (0, 1):
                for front, side in enumerate(("back", "front")):
                    row = 2 * season + front
                    for kind in ("image", "image2"):
                        want[side, kind, "ns", season] = (name, row, 2)
                        want[side, kind, "ew", season] = (name, row, 3)
                    for kind, column in END_COLUMNS.items():
                        for i, d in enumerate("nwse"):
                            want[side, kind, d, season] = (name, row, column + i)
            self.assertEqual(got, want, name)

    def test_old_way_keeps_its_name_and_has_no_tool(self):
        """前の版で置いた橋は道の名前で読まれる。名前が変わると既定の道に化け、アイコンがあると道具の一覧に出る"""
        for name, waytype, speed, (cost, maintenance, _) in names():
            text = read(name + "_way")
            for line in ("obj=way", f"name={name}", f"waytype={waytype}", f"cost={cost}", f"maintenance={maintenance}",
                         f"topspeed={speed}", "system_type=1"):
                self.assertIn(line + "\n", text, name)
            self.assertNotRegex(text, r"(?m)^(icon|cursor)=", name)
            got = {(m[0], m[1], int(m[2])): (m[3], int(m[4]), int(m[5])) for m in WAY_LINE.findall(text)}
            want = {}
            for season in (0, 1):
                for front, key in enumerate(("image", "frontimage")):
                    for column, ribis in ((2, RIBI_NS), (3, RIBI_EW)):
                        for ribi in ribis:
                            want[key, ribi, season] = (name, 2 * season + front, column)
            self.assertEqual(got, want, name)

    def test_road_deck_is_wider_than_the_walking_one(self):
        """道路用の床と欄干は歩道用より広い（歩行者が欄干の外に見えない。#1564）。細い床の絵に戻ったら落ちる"""
        for base in BRIDGES:
            walk, road = opaque_pixels(base), opaque_pixels(base + "_road")
            # 床は奥の絵（行 0・2）。手前の絵（行 1・3）は欄干が外へ動くだけで、画素の数はほとんど変わらない
            for cell, count in walk.items():
                if cell[0] in (0, 2):
                    self.assertGreater(road[cell], count * 1.2, (base, cell))

    def test_every_end_cell_has_a_picture(self):
        """端の絵が空だと、平らな岸を 1 回押しても橋が架からない（#1594 で確かめた）。奥の絵の行（夏・雪）の端の列が空でないこと"""
        for name, *_ in names():
            with Image.open(os.path.join(SRC, name + ".png")) as im:
                rgba = np.asarray(im.convert("RGBA"))
            size = rgba.shape[0] // 4
            for row in (0, 2):
                for column in range(4, 20):
                    px = rgba[row * size:(row + 1) * size, column * size:(column + 1) * size]
                    drawn = (px[..., 3] > 0) & ~(px[..., :3] == (231, 255, 255)).all(-1)
                    self.assertTrue(drawn.any(), (name, row, column))

    def test_only_the_bridge_way_without_icon_is_skipped(self):
        """前の版の dat（アイコンのある高架の道）は、版を配る前の保存データの比べで敷くので飛ばさない。ほかの道のアイコンの付け忘れも飛ばさない"""
        from check_lib import is_hidden_way
        for name, *_ in names():
            self.assertTrue(is_hidden_way({"obj": "way", "name": name}), name)
            self.assertFalse(is_hidden_way({"obj": "way", "name": name, "icon": "> " + name + ".0.0"}), name)
            self.assertFalse(is_hidden_way({"obj": "bridge", "name": name}), name)
        self.assertFalse(is_hidden_way({"obj": "way", "name": "ami_sidewalk"}))

    def test_icon_check_picks_the_bridge_not_the_hidden_way(self):
        """check_icons.py の --only が、同じ名前の道でなく橋の dat を検査の単位にする（道は何も検査しないので、素通りする）"""
        import check_icons
        from check_lib import read_dats
        objs = read_dats(SRC)
        for name, *_ in names():
            self.assertEqual(check_icons.pick_units(objs, None, [name]), {name}, name)

    def test_packed_into_the_extra_pak(self):
        import build
        for name, *_ in names():
            self.assertTrue(build.belongs("ami_extra.pak", name), name)
            self.assertTrue(build.belongs("ami_extra.pak", name + "_way"), name)


if __name__ == "__main__":
    unittest.main()
