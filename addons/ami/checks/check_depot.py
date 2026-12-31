"""車庫（building）の絵の大きさの検査（#112）。check.sh が呼ぶ。Python の標準ライブラリだけで動く（numpy・Blender は使わない）。

    python -X utf8 checks/check_depot.py [src のディレクトリ]

車庫は、箱積み駅舎の箱 1 段（1 タイル × 高さ 2 段 = 32px。#140）に収める（2026-11-21、ユーザーの決定）。dat の obj=building の物について:

1. 奥の絵・手前の絵（backimage・frontimage）の塗った画素が、箱の六角形の中にあるか。六角形は pak128 の 128px のセルの座標で
   (64,32)(128,64)(128,96)(64,128)(0,96)(0,64)（地面の菱形 y64〜127 と、その 32px 上の菱形を結んだ形）。画素の中心で判定する。
   セルの座標に dat のオフセットを足すと 128px の座標（256px のセルを切る AMI の決まり。build.py の PAKSET）。
   256（SHEET_PAK_SIZE=256。pak256 が使う大きさ）は座標が全部 2 倍（箱 1 段 = 64px。#261）。
   外へ出ると、隣や上に積んだ箱と重なる。車庫 7 種の閉じた辺の画素（128 は 64、256 は 128。CLOSED_EDGE_DEPOTS。#1281・#1436）と、大型の駐機場の
   手前の 2 辺の同じ画素（FULL_GROUND_STANDS）だけは、六角形の外でもこの升の地面なので許す
2. 奥の絵の上端が y32（256 は y64）より下か。本体は奥の絵の不透明な上端から建物の高さ（段）を出し、その上に高架を引けるかを決める
   （OTRP の building_desc.cc の get_drawn_height: 段 = (64 - 上端) / 16 の切り捨て。wegbauer.cc は車庫も見る）。
   y32 なら 2 段で、箱の 2 段目（高架の運河、+2 段）を上に積める
3. 車庫（type=depot）と操車場（type=stop）に noconstruction=1 があるか（#486）。無いと、建てた直後に本体が「工事中の穴」の絵を出す
   （docs/reference/render-tools-quirks.md）

坂に建つ駅の建物（type=stop で dims の 3 つ目が 80・112。AMI の ami_rail_platform。#691）の坂の配置（layout 48〜79 が一段、80〜111 が二段）は、
地面そのものが坂の高い端で 1 段・2 段上がる（絵は低い角の高さから描かれる）ので、1・2 では次のように見る:
   - 六角形の上の 3 つの頂点を、段の数 × 16px（256 は 32px）だけ上へずらす（下の 3 つの頂点 = 地面の菱形の下の辺は変えない）
   - 奥の絵の上端が y17（256 は y33）かそれより下か。本体の段の数（上の get_drawn_height の式）が 2 段のまま（3 段にならない）の範囲。
     建物の高さは全部の配置の最大で 1 つ（building_desc.cc の calc_height_clearance）なので、坂の配置で 3 段になると、平地の配置の上にも
     高架を引けなくなる
"""
import functools
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib・catalog
from check_lib import CELL, SCALE, SRC, cell_of, fmt, offset_of, opaque_mask, read_dats, read_rows, size_error  # noqa: E402

# 箱 1 段の六角形（pak128 のセルの座標を SCALE 倍した座標。時計回り）。256 は 2 倍（#261）
HEX = [(x * SCALE, y * SCALE) for x, y in [(64, 32), (128, 64), (128, 96), (64, 128), (0, 96), (0, 64)]]
BOX_TOP = 32 * SCALE  # 奥の絵の上端の下限（同じ座標）


