"""ほかの対象のシートを読む対象と、先に描く対象（#539）。tools/blender/render_parallel.py が読み、先の対象が終わってから始める。

render.py で、描くときに別の対象のシートを読む物を足したら、ここに足す。Blender は使わない。
"""
import catalog
import sheet_rows
import sheet_settings

AFTER = {}


def _after(target, *before):
    AFTER[target] = tuple(dict.fromkeys(AFTER.get(target, ()) + before))


# 描くときに（render.py の --own のアイコンが）別の対象のシートを読む物。先に描いていないと、読んだ後に相手のシートが書き換わり、
# 印（render_done）の読んだ PNG の sha256 が合わなくなって、次の回に描き直しになる（#611。pak256 #415 の front_divider）。
# 読む先は、描いた後の印（work/render_done/<大きさ>/<対象>.files）から拾った（tools/blender/render_done.cross_reads。
# render_parallel.py が、ここに無い読む先を最後に知らせる）
_targets = set(catalog.PICTURED_TARGETS)
for _t in sorted(_targets):
    _src = catalog.catenary_track(_t)  # 架線・電化のアイコン: 下に見せる軌道のシート
    if _src:
        _after(_t, _src)
    elif _t.endswith("_tunnel"):  # トンネルのアイコン: 中の way のシート（磁気浮上は名前で引けないので表がある）
        _in = catalog.MAGLEV_TUNNELS.get(_t, _t[:-len("_tunnel")])
        if _in in _targets:
            _after(_t, _in)
# 空港の作業車と消防車庫（#1693）・燃料タンク（#2022）: 地面はエプロンのシートのセルを写す。pak128 だけに描く
if sheet_settings.SCALE == 1:
    for _n in (*catalog.GROUND_VEHICLES, *catalog.GROUND_VEHICLE_STOPS, catalog.FIRE_STATION, *catalog.HELIPORTS, catalog.AIRPORT_FUEL_FARM):
        _after(_n, f"{catalog.PREFIX}apron")
# 壁の front・back どうし: 奥の壁は手前の壁の絵、分離帯つきの手前の壁は今の奥の壁（ami_wall_road_back）をそのまま使う
_after("ami_wall_road_back", "ami_wall_road_front")
_after("ami_wall_road_front_divider", "ami_wall_road_back")
_after("ami_wall_road_front_planter", "ami_wall_road_back")
# 中央分離帯の街灯（#1143）: 街灯の無い物のシートに重ねる。front は twin のアイコンが今の奥の壁も読む
for _t, (_base, _v) in catalog.ROAD_MEDIAN_LIGHTS.items():
    _after(_t, _base, *(("ami_wall_road_back",) if _v == "front" else ()))
for _old in ("", "old_"):
    _after(f"ami_wall_rail_{_old}twin_catenary_back", f"ami_wall_rail_{_old}twin_catenary_front")
# 地上の線路の架線（#1499・#1535）: 柱つきの奥の版は、手前の版のシートを読む（#1614）
for _names in (catalog.POLE_CATENARY, catalog.WOODPOLE_CATENARY, catalog.GATE_CATENARY):
    _after(_names["back"], _names["front"])
# 盛土の閉じた版・四角錐の版のアイコンは元の盛土のシートを、車両の停止位置の信号機は信号機のシートを読む
for _t, _base in {**catalog.EMBANKMENTS_CLOSED, **catalog.EMBANKMENTS_PYRAMID}.items():
    _after(_t, _base)
_after(catalog.ROADSIGN_TRAFFIC_LIGHT_STOP, catalog.ROADSIGN_TRAFFIC_LIGHT)
# 歩行者デッキの灯（#1453）: 高架の歩道の床と柵の画素を読む
_after(catalog.DECK_LAMP, *catalog.DECK_LAMP_SOURCES)
# 生け垣つきの街路樹（#1421）: 生け垣の帯の影を、生け垣だけのシートで見分ける
for _t, (_v, _k) in catalog.SIDEWALK_TREES.items():
    if catalog.SIDEWALK_TREE_KINDS[_k][2]:
        _after(_t, *(_n for _n, _hv in catalog.SIDEWALK_HEDGES.items() if _hv == _v))
