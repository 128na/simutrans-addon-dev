"""駅の上屋・駅舎・跨線橋（AMI の ami_rail_platform_canopy・ami_rail_station・ami_rail_footbridge。#1330）で共通の色と、雪・夜の灯りの材質。
1 つの駅に見えるように、同じ役目の部品は同じ材質を使う（station_canopy.py・station_house.py・station_bridge.py が読む）。

    赤さび色のトタン（TIN）= 上屋と跨線橋の屋根    薄緑（MINT）= 上屋と跨線橋の鉄骨    瓦（KAWARA）= 駅舎の屋根
    クリーム色（CREAM）= 駅舎の漆喰と跨線橋の壁    焦げ茶（WOOD）= 上屋の鼻隠しと駅舎の板
都市型の駅の物（#1451）の色は CITY_… にまとめる。都市型の階段の囲い・駅ビル・平屋根も、ここの値を使う:
    CITY_FOLDED_… = 折板の平屋根（ami_rail_platform_canopy_folded）    CITY_SKYLIGHT_… = 勾配と明かり取りの屋根（ami_rail_platform_canopy_skylight）
"""
import shared_parts

from .core import ONLY
from .depot_model import LIT, ROOF_SNOW, SNOW, SNOW_GROUND, SNOW_LOW, SNOW_OPEN, _make, flat, mottled  # noqa: F401

TIN = mottled("st_tin", (0.36, 0.125, 0.075), 0.07, 1.6, 0.14)
TIN_RIB = flat("st_tin_rib", (0.225, 0.070, 0.045), 0.7)
MINT = flat("st_mint", (0.58, 0.80, 0.64), 0.6)
MINT_DK = flat("st_mint_dk", (0.36, 0.54, 0.42), 0.6)                  # 桁・筋交い（薄緑の 1 段暗い色）
CREAM = mottled("st_cream", (0.76, 0.71, 0.58), 0.04, 1.8, 0.06)
CREAM_SHADE = mottled("st_cream_shade", (0.95, 0.88, 0.70), 0.03, 1.8, 0.04)   # いつも日陰になる東の面に使う（日なたの面との差を詰める）
SHADE_EMIT = 0.10        # CREAM_SHADE の発光の強さ。日陰の灰色が、壁のクリーム色に寄る
WOOD = mottled("st_wood", (0.27, 0.145, 0.07), 0.10, 2.2, 0.08)
WOOD_LT = mottled("st_wood_lt", (0.46, 0.27, 0.13), 0.08, 2.2, 0.08)
WOOD_DK = flat("st_wood_dk", (0.125, 0.070, 0.038), 0.85)
KAWARA = mottled("st_kawara", shared_parts.STATION_KAWARA["face"], 0.08, 1.8, 0.12)
KAWARA_RIB = flat("st_kawara_rib", shared_parts.STATION_KAWARA["rib"], 0.7)
KAWARA_CAP = flat("st_kawara_cap", shared_parts.STATION_KAWARA["cap"], 0.7)
# 灯り: 昼はほぼ白（#E3E3FF）、夜は電球の白（#FFFFE3）。窓は sheetlib の LIT（昼 #57656F、夜 #D3C380）
LAMP = flat("st_lamp", (0.85, 0.85, 0.95), 0.4, "light_white")
# ---- 都市型（#1451）
CITY_FOLDED_ROOF = mottled("st_city_folded_roof", shared_parts.STATION_FOLDED["face"], 0.05, 1.8, 0.08)      # 折板の谷
CITY_FOLDED_RIB = flat("st_city_folded_rib", shared_parts.STATION_FOLDED["rib"], 0.7)                      # 折板の山
CITY_FOLDED_EDGE = flat("st_city_folded_edge", (0.93, 0.94, 0.94), 0.7)                      # 軒の白い縁
CITY_FOLDED_EDGE_SHADE = flat("st_city_folded_edge_shade", (0.93, 0.94, 0.94), 0.7)          # 日陰を向く軒（わずかに発光させ、白が灰に沈まないようにする）
CITY_FOLDED_EDGE_SNOW = flat("st_city_folded_edge_snow", (0.40, 0.42, 0.45), 0.7)            # 雪の軒の縁（細い白は雪の地面に消える）
CITY_FOLDED_POST = flat("st_city_folded_post", (0.36, 0.38, 0.40), 0.7)
CITY_SKYLIGHT_ROOF = mottled("st_city_skylight_roof", shared_parts.STATION_SKYLIGHT["face"], 0.05, 1.8, 0.08)
CITY_SKYLIGHT_RIB = flat("st_city_skylight_rib", shared_parts.STATION_SKYLIGHT["rib"], 0.7)                    # 屋根の継ぎ目
CITY_SKYLIGHT_EDGE = flat("st_city_skylight_edge", shared_parts.STATION_SKYLIGHT["edge"], 0.7)
CITY_SKYLIGHT_POST = flat("st_city_skylight_post", (0.52, 0.54, 0.56), 0.7)
CITY_SKYLIGHT_GLASS = flat("st_city_skylight_glass", shared_parts.STATION_SKYLIGHT["glass"], 0.4)                # 明かり取り
CITY_SKYLIGHT_GLASS_SNOW = flat("st_city_skylight_glass_snow", shared_parts.STATION_SKYLIGHT["glass_snow"], 0.4)      # 雪が滑り落ちた明かり取り
EMIT = {CREAM_SHADE: SHADE_EMIT, CITY_FOLDED_EDGE_SHADE: 0.16}      # わずかに発光させる材質 → 強さ


def make(spec):
    """材質を作る。EMIT の材質だけ、わずかに発光させる"""
    m = _make(spec)
    if spec in EMIT:
        node = m.node_tree.nodes["Principled BSDF"]
        node.inputs["Emission Color"].default_value = (*spec[2], 1)
        node.inputs["Emission Strength"].default_value = EMIT[spec]
    return m


def asked(layouts):
    """(描く配置, 描く季節)。SHEET_ONLY が無ければ全部。SHEET_ONLY=0,9,snow のように配置の番号と snow で絞る"""
    if not ONLY:
        return range(layouts), (False, True)
    return [k for k in range(layouts) if str(k) in ONLY], (False, True) if "snow" in ONLY else (False,)