# 箱 1 段に収めない建物（名前で外す。1・2 は見ず、3 の noconstruction だけを見る）: 3×3 の格納庫の建物と口の升の車庫（#1046）は、
# 大型機が入る高さ 20m（約 10 段）の 1 つの建物で、箱を積む駅の建物ではない（2026-12-21、ユーザーが絵と大きさを承認。docs/objects/airport.md）。
# 3×3 の格納庫で上に高架を引けないのは本体の get_drawn_height の段の数どおりで、ほかの車庫・駅の建物には広げない
# 都市の駅の建物のガラスと大屋根（#1455）も、地面から約 56px の 1 つの建物で、箱を積まない（高さの上限は描く側 sheetlib/station_building.py の TOP_PX が見る）。
# 駅ビル 3 物（#1467。4〜6 階で約 77〜106px）も同じ（上限は sheetlib/station_building_large.py の TOP_PX）
TALL = {"ami_hangar_3x3", "ami_hangar_3x3_bay", "ami_rail_station_glass", "ami_rail_station_vault",
        "ami_rail_station_block", "ami_rail_station_slab", "ami_rail_station_tower",
        "ami_ropeway_base", "ami_ropeway_summit", "ami_ropeway_hall",  # ロープウェイの駅（#1513）は索の滑車を掛ける背の高い 1 つの建物で、箱を積まない
        "ami_control_tower",  # 地方空港の管制塔（#1692。屋根の頂 25m の 1 つの建物）も同じ
        "ami_control_tower_tall",  # 大型空港の高い管制塔（#2008。屋根の頂 約 60m）も同じ
        "ami_airport_terminal_hall",  # 大型空港の中央棟（#1768。屋根の頂 22.8m の 4×3 升の 1 つの建物を升で切る）も同じ
        # 新交通の駅の橋と階段（#1766）は、地面の 2 段上の床と屋根が道路をまたぐ 1 つの建物で、箱を積まない（ゲームの画面で隣との欠けは無かった）
        "ami_guideway_footbridge", "ami_guideway_footbridge_stairs_right", "ami_guideway_footbridge_stairs_left"}
# 線路をまたぐ橋の高さ（手前の絵の上端は y9）の 1 つの建物（#1330）は、六角形は見ず、本体が段を数える奥の絵の上端だけを見る（名前 → 上端の下限。pak128 の数）。
# 今の上端は y22 で 2 段。これより上だと 3 段になり、docs/objects/station.md の高架の説明が合わなくなる
# 都市の駅の建物の庇と柱（#1455）も同じ見方にする。上端は y28〜33 で 2 段。3 段になると、上に高架を引けるという説明が合わなくなる
BACK_TOP = {"ami_rail_footbridge": 17, "ami_rail_footbridge_reverse": 17, "ami_rail_station_colonnade": 17}
# 大型空港の斜めの搭乗棟（#1768）は、屋根の縁が上端 y28 に出る。本体の段の数 (64 - 上端) / 16 の切り捨てで 2 段のまま。六角形の外の画素は OVERHANG で見る
LOW_TOP = {f"ami_airport_concourse_diagonal{k}": 28 for k in ("", "_fill", "_fill_bridge", "_joint", "_joint_left", "_end")}
# 地面の舗装の建物（名前で限る）: 過走帯の舗装は、空港の way（建物より 1px 下に描く）と隙間なくつなぐため、六角形の下の辺から 1px 出る（#1216）。
# 下へ出るのは地面の舗装の縁だけで、上に積む箱と重ならない。1 の判定だけを 1px（256 は 2px）緩め、2・3 はそのまま見る
# 空港の地上の作業車（#1693）は、エプロンの升の絵をそのまま地面に敷くので、way のエプロンと同じく下の辺から 1px 出る（blender/apron_vehicles.py）
# 停留所の版（#1795）は舗装は無いが、同じ縁に影が 1px 出る
FLAT_PAVEMENT = {"ami_runway_overrun", "ami_ground_stairs", "ami_ground_carts", "ami_ground_fuel",
                 "ami_airport_lounge_stop", "ami_ground_stairs_stop", "ami_ground_carts_stop", "ami_ground_fuel_stop",
                 "ami_ground_loader_stop", "ami_ground_uld_stop",
                 # ヘリポート（#1858）はエプロンの way と同じ画素を地面いっぱいに塗る（blender/heliport.py）
                 "ami_heliport", "ami_heliport_roof", "ami_heliport_island"}
# 車庫 7 種（名前で限る）: 下の 2 辺のうち道の出ない辺で、中心が六角形の 0.25px 外にある地面の画素（1 列おき。1 辺は 128 で 32 個、256 で 64 個）を
# 車庫の色で塞ぐ。塞がないと、下の way の縁が点線で見える（#1281・256 は #1436。sheetlib/depot.py の _depot_cover_closed_edge）
CLOSED_EDGE_DEPOTS = {"ami_rail_depot", "ami_tram_depot", "ami_road_depot", "ami_monorail_depot", "ami_canal_depot", "ami_maglev_depot", "ami_narrow_depot"}
# 升の地面いっぱいに舗装を敷く駐機場と、庭を敷く駅舎（名前で限る）: 手前の 2 辺とも、同じ 64 画素を舗装の色で塞ぐ（#1281。sheetlib/airport_large.py の _fill_stand_ground、駅舎は sheetlib/station_house.py の _fill_ground）
FULL_GROUND_STANDS = {"ami_air_stop_large", "ami_air_stop_large_bridge", "ami_air_stop_large_bridge_right", "ami_air_stop_large_bridge_left", "ami_rail_station",
                      # 地方空港の建物（#1692。升いっぱいに舗装を敷く）
                      *(f"ami_airport_terminal_{k}" for k in ("main", "annex", "annex_solar", "deck", "corner", "corridor")),
                      "ami_airport_lounge",
                      # 大型空港の通路（#1768。升いっぱいに舗装を敷く）
                      *(f"ami_airport_concourse_diagonal{k}" for k in ("", "_fill", "_fill_bridge", "_joint", "_joint_left", "_end")),
                      *(f"ami_airport_concourse{k}" for k in ("", "_end", "_t", "_corner"))}
