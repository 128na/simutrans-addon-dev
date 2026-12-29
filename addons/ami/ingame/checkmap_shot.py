"""検証マップ（ingame/checkmap.sh が作る保存データ）の、指定した物・区画を撮る（#1346）。起動と停止は ingame/checkmap_shot.sh。

撮る場所は検証マップの index.tsv（物の名前 → 升の原点）と、見本の区画の表（catalog.py の REUSE・EXTENT）から引くので、座標は手で書かない。

検証マップが 2 枚以上に分かれる版（index.tsv に map の列がある。#1573）は、地図ごとに起動し直して --map で撮る（checkmap_shot.sh がする）。

指定（PICK。何個でも。1 つも当たらない指定があれば止まる）:
  物の名前か区画の名前の glob … ami_rail_footbridge*、station、viaduct、airport*、platform、crossing
  index.tsv の区画の見出しの一部 … 踏切、空港、高架、駅 など（見出しは `--list` で出る。00 の「今の版で足した物・変えた物」は見出しで指定する）
  名前・見出しの番号（index.tsv の no。36-05 など）
出力は <out>/<指定した名前>_<季節>_<day|night>_<1x|2x>_<番号>.png と、撮った画面の一覧 shots.tsv（ファイル・中心のタイル）。
季節は summer（温暖側）と snow（降雪側。x+512）。昼夜はゲームを起動するときに決まるので、checkmap_shot.sh が起動し直す。
summer は「雪の無い側」のことで、地図の月は変えない。季節の絵は --month 1〜12 で、撮る前にその月まで早送りして撮る
（ingame/month_wait.py。ファイル名の末尾に _m04 が付く。撮っている間に月が変わったら失敗）。

    python -X utf8 ingame/checkmap_shot.py --index <index.tsv> --list
    python -X utf8 ingame/checkmap_shot.py --index <index.tsv> --port 47200 --out work/shots station viaduct
    python -X utf8 ingame/checkmap_shot.py --index <index.tsv> --plan --out work/shots station     … 撮る場所だけを出す
    python -X utf8 ingame/checkmap_shot.py --self-test
"""
import argparse
import csv
import fnmatch
import io
import math
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalog  # noqa: E402  REUSE・EXTENT（見本の区画）と MCP のクライアント
import month_wait  # noqa: E402  狙いの月まで早送り
import state_shot  # noqa: E402  つないだままの MCP（Session）と飛ぶ命令

# 1 画面（1280x800）に収める区画の一辺（タイル）。等倍はタイルの横幅 128px なので 10 四方、2 倍は 5 四方
CHUNK = {1: 10, 2: 5}
ZOOM = {1: 3, 2: 0}  # gui.set_zoom の番号（本体 display/simgraph16.cc の zoom_num・zoom_den。3 が等倍、0 が 2 倍）
SEASONS = {"summer": 0, "snow": catalog.SNOW_DX}


