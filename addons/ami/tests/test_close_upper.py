"""close_upper.SHEETS の物の src の PNG が、奥の 2 辺を延ばした後の絵か（#1780）。

掛けた後は何画素も写らない。0 でなければ、描き直した PNG に render.py の後処理が掛かっていない。
大型空港の搭乗棟と中央棟は test_airport_upper_edge.py が見る。
升いっぱいに舗装する建物は、SHEETS か、掛けない物の一覧（SMALL_GAP・NO_DOTS）のどれかに入れる（#2181）。
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import close_upper  # noqa: E402
from check_lib import CELL, cell_of, offset_of, read_dats  # noqa: E402


# 直すと決めた物（#1780 の記録の表と #2181）。SHEETS から抜けると、描き直したときに点線が戻る
EXPECTED = set("""
ami_airport_cargo_shed ami_airport_lounge ami_airport_terminal_annex ami_airport_terminal_annex_solar
ami_airport_terminal_corner ami_airport_terminal_corridor ami_airport_terminal_deck ami_chozuya_red ami_chozuya_wood ami_beach_house ami_beach_hut ami_beach_parasol ami_beach_tower
ami_civic_bon_yagura ami_civic_fire_post_gable ami_civic_fire_post_side ami_civic_hydro_control ami_civic_hydro_hall ami_civic_gas_station_2x1 ami_civic_koban ami_civic_stall_candy ami_civic_stall_goldfish ami_civic_stall_grill ami_civic_rail_material_rail ami_civic_rail_material_sleeper ami_civic_rail_material_wheel
ami_civic_worksite_crane ami_civic_worksite_earth ami_civic_worksite_office ami_civic_worksite_roller
ami_civic_worksite_spoil ami_control_tower ami_control_tower_tall ami_field_leaf ami_field_negi ami_field_soil
ami_footbath_gable ami_footbath_pavilion ami_machiya_board ami_machiya_low ami_machiya_plaster ami_onsen_derrick
ami_onsen_wellhouse ami_paddy ami_paddy_end ami_paddy_hasa ami_plaza_parking_tower_rc ami_plaza_parking_tower_steel
ami_power_substation_1x1 ami_power_substation_2x2 ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper ami_ryokan_garden
ami_shop_souvenir ami_shop_teahouse ami_shrine_red ami_shrine_wood ami_tea_field ami_town_machiya_gangi
ami_town_machiya_gangi_plaster ami_viaduct_bicycle_open
""".split())

# 掛けない物 1: 奥の辺の欠けがどのセルも 8 列未満（角の数画素か 0。点線にならない）。テストが欠けの列数を確かめる
SMALL_GAP = set("""
ami_air_stop_large ami_air_stop_large_bridge ami_air_stop_large_bridge_left ami_air_stop_large_bridge_right
ami_airport_concourse ami_airport_concourse_corner ami_airport_concourse_diagonal ami_airport_concourse_diagonal_end
ami_airport_concourse_diagonal_fill ami_airport_concourse_diagonal_fill_bridge ami_airport_concourse_diagonal_joint
ami_airport_concourse_diagonal_joint_left ami_airport_concourse_end ami_airport_concourse_t ami_airport_terminal_hall
ami_airport_terminal_main ami_cedar_plantation ami_cedar_shrine ami_civic_airport_fuel_farm ami_civic_dam_spillway ami_civic_gas_station_2x2
ami_civic_playground ami_civic_rest_area ami_deck_elevator_glass ami_deck_elevator_wall ami_embankment_building
ami_embankment_building_inner ami_embankment_building_ramp_cut_left ami_embankment_building_ramp_cut_right
ami_embankment_building_ramp_edge_left ami_embankment_building_ramp_edge_right ami_fire_station
ami_flowerbed_block_pink ami_flowerbed_block_yellow ami_flowerbed_mix_pink ami_flowerbed_mix_yellow
ami_flowerbed_tall_pink ami_flowerbed_tall_yellow ami_ground_carts ami_ground_fuel ami_ground_stairs ami_grove_bright
ami_grove_deep ami_grove_open ami_hangar_3x3 ami_hangar_3x3_bay ami_heliport ami_heliport_island ami_heliport_roof
ami_maglev_depot ami_monorail_depot ami_narrow_depot ami_nature_bench_tree_zelkova ami_nature_grove_sakura
ami_parking_car_a ami_parking_car_b ami_parking_car_c ami_parking_car_empty ami_parking_taxi_a ami_parking_taxi_b
ami_parking_taxi_empty ami_plaza_parking_truck_a ami_plaza_parking_truck_b ami_plaza_parking_truck_c
ami_plaza_parking_truck_empty ami_plaza_parking_truck_light ami_rail_depot ami_rail_station ami_rail_station_block
ami_rail_station_colonnade ami_rail_station_glass ami_rail_station_slab ami_rail_station_tower ami_rail_station_vault
ami_ropeway_base ami_ropeway_hall ami_ropeway_summit ami_runway_overrun ami_shrubbery_azalea ami_shrubbery_grass
ami_temple_belfry ami_temple_main_hall ami_tram_depot ami_wave_stop_left ami_wave_stop_right
""".split())

# 掛けない物 2: 欠けは 8 列以上あるが、ゲームで直す前と後を撮り比べて点線が出なかった物（#1780 の記録。漁港・岸壁・市場・灯台・高架下の店と門と駐輪場。河川敷のグラウンドは土の縁を升の内側で草に混ぜるので点線にならない〔#2251 の画面〕）
NO_DOTS = set("""
ami_fishing_banya ami_fishing_boat ami_fishing_boxes ami_fishing_forklift ami_fishing_gear_shed ami_fishing_kei_truck
ami_fishing_net ami_fishing_pots ami_fishing_wooden_boat ami_lighthouse_red ami_lighthouse_white ami_market_cart
ami_market_empty ami_market_fish ami_quay_corner ami_quay_inner ami_quay_straight ami_quay_wall_corner
ami_quay_wall_inner ami_civic_riverside_ground ami_viaduct_bicycle ami_viaduct_gate ami_viaduct_shop_a ami_viaduct_shop_b
""".split())

# 下の行でなく向かいの辺を写す物（#2181）。抜けると、描き直したときに田畑の継ぎ目が崩れる
EXPECTED_WRAP = set("ami_field_leaf ami_field_negi ami_field_soil ami_paddy ami_paddy_end ami_paddy_hasa ami_tea_field".split())
# 向かいの辺と同じ色でなければならない列の下限（1 シート 20 セル x 128 列 = 2560。稲架の 120 列は描いた絵がもともと塗る）
WRAP_MATCH = 2440

FULL = 0.97  # 升の菱形の内側をこれ以上塗るセルを「升いっぱいに舗装」とする


def building_sheets():
    """obj=building の dat の地面の段の backimage が指すシート → セル (行, 列, offset x, offset y) の集まり"""
    sheets = {}
    for o in read_dats(close_upper.SRC):
        if o["obj"] != "building":
            continue
        for key, value in o["keys"].items():
            if not key.startswith("backimage[") or not cell_of(value):
                continue
            index = key[len("backimage["):].rstrip("]").split("][")
            if len(index) >= 4 and index[3] != "0":
                continue
            sheet, row, col = cell_of(value)
            sheets.setdefault(sheet, set()).add((row, col, *(offset_of(value) or (0, 0))))
    return sheets


def full_sheets():
    """升いっぱいに舗装するセルを持つシート → そのセルの、奥の辺の欠けた列数の最大"""
    x = np.arange(128)
    up = np.array([close_upper.upper_row(i) for i in x])
    low = np.where(x < 64, 96 + x // 2, 127 - (x - 64) // 2)
    ys = np.arange(64, 128)
    inner = (ys[:, None] > up) & (ys[:, None] < low)
    result = {}
    for sheet, refs in building_sheets().items():
        with Image.open(os.path.join(close_upper.SRC, sheet + ".png")) as im:
            paved = (np.array(im)[..., :3] != close_upper.TRANSPARENT).any(-1)
        for row, col, dx, dy in refs:
            cols = col * CELL + x - dx
            if paved[np.ix_(row * CELL + ys - dy, cols)][inner].mean() < FULL:
                continue
            gap = ~paved[row * CELL + up - dy, cols] & paved[row * CELL + up + 1 - dy, cols]
            result[sheet] = max(result.get(sheet, 0), int(gap.sum()))
    return result


class CloseUpper(unittest.TestCase):
    def test_sheet_list(self):
        self.assertEqual(set(close_upper.SHEETS), EXPECTED)

    def test_every_paved_building_is_listed(self):
        full = full_sheets()
        listed = set(close_upper.SHEETS) | SMALL_GAP | NO_DOTS
        missing = sorted(set(full) - listed)
        self.assertEqual(missing, [], "升いっぱいに舗装する建物が一覧に無い。close_upper.SHEETS（と EXPECTED）に足すか、"
                         "掛けない理由に合わせて SMALL_GAP・NO_DOTS に足す: " + " ".join(missing))
        self.assertEqual(sorted((SMALL_GAP | NO_DOTS) - set(full)), [], "一覧の物が、もう升いっぱいに舗装する建物でない")
        self.assertEqual(sorted(set(close_upper.SHEETS) & (SMALL_GAP | NO_DOTS)), [])
        self.assertEqual({n: full[n] for n in SMALL_GAP if n in full and full[n] >= 8}, {}, "欠けが 8 列以上になった")

    def test_wrap_copies_the_opposite_edge(self):
        # wrap は、下の行でなく (x±64, y+32) の画素（奥の隣に同じ物があるときに見える画素）を写す。そこが透明なら下の行
        cell = close_upper.CELL
        img = np.zeros((cell, cell, 3), np.uint8)
        img[:] = close_upper.TRANSPARENT
        left, right, bare = 10, 100, 20
        for x in (left, right, bare):
            img[close_upper.upper_row(x) + 1, x] = (10, 20, 30)
        img[close_upper.upper_row(left) + 32, left + 64] = (40, 50, 60)
        img[close_upper.upper_row(right) + 32, right - 64] = (70, 80, 90)
        self.assertEqual(close_upper.apply(img, [(0, 0, 0, 0)], wrap=True), 3)
        for x, color in ((left, (40, 50, 60)), (right, (70, 80, 90)), (bare, (10, 20, 30))):
            self.assertEqual(tuple(img[close_upper.upper_row(x), x]), color)

    def test_wrap_sheets(self):
        self.assertEqual(set(close_upper.WRAP), EXPECTED_WRAP)
        self.assertLessEqual(EXPECTED_WRAP, set(close_upper.SHEETS))
        for name in sorted(EXPECTED_WRAP):
            with Image.open(os.path.join(close_upper.SRC, name + ".png")) as im:
                img = np.array(im)
            same = sum(tuple(img[row * CELL + close_upper.upper_row(x) - dy, col * CELL + x - dx])
                       == tuple(img[row * CELL + close_upper.upper_row(x) + 32 - dy, col * CELL + x - dx + (64 if x < 64 else -64)])
                       for row, col, dx, dy in close_upper.refs_of(name) for x in range(128))
            self.assertGreaterEqual(same, WRAP_MATCH, name)

    def test_apply_copies_one_row_up(self):
        # 2 行 2 列のシートの (1, 1) のセルを offset (-3, 5) で引く。舗装は ami_apron より 1px 低い行から下
        cell = close_upper.CELL
        img = np.zeros((2 * cell, 2 * cell, 3), np.uint8)
        img[:] = close_upper.TRANSPARENT
        row, col, dx, dy = 1, 1, -3, 5
        tops = {}
        for x in range(8, 100):
            top = (95 - x // 2 if x < 64 else 64 + (x - 64) // 2) - dy
            tops[x] = (cell + top, cell + x - dx)
            img[cell + top + 1:cell + top + 4, cell + x - dx] = (10, 20, 30)
        refs = [(row, col, dx, dy)]
        self.assertEqual(close_upper.apply(img, refs), len(tops))
        for y, cx in tops.values():
            self.assertEqual(tuple(img[y, cx]), (10, 20, 30))
            self.assertEqual(tuple(img[y - 1, cx]), close_upper.TRANSPARENT)
        self.assertEqual(close_upper.apply(img, refs), 0)

    def test_sheets_are_closed(self):
        self.assertTrue(close_upper.SHEETS)
        bad = []
        for name in close_upper.SHEETS:
            with Image.open(os.path.join(close_upper.SRC, name + ".png")) as im:
                left = close_upper.apply(np.array(im), close_upper.refs_of(name), name in close_upper.WRAP)
            if left:
                bad.append(f"{name}: {left} 画素")
        self.assertEqual(bad, [], "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