# 相対式の手前のホーム（frontimage）: 手前の道路との間に地面の線が出ないよう、下の辺の同じ画素まで側面の色で塗る（#1305。sheetlib/rail_platform.py の _fill_platform_edge）
# 上屋つきのホーム 7 物（木の上屋、都市型の折板・明かり取り（#1451）と、その階段・エスカレーター（#1452））
CANOPIES = ("ami_rail_platform_canopy", "ami_rail_platform_canopy_folded", "ami_rail_platform_canopy_skylight",
            *(f"ami_rail_platform_{k}_{r}" for k in ("stairs", "escalator") for r in ("folded", "skylight")))
FRONT_EDGE_PLATFORMS = {"ami_rail_platform", *CANOPIES}
# 箱の外へ少しだけ出てよい建物（名前 → 1 セルの画素の数の上限。pak128 の数で、256 は 4 倍。#1330）: 上屋は、続く屋根をタイルの辺から延ばした先が
# 右の端の 1 列（x=128）へ出る。駅舎は、庭の木の枝先が箱の斜めの辺を越える（ゲームの画面で、隣のタイルとの重なりに欠けは無かった）
# 料金所は、屋根を隣のタイルの料金所とつなぐため横へ約 2px 重ねる（#1353。sheetlib/tollgate.py の LAP）。奥の端の延ばした分が箱の斜めの辺の外へ出る
# 胸壁つきの岸壁の停留所は、胸壁の端がタイルの左右の角の外へ 1〜2 列出る（#1646。続く胸壁の上に重なる所で、ゲームの画面で欠けは無かった）
# 消波ブロックの停留所は、ブロックが水の側へ張り出し、端の版は出角の角の升まで覆う（#1650。wave_blocks.py。ゲームの画面で、貨物船と隣の升との重なりに欠けは無かった）
OVERHANG = {"ami_airport_concourse_diagonal": 40, "ami_airport_concourse_diagonal_fill": 26,
            # 固定橋は隣の斜めの駐機場の扉まではみ出す（機体の下に描かれる）。斜めの駐機場は、雪の線の端が升の辺で 2px 出る（#1935）
            "ami_airport_concourse_diagonal_fill_bridge": 1039, "ami_air_stop_large_diagonal": 2,
            "ami_airport_concourse_diagonal_end": 26,
            "ami_airport_concourse_diagonal_joint": 53, "ami_airport_concourse_diagonal_joint_left": 53, **{n: 4 for n in CANOPIES}, "ami_rail_station": 26, "ami_quay_wall_stop": 9,
            # 出角の隣の端の版（#1681。quay.py の end_sheet）: 手前の絵が、隣の出角の升まるごとを覆う（角の升は空ける。ゲームの画面で欠けは無かった）
            "ami_quay_stop_left": 5136, "ami_quay_stop_right": 5136, "ami_quay_wall_stop_left": 5232, "ami_quay_wall_stop_right": 5232,
            "ami_quay_light_stop": 12,  # 灯つきの岸壁（#1659）: 雪の灯器の上の雪が、箱の斜めの辺の外へ出る（ゲームの画面で欠けは無かった）
            "ami_wave_stop": 280,
            "ami_quay_boat_stop": 800,  # 漁船の着いた岸壁（#1691）: 船が水の側の升へ張り出す（pak128 の数。256 は 4 倍）
            "ami_wave_stop_left": 2100, "ami_wave_stop_right": 1900,
            # 棟が横に来る向きの搭乗待合（#1934）: 通路の先が、隣の升の搭乗棟の壁まで箱の斜めの辺を越えて出る（ゲームの画面で、隣の棟との重なりに欠けは無かった）
            "ami_airport_lounge_stop_right": 16, "ami_airport_lounge_stop_left": 25,
            # 貨物上屋（#2020）: 隣と続く屋根と庇が升の辺いっぱいまで続くので、軒と庇の先が箱の左上・右上の角の上へ出る（ゲームの画面で欠けは無かった）
            "ami_airport_cargo_shed": 68,
            # 大型空港の通路（#1768）: 棟が升の辺いっぱいまで続くので、屋根の縁が箱の左上・右上の角の上へ出る（ゲームの画面で欠けは無かった）
            **{f"ami_airport_concourse{k}": 53 for k in ("", "_end", "_t", "_corner")},
            **{f"ami_tollgate_{b}_{lanes}": 19 for b in ("staffed", "etc") for lanes in ("opposite", "same", "same_reverse")}}
