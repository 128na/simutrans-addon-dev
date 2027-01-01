"""AMI の設定のうち、tools/blender の判定・比較の道具が読むもの（共通とアドオンの分け方は tools/README.md）。"""
import catalog

# ゲームのタイル一覧（seam_judge.py・slope_measure.py）で、このアドオンの道を見分ける名前の接頭辞
PREFIX = catalog.PREFIX

# 道の名前（dat の name）→ シート名（src/<シート名>.png）。絵を作った way だけ。
# 絵を作った way（線路・道路・路面軌道・モノレール・運河。dat と同じ並び）は catalog.BUILT_WAYS から引く（#242。別々に書いて懸垂式が抜けていた）
SHEETS = {_n: _n for _n in catalog.BUILT_WAYS}
SHEETS.update({catalog.pier_rail(_g, _o): catalog.pier_rail(_g, _o) for _o in (False, True) for _g in (False, True)})
SHEETS.update({_m: _m for _m in catalog.MARKINGS})  # 路面表示の way（#187）
SHEETS.update({_m: _m for _m in catalog.ROAD_WEARS})  # 傷んだ路面と路肩の草（#1517）
SHEETS[catalog.ANTISLIP] = catalog.ANTISLIP  # 急な坂の滑り止め舗装（#2105）
SHEETS[catalog.PIER_ROAD] = catalog.PIER_ROAD
SHEETS.update({_n: _n for _n in catalog.ELEV_PIERS})
SHEETS.update({_s: _s for _s in catalog.SIDEWALKS})
SHEETS[catalog.STONE_ALLEY] = catalog.STONE_ALLEY  # 石段の路地（#2099）
SHEETS[catalog.SNOW_FENCE] = catalog.SNOW_FENCE  # 防雪柵（#2174）
SHEETS[catalog.BALL_NET] = catalog.BALL_NET  # 防球ネット（#2256）
SHEETS.update({_s: _s for _s in catalog.SIGN_GATES})  # 楼門の標識（#1822）
SHEETS.update({_s: _s for _s in catalog.SIGN_TORII})  # 鳥居の標識（#1595）
SHEETS.update({_s: _s for _s in catalog.SIDEWALK_WEEDS})  # 草の生えた歩道（#1517）
SHEETS.update({_s: _s for _s in (*catalog.ONSEN_BRIDGES, *catalog.ONSEN_BRIDGE_ROADS)})  # 温泉街の橋（#1505。道路用は床の広い別の絵。#1564）
SHEETS[catalog.SUSPENSION_BRIDGE] = catalog.SUSPENSION_BRIDGE  # 歩行者の吊り橋（#1514）
SHEETS[catalog.SIDEWALK_STAIRS_BRIDGE] = catalog.SIDEWALK_STAIRS_BRIDGE  # 歩道橋（階段。#1596）
SHEETS.update(catalog.SIDEWALK_ROADS)  # 道路の属性の歩道（#1180）は元の歩道のシートを指す
SHEETS.update({_e: _e for _e in catalog.EMBANKMENTS})
SHEETS.update({_a: _a for _a in catalog.AIRPORTS})  # 空港の way（ADR 0025）
SHEETS.update({_a: _a for _a in catalog.AIRPORT_EDGE_SHOULDERS})  # 斜めの誘導路の路肩の道（#1865）
SHEETS.update({_b: _b for _b in catalog.AIRPORT_BUILDINGS})  # 滑走路の端の建物（#831）
SHEETS.update({_b: _b for _b in catalog.AIRPORT_LARGE_BUILDINGS})  # 大型の駐機場と 3×3 の格納庫（#1046）
SHEETS.update({_t: _t for _t in catalog.TOLLGATES})  # 料金所（ADR 0026）

# カーブに斜めの絵を使うシート。唯一の定義は catalog.py の DIAG_CURVE_WAYS（dat を書く ami_dat.py の DIAG_CURVES と同じ集まり。#227）
DIAG_CURVE_SHEETS = catalog.DIAG_CURVE_WAYS