_after(catalog.POWER_TUNNEL, catalog.POWER_UNDER)  # 地中の送電線の坑口（#1523）のアイコンは、中の洞道のシートから作る
for _n in catalog.QUAY_BUILDINGS:  # 護岸の建物の版（#1638）は、奥の辺の柵を隠すのに舗装と停留所の版のシートを読む
    _after(_n, catalog.QUAY_PAVING, catalog.QUAY_STOP)
for _n in catalog.QUAY_WALL_BUILDINGS:  # 胸壁つきの岸壁の建物の版（#1646）は、舗装と胸壁つきの停留所の版を読む
    _after(_n, catalog.QUAY_PAVING, catalog.QUAY_WALL_STOP)
# 海水浴場の区画（#2219）: 足元は砂浜の舗装のセルを写す
for _n in [*catalog.BEACH_PLOTS, *catalog.BEACH_HOUSES]:
    _after(_n, catalog.sidewalk("beach"))
# 懸垂式の柱の way-object（#1831）: center と front の way のシートを読む。給電＋柱は柱と給電のシートを重ねる
for _n, _power in catalog.MONORAIL_PILLARS.items():
    if _power:
        _after(_n, f"{catalog.PREFIX}monorail_suspended_pillar", f"{catalog.PREFIX}monorail_suspended_power")
    else:
        _after(_n, catalog.monorail_suspended("center"), catalog.monorail_suspended("front"))
# 踏切: 道路の直線のセルを写す。水路の踏切（#1056）: 運河（道路の版は道路も）の直線のセルを写す
for _n, _b in catalog.SIDEWALK_ROADS.items():  # 道路の属性の歩道のアイコンは、元の歩道のシートから作る（#1180）
    _after(_n, _b)
for _r in catalog.ROADS:  # 雪の絵の端は線路の雪の絵へなじませるので、線路のシートも読む（#1348）
    AFTER[catalog.crossing_sheet(_r)] = (_r.way, catalog.RAIL_BALLAST.way)
    AFTER[catalog.narrow_crossing_sheet(_r)] = (_r.way, catalog.NARROW_BALLAST)
for _n in catalog.STREETS:  # 細い田舎道（#1331）: 生活道路のシートを下地に塗る。踏切はそれぞれの道のセルを写す
    AFTER[_n] = (catalog.STREET_SOURCE,)
AFTER[catalog.ROAD_CONSTRUCTION] = (catalog.STREET_SOURCE,)  # 造成中の道路（#2141）
for _r in catalog.STREET_ROADS:  # 狭軌の版も同じ道のセルを写す（#1348）
    AFTER[catalog.crossing_sheet(_r)] = (_r.way,)
    AFTER[catalog.narrow_crossing_sheet(_r)] = (_r.way,)
for _sheet in (catalog.crossing_sheet(catalog.SIDEWALK_CROSSING_ROAD), catalog.narrow_crossing_sheet(catalog.SIDEWALK_CROSSING_ROAD)):
    AFTER[_sheet] = ()  # 歩道の踏切（#1373）は何も写さない
for _r in catalog.CANAL_ROADS:
    AFTER[catalog.canal_crossing_sheet(_r)] = (catalog.CANAL, _r.way)
AFTER[catalog.CANAL_CROSSING_RAIL_SHEET] = (catalog.CANAL,)
AFTER[catalog.CANAL_CROSSING_NARROW_RAIL_SHEET] = (catalog.CANAL,)
AFTER["ami_crossing_road_stone_steps_canal"] = (catalog.STONE_ALLEY,)  # 運河を渡る低い桁橋（#2126）: 路地・歩道の直線のセルを写す
AFTER["ami_crossing_road_sidewalk_canal"] = (catalog.SIDEWALK,)
for _n, _w in catalog.LANE_CANAL_CROSSINGS.items():  # 里道・土の道の桁橋（#2136）: 道の直線のセルを写す
    AFTER[_n] = (_w.way,)
for _n, _w in catalog.NARROW_DITCH_CROSSINGS.items():  # 狭軌の暗渠（#1952）: 狭軌の直線のセルを写す
    AFTER[_n] = (_w,)
for _n, _w in catalog.DITCH_CROSSINGS.items():  # 用水路の暗渠（#1802）: 道・線路の直線のセルを写す
    AFTER[_n] = (catalog.SIDEWALK if _w == catalog.SIDEWALK_CROSSING_ROAD else _w.way,)
