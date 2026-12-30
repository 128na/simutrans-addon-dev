"""本体が交わりの踏切を選ぶ決まりの写し（本体 c0e87f65a の dataobj/crossing_logic.cc の compare_crossing・get_crossing）。

踏切の組は (名前, waytype[0], speed[0], speed[1], 登場年, 引退年, …) の並び。script からはどの踏切が選ばれたかを読めないので、
検証マップ（ingame/checkmap.py）と test_ditch_dat.py はこれで計算する。"""

# 水路の踏切の名前の終わり（長い物を先に）。check_beta.py と検証マップが使う
WATER_SUFFIXES = ("_water_sidewalk", "_canal_fast", "_canal", "_ditch")

# pak128 の踏切（infrastructure/*_crossings の dat。refs は CI に無いので値を持つ）: (名前, waytype[0], speed[0], speed[1], 登場年, 引退年, waytype[1])
PAK128_WATER = [("CrossingRoadWater", "road", 100, 25, 1900, 2999, "water"),
                ("CrossingTrackWater", "track", 160, 25, 1900, 2999, "water")]
PAK128 = PAK128_WATER + [("p128_crossing_road040_rail080", "road", 40, 80, 1810, 2999, "track"),
                         ("p128_crossing_road090_rail160", "road", 90, 160, 1910, 2999, "track")]


def compare(a, b):
    return (b[2] - a[2]) or (b[3] - a[3]) or ((a[0] > b[0]) - (a[0] < b[0]))


def select(sorted_crossings, speed, water):
    """compare の順に並んだ踏切から、waytype[0] の速さ speed と waytype[1] の速さ water の交わりで選ばれる物。無ければ None"""
    best = None
    for c in sorted_crossings:
        if best:
            if (c[2] < speed or best[2] < c[2]) and (speed < best[2] or c[2] < best[2]):
                continue
            if (c[3] < water or best[3] < c[3]) and (water < best[3] or c[3] < best[3]):
                continue
        best = c
    return best
