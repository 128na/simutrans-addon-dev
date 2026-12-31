"""名所の建物（type=cur）の名前の対応表（#1823。ADR 0066。Blender を使わない）。古い名前 → テーマの語を頭に付けた新しい名前。

dat の name= と訳の鍵はこの新しい名前を使う（dat のファイル名・シートの名前・描画の鍵は古い名前のまま）。compat.tab もこの表から作る。
新しい名所の建物は、描く側の名前を初めから ami_<群>_…（GROUPS の群）にする（この表には足さない）。
配った版の名前を消さない（消すと、古い保存データの建物が失われる）。
"""

# 群 → (訳の 2 行目に書く日本語の呼び名, 英語の呼び名)
GROUPS = {
    "farm": ("農村", "farm"),
    "nature": ("山と川", "nature"),
    "port": ("港", "port"),
    "temple": ("寺社", "temple"),
    "town": ("町並み", "town"),
    "onsen": ("温泉街", "onsen"),
    "flora": ("植え込み", "flora"),
    "plaza": ("駅まわり", "plaza"),
    "embank": ("盛土", "embank"),
    "civic": ("公共の施設", "civic"),
}

# 描く側の名前（dat のファイル名・シートの名前） → 名所の建物の name=
RENAMES = {
    # farm: 農村
    "ami_farmhouse_irimoya": "ami_farm_farmhouse_irimoya",
    "ami_farmhouse_tsushi": "ami_farm_farmhouse_tsushi",
    "ami_field_leaf": "ami_farm_field_leaf",
    "ami_field_negi": "ami_farm_field_negi",
    "ami_field_soil": "ami_farm_field_soil",
    "ami_paddy": "ami_farm_paddy",
    "ami_paddy_end": "ami_farm_paddy_end",
    "ami_paddy_hasa": "ami_farm_paddy_hasa",
    "ami_tea_field": "ami_farm_tea_field",
    # nature: 山と川
    "ami_cedar_plantation": "ami_nature_cedar_plantation",
    "ami_cedar_shrine": "ami_nature_cedar_shrine",
    "ami_grove_bright": "ami_nature_grove_bright",
    "ami_grove_deep": "ami_nature_grove_deep",
    "ami_grove_open": "ami_nature_grove_open",
    "ami_riverbed_grass": "ami_nature_riverbed_grass",
    "ami_riverbed_gravel": "ami_nature_riverbed_gravel",
    "ami_riverbed_reed": "ami_nature_riverbed_reed",
    "ami_rock_cliff": "ami_nature_rock_cliff",
    "ami_rock_field": "ami_nature_rock_field",
    # port: 港
    "ami_fishing_banya": "ami_port_fishing_banya",
    "ami_fishing_banya_grass": "ami_port_fishing_banya_grass",
    "ami_fishing_boat": "ami_port_fishing_boat",
    "ami_fishing_boxes": "ami_port_fishing_boxes",
    "ami_fishing_forklift": "ami_port_fishing_forklift",
    "ami_fishing_gear_shed": "ami_port_fishing_gear_shed",
    "ami_fishing_gear_shed_grass": "ami_port_fishing_gear_shed_grass",
    "ami_fishing_kei_truck": "ami_port_fishing_kei_truck",
    "ami_fishing_net": "ami_port_fishing_net",
    "ami_fishing_net_grass": "ami_port_fishing_net_grass",
    "ami_fishing_pots": "ami_port_fishing_pots",
    "ami_fishing_wooden_boat": "ami_port_fishing_wooden_boat",
    "ami_fishing_wooden_boat_grass": "ami_port_fishing_wooden_boat_grass",
    "ami_lighthouse_red": "ami_port_lighthouse_red",
    "ami_lighthouse_white": "ami_port_lighthouse_white",
    "ami_market_cart": "ami_port_market_cart",
    "ami_market_empty": "ami_port_market_empty",
    "ami_market_fish": "ami_port_market_fish",
    "ami_quay_corner": "ami_port_quay_corner",
    "ami_quay_inner": "ami_port_quay_inner",
    "ami_quay_straight": "ami_port_quay_straight",
    "ami_quay_wall_corner": "ami_port_quay_wall_corner",
    "ami_quay_wall_inner": "ami_port_quay_wall_inner",
    # temple: 寺社
    "ami_chozuya_red": "ami_temple_chozuya_red",
    "ami_chozuya_wood": "ami_temple_chozuya_wood",
    "ami_shrine_red": "ami_temple_shrine_red",
    "ami_shrine_wood": "ami_temple_shrine_wood",
    # town: 町並み
    "ami_dozo_namako": "ami_town_dozo_namako",
    "ami_dozo_yakisugi": "ami_town_dozo_yakisugi",
    "ami_machiya_board": "ami_town_machiya_board",
    "ami_machiya_low": "ami_town_machiya_low",
    "ami_machiya_plaster": "ami_town_machiya_plaster",
    "ami_shop_souvenir": "ami_town_shop_souvenir",
    "ami_shop_teahouse": "ami_town_shop_teahouse",
    # onsen: 温泉街
    "ami_footbath_gable": "ami_onsen_footbath_gable",
    "ami_footbath_pavilion": "ami_onsen_footbath_pavilion",
    "ami_ryokan_2f": "ami_onsen_ryokan_2f",
    "ami_ryokan_3f": "ami_onsen_ryokan_3f",
    "ami_ryokan_copper": "ami_onsen_ryokan_copper",
    "ami_ryokan_garden": "ami_onsen_ryokan_garden",
    # flora: 植え込み
    "ami_flowerbed_block_pink": "ami_flora_flowerbed_block_pink",
    "ami_flowerbed_block_yellow": "ami_flora_flowerbed_block_yellow",
    "ami_flowerbed_mix_pink": "ami_flora_flowerbed_mix_pink",
    "ami_flowerbed_mix_yellow": "ami_flora_flowerbed_mix_yellow",
    "ami_flowerbed_tall_pink": "ami_flora_flowerbed_tall_pink",
    "ami_flowerbed_tall_yellow": "ami_flora_flowerbed_tall_yellow",
    "ami_shrubbery_azalea": "ami_flora_shrubbery_azalea",
    "ami_shrubbery_grass": "ami_flora_shrubbery_grass",
    # plaza: 駅まわり
    "ami_deck_elevator_glass": "ami_plaza_deck_elevator_glass",
    "ami_deck_elevator_wall": "ami_plaza_deck_elevator_wall",
    "ami_parking_car_a": "ami_plaza_parking_car_a",
    "ami_parking_car_b": "ami_plaza_parking_car_b",
    "ami_parking_car_c": "ami_plaza_parking_car_c",
    "ami_parking_car_empty": "ami_plaza_parking_car_empty",
    "ami_parking_taxi_a": "ami_plaza_parking_taxi_a",
    "ami_parking_taxi_b": "ami_plaza_parking_taxi_b",
    "ami_parking_taxi_empty": "ami_plaza_parking_taxi_empty",
    "ami_parking_tower_steel": "ami_plaza_parking_tower_steel",
    "ami_parking_tower_rc": "ami_plaza_parking_tower_rc",
    "ami_viaduct_bicycle": "ami_plaza_viaduct_bicycle",
    "ami_viaduct_bicycle_open": "ami_plaza_viaduct_bicycle_open",
    "ami_viaduct_gate": "ami_plaza_viaduct_gate",
    "ami_viaduct_shop_a": "ami_plaza_viaduct_shop_a",
    "ami_viaduct_shop_b": "ami_plaza_viaduct_shop_b",
    # embank: 盛土
    "ami_embankment_building_angle": "ami_embank_building_angle",
    "ami_embankment_building_ramp1_cut": "ami_embank_building_ramp1_cut",
    "ami_embankment_building_ramp1_fill": "ami_embank_building_ramp1_fill",
    "ami_embankment_building_ramp_cut": "ami_embank_building_ramp_cut",
    "ami_embankment_building_ramp_edge": "ami_embank_building_ramp_edge",
    "ami_embankment_building_ramp_fill": "ami_embank_building_ramp_fill",
    "ami_embankment_building_slope": "ami_embank_building_slope",
    # civic: 公共の施設
    "ami_fire_station": "ami_civic_fire_station",
    "ami_power_substation_1x1": "ami_civic_power_substation_1x1",
    "ami_power_substation_2x2": "ami_civic_power_substation_2x2",
}


