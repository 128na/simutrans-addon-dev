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
    "embankment_building_ramp_fill_left": ("tram", "盛土の建物", None),  # #1139
    "embankment_front": ("tram", "盛土", "盛"),
    "tram_catenary": ("tram", "路面軌道の架線", None),
    "tram_stone": ("tram", None, None),
    "road_pole_back": ("road", "道路の電柱", "柱"),
    "road_general": ("road", None, None),
    "monorail_suspended_power": ("monorail", "モノレールの電化（懸垂式用）", None),
    "monorail_suspended_pillar": ("monorail", "懸垂式モノレールの柱（坂用）", "柱"),
    "monorail_suspended_power_pillar": ("monorail", "モノレールの電化と柱（懸垂式の坂用）", "柱"),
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
    "wall_sidewalk_chochin_single": ("road", "祭りの提灯の列", "祭"),  # #2282
    "wall_sidewalk_stone_andon_front": ("road", "歩道の柵", None),  # #1507
    "wall_road_clear": ("road", "{wt}の壁", "透"),
    "wall_road_back_divider": ("road", "中央分離帯", "分"),
    "sidewalk_hedge_back": ("road", "歩道の生け垣", "緑"),  # #693
    "sidewalk_flowers_pink_back": ("road", "歩道の草花", "緑"),  # #1463
    "sidewalk_tree_ginkgo_hedge_back": ("road", "歩道の街路樹", "緑"),  # #825
    "sidewalk_light_center": ("road", "歩道の街灯", "灯"),  # #1182
    "sidewalk_lantern_kasuga_back": ("road", "歩道の石灯籠", "灯"),  # #1506
    "sidewalk_light_front_road": ("road", "歩道の街灯（道路用）", "灯"),  # #1182
    "wall_road_back_planter": ("road", "中央分離帯の植栽", "緑"),  # #693
    "wall_road_lane_front": ("road", "1 車線の{wt}の壁", "1"),  # #1089
    "wall_road_median_hedge": ("road", "中央分離帯の生け垣", "垣"),  # #1091
    "wall_road_median_planter": ("road", "中央分離帯の植栽", "緑"),  # #1091
    "wall_road_median_hedge_light": ("road", "中央分離帯の生け垣と街灯", "垣"),  # #1143
    "wall_road_twin_divider_light": ("road", "中央分離帯と街灯", "分"),  # #1143
    "wall_road_back_planter_light": ("road", "中央分離帯の植栽と街灯", "緑"),  # #1143
    "wall_road_guardrail_single_arc": ("road", "ガードレール", "柵"),  # #1511
    "wall_road_rockfall_back": ("road", "落石防護柵", "落"),  # #1511
    "wall_road_rockfall_single_arc": ("road", "落石防護柵", "落"),  # #2085
    "wall_road_rockfall_guardrail_front": ("road", "落石防護柵とガードレール", "落柵"),  # #1511
    "sign_deck_lamp": ("road", "歩行者デッキの灯", "灯"),  # #1453
    "deck_elevator_glass": ("road", "歩行者デッキのエレベーター", None),  # #1453
    "sign_plaza_clock": ("road", "歩道・広場の小物", None),  # #1456
    "sign_phone_booth": ("road", "電話ボックス", None),  # #2203
    "sign_stop": ("road", None, None),
    "rail_turntable": ("rail", "転車台・遷車台", "転"),
    "rail_slab": ("rail", None, None),
    "civic_playground": ("rail", "児童遊園", None),  # #2067
    "civic_airport_fence_corner": ("air", "空港の外周の柵", None),  # #2083
    "civic_airport_guardhouse": ("air", "空港の守衛所", None),  # #2090
    "sign_airport_gate": ("road", "空港の門", "空"),  # #2090
    "sign_worksite_barrier": ("road", "工事の通行止めの柵", "工"),  # #2155
    "sign_nobori": ("road", "祭りののぼり旗", "祭"),  # #2284
    "civic_airport_windsock": ("air", "空港の吹き流し", None),  # #2092
    "civic_rail_material_wheel": ("rail", "鉄道の資材置き場", None),  # #2123
    "civic_worksite_earth": ("road", "工事現場の重機", None),  # #2152
    "civic_worksite_spoil": ("road", "工事現場の土砂の山", None),  # #2153
    "civic_worksite_office": ("road", "工事現場の事務所", None),  # #2153
    "civic_rail_signal_box": ("rail", "鉄道の信号扱所", None),  # #2124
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

    def test_sidewalk_tree_species_match_vegetation(self):
        """街路樹の種（catalog.SIDEWALK_TREE_KINDS）が、描く側（vegetation.SPECIES・sidewalk.TREE_SHADOW_R）に在る（#825）。bpy は読まず、ソースの文字で比べる"""
        import re
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender", "sheetlib")
        veg = open(os.path.join(root, "vegetation.py"), encoding="utf8").read()
        sid = open(os.path.join(root, "sidewalk.py"), encoding="utf8").read()
        species = {k for k, _, _ in catalog.SIDEWALK_TREE_KINDS.values()}
        self.assertEqual(len(catalog.SIDEWALK_TREES), len(catalog.SIDEWALK_TREE_KINDS) * 2)
        for sp in species:
            with self.subTest(species=sp):
                self.assertRegex(veg, r'"%s": dict\(trunk_h' % sp)
                self.assertRegex(sid, r'"%s": \(' % sp)


if __name__ == "__main__":
    unittest.main()
