"""catalog.NAME_KINDS（名前 → アイコンと一覧の種類。#751）の、順番に依る行と知らない名前の確かめ。

    python -X utf8 -m unittest discover -s tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import catalog  # noqa: E402

# 名前（頭の ami_ を除く）→ (地の色, 一覧の呼び方, 左上の字)。上の行が下の広い行より先に当たる物を並べる
EXPECTED = {
    "embankment_building": ("tram", "盛土の建物", None),
    "embankment_front": ("tram", "盛土", "盛"),
    "tram_catenary": ("tram", "路面軌道の架線", None),
    "tram_stone": ("tram", None, None),
    "road_pole_back": ("road", "道路の電柱", "柱"),
    "road_general": ("road", None, None),
    "monorail_suspended_power": ("monorail", "モノレールの電化（懸垂式用）", None),
    "monorail_suspended_elev_front": ("monorail", "懸垂式モノレール", None),
    "monorail_suspended_tunnel": ("monorail", None, None),
    "maglev_guide": ("maglev", "リニアのガイド（電化）", None),
    "maglev_guideway_single": ("maglev", None, None),
    "maglev_tube_cover": ("maglev", "リニアのチューブ", None),
    "pier_rail_old_gate": ("rail", "線路の橋脚", "門"),
    "pier_rail_old_elev": ("rail", "線路の橋脚", "高"),
    "pier_road_elev": ("road", "道路の橋脚", "高"),
    "sidewalk_pole_back": ("road", "電柱", "柱"),
    "wall_sidewalk_back_pole": ("road", "柵つきの電柱", "柱"),
    "wall_sidewalk_back": ("road", "歩道の柵", None),
    "wall_road_clear": ("road", "{wt}の壁", "透"),
    "wall_road_back_divider": ("road", "中央分離帯", "分"),
    "sidewalk_hedge_back": ("road", "歩道の生け垣", "緑"),  # #693
    "wall_road_back_planter": ("road", "中央分離帯の植栽", "緑"),  # #693
    "rail_turntable": ("rail", "転車台・遷車台", "転"),
    "rail_slab": ("rail", None, None),
}


class NameKindTest(unittest.TestCase):
    def test_expected(self):
        for name, want in EXPECTED.items():
            with self.subTest(name=name):
                k = catalog.name_kind(catalog.PREFIX + name)
                self.assertEqual((k.way, k.label, k.mark), want)

    def test_unknown_name_fails(self):
        for name in ("ami_nothing", "nothing_rail_slab"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                catalog.name_kind(name)


if __name__ == "__main__":
    unittest.main()