def read_index(path):
    with open(path, encoding="utf8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def item_rect(row):
    """index.tsv の 1 行の升の範囲 (x, y, 幅, 高さ)"""
    return int(row["x"]), int(row["y"]), int(row["w"]), int(row["h"])


def sample_rects(name):
    """見本の区画の範囲の矩形の並び（温暖側の座標）"""
    for n, _nut, x, y, _ in catalog.REUSE:
        if n == name:
            out = []
            for r in catalog._rects(catalog.EXTENT, n):
                dx, dy, w, h = r if len(r) == 4 else (0, 0, r[0], r[1])
                out.append((x + dx, y + dy, w, h))
            return out
    raise KeyError(name)


def resolve(pick, rows):
    """指定 1 つから [(札, [矩形], 地図の番号)]。当たらなければ空。見本の区画は 1 枚目の地図にある"""
    out = [(n, sample_rects(n), 1) for n, *_ in catalog.REUSE if fnmatch.fnmatchcase(n, pick)]
    items = [r for r in rows if fnmatch.fnmatchcase(r["name"], pick) or r["no"] == pick]
    main = [r for r in items if not r["main_no"]] or items  # 00 の区画の重なりは撮らない
    if not main:  # 見出しは「pak 種類」。pak の見出しに指定の語が入る（「…・踏切」「景観・空港」）ので、種類の一致を先に見る
        main = [r for r in rows if pick in (r["section"], r["section"].split(" ", 1)[-1])] or [r for r in rows if pick in r["section"]]
    seen = set()
    for r in main:
        label = f"{r['name']}_{r['no']}" if "-G" in r["no"] else r["name"]  # 組の升は物の単独の升と別に撮る
        spot = (tuple(item_rect(r)), int(r.get("map") or 1))
        if spot not in seen:  # 組の升は物ごとの行が同じ升
            seen.add(spot)
            out.append((label, [spot[0]], spot[1]))
    return out


def centers(rect, scale):
    """矩形を画面に収まる大きさに分けた、各画面の中心のタイル"""
    x, y, w, h = rect
    c = CHUNK[scale]
    nx, ny = max(1, math.ceil(w / c)), max(1, math.ceil(h / c))
    return [(x + min(w - 1, int((i + 0.5) * w / nx)), y + min(h - 1, int((j + 0.5) * h / ny))) for j in range(ny) for i in range(nx)]


def plan(picks, rows, seasons, scales, night, month=None):
    """[(ファイル名, x, y, zoom の番号, 地図の番号)]。当たらない指定があれば ValueError"""
    targets, seen, missing = [], set(), []
    for p in picks:
        found = resolve(p, rows)
        if not found:
            missing.append(p)
        for label, rects, no in found:
            if label not in seen:
                seen.add(label)
                targets.append((label, rects, no))
    if missing:
        raise ValueError(f"当たる物・区画が無い: {' '.join(missing)}（--list で一覧）")
    out = []
    for label, rects, no in targets:
        for season in seasons:
            for scale in scales:
                spots = [s for r in rects for s in centers(r, scale)]
                for k, (x, y) in enumerate(spots):
                    name = f"{re.sub(r'[^0-9A-Za-z_-]', '_', label)}_{season}_{'night' if night else 'day'}_{scale}x_{k:02d}{month_tag(month)}.png"
                    out.append((name, x + SEASONS[season], y, ZOOM[scale], no))
    return out


def month_tag(month):
    """ファイル名の末尾の月の札。月を指定しなければ無し"""
    return f"_m{month:02d}" if month else ""


def on_map(shots, no):
    """開いている地図の分だけ。no が無ければ全部"""
    return [s for s in shots if not no or s[4] == no]


def capture(shots, port, out, wait, month=None, month_timeout=900):
    s = state_shot.Session(catalog.load_client(), port)
    try:
        if month:
            month_wait.advance(s, month, month_timeout)
        for name, x, y, zoom, _ in shots:
            path = os.path.join(out, name)
            got = s.squirrel(state_shot.jump_code(x, y, zoom))
            if "error" in got.lower() or "failed" in got.lower():  # 飛べないまま撮ると、前の場所の画面がこの名前で残る
                raise SystemExit(f"[checkmap_shot] ({x},{y}) へ飛べない: {got[:300]}")
            time.sleep(wait)
            s.capture(path)  # 飛んだ直後の 1 回目は前の画面になることがあるので、撮り直す（ingame/crossing_sample.sh の shoot と同じ）
            time.sleep(wait)
            s.capture(path)
            print(f"[shot] {path} ({x},{y})", flush=True)
        if month:
            month_wait.check(s, month)
    finally:
        s.close()


def capture_test():
    """偽のゲームで capture を通す: 月の指定があるときだけ早送りし、撮った後に月が変わっていたら失敗する"""
    log = []

    class Fake:
        def __init__(self, m, port):
            pass

        def squirrel(self, code):
            return "now=1930:4" if code == month_wait.NOW else "1"  # 0 始まりの 4 = 5 月

        def capture(self, path):
            log.append("shot")

        def close(self):
            pass

    saved = state_shot.Session, catalog.load_client, month_wait.advance, sys.stdout
    state_shot.Session, catalog.load_client = Fake, lambda: None
    month_wait.advance = lambda s, month, timeout: log.append(f"advance{month}")
    sys.stdout = io.StringIO()
    try:
        got = []
        for month in (None, 5, 4):
            log.clear()
            try:
                capture([("a.png", 1, 1, 3, 1)], 0, ".", 0, month)
                got.append(("ok", list(log)))
            except SystemExit:
                got.append(("fail", list(log)))
    finally:
        state_shot.Session, catalog.load_client, month_wait.advance, sys.stdout = saved
    want = [("ok", ["shot", "shot"]), ("ok", ["advance5", "shot", "shot"]), ("fail", ["advance4", "shot", "shot"])]
    return [] if got == want else [f"capture の月の扱いが違う: {got}"]


def self_test():
    rows = [dict(section="踏切", no="36-01", main_no="", name="ami_crossing_a", x="8", y="127", w="8", h="4"),
            dict(section="線路 高架", no="02-01", main_no="", name="ami_rail_elev", x="20", y="36", w="12", h="5"),
            dict(section="今の版で足した物・変えた物", no="00-01", main_no="02-01", name="ami_rail_elev", x="8", y="8", w="12", h="5")]
    errors = capture_test()
    if [r for _, r, _ in resolve("ami_rail_elev", rows)] != [[(20, 36, 12, 5)]]:
        errors.append("名前の指定が本体の区画を引かない")
    if resolve("踏切", rows)[0][0] != "ami_crossing_a":
        errors.append("区画の見出しで引けない")
    if [n for n, *_ in resolve("viaduct", rows)] != ["viaduct"]:
        errors.append("見本の区画を引けない")
    group = rows + [dict(section="線路 線路・道", no="01-G01", main_no="", name=n, x="40", y="8", w="10", h="10") for n in ("ami_rail_elev", "b")]
    if [l for l, *_ in resolve("ami_rail_elev", group)] != ["ami_rail_elev", "ami_rail_elev_01-G01"] or len(resolve("01-G01", group)) != 1:
        errors.append("組の升を撮れない・同じ升を何枚も撮る")
    pages = [dict(section=f"壁・踏切 {o}", no=f"0{n}-01", main_no="", name=f"x{n}", x="8", y=str(8 + 20 * n), w="4", h="4") for n, o in enumerate(("踏切", "壁"))]
    if [l for l, *_ in resolve("踏切", pages)] != ["x0"]:
        errors.append("種類の見出しの指定が pak の見出しに当たる")
    got = plan(["ami_crossing_a"], rows, ["summer", "snow"], [1, 2], False)
    if len(got) != 2 * (1 + 2) or got[0][1:] != (12, 129, 3, 1) or got[1][1:] != (10, 129, 0, 1):
        errors.append(f"撮る場所が違う: {got[:3]}")
    if not any(x == 12 + catalog.SNOW_DX for _, x, *_ in got):
        errors.append("降雪側の x がずれていない")
    split = rows + [dict(section="駅", no="40-01", main_no="", name="ami_station_b", x="8", y="8", w="8", h="4", map="2")]
    got = plan(["ami_station_b", "viaduct", "ami_crossing_a"], split, ["summer"], [1], False)
    if sorted({n for *_, n in got}) != [1, 2] or {n for name, *_, n in got if name.startswith("ami_station_b")} != {2}:
        errors.append("2 枚目の地図の物の地図の番号が違う")
    if {n for name, *_, n in got if name.startswith("viaduct")} != {1}:
        errors.append("見本の区画が 1 枚目の地図でない")
    if {s[4] for s in on_map(got, 2)} != {2} or len(on_map(got, None)) != len(got):
        errors.append("開いている地図の分に絞れない")
    names = [s[0] for s in plan(["viaduct"], rows, ["summer"], [1], False, 4)]
    if names != [s[0].replace(".png", "_m04.png") for s in plan(["viaduct"], rows, ["summer"], [1], False)]:
        errors.append("月の札が末尾に付かない")
    if len(centers((0, 0, 35, 15), 1)) != 8:
        errors.append("区画の分け方が違う")
    try:
        plan(["nosuch"], rows, ["summer"], [1], False)
        errors.append("当たらない指定で止まらない")
    except ValueError:
        pass
    if errors:
        sys.exit("[checkmap_shot] self-test 失敗: " + " / ".join(errors))
    print("[checkmap_shot] self-test ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pick", nargs="*")
    ap.add_argument("--index", help="検証マップの index.tsv")
    ap.add_argument("--port", type=int)
    ap.add_argument("--out")
    ap.add_argument("--seasons", default="summer snow")
    ap.add_argument("--zooms", default="1", help="1（等倍）と 2（2 倍）を空白区切りで")
    ap.add_argument("--night", action="store_true", help="ファイル名の昼夜の札（明るさはゲームの起動で決まる）")
    ap.add_argument("--wait", type=float, default=0.3)
    ap.add_argument("--month", type=month_wait.parse_month, help="撮る前にこの月（1〜12）まで早送りする。無ければ月は進めない")
    ap.add_argument("--month-timeout", type=float, default=900)
    ap.add_argument("--map", type=int, help="開いている地図の番号。その地図の分だけを撮る（2 枚以上に当たる指定では要る）")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    if not a.index:
        ap.error("--index が要る")
    rows = read_index(a.index)
    if a.list:
        print("見本の区画: " + " ".join(n for n, *_ in catalog.REUSE))
        print("区画の見出し: " + "、".join(dict.fromkeys(r["section"] for r in rows)))
        print("物: " + " ".join(dict.fromkeys(r["name"] for r in rows)))
        return 0
    if not a.pick or not a.out or (not a.plan and a.port is None):
        ap.error("PICK と --out と、--plan か --port が要る")
    seasons, scales = a.seasons.split(), [int(z) for z in a.zooms.split()]
    if set(seasons) - set(SEASONS) or set(scales) - set(ZOOM):
        ap.error(f"--seasons は {' '.join(SEASONS)}、--zooms は 1 2")
    try:
        shots = plan(a.pick, rows, seasons, scales, a.night, a.month)
    except ValueError as e:
        sys.exit(f"[checkmap_shot] {e}")
    shots = on_map(shots, a.map)
    maps = sorted({s[4] for s in shots})
    if not a.plan and not a.map and len(maps) > 1:
        sys.exit("[checkmap_shot] 2 枚以上の地図に当たる指定。--map で 1 枚ずつ撮る（ingame/checkmap_shot.sh）")
    print(f"[checkmap_shot] {len(shots)} 枚", flush=True)
    print(f"[checkmap_shot] 地図 {' '.join(map(str, maps))}", flush=True)
    os.makedirs(a.out, exist_ok=True)
    suffix = (f"_map{a.map}" if a.map and a.map > 1 else "") + month_tag(a.month)
    with open(os.path.join(a.out, f"shots_{'night' if a.night else 'day'}{suffix}.tsv"), "w", encoding="utf8", newline="\n") as f:
        f.write("file\tx\ty\tzoom\n" + "".join(f"{n}\t{x}\t{y}\t{z}\n" for n, x, y, z, _ in shots))
    if not a.plan:
        capture(shots, a.port, a.out, a.wait, a.month, a.month_timeout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
