"""組み合わせと風景の見本の区画（REUSE）を、動いているゲームに敷く（#203。検証マップ ingame/checkmap.py も同じ区画を使う）。

使い方（アドオンのディレクトリで。MCP_CLIENT は ingame/mcp_client.sh が決める）:
    python -X utf8 ingame/catalog.py --port 47500 [--only marking,depot] [--side temperate|snow] [--list]
物を 1 つずつ見せる並びはここに書かない（checkmap.py が dat から自動で敷く。#1349）。ここに足すのは、標準の敷き方では見せられない組み合わせと風景だけ。
区画の割り付けは README.md の「カタログ」。温暖側は y=206 から下、降雪側は同じ配置を x+512（土台 flat_1024_left_3 の降雪側は、x≥512 の高さ 8 の台地。#696）。
"""
import argparse
import importlib.util
import os
import re
import subprocess
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # 版・種類の名前の表


def _load_names():
    """版・種類の名前の表（blender/catalog.py）。このファイルと名前が同じなので、別の名前で読み込む"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender", "catalog.py")
    spec = importlib.util.spec_from_file_location("ami_blender_catalog", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclass が自分のモジュールを引く
    spec.loader.exec_module(mod)
    return mod


names = _load_names()

SNOW_DX = 512
TEMPERATE_END = 508  # 温暖側の平らな範囲の端（x=508〜511 は降雪側の台地へ上がる坂）


# 既存の見本をそのまま流す区画: (名前, nut, x の原点, y の原点, 置き換え)。1 区画は 100×90 マスの枠（温暖側の x。降雪側は +512）
REUSE = [
    ("sidewalk", "sidewalk_sample.nut", 8, 206, {}),
    ("airport", "airport_sample.nut", 110, 920, {}),  # 空港の道（#689）。曲がり 4 向きの約 48×12 マス。y=920 の帯
    ("airport_apron", "airport_apron_sample.nut", 162, 920, {}),  # 空港のエプロン 2 種（#829）。約 24×12 マス（airport の東の空き。料金所の 212 の手前）
    ("airport_runway", "airport_runway_sample.nut", 290, 920, {}),  # 空港の滑走路と路肩 4 種（#830）。約 24×12 マス（料金所 212〜274 の東。y=920 の帯）
    ("airport_runway_end", "airport_runway_end_sample.nut", 330, 920, {}),  # 空港の滑走路の端の建物 2 種（#831）。約 52×13 マス（滑走路の 290〜314 の東。y=920 の帯）
    ("airport_large", "airport_large_sample.nut", 390, 920, {}),  # 大型の駐機場と 3×3 の格納庫（#1046）。16×16 の区画を 17 升おきに 4 つで 67×16 マス（滑走路の端の 330〜382 の東。y=920 の帯）
    ("embankment", "embankment_sample.nut", 110, 206, {}),
    ("pole", "pole_sample.nut", 220, 206, {}),  # 盛土の曲がりの区画（x=214 まで）を避ける（#1034）
    ("roadsign", "roadsign_sample.nut", 314, 206, {}),
    ("crosswalk_sign", "crosswalk_sign_sample.nut", 416, 206, {}),
    ("marking6", "marking6_sample.nut", 8, 300, {}),
    ("marking", "marking_sample.nut", 110, 300, {}),
    ("traffic_light", "traffic_light_sample.nut", 212, 300, {}),  # 道路の信号機（#824。ADR 0028）。約 47×30 マス（marking の東、yard の西）
    ("multilane_light", "multilane_light_sample.nut", 264, 300, {}),  # 4・6 車線向けの信号機（#1144）。34×29 マス（traffic_light の東、yard の西）
    ("yard", "yard_sample.nut", 314, 300, {}),
    ("platform", "platform_sample.nut", 310, 850, {}),  # プラットホーム（#691）。約 109×23 マス（平地・斜め・坂・列車）。road_pole（y=820〜845）の南、y=920 の帯の北
    ("tram_platform", "tram_platform_sample.nut", 8, 660, {}),  # 路面電車の低床ホーム（#1092）。約 92×19 マス
    ("station", "station_sample.nut", 110, 662, {}),  # 駅の上屋・駅舎・跨線橋（#1330。ADR 0038）。35×15 マス。tram_platform の東
    ("plaza", "plaza_sample.nut", 150, 662, {}),  # 歩道・広場の小物（#1456）。29×27 マス。station の東
    ("catenary_pole", "catenary_pole_sample.nut", 185, 662, {}),  # 壁の無い線路の柱つきの架線（#1499）。約 212×50 マス。plaza の東
    ("canal_scenic", "canal.nut", 416, 300, {}),
    ("depot", "depot.nut", 8, 390, {}),
    ("monorail", "monorail.nut", 110, 390, {}),
    ("suspended", "suspended_sample.nut", 212, 390, {}),
    ("left_turn_diag", "left_turn_diag_sample.nut", 314, 390, {}),  # 左折バイパス（#851）。約 98×18 マス（suspended の東、turntable の西）
    ("left_turn_diag6", "left_turn_diag6_sample.nut", 314, 412, {}),  # 6 車線の十字の左折バイパス（#1090）。91×43 マス（left_turn_diag の南。同じ枠の中）
    ("turntable", "turntable_sample.nut", 416, 390, {}),
    ("crossing", "crossing_sample.nut", 8, 480, {}),
    # 約 152×88 マスなので 2 区画ぶん（x 110〜310）を使う。踏切の見本は y=480 の列を x=191 まで使うので、y は 520（#392）
    ("maglev", "maglev.nut", 110, 520, {}),
    # y=720 の列（#398）
    ("canal_crossing", "canal_crossing.nut", 8, 720, {}),
    ("narrow", "narrow.nut", 110, 720, {}),
    ("tram_catenary", "tram_catenary.nut", 212, 720, {}),
    ("color_marking", "color_marking_sample.nut", 314, 720, {}),
    ("scenic", "scenic_sample.nut", 416, 720, {}),
    # 斜張橋に見せる way（#382）。地形を上げ下げして敷く。y=820 の帯
    ("stayed", "stayed.nut", 8, 820, {}),
    ("road_pole", "road_pole_sample.nut", 212, 820, {}),  # 道路の電柱（#662）。約 77×25 マス
    ("narrow_crossing", "narrow_crossing_sample.nut", 270, 480, {}),  # 狭軌の踏切（#663）。約 115×123 マス
    ("tollgate", "tollgate_sample.nut", 212, 920, {}),  # 料金所（#690。ADR 0026）。約 73×57 マス。y=920 の帯
    ("expwy_main", "expwy_main_sample.nut", 8, 920, {}),  # 本線の列だけの高速道路の分岐・合流（#795）。約 85×86 マス。y=920 の帯
    ("expwy_lane", "expwy_lane_sample.nut", 290, 945, {}),  # 枝が 1 車線の道路の分岐・合流（#1093）。約 85×41 マス。滑走路の見本の南
    # 6 車線の T 字路（#687）。名前の網羅には 1 向きで足りるので、4 向きの行は 1 行だけ敷く（約 67×19 マス）
    ("marking6t", "marking6t_sample.nut", 416, 820, {"ROT < 4": "ROT < 1"}),
    ("viaduct", "viaduct_sample.nut", 110, 820, {}),  # 高架下の建物（#1183。ADR 0036）。約 20×14 マス。stayed の東
    ("riverbed", "riverbed_sample.nut", 132, 820, {}),  # 河原の建物（#1332）。約 10×6 マス。viaduct の東
    ("parking", "parking_sample.nut", 146, 820, {}),  # 送迎の駐車場とタクシー待機場（#1457）。約 16×8 マス。riverbed の東
    ("greenery", "greenery_sample.nut", 166, 820, {}),  # 公園の植え込み（#1461）。約 10×18 マス。parking の東
    ("grove", "grove_sample.nut", 180, 820, {}),  # 公園の木立（#1462）。約 15×13 マス。greenery の東
    ("verge", "verge_sample.nut", 110, 936, {}),  # 車道の外の歩道の舗装（#1477）。約 25×78 マス。airport の南、expwy_main の東
]


# 区画の占有範囲が既定の FRAME と違う物。値は (幅, 高さ)、または L 字などのための矩形の並び [(dx, dy, 幅, 高さ), ...]
# （区画の原点からのずれ）。nut が実際に敷く範囲の外接矩形を書く。枠より小さい区画は隣との間に収めるために、
# 枠より大きい区画は重なりを見落とさないために書く。見るのはここに申告した矩形で、実際のタイルは見ない（#837）。
# 新しい区画は、既定の枠（100×90）に収まるなら書かなくてよい。収まらない・隣へ寄せるなら、nut を読んで実寸を書く
FRAME = (100, 90)
EXTENT = {
    "embankment": (105, 46),  # 曲がりの区画 C・N が x=104 まで（embankment_sample.nut。#1034）
    "pole": (68, 16),
    "airport": (48, 12),
    "airport_apron": (24, 12),
    "airport_runway": (24, 12),
    "airport_runway_end": (52, 13),
    "airport_large": (67, 16),
    "traffic_light": (47, 30),  # 道路の形ごとの 8 区画（A〜H）。x は 0〜44、y は 0〜25（ラベルは y=-3）
    "multilane_light": (34, 29),  # 4 車線（x=0〜13）と 6 車線（x=19〜33）の、十字（y=0〜14）と T 字（y=16〜28）
    "left_turn_diag": (98, 18),  # A・B・C の 3 つの十字（x を 40 ずつ。1 つは 18×18）
    "left_turn_diag6": (91, 43),  # 19×19 の区画を 24 おきに 4 列・2 行（2 行目は 3 区画）
    "tollgate": (73, 57),  # WGEW・WEEW は bx=60 から x=60〜72（tollgate_sample.nut の grp）。逆向き（#1500）の区画 R が y=56 まで
    "expwy_main": (85, 86),
    "expwy_lane": (85, 41),
    "road_pole": (77, 25),
    "tram_platform": (92, 19),  # S2 の東西の線路が x=90 まで（tram_platform_sample.nut）。y は -1〜17
    "station": (35, 15),  # B の南北の線路が x=29・駅舎 x=30、A の列車が x=25 まで（station_sample.nut）。y は 0〜14
    "plaza": (29, 27),  # デッキが x=28、南北の坂が y=26 まで（plaza_sample.nut）
    "catenary_pole": (212, 50),  # 片持ちが x=0〜84、木柱が x=86〜98、門型が x=100〜206 と右下の街（x=208〜）。y は 0〜49（catenary_pole_sample.nut）
    "platform": (109, 23),  # S2I の東西の線路が x=108 まで（platform_sample.nut の S1I・S2I）。y は 0〜22
    "stayed": (42, 16),  # 道路の南北の手前の列が x=41、道路の東西の手前の列が y=15 まで（stayed.nut）。書かないと既定の大きさで数えて、検証マップに物が入りきらない
    "viaduct": (20, 14),
    "riverbed": (10, 6),
    "parking": (17, 13),
    "greenery": (10, 18),
    "grove": (15, 13),
    "verge": (25, 78),
    "marking6t": (91, 19),  # TD〜TG の 4 列（x を 24 ずつ）
    "maglev": (152, 88),
    "narrow_crossing": (115, 123),
    # 踏切の見本は L 字: 東西の列（y=2 から。x=191 まで）と南北の列（x=4 から。y=12〜146）。maglev は L 字の内側（y=520 から）に置く
    "crossing": [(10, 0, 174, 5), (0, 2, 10, 1), (4, 12, 1, 135), (2, 22, 7, 125)],  # 東西の列、南北の列、その枝と名札（x=2〜8）。値は区画の原点からのずれ
    "suspended": (31, 112),  # W 区画の高架が y=111 まで
    # 車庫: 組 8 行は 9×91（POS・STUB から）。車両の列（y=99〜）は、南向きが x=3・35・67 の縦 9 マス、東向きが y=99 の横の列（x=19〜91）。
    # 踏切の南北の列（x=12）の 1 つ隣（x=11）まで来るが、同じタイルではない
    "depot": [(0, 0, 9, 91), (3, 99, 1, 9), (35, 99, 1, 9), (67, 99, 1, 9), (19, 99, 73, 1)],
}


def _rects(extent, name):
    v = extent.get(name, FRAME)
    return [v] if isinstance(v, tuple) else v


def reuse_overlaps(reuse=None, extent=None):
    """流用する見本（REUSE）の区画どうしが重ならないか。区画は (x, y) から EXTENT の矩形（無ければ FRAME）。
    降雪側（x + SNOW_DX）も並べて見る（温暖側の区画が 512 を越えて降雪側にかかる場合も拾う）。辺が接するだけなら重ならない"""
    reuse = REUSE if reuse is None else reuse
    extent = EXTENT if extent is None else extent
    names = [r[0] for r in reuse]
    out = [f"EXTENT に REUSE に無い名前がある: {n}" for n in extent if n not in names]
    out += [f"REUSE の名前が重複している: {n}" for n in sorted({n for n in names if names.count(n) > 1})]
    boxes = []  # (区画の通し番号, 表示名, x0, y0, x1, y1)
    for side, label in ((0, "温暖"), (SNOW_DX, "降雪")):
        for i, (name, _nut, x, y, _repl) in enumerate(reuse):
            for r in _rects(extent, name):
                dx, dy, w, h = r if len(r) == 4 else (0, 0, r[0], r[1])
                boxes.append(((side, i), f"{name}（{label}側 x={x + side}, y={y}）", x + side + dx, y + dy, x + side + dx + w, y + dy + h))
    seen = set()
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[0] != b[0] and a[2] < b[4] and b[2] < a[4] and a[3] < b[5] and b[3] < a[5] and (a[1], b[1]) not in seen:
                seen.add((a[1], b[1]))
                out.append(f"見本の区画が重なる: {a[1]} と {b[1]}")
    return out


def reuse_code(nut, ox, oy, snow, repl):
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), nut), encoding="utf-8").read()
    sx = SNOW_DX if snow else 0
    src = re.sub(r"^local ORIGINS = \[\[.*?\]\];", "local ORIGINS = [[%d, %d]];" % (ox + sx, oy), src, flags=re.M)
    # crossing_sample.nut の SNOW は「区画 M を敷かない原点の番号」（降雪側の 1 つ目 = 0 なら敷かない）
    src = re.sub(r"^local SNOW = \d+;", "local SNOW = %d;" % (0 if snow else 9), src, flags=re.M)
    src = re.sub(r"^local OX = \d+;", "local OX = %d;" % (ox + sx), src, flags=re.M)
    src = re.sub(r"^local OY = \d+;", "local OY = %d;" % oy, src, flags=re.M)
    for a, b in repl.items():
        src = src.replace(a, b)
    return compact(src)


def reuse_ok(out):
    """ok で始まるか、情報の行（[check]・[v]・[d]・start=）だけなら成功。ほかの行（name=[…]・no ship などの理由の行）や missing・error があれば失敗"""
    if '"error"' in out:
        return False
    body = out.split('"result":"', 1)[-1].rstrip('"}')
    if body.startswith("ok"):
        return True
    # "no vehicle tram" は、その年代に路面電車が無いだけ（depot.nut の車両の行は撮影用で、車庫は建っている。#1778）
    return all(not l or l == "no vehicle tram" or l.startswith(("[", "start=")) and "missing" not in l for l in body.split("\\n"))


def selected(name, only):
    """--only に当たる見本か。完全一致。末尾が * の指定は前方一致"""
    return not only or any(name.startswith(o[:-1]) if o.endswith("*") else name == o for o in only)


def unknown_only(only):
    """--only のうち、どの見本にも当たらない指定"""
    return [o for o in only if not any(selected(r[0], [o]) for r in REUSE)]


def load_client():
    p = os.environ.get("MCP_CLIENT")
    if not p:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip()
        repo = os.path.dirname(common)
        p = os.path.join(os.path.dirname(repo), "simutrans", ".agents", "skills", "simutrans-mcp-gui-debug", "scripts", "mcp_client.py")
    spec = importlib.util.spec_from_file_location("mcp_client", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_squirrel(m, port, code, timeout=300):
    sock = m.connect(["::1", "127.0.0.1"], port, 8.0)
    m.send(sock, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "catalog", "version": "1"}}})
    m.send(sock, {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "run_squirrel", "arguments": {"code": code, "player_nr": 0}}})
    resp = m.read_responses(sock, {1, 2}, timeout)
    sock.close()
    return m.content_text(resp[2])


def compact(code):
    return "\n".join(l.strip() for l in code.splitlines() if l.strip() and not l.strip().startswith("//"))


def self_test():
    errors = reuse_overlaps()
    # --only の当たり方（#1249）
    only_cases = [
        ("marking6", ["marking"], False),
        ("marking6", ["marking*"], True),
        ("crossing", ["marking", "cross*"], True),
        ("depot", [], True),
    ]
    for name, only, want in only_cases:
        if selected(name, only) != want:
            errors.append(f"--only の当たり方が合わない: {name} {only}")
    if unknown_only(["marking*", "depot"]) or unknown_only(["road"]) != ["road"]:
        errors.append("--only の知らない名前の見分けが合わない")
    # 検出の確かめ（#837。#829 は料金所と同じ原点だった）。合成の区画 a（0,0）に、もう 1 つ t を足して重なりを見る
    base = [("a", "a.nut", 0, 0, {})]

    def with_(x, y, t_extent=None):
        return reuse_overlaps(base + [("t", "t.nut", x, y, {})], {"a": (10, 10), "t": t_extent} if t_extent else {"a": (10, 10), "t": (10, 10)})

    cases = [
        ("同じ原点", with_(0, 0), True),
        ("一部だけ重なる", with_(5, 5), True),
        ("辺が接するだけ", with_(10, 0), False),
        ("遠い", with_(300, 300), False),
        ("降雪側だけで重なる（温暖側が 512 を越える）", with_(505, 0, (10, 10)), True),
        ("矩形の並びの穴は重ならない", with_(5, 5, [(0, 0, 5, 1), (0, 4, 5, 1)]), True),
        ("矩形の並びの隙間は重ならない", with_(5, 5, [(0, 5, 5, 1), (0, 6, 5, 1)]), False),
    ]
    for label, got, want in cases:
        if bool(got) != want:
            errors.append(f"区画の重なりの確かめが合わない: {label}（{got}）")
    # #1034: 盛土の見本は既定の枠より広い。電柱を盛土のすぐ右（x=212）に戻すと見つける
    old = [r if r[0] != "pole" else (r[0], r[1], 212, r[3], r[4]) for r in REUSE]
    if not reuse_overlaps(old):
        errors.append("盛土と電柱の区画の重なりを見つけない")
    if not reuse_overlaps(base + base, {"a": (10, 10)}):
        errors.append("REUSE の名前の重複を見つけない")
    if not reuse_overlaps(base, {"a": (10, 10), "nosuch": (1, 1)}):
        errors.append("EXTENT の未知の名前を見つけない")
    if errors:
        sys.exit("[catalog] self-test 失敗: " + " / ".join(errors))
    print("[catalog] self-test ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true", help="区画の重なりと --only の確かめ（check.sh）")
    ap.add_argument("--port", type=int, help="ゲームの MCP のポート（敷くときに要る）")
    ap.add_argument("--only", default="", help="見本の名前（カンマ区切り）。完全一致。末尾が * なら前方一致")
    ap.add_argument("--side", default="both", choices=["both", "temperate", "snow"])
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    if a.list:
        for name, _nut, x, y, _ in REUSE:
            print(f"{name}\tx={x}\ty={y}")
        return 0
    if a.port is None:
        ap.error("敷くには --port が要る")
    only = [s for s in a.only.split(",") if s]
    unknown = unknown_only(only)
    if unknown:
        ap.error("--only の名前がどの見本にも当たらない: " + ",".join(unknown) + "（--list の名前。前方一致は末尾に *）")
    m = load_client()
    fails = 0
    for name, nut, x, y, repl in REUSE:
        if not selected(name, only):
            continue
        for side in (["temperate", "snow"] if a.side == "both" else [a.side]):
            out = run_squirrel(m, a.port, reuse_code(nut, x, y, side == "snow", repl), 600)
            ok = reuse_ok(out)
            if not ok:
                fails += 1
            print(("[ok] " if ok else "[NG] ") + f"{side} {name} ({x},{y}) " + ("" if ok else out[:500]))
    print("failures:", fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