AFTER[catalog.NARROW_CROSSING_RAIL_SHEET] = tuple(_t.way for _t in catalog.TRACKS if _t.crossing)  # 雪の絵に線路の雪のセルを写す（#1414）。踏切のシートはすべてここに載せる（tools/ci/test_render_order.py）
# 3×3 の格納庫（#1046）: 車庫のアイコンは、建物のシートの 8 升と組んだ 3×3 の全体（icons.py の hangar_tiles。建物のアイコンは車庫のシートを読まない）
# pak128 だけに描く物なので、ほかの大きさ（pak256 の描画）の回には足さない
if sheet_settings.SCALE == 1:
    _after(catalog.AIRPORT_HANGAR_BAY, catalog.AIRPORT_HANGAR)
# 斜めの誘導路の路肩の道（#1865）のアイコン: 誘導路・滑走路と隣の路肩を薄く敷く
for _n, (_kind, _) in catalog.AIRPORT_EDGE_SHOULDERS.items():
    _after(_n, catalog.AIRPORT_TAXIWAY, *(() if _kind in ("diag", "end") else catalog.AIRPORT_SHOULDERS if _kind in ("acute", "bare_acute", "short_acute") else
                                          (catalog.AIRPORT_RUNWAY, *(_s for _s, (_a, _) in catalog.AIRPORT_RW_SHOULDERS.items() if _a == "ew"))))
# 新交通の坑口（#1954）のアイコンは、中の地上の軌道のシートから作る。これも pak128 だけに描く
if sheet_settings.SCALE == 1:
    _after(catalog.GUIDEWAY_TUNNEL, catalog.GUIDEWAY_GROUND)
# 傷んだ路面と路肩の草（#1517）: 一般道路のシートを下地に塗る（アイコンも読む）。これも pak128 だけに描く
if sheet_settings.SCALE == 1:
    for _n in (*catalog.ROAD_WEARS, catalog.ANTISLIP):
        _after(_n, catalog.ROAD_WEAR_SOURCE)
# 草の生えた歩道（#1517）: 敷石の歩道のシートを下地に読む。これも pak128 だけに描く
if sheet_settings.SCALE == 1:
    for _n in catalog.SIDEWALK_WEEDS:
        _after(_n, catalog.SIDEWALK)
# 車庫: 戸口の奥の床に pak128 の src/ の way のシートを読む。ほかの大きさの回は src/ を書かないので待たない
if sheet_settings.SCALE == 1:
    for _d in (d for d in catalog.DEPOTS if d.name not in catalog.NOT_DISTRIBUTED):
        AFTER[_d.name] = (catalog.DEPOT_FLOOR_WAYS[_d.kind],)
# 建物の地面の舗装は、歩道 ami_sidewalk_tile の全つながりの升の画素を写す（#1597。sheetlib の tile_paving.py）
# 空港の付属の建物（#1692）と大型空港の中央棟（#1768）は道の側が歩道。待合と両側が駐機場の棟の地面はエプロンだけなので入れない。pak128 だけに描く
AIRPORT_PAVED = (*(n for n, kind in catalog.AIRPORT_TERMINALS.items() if kind not in sheet_rows.AIR_BUILDING_APRON_KINDS), catalog.AIRPORT_HALL) if sheet_settings.SCALE == 1 else ()
SIDEWALK_PAVED = (*catalog.VIADUCT_BUILDINGS, *catalog.DECK_ELEVATORS, *catalog.RAIL_STATION_BUILDINGS, *AIRPORT_PAVED)  # この一覧の物。検査は tests/test_building_paving.py
for _n in SIDEWALK_PAVED:
    _after(_n, catalog.sidewalk("tile"))
# ベンチを囲む大きな木（#2065）の広場の版: 敷石は歩道の升を写す（tile_paving.lay は通さず、影も bench_tree.py が付けるので SIDEWALK_PAVED には入れない）。pak128 だけに描く
if sheet_settings.SCALE == 1:
    for _n in (n for n, kind in catalog.BENCH_TREE_BUILDINGS.items() if kind == "plaza"):
        _after(_n, catalog.sidewalk("tile"))
for _n in (*catalog.TEMPLE_BUILDINGS, *catalog.BELFRY_BUILDINGS):  # 寺の本堂（#1716）と鐘楼（#1719）: 足元に白砂の玉砂利のシートを敷く
    _after(_n, catalog.sidewalk("gravel_white"))