# 消した道の版 → 代わりに残る道（#1822。門と鳥居は消え、舗装の道だけが残る。ユーザー、2026-12-29）。compat.tab にだけ入れる
REPLACED_WAYS = {
    **{f"ami_sidewalk_gate_romon_{d}": "ami_sidewalk" for d in "nesw"},
    **{f"ami_sidewalk_torii_{c}": "ami_sidewalk" for c in ("red", "stone", "wood")},
    **{f"ami_sidewalk_gate_romon_white_{d}": "ami_sidewalk_gravel_white" for d in "nesw"},
}

# 名所の建物と道の版の外で、配った名前を変えた・消した物 → 読み替え先（同じ種類。#1829）。compat.tab にだけ入れる
OTHER_RENAMES = {}

_DRAWN = {new: old for old, new in RENAMES.items()}


def new_name(name):
    """描く側の名前を物の name= にする（改名しない物はそのまま返す）"""
    return RENAMES.get(name, name)


def drawn_name(name):
    """物の name= を描く側の名前に戻す（catalog の表は描く側の名前で引く）"""
    return _DRAWN.get(name, name)


def group(name):
    """物の name= の群（群の無い物は None）"""
    parts = name.split("_", 2)
    return parts[1] if len(parts) == 3 and parts[1] in GROUPS else None


def compat_pairs():
    """compat.tab に書く 古い名前 → 新しい名前"""
    return {**RENAMES, **REPLACED_WAYS, **OTHER_RENAMES}


def compat_tab():
    """compat.tab の中身（1 組は 2 行。古い名前、新しい名前）。ASCII だけ・BOM なし。空行は 1 つで後の組が全部ずれるので置かない。
    # の注記を置くなら組と組の間だけ（dataobj/translator.cc の load_language_file_body）"""
    return "".join(f"{old}\n{new}\n" for old, new in compat_pairs().items())