# 決まった配置だけ、もっと出てよい物（名前 → (配置の始め, 終わり, 上限)。#1354）: 画面の縦の斜め（16〜31）の上屋は、角の三角のマスの屋根が、ホームの外の縁の
# 上を通ってタイルの左右の角の外へ出る（夏 60〜75・雪 61〜79 画素。ゲームの画面で、隣の列車・駅舎・ホームとの重なりに欠けは無かった）
OVERHANG_LAYOUTS = {n: (16, 32, 80) for n in CANOPIES}
# 256 だけの、奥の向き（layout 2・3）の奥の絵の許し（名前で限る。名前 → 画素の数の上限。256 の数。#1921）: 車庫の奥の角が、箱の上の斜めの辺に沿って
# 画素の階段で 1〜5 画素外へ出る（夏・雪とも）。128 は出ない。上に積む箱の裏の縁に重なるだけの数なので、絵は直さずに通す
BACK_STAIR_256 = {"ami_road_depot": 5, "ami_canal_depot": 5, "ami_narrow_depot": 1}
CLOSED_EDGE_LEFT = {96 * SCALE + x // 2: x for x in range(0, 64 * SCALE, 2)}          # 左下の辺（南）: 行 → 列（pak の大きさの座標）
CLOSED_EDGE_RIGHT = {128 * SCALE - 1 - (x - 64 * SCALE - 1) // 2: x for x in range(64 * SCALE + 1, 128 * SCALE, 2)}  # 右下の辺（東）
SLOPE_LEVELS = {80: ((48, 80, 1),), 112: ((48, 80, 1), (80, 112, 2))}  # dims の 3 つ目 → (坂の配置の始め, 終わり, 段の数)
SLOPE_TOP = 16 * SCALE + 1  # 坂の配置の奥の絵の上端の下限（ここかそれより下なら、本体の段の数 (64 - 上端) / 16 の切り捨てが 2 のまま）


def closed_edges(o, key):
    """車庫の閉じた辺の、六角形の外でも許す画素（行 → 列の表の並び）。道の出る辺（layout 0 = 南・1 = 東）は入れない。駐機場は 2 辺とも"""
    if SCALE == 1 and (o["name"] in FULL_GROUND_STANDS or o["name"] in FRONT_EDGE_PLATFORMS and key.startswith("frontimage[")):
        return [CLOSED_EDGE_LEFT, CLOSED_EDGE_RIGHT]
    if o["name"] not in CLOSED_EDGE_DEPOTS:
        return []
    layout = int(key.split("[", 2)[1].rstrip("]"))
    return [edge for mouth, edge in ((0, CLOSED_EDGE_LEFT), (1, CLOSED_EDGE_RIGHT)) if layout != mouth]


def slope_levels(o, key):
    """坂に建つ駅の建物の、坂の配置の段の数（それ以外は 0）。key は backimage[<layout>]…"""
    if o["keys"].get("type", "").lower() != "stop":
        return 0
    dims = o["keys"].get("dims", "").split(",")
    layouts = int(dims[2]) if len(dims) == 3 and dims[2].strip().isdigit() else 0
    layout = int(key.split("[", 2)[1].rstrip("]"))
    for lo, hi, n in SLOPE_LEVELS.get(layouts, ()):
        if lo <= layout < hi:
            return n
    return 0


def overhang(o, key):
    """箱の外へ出てよい画素の数の上限（pak128 の数）。key は backimage[<layout>]…"""
    lo, hi, n = OVERHANG_LAYOUTS.get(o["name"], (0, 0, 0))
    return n if lo <= int(key.split("[", 2)[1].rstrip("]")) < hi else OVERHANG.get(o["name"], 0)


def back_stair(o, key):
    """256 の奥の向きの車庫の許し（画素の数。pak の大きさの数）"""
    if SCALE == 1 or not key.startswith(("backimage[2]", "backimage[3]")):
        return 0
    return BACK_STAIR_256.get(o["name"], 0)


def inside(x, y, levels=0):
    """セルの座標 (x, y)（pak の大きさに合わせた画素。128 は 128px の座標）の点が六角形の中か（辺の上を含む）。
    levels は坂の配置の段の数（上の 3 つの頂点を段の数だけ上へ）"""
    up = 16 * SCALE * levels
    hexagon = [(hx, hy - up if hy <= 64 * SCALE else hy) for hx, hy in HEX]
    for (x0, y0), (x1, y1) in zip(hexagon, hexagon[1:] + hexagon[:1]):
        if (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) < -1e-6:
            return False
    return True


@functools.lru_cache(maxsize=None)
def span(v, levels):
    """縦が v の画素の行で、中心が六角形の中にある横の範囲 [始め, 終わり)（inside と同じ座標。六角形は凸なので 1 続き。無ければ (0, 0)）。
    画素を 1 つずつ inside で見ないで済ませる（#1158）"""
    us = [u for u in range(128 * SCALE) if inside(u + 0.5, v + 0.5, levels)]
    return (us[0], us[-1] + 1) if us else (0, 0)


def main(src):
    errors = []
    sheets = {}
    checked = 0
    for o in read_dats(src):
        # 盛土の建物（type=cur。#372）は箱に積まない。絵は盛土の way と同じ持ち分（地面の菱形の列）で切るので、見ない
        if o["obj"] != "building" or o["keys"].get("type") == "cur":
            continue
        # 本体は 0 より大きい値で工事中の絵を出さないが、AMI の dat は 1 に決める。type は makeobj が大文字小文字を区別しない
        if o["keys"].get("type", "").lower() in ("depot", "stop") and o["keys"].get("noconstruction") != "1":
            errors.append(f"{o['name']}: noconstruction=1 が無い（建てた直後に工事中の穴の絵が出る）")
        if o["name"] in TALL:
            continue
        for key, value in o["keys"].items():
            if not (key.startswith("backimage[") or key.startswith("frontimage[")):
                continue
            cell = cell_of(value)
            if cell is None:
                continue
            sheet, r, c = cell
            if sheet not in sheets:
                path = os.path.join(src, sheet + ".png")
                w, h, _ = read_rows(path, 1)
                bad = size_error(path, w, h)
                if bad:
                    sys.exit(f"[check_depot] {bad}")
                sheets[sheet] = read_rows(path, h)[2]
            rows = sheets[sheet]
            dx, dy = offset_of(value) or (0, 0)  # offset が無ければ (0, 0)
            levels = slope_levels(o, key)
            edges = closed_edges(o, key)
            out, top = 0, None
            for y in range(CELL):
                mask = opaque_mask(rows[r * CELL + y][c * CELL * 3:(c + 1) * CELL * 3])
                n = mask.count(1)
                if not n:
                    continue
                if top is None:
                    top = y + dy
                lo, hi = span(y + dy, levels)
                if o["name"] in FLAT_PAVEMENT:
                    lo2, hi2 = span(y + dy - SCALE, levels)  # 1px 上の行の六角形の中なら、下へ 1px の出
                    if hi2 > lo2:
                        lo, hi = (min(lo, lo2), max(hi, hi2)) if hi > lo else (lo2, hi2)
                out += n - mask[max(lo - dx, 0):max(hi - dx, 0)].count(1)
                out -= sum(mask[edge[y + dy] - dx] for edge in edges if y + dy in edge)
            checked += 1
            if o["name"] in BACK_TOP:
                if key.startswith("backimage[") and top is not None and top < BACK_TOP[o["name"]] * SCALE:
                    errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の上端が y{top}（y{BACK_TOP[o['name']] * SCALE} より上）")
                continue
            if out > overhang(o, key) * SCALE * SCALE + back_stair(o, key):
                errors.append(f"{o['name']}: {key} のセル {fmt(cell)} に、箱の六角形の外の画素が {out} ある")
            box_top = SLOPE_TOP if levels else LOW_TOP.get(o["name"], BOX_TOP // SCALE) * SCALE
            if key.startswith("backimage[") and top is not None and top < box_top:
                errors.append(f"{o['name']}: {key} のセル {fmt(cell)} の上端が y{top}（y{box_top} より上。建物の高さが 2 段を超える）")
    for e in errors:
        print(e)
    if errors:
        sys.exit(f"[check_depot] {len(errors)} 件")
    print(f"[check_depot] 建物の絵 {checked} 枚が箱 1 段（{32 * SCALE}px）に収まる。車庫・操車場の noconstruction=1 もある")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else SRC)
