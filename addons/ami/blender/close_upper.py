"""升いっぱいに舗装する建物の、升の奥の 2 辺の絵を 1px 上へ延ばす（#1780）。

building_ground() などで切ると、奥の辺がエプロンの絵より 1px 低くなり、隣の舗装との境に、この升の草（雪）が点線に出る。
掛けるシートは SHEETS（ゲームで点が見えた物）。描いた後に render.py が掛ける。pak128 だけ（256 は扱わない）。
どのセルを直すかは src/<名前>.dat の backimage の offset から決める。Blender にも素の Python にも依らない（numpy だけ）。
"""
import os

from check_lib import CELL, SRC, TRANSPARENT, cell_of, offset_of, read_dats

SHEETS = (
    "ami_airport_cargo_shed",
    "ami_airport_lounge",
    "ami_airport_terminal_annex",
    "ami_airport_terminal_annex_solar",
    "ami_airport_terminal_corner",
    "ami_airport_terminal_corridor",
    "ami_airport_terminal_deck",
    "ami_beach_house",
    "ami_beach_hut",
    "ami_beach_parasol",
    "ami_beach_tower",
    "ami_chozuya_red",
    "ami_chozuya_wood",
    "ami_civic_bon_yagura",
    "ami_civic_gas_station_2x1",
    "ami_civic_fire_post_gable",
    "ami_civic_fire_post_side",
    "ami_civic_hydro_control",
    "ami_civic_hydro_hall",
    "ami_civic_koban",
    "ami_civic_stall_candy",
    "ami_civic_stall_goldfish",
    "ami_civic_stall_grill",
    "ami_civic_rail_material_rail",
    "ami_civic_rail_material_sleeper",
    "ami_civic_rail_material_wheel",
    "ami_civic_worksite_crane",
    "ami_civic_worksite_earth",
    "ami_civic_worksite_office",
    "ami_civic_worksite_roller",
    "ami_civic_worksite_spoil",
    "ami_control_tower",
    "ami_control_tower_tall",
    "ami_field_leaf",
    "ami_field_negi",
    "ami_field_soil",
    "ami_footbath_gable",
    "ami_footbath_pavilion",
    "ami_machiya_board",
    "ami_machiya_low",
    "ami_machiya_plaster",
    "ami_onsen_derrick",
    "ami_onsen_wellhouse",
    "ami_paddy",
    "ami_paddy_end",
    "ami_paddy_hasa",
    "ami_plaza_parking_tower_rc",
    "ami_plaza_parking_tower_steel",
    "ami_power_substation_1x1",
    "ami_power_substation_2x2",
    "ami_ryokan_2f",
    "ami_ryokan_3f",
    "ami_ryokan_copper",
    "ami_ryokan_garden",
    "ami_shop_souvenir",
    "ami_shop_teahouse",
    "ami_shrine_red",
    "ami_shrine_wood",
    "ami_tea_field",
    "ami_town_machiya_gangi",
    "ami_town_machiya_gangi_plaster",
    "ami_viaduct_bicycle_open",
)

# 隣り合わせて敷き詰める物（田畑。#2181）: 下の行ではなく、奥の隣に同じ物があるときに見える画素（同じセルの向かいの下の辺）を写す。
# 下の行を写すと、隣の田畑との継ぎ目で畝がずれて点の列に見える
WRAP = (
    "ami_field_leaf",
    "ami_field_negi",
    "ami_field_soil",
    "ami_paddy",
    "ami_paddy_end",
    "ami_paddy_hasa",
    "ami_tea_field",
)


def refs_of(name, src=SRC):
    """物 name の dat の backimage（地面の段 = 4 つ目の添字 0）が指すセル (行, 列, offset x, offset y) の集まり"""
    refs = set()
    for o in read_dats(src):
        if o["file"] != name + ".dat":
            continue
        for key, value in o["keys"].items():
            if not key.startswith("backimage[") or not cell_of(value):
                continue
            index = key[len("backimage["):].rstrip("]").split("][")
            if len(index) >= 4 and index[3] != "0":
                continue
            sheet, row, col = cell_of(value)
            if sheet == name:
                refs.add((row, col, *offset_of(value)))
    if not refs:
        raise ValueError(f"{name}.dat に backimage のセルが無い")
    return sorted(refs)


def upper_row(x):
    """pak128 の座標で、列 x の舗装（ami_apron の絵）のいちばん上の行"""
    return 95 - x // 2 if x < 64 else 64 + (x - 64) // 2


def apply(img, refs, wrap=False):
    """img（高さ x 幅 x 3 か 4 の uint8。上の行が先）を直し、写した画素の数を返す。透明な画素は #E7FFFF。何度掛けても同じ。
    wrap は WRAP の物: 写す元は (x±64, upper_row(x)+32)。そこが透明なら下の行"""
    count = 0
    for row, col, dx, dy in refs:
        for x in range(128):
            y, cx = row * CELL + upper_row(x) - dy, col * CELL + x - dx
            here, below = tuple(img[y, cx, :3]), tuple(img[y + 1, cx, :3])
            if here == TRANSPARENT and below != TRANSPARENT and (img.shape[2] == 3 or img[y + 1, cx, 3] == 255):
                sy, sx = y + 1, cx
                if wrap:
                    wy, wx = y + 32, cx + (64 if x < 64 else -64)
                    if tuple(img[wy, wx, :3]) != TRANSPARENT and (img.shape[2] == 3 or img[wy, wx, 3] == 255):
                        sy, sx = wy, wx
                img[y, cx] = img[sy, sx]
                count += 1
    return count


if __name__ == "__main__":
    # 今ある src/ の PNG に掛ける: python -X utf8 blender/close_upper.py [名前…]（無ければ SHEETS）
    import sys

    import numpy as np
    from PIL import Image

    for name in sys.argv[1:] or SHEETS:
        path = os.path.join(SRC, name + ".png")
        with Image.open(path) as im:
            mode = im.mode
            arr = np.array(im)
        n = apply(arr, refs_of(name), name in WRAP)
        if n:
            Image.fromarray(arr, mode).save(path, optimize=True)
        print(f"{name}: {n} 画素")
