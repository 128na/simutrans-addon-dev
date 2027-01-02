"""人の訪れる建物の旅客（#1765）。src/ の type=cur の建物の passengers が、決めた値のとおり（一覧に無い物は 0）であることと、値のある建物に維持費が付かない（maintenance=0）ことを見る。
田んぼ（#1761）と畑・茶畑（#1786）と土蔵（#1788）は旅客 0 のまま維持費なし。値の理由は docs/records/2026-12-28_ami-visitor-passengers.md"""
import glob
import os
import re
import unittest

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXPECTED = {
    "ryokan_2f": 4, "ryokan_3f": 6, "ryokan_copper": 4, "ryokan_garden": 3,
    "temple_main_hall": 1, "shrine_red": 4, "shrine_wood": 4, "shop_teahouse": 3, "shop_souvenir": 3,
    "footbath_gable": 2, "footbath_pavilion": 2, "market_fish": 2, "market_cart": 2, "viaduct_shop_a": 1, "viaduct_shop_b": 1,
    "fishing_banya": 1, "fishing_banya_grass": 1, "fishing_gear_shed": 1, "fishing_gear_shed_grass": 1,
    "civic_rest_area": 1, "beach_tower": 1, "beach_hut": 2, "beach_house": 1,
    "civic_riverside_ground": 1, "civic_riverside_ground_grass": 1,
    "civic_gas_station_2x1": 1, "civic_gas_station_2x2": 1, "civic_koban": 1, "civic_fire_post_gable": 1, "civic_fire_post_side": 1, "civic_fire_tower_steel": 0, "civic_fire_tower_wood": 0, "civic_garbage_net": 0, "civic_bon_yagura": 2, "civic_hydro_hall": 0, "civic_hydro_control": 0, "civic_stall_grill": 0, "civic_stall_goldfish": 0, "civic_stall_candy": 0, "fire_station": 1, "onsen_wellhouse": 1, "market_empty": 1,
}


class VisitorPassengersTest(unittest.TestCase):
    def test_passengers(self):
        for src in ("src",):
            found = set()
            for path in glob.glob(os.path.join(ADDON, src, "ami_*.dat")):
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                if not re.search(r"^obj=building$", text, re.M) or not re.search(r"^type=cur$", text, re.M):
                    continue
                name = os.path.basename(path)[len("ami_"):-len(".dat")]
                found.add(name)
                with self.subTest(src=src, name=name):
                    self.assertEqual(re.findall(r"^passengers=(\d+)$", text, re.M), [str(EXPECTED.get(name, 0))])
                    self.assertEqual(re.findall(r"^maintenance=(\d+)$", text, re.M), ["0"] if name in EXPECTED or name in ("paddy", "paddy_end", "paddy_hasa", "field_leaf", "field_negi", "field_soil", "tea_field", "dozo_namako", "dozo_yakisugi", "town_slope_garage", "town_slope_steps", "farmhouse_irimoya", "farmhouse_tsushi") else [])
            self.assertEqual(set(EXPECTED) - found, set())

    def test_koban_intro_year(self):
        """昭和の交番の登場年は 1950（#2202 の受け入れ条件）"""
        with open(os.path.join(ADDON, "src", "ami_civic_koban.dat"), encoding="utf-8") as f:
            self.assertIn("intro_year=1950", f.read().split("\n"))

    def test_stall_cost_and_intro_year(self):
        """縁日の屋台の費用と登場年（#2283。50 cr・1926）"""
        for kind in ("grill", "goldfish", "candy"):
            with open(os.path.join(ADDON, "src", f"ami_civic_stall_{kind}.dat"), encoding="utf-8") as f:
                lines = f.read().split("\n")
            with self.subTest(kind=kind):
                self.assertIn("cost=5000", lines)
                self.assertIn("intro_year=1926", lines)

    def test_fire_tower_cost_and_intro_year(self):
        """火の見やぐらの費用と登場年（#2265。鉄骨 200 cr・1926、木造 150 cr・1900）"""
        for kind, cost, year in (("steel", 20000, 1926), ("wood", 15000, 1900)):
            with open(os.path.join(ADDON, "src", f"ami_civic_fire_tower_{kind}.dat"), encoding="utf-8") as f:
                lines = f.read().split("\n")
            with self.subTest(kind=kind):
                self.assertIn(f"cost={cost}", lines)
                self.assertIn(f"intro_year={year}", lines)

    def test_fire_post_cost_and_intro_year(self):
        """消防団の詰所の費用と登場年（#2270。250 cr・1947）"""
        for name in ("gable", "side"):
            with open(os.path.join(ADDON, "src", f"ami_civic_fire_post_{name}.dat"), encoding="utf-8") as f:
                lines = f.read().split("\n")
            self.assertIn("cost=25000", lines)
            self.assertIn("intro_year=1947", lines)

    def test_bon_yagura_cost_and_intro_year(self):
        """盆踊りのやぐらの費用と登場年（#2285。200 cr・1900）"""
        with open(os.path.join(ADDON, "src", "ami_civic_bon_yagura.dat"), encoding="utf-8") as f:
            lines = f.read().split("\n")
        self.assertIn("cost=20000", lines)
        self.assertIn("intro_year=1900", lines)

    def test_garbage_station_cost_and_intro_year(self):
        """ごみの集積所の費用と登場年（#2269。50 cr・1964）"""
        with open(os.path.join(ADDON, "src", "ami_civic_garbage_net.dat"), encoding="utf-8") as f:
            lines = f.read().split("\n")
        self.assertIn("cost=5000", lines)
        self.assertIn("intro_year=1964", lines)

if __name__ == "__main__":
    unittest.main()
