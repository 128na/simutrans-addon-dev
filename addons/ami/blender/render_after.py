"""ほかの対象のシートを読む対象と、先に描く対象（#539）。tools/blender/render_parallel.py が読み、先の対象が終わってから始める。

render.py で、描くときに別の対象のシートを読む物を足したら、ここに足す。Blender は使わない。
"""
import catalog
import sheet_settings

AFTER = {}
# 踏切: 道路の直線のセルを写す。水路の踏切: 運河（道路の版は道路も）の直線のセルを写す
for _r in catalog.ROADS:
    AFTER[catalog.crossing_sheet(_r)] = (_r.way,)
for _r in catalog.CANAL_ROADS:
    AFTER[catalog.canal_crossing_sheet(_r)] = (catalog.CANAL, _r.way)
AFTER[catalog.CANAL_CROSSING_RAIL_SHEET] = (catalog.CANAL,)
# 車庫: 戸口の奥の床に pak128 の src/ の way のシートを読む。ほかの大きさの回は src/ を書かないので待たない
if sheet_settings.SCALE == 1:
    for _d in catalog.DEPOTS:
        AFTER[_d.name] = (catalog.DEPOT_FLOOR_WAYS[_d.kind],)
