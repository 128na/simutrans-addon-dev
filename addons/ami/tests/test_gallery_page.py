"""景観の見本の頁（pack/gallery_page.py。#1824）の確かめ。本物の gallery/ と dat の全部は check.sh の gallery_page.py --check が見る。"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))
import gallery_page as gallery  # noqa: E402
import lineup_page  # noqa: E402


class GalleryPage(unittest.TestCase):
    def test_used_from_log(self):
        log = json.dumps({"result": "ok;obj|ami_road_local||3;obj|RES_01_05||1;tree|tree020||4;obj|canal_020|運河|1;vehicle|X||1;"})
        self.assertEqual(gallery.used_from_log(log), {"ami": ["ami_road_local"], "pak128": ["X", "運河"], "houses": ["RES_01_05"], "trees": ["tree020"]})
        with self.assertRaises(ValueError):
            gallery.used_from_log(json.dumps({"result": "check\n"}))

    def test_long_pak128_name_is_the_first_line(self):
        log = json.dumps({"result": "ok;obj|Pagoda01|寺院\n\n長い説明|1;"})
        self.assertEqual(gallery.used_from_log(log)["pak128"], ["寺院"])

    def test_crossing_and_unreadable(self):
        log = json.dumps({"result": "ok;crossing|ami_rail_ballast+ami_road_narrow_dirt||2;"})
        self.assertEqual(gallery.used_from_log(log)["ami"], ["ami_crossing_rail_ballast_road_narrow_dirt"])
        ditch = json.dumps({"result": "ok;crossing|ami_road_narrow_paved+ami_canal_ditch||1;"})
        self.assertEqual(gallery.used_from_log(ditch)["ami"], ["ami_crossing_road_narrow_paved_ditch"])
        narrow = json.dumps({"result": "ok;crossing|ami_narrow_wood+ami_rail_ballast||1;"})
        self.assertEqual(gallery.used_from_log(narrow)["ami"], ["ami_crossing_narrow_wood_rail_ballast"])
        walk = json.dumps({"result": "ok;crossing|ami_rail_wood+ami_sidewalk_tile_road||1;"})
        self.assertEqual(gallery.used_from_log(walk)["ami"], ["ami_crossing_rail_ballast_road_sidewalk"])
        walk_narrow = json.dumps({"result": "ok;crossing|ami_narrow_wood+ami_sidewalk_tile||1;"})
        self.assertEqual(gallery.used_from_log(walk_narrow)["ami"], ["ami_crossing_narrow_wood_water_sidewalk"])
        # 景観の運河の跳ね橋は、運河の踏切の名前になる
        scenic = json.dumps({"result": "ok;crossing|ami_road_local+ami_canal_scenic||1;"})
        self.assertEqual(gallery.used_from_log(scenic)["ami"], ["ami_crossing_road_local_canal"])
        for bad in ("crossing|rail_x+ami_road_local||1;", "crossing|ami_rail_wood+ami_sidewalk_tile||1;", "unknown|type7||1;"):
            with self.assertRaises(ValueError):
                gallery.used_from_log(json.dumps({"result": "ok;" + bad}))

    def test_versions_are_one_card_and_missing_name_fails(self):
        table = {"ami_a": ("護岸（直線）", "building"), "ami_b": ("護岸（入り隅）", "building"), "ami_c": ("番屋（木）", "building"), "ami_d": ("護岸（橋）", "bridge")}
        self.assertEqual(gallery.groups(["ami_a", "ami_b", "ami_c", "ami_d"], table), [("番屋（木）", "ami_c"), ("護岸（橋）", "ami_d"), ("護岸 2 種", "ami_a")])
        with self.assertRaisesRegex(ValueError, "ami_renamed"):
            gallery.groups(["ami_renamed"], table)

    def test_coverage(self):
        table = {"ami_a": ("護岸（直線）", "building"), "ami_b": ("護岸（入り隅）", "building"), "ami_c": ("番屋", "building"),
                 "ami_crossing_x_road_local": ("踏切 X", "crossing"), "ami_crossing_y_road_trunk": ("踏切 Y", "crossing"),
                 "ami_road_local_under": ("生活道路（地下用）", "way"), "ami_tunnel_shield_rail": ("内壁（丸）", "way-object")}
        names = ["ami_a", "ami_b", "ami_c", "ami_crossing_x_road_local", "ami_crossing_y_road_trunk", "ami_road_local_under", "ami_tunnel_shield_rail"]
        rows, excluded = gallery.coverage({"ami_b", "ami_crossing_y_road_trunk"}, table, [("ami_x.pak", names), ("ami_rail_old.pak", ["ami_a"])])
        self.assertEqual(rows, [("ami_x.pak", 2, 3, [("番屋", "building", ["ami_c"])])])
        self.assertEqual(sorted(sum((n for _, n in excluded), [])), ["ami_a", "ami_road_local_under", "ami_tunnel_shield_rail"])

    def test_card_key(self):
        table = {n: ("踏切", "crossing") for n in ("ami_crossing_rail_slab_canal_fast", "ami_crossing_narrow_ballast_rail_slab", "ami_crossing_rail_slab_road_local")}
        table["ami_e"] = ("高速線（スラブ軌道）の高架（奥）", "way")
        self.assertEqual([gallery.card_key(n, table)[0] for n in table], ["運河の踏切", "線路どうしの交差", "道路の踏切", "高速線の高架"])

    def test_name_is_before_the_blank_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ja.tab")
            with open(path, "w", encoding="utf8") as f:
                f.write("§\nami_q\n護岸（直線）\\n\\n（AMI。出角（でかど）は空ける。置き方の注意）\n")
            self.assertEqual(lineup_page.read_tab(path)["ami_q"], ("護岸（直線）", "出角（でかど）は空ける。置き方の注意"))


    def test_crop_can_shrink(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "t"))
            Image.new("RGB", (40, 30)).save(os.path.join(tmp, "a.png"))
            gallery.crop(tmp, "t", ["a:0:0:40:20"], gallery=tmp)
            with Image.open(os.path.join(tmp, "t", "a.webp")) as im:
                self.assertEqual(im.size, (40, 20))
            gallery.crop(tmp, "t", ["a:0:0:40:20:20:10"], gallery=tmp)
            with Image.open(os.path.join(tmp, "t", "a.webp")) as im:
                self.assertEqual(im.size, (20, 10))

if __name__ == "__main__":
    unittest.main()
