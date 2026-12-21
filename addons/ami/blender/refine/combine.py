"""精細化のラウンドで、観点 × 案をまとめて描く・選んだ組を描く（#886）。Blender を使わない Python で流す。

アドオンのディレクトリ（addons/ami）で:

    python -X utf8 blender/refine/combine.py <系統>                     # 観点 × 案を全部描いて、選ぶ画面を作る
    python -X utf8 blender/refine/combine.py <系統> "joint=2,snow=1"    # 選んだ組（pick_sheet.py の答え）を描き、pak を作る

LEAVES の形は leaves.py の冒頭。描いた案は work/rounds/<系統>/round<鍵>/src/、選ぶ画面は work/rounds/<系統>/pick<n>/
（<観点>_<案>.png〔土台は <観点>_0.png〕・pick.json・pick.html・logs/）。描くと記録の下書き（docs/records/。report.py）を作り、
組を描くと観点ごとの比べ画像 compare_<観点>.png（土台・単独の版・組んだ版。雪は _snow）を同じ場所に作る（#950）。途中で落ちたら同じコマンドを流し直す（描き終えた
対象は飛ばす。描くコード〔blender/ の .py〕を直してから流すと、全部の案を描き直す）。--no-draw は描かずに、今の設定で描き終えた
絵から選ぶ画面（選んだ組なら pak）を作り直す（おすすめ・cells の書き換えなど）。
選んだ組は SHEET_PAK_SIZE=256 でも描ける（round<n>/src256/。pak は 128 だけ）。
"""
import argparse
import ast
import fnmatch
import glob
import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(_HERE))
TOOLS = os.path.join(ROOT, "..", "..", "tools")
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(TOOLS, "blender"))

import leaves as L  # noqa: E402
import render_done  # noqa: E402
import report  # noqa: E402
import render_slots  # noqa: E402
import sheet_settings  # noqa: E402

BACKGROUND = {"temperate": "#5b7f3a", "snow": "#e4e8ee"}
SEASON_LABEL = {"temperate": "温暖", "snow": "雪"}
TRANSPARENT = "#e7ffff"


def viewpoint_targets(leaves, family_targets):
    """{観点: 描く対象}。glob に当たる対象が 0 の観点は止める。"""
    out = {}
    for vid, leaf in leaves.items():
        pats = leaf.get("targets")
        hit = [t for t in family_targets if pats is None or any(fnmatch.fnmatchcase(t, p) for p in pats)]
        if not hit:
            raise L.LeavesError(f"観点 {vid} の targets に当たる対象が無い: {pats}")
        out[vid] = hit
    return out


def _cell(sheet_dir, sheet, row, col, cell):
    """1 セルを切り出す。"""
    from PIL import Image
    path = os.path.join(sheet_dir(sheet), sheet + ".png")
    if not os.path.isfile(path):
        raise L.LeavesError(f"cells のシートが無い（その案の targets が描いていない）: {path}")
    with Image.open(path) as im:
        box = (col * cell, row * cell, (col + 1) * cell, (row + 1) * cell)
        if row < 0 or col < 0 or box[2] > im.width or box[3] > im.height:
            raise L.LeavesError(f"cells の ({row}, {col}) がシート {sheet}（{im.width}x{im.height}）の外")
        return im.convert("RGBA").crop(box)


def _is_empty(im):
    return all(a == 0 or (r, g, b) == (0xE7, 0xFF, 0xFF) for _, (r, g, b, a) in im.getcolors(im.width * im.height))


def _stack(sheet_dir, layers, cell, strict):
    """層を下から順に重ねた絵。大きさは、置く位置（dx, dy）の全部が入る大きさ（案が違っても同じ）。"""
    from PIL import Image, ImageChops
    placed = [[(*c[:3], *(c[3:] or (0, 0))) for c in layer] for layer in layers]
    xs = [c[3] for layer in placed for c in layer]
    ys = [c[4] for layer in placed for c in layer]
    out = Image.new("RGBA", (max(xs) - min(xs) + cell, max(ys) - min(ys) + cell))
    for layer in placed:
        for sheet, row, col, dx, dy in layer:
            tile = _cell(sheet_dir, sheet, row, col, cell)
            if strict and _is_empty(tile):
                raise L.LeavesError(f"cells の ({sheet}, {row}, {col}) は空のセル")
            r, g, b = ImageChops.difference(tile.convert("RGB"), Image.new("RGB", tile.size, (0xE7, 0xFF, 0xFF))).split()
            opaque = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 0 if v == 0 else 255)
            tile.putalpha(ImageChops.darker(tile.getchannel("A"), opaque))   # 透過色は下の層を透かす
            out.alpha_composite(tile, (dx - min(xs), dy - min(ys)))
    if _is_empty(out):
        raise L.LeavesError(f"cells の stack が全部空: {layers}")
    return out


def cell_tiles(sheet_dir, group, cell, stack_dir=None, strict=True):
    """cells の 1 つの季節（セルか重ねる組の一覧）を、1 つずつの絵の一覧にする（cell_strip の元）。"""
    tiles = []
    for item in group:
        if isinstance(item, dict):
            tiles.append(_stack(stack_dir or sheet_dir, item["stack"], cell, strict))
            continue
        sheet, row, col = item
        tile = _cell(sheet_dir, sheet, row, col, cell)
        if _is_empty(tile):
            raise L.LeavesError(f"cells の ({sheet}, {row}, {col}) は空のセル")
        tiles.append(tile)
    return tiles


def cell_strip(sheet_dir, group, cell, stack_dir=None, strict=True):
    """cells の 1 つの季節（セルか重ねる組の一覧）を切り出して、横に並べる。

    stack_dir は重ねる組のシートの置き場（省くと sheet_dir）。strict=False は、重ねる組の中の空のセルを通す
    （案が手前の絵を無くすなど）。組の全部が空なら、どちらでも止める。
    """
    from PIL import Image
    tiles = cell_tiles(sheet_dir, group, cell, stack_dir, strict)
    strip = Image.new("RGBA", (sum(t.width for t in tiles), max(t.height for t in tiles)))
    x = 0
    for tile in tiles:
        strip.paste(tile, (x, 0))
        x += tile.width
    return strip


def _stack_dir(drawn_dir, base_dir, targets):
    """重ねる組のシートの置き場: 案が描く対象（targets）は案の置き場、ほか（下に敷く way など）は土台。"""
    return lambda s: drawn_dir if targets is None or s in targets else base_dir


def case_stats(leaves, targets, base_dir, case_dir, cell):
    """{(観点, 案): {"outline": (セル, 画素) か None, "snow": [(夏の変化画素, 雪の変化画素), …] か None}}（#1077）。

    outline: その観点が描いた対象（targets[観点]）のシート全体で、土台と不透明な画素の形が違うセル・画素。
    snow: cells に夏と雪の両方がある観点で、向きごと（cells の並び順）に、土台との変化画素数。雪で消える細部は、
    夏の数に対して雪の数が少ない所に出る。案が描かれていなければ（case_dir が None）その案は入れない。
    """
    out = {}
    for vid, leaf in leaves.items():
        groups = L.cells(leaf)
        for cid in leaf["cases"]:
            folder = case_dir(vid, cid)
            if folder is None:
                continue
            try:
                out[(vid, cid)] = _case_stat(leaf, groups, vid, cid, folder, targets, base_dir, cell)
            except L.LeavesError as e:   # 数字は補助。空のセルなどで止めない（描く道具は build_pick が止める）
                print(f"[combine] 注意: {vid} の案 {cid} の外形の差・雪の数字を出せない: {e}")
    return out


def _case_stat(leaf, groups, vid, cid, folder, targets, base_dir, cell):
    """case_stats の 1 案分"""
    from PIL import Image
    cells = pixels = 0
    seen = False
    for name in targets[vid]:
        base_png, case_png = os.path.join(base_dir, name + ".png"), os.path.join(folder, name + ".png")
        if not (os.path.isfile(base_png) and os.path.isfile(case_png)):
            continue
        with Image.open(base_png) as b, Image.open(case_png) as c:
            n_cells, n_pixels = report.outline_diff(b, c, cell)
        cells, pixels, seen = cells + n_cells, pixels + n_pixels, True
    snow = None
    if "temperate" in groups and "snow" in groups and len(groups["temperate"]) == len(groups["snow"]):
        under = _stack_dir(folder, base_dir, targets[vid])
        pair = {}
        for season in ("temperate", "snow"):
            base_tiles = cell_tiles(lambda s: base_dir, groups[season], cell, None, strict=False)
            case_tiles = cell_tiles(lambda s: folder, groups[season], cell, under, strict=False)
            pair[season] = [report.changed_pixels(b, c) for b, c in zip(base_tiles, case_tiles)]
        snow = list(zip(pair["temperate"], pair["snow"]))
    return {"outline": (cells, pixels) if seen else None, "snow": snow}


def save_stats(pick_dir, stats):
    """案ごとの数字を pick<ROUND>/stats.json に残す（組を描く回・256 の回が記録を書き直しても、案を描いた回の数字を消さない）"""
    os.makedirs(pick_dir, exist_ok=True)
    data = {f"{v}|{c}": st for (v, c), st in stats.items()}
    _write(os.path.join(pick_dir, "stats.json"), json.dumps(data, ensure_ascii=False, indent=1))


def load_stats(pick_dir):
    text = _read(os.path.join(pick_dir, "stats.json"))
    if not text:
        return {}
    return {tuple(k.split("|", 1)): v for k, v in json.loads(text).items()}


def _stats_label(st):
    """選ぶ画面の案の名前に付ける、外形の差と雪の数字（無ければ空）"""
    if not st:
        return ""
    return f"［外形差 {report.outline_text(st)}｜雪/夏 {report.snow_text(st)}］"


def build_pick(leaves, out, base_dir, case_dir, title, cell, targets=None, stats=None):
    """選ぶ画面の画像と pick.json を out に作る。base_dir は土台のシート、case_dir(観点, 案) は案のシートの置き場、
    targets は {観点: 描いた対象}。"""
    os.makedirs(out, exist_ok=True)
    seasons = [s for s in L.SEASONS if any(s in L.cells(leaf) for leaf in leaves.values())]
    aspects, same = [], []
    for vid, leaf in leaves.items():
        groups = L.cells(leaf)
        images, pixels = {}, {}
        for cid in ("0", *leaf["cases"]):
            images[cid] = {}
            for season, group in groups.items():
                find = (lambda s: base_dir) if cid == "0" else (lambda s, c=cid: case_dir(vid, c))
                under = None if cid == "0" else _stack_dir(case_dir(vid, cid), base_dir, targets and targets[vid])
                strip = cell_strip(find, group, cell, under, strict=False)
                name = f"{vid}_{cid}.png" if season == "temperate" else f"{vid}_{cid}_{season}.png"
                strip.save(os.path.join(out, name))
                images[cid][season] = name
                pixels.setdefault(cid, []).append(strip.tobytes())
        same += [f"{vid} の案 {c}" for c in leaf["cases"] if pixels[c] == pixels["0"]]
        aspect = {"id": vid, "label": leaf["label"], "note": leaf.get("note", ""), "why": leaf.get("why", ""),
                  "base": images["0"],
                  "options": [{"id": c, "label": case[0] + _stats_label((stats or {}).get((vid, c))), "images": images[c]}
                              for c, case in leaf["cases"].items()]}
        if "recommend" in leaf:
            aspect["recommend"] = leaf["recommend"]
        if seasons == ["temperate"]:
            aspect["base"] = images["0"]["temperate"]
            for o in aspect["options"]:
                o["images"] = o["images"]["temperate"]
        aspects.append(aspect)
    data = {"title": title, "scale": 2, "transparent": TRANSPARENT, "background": BACKGROUND["temperate"], "aspects": aspects}
    if seasons != ["temperate"]:
        data["axes"] = [{"id": "season", "label": "気候",
                         "values": [{"id": s, "label": SEASON_LABEL[s], "background": BACKGROUND[s]} for s in seasons]}]
    path = os.path.join(out, "pick.json")
    with open(path, "w", encoding="utf8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    for what in same:
        print(f"[combine] 注意: 選ぶ画面のセルが土台と同じ絵: {what}（cells か案を見直す）")
    return path


def _spec(cfg, targets):
    return repr((sorted(cfg.items()), list(targets)))


def _read(path):
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf8") as f:
        return f.read()


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(text)


def prepare_round(folder, suffix, cfg, targets):
    """描く前の支度。版の置き場の絵が今と違う設定・対象で描いた物なら消す（前の絵が混ざらないようにする）。
    「描けた」印は消し、描き終えたら mark_drawn で付け直す"""
    spec = _spec(cfg, targets)
    if _read(os.path.join(folder, f"spec{suffix}.txt")) != spec:
        shutil.rmtree(os.path.join(folder, "src" + suffix), ignore_errors=True)
    done = os.path.join(folder, f"drawn{suffix}.txt")
    if os.path.exists(done):
        os.remove(done)
    _write(os.path.join(folder, f"spec{suffix}.txt"), spec)


def _values_of_leaves(body):
    """LEAVES と、LEAVES だけが使う定数（cells の組など）の代入文。"""
    assigns = {n.targets[0].id: n for n in body
               if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}

    def used(nodes):
        seen, todo = set(), list(nodes)
        while todo:
            for x in ast.walk(todo.pop()):
                if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id in assigns and x.id not in seen:
                    seen.add(x.id)
                    todo.append(assigns[x.id])
        return seen

    leaves = assigns.get("LEAVES")
    if leaves is None:
        return []
    others = used(n for n in body if n not in assigns.values())
    return [assigns[name] for name in {"LEAVES"} | (used([leaves]) - others)]


def code_print(module_path, suffix):
    """描くコードの指紋。直した後の絵と直す前の絵を取り違えないようにする。

    render_done が済みの印に入れるファイル（render.py・sheetlib・src の dat など）と、系統のモジュール（apply・定数・import）。
    モジュールの LEAVES（と LEAVES だけが使う定数）と説明の文字列は入れない。LEAVES の差分は _spec で比べるので、
    おすすめ・cells を書き換えても --no-draw で作り直せる。
    """
    skip = os.path.normcase(os.path.abspath(_HERE))
    h = hashlib.sha256()
    tools = os.path.join(TOOLS, "blender")
    for path in render_done.input_files(ROOT, os.path.join("blender", "refine", "round.py"), tools, suffix):
        folder, name = os.path.split(os.path.normcase(path))
        if folder == skip and name != "round.py":
            continue
        h.update(f"{os.path.relpath(path, ROOT)}\0{render_done.file_sha(path)}\0".encode())
    with open(module_path, encoding="utf8") as f:
        tree = ast.parse(f.read())
    values = _values_of_leaves(tree.body)
    for node in tree.body:
        docstring = isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        if node not in values and not docstring:
            h.update(ast.dump(node).encode())
    return h.hexdigest()


def mark_drawn(folder, suffix, cfg, targets, code):
    _write(os.path.join(folder, f"drawn{suffix}.txt"), _spec(cfg, targets) + "\n" + code)


def is_drawn(folder, suffix, cfg, targets, code):
    """今の設定・対象・描くコードで、最後まで描けた絵があるか"""
    return _read(os.path.join(folder, f"drawn{suffix}.txt")) == _spec(cfg, targets) + "\n" + code


def require_drawn(folder, suffix, cfg, targets, code):
    if not is_drawn(folder, suffix, cfg, targets, code):
        raise L.LeavesError(f"--no-draw だが、今の設定とコードで描き終えた絵が無い（--no-draw を外して描く）: {folder}")


def base_commit():
    """土台のコミット（描くコードに未コミットの変更があれば、そう書く）。"""
    def git(*args):
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, timeout=60)
        return r.stdout.decode("utf8", errors="replace").strip() if r.returncode == 0 else ""
    head = git("rev-parse", "--short=9", "HEAD")
    if not head:
        return "（git で読めない）"
    dirty = git("status", "--porcelain", "--", "blender", "../../tools/blender", "src")
    return f"`{head}`" + ("（描くコードか src/ に未コミットの変更あり）" if dirty else "")


def add_time(pick_dir, line):
    """描いた所要を控える（記録の下書きに並べる）。"""
    with open(os.path.join(pick_dir, "times.txt"), "a", encoding="utf8") as f:
        f.write(line + "\n")


def is_committed(path):
    r = subprocess.run(["git", "log", "-1", "--format=%h", "--", os.path.abspath(path)], cwd=ROOT, capture_output=True, timeout=60)
    return r.returncode == 0 and bool(r.stdout.strip())


def update_record(family, n, leaves, targets, picks, pick_dir, stats=None):
    today = time.strftime("%Y-%m-%d")
    path = report.record_path(os.path.join(ROOT, "..", "..", "docs", "records"), family, n, today)
    if os.path.isfile(path) and is_committed(path):   # 記録は作った後は変えない（docs/README.md）
        print(f"[combine] 記録はコミット済みなので書き直さない: {os.path.normpath(path)}（次のラウンドなら ROUND を上げる）")
        return
    times = (_read(os.path.join(pick_dir, "times.txt")) or "").splitlines()
    now = base_commit()
    base = _read(os.path.join(pick_dir, "base.txt")) or now   # 案を描いた時の土台
    if base != now:
        base += f"（記録を書いた時は {now}）"
    block = report.auto_block(family, n, leaves, targets, picks, base, times, stats)
    done, notes = report.write_record(path, family, n, leaves, block, today)
    print(f"[combine] 記録の下書きを{done}: {os.path.normpath(path)}")
    for note in notes:
        print(f"[combine] 注意: {note}")


def build_compare(leaves, picked, out, base_dir, case_dir, combined_dir, cell, scale, targets=None):
    """選んだ観点ごとに、土台・選んだ案の単独の版・組んだ版を並べた絵を out に作る。

    case_dir(観点, 案) は、単独の版が今の設定で描けていなければ None。そのときは欄を空けて知らせる。
    """
    paths = []
    for vid, cid in picked.items():
        single = case_dir(vid, cid)
        if single is None:
            print(f"[combine] 注意: 案 {vid}={cid} の単独の版が描かれていない（か、描いた後に設定・コードが変わった）ので、比べ画像の欄が空く（組を渡さずに流して描く）")
        under = _stack_dir(single, base_dir, targets and targets[vid])
        combined = lambda s: combined_dir if os.path.isfile(os.path.join(combined_dir, s + ".png")) else base_dir  # noqa: E731
        for season, group in L.cells(leaves[vid]).items():
            panels = [("BASE", cell_strip(lambda s: base_dir, group, cell, strict=False)),
                      (f"{vid}={cid} ONLY" if single else f"{vid}={cid} NOT DRAWN",
                       cell_strip(lambda s: single, group, cell, under, strict=False) if single else None),
                      ("COMBINED", cell_strip(combined, group, cell, strict=False))]
            os.makedirs(out, exist_ok=True)
            path = os.path.join(out, f"compare_{vid}" + ("" if season == "temperate" else f"_{season}") + ".png")
            report.compare_image(panels, BACKGROUND[season], scale).save(path)
            print(f"[combine] 比べ画像: {path}")
            paths.append(path)
    return paths


def render_cases(jobs, log_dir):
    """jobs = [(鍵, 対象, 環境)] を、render_parallel.py を並べて描く。Blender の数は共有の描画の枠が抑える。失敗した鍵を返す。"""
    render_slots.kill_children_with_parent()   # この道具を止めたら、下の回も止まる
    os.makedirs(log_dir, exist_ok=True)
    queue, running, failed = list(jobs), {}, []
    start = time.time()
    while queue or running:
        while queue and len(running) < sheet_settings.JOBS:
            key, targets, env = queue.pop(0)
            log = open(os.path.join(log_dir, f"{key}.log"), "w", encoding="utf8")
            cmd = [sys.executable, "-X", "utf8", os.path.join(TOOLS, "blender", "render_parallel.py"),
                   "--entry", os.path.join("blender", "refine", "round.py"), "--skip-existing", *targets]
            p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            running[key] = (p, log, time.time(), len(targets))
        time.sleep(1)
        for key, (p, log, begun, count) in list(running.items()):
            if p.poll() is None:
                continue
            log.close()
            if p.returncode != 0:
                failed.append(key)
            print(f"[combine] {key}: {'ok' if p.returncode == 0 else 'FAILED'}（{count} 対象、{time.time() - begun:.0f}s）", flush=True)
            del running[key]
    print(f"[combine] 描画の合計 {time.time() - start:.0f}s（{len(jobs)} 版）")
    if failed:
        print(f"[combine] 失敗: {' '.join(failed)}。ログは {log_dir}。直して同じコマンドを流し直す（描き終えた対象は飛ばす）")
    return failed


def main(argv=None):
    ap = argparse.ArgumentParser(prog="combine.py", allow_abbrev=False, description="観点 × 案と、選んだ組を描く（#886）")
    ap.add_argument("family", help="系統（round.py の FAMILIES）")
    ap.add_argument("picks", nargs="?", help='選んだ組（pick_sheet.py の答え。例 "joint=2,snow=1"）。省くと観点 × 案を全部描く')
    ap.add_argument("--scale", type=int, default=4, help="比べ画像の拡大（整数倍。既定 4）")
    ap.add_argument("--no-draw", action="store_true", help="描かない（描いてある絵から、選ぶ画面か pak を作り直す）")
    args = ap.parse_args(argv)
    if args.scale < 1:
        ap.error("--scale は 1 以上の整数")
    if sheet_settings.LAYOUT or sheet_settings.ONLY:
        ap.error("SHEET_LAYOUT・SHEET_ONLY は外して流す")
    if args.picks is None and sheet_settings.SUFFIX:
        ap.error("観点 × 案と選ぶ画面は 128 だけ（SHEET_PAK_SIZE を外す）")

    os.environ["AMI_FAMILY"] = args.family   # round.py は読み込み時に系統を読む
    import round as ami_round  # noqa: E402  組み込みの round でなく、隣の round.py
    module = ami_round.FAMILIES[args.family]["module"]
    if module is None:
        ap.error(f"系統 {args.family} は描き分けのモジュールを持たない（round.py の冒頭）")
    mod = importlib.import_module(module)
    leaves = getattr(mod, "LEAVES", None)
    try:
        if not leaves:
            raise L.LeavesError(f"{module}.py に LEAVES が無い（鍵を持たない系統。次のラウンドは round_<系統>.py を足し、round.py の FAMILIES の module を書き換える）")
        picks = None if args.picks is None else L.picks_text(L.parse_picks(args.picks, leaves), leaves)
        L.settings(mod, picks)   # 鍵の重なり・合成の衝突を、描く前に止める
        names = [os.path.basename(p)[:-4] for p in sorted(glob.glob(os.path.join(ROOT, "src", "*.png")))]
        targets = viewpoint_targets(leaves, ami_round.family_targets(names))
        env = dict(os.environ, PYTHONUTF8="1")
        env.pop("AMI_PICKS", None)
        env.pop("AMI_ROUND", None)
        n = mod.ROUND
        pick_dir = os.path.join(ROOT, "work", "rounds", args.family, f"pick{n}")
        cell = 2 * sheet_settings.PAK_SIZE
        src = os.path.join(ROOT, "src" + sheet_settings.SUFFIX)
        for leaf in leaves.values():   # cells の書き間違いは、描く前に土台の絵で止める
            for group in L.cells(leaf).values():
                if not sheet_settings.SUFFIX:   # 256 の土台（src256/）は、描いてない手元がある
                    cell_strip(lambda s: src, group, cell)
        # 同じ系統・同じ ROUND の回は 1 つずつ（置き場の絵を消して描き直すので）。印は回が終わるまで持つ
        lock = render_slots.SlotPool(os.path.join(pick_dir, "lock"), 1).try_acquire()
        if lock is None:
            raise L.LeavesError(f"{args.family} のラウンド {n} を、ほかの combine.py が描いている（終わるのを待つ）")
        table, _ = L.settings(mod, picks)
        code = code_print(mod.__file__, sheet_settings.SUFFIX)
        def case_src(v, c):   # 描いてある案のシートの置き場（描いていなければ None）
            key = L.case_key(n, v, c)
            folder = ami_round.round_dir(key)
            return os.path.join(folder, "src") if is_drawn(folder, "", table[key], targets[v], code) else None

        if picks is None:
            jobs = [(L.case_key(n, v, c), targets[v], dict(env, AMI_ROUND=L.case_key(n, v, c)))
                    for v in leaves for c in leaves[v]["cases"]]
            for key, names, _env in jobs:
                if args.no_draw:
                    require_drawn(ami_round.round_dir(key), "", table[key], names, code)
                else:
                    prepare_round(ami_round.round_dir(key), "", table[key], names)
            if not args.no_draw:
                _write(os.path.join(pick_dir, "base.txt"), base_commit())   # 描く前に控える（描く間のコミットとずれない）
                begun = time.time()
                failed = render_cases(jobs, os.path.join(pick_dir, "logs"))
                add_time(pick_dir, f"案 {len(jobs)} 版を描いた回: {time.time() - begun:.0f} 秒"
                         + (f"（失敗 {len(failed)} 版）" if failed else "（描き終えた対象は飛ばす）"))
                for key, names, _env in jobs:
                    if key not in failed:
                        mark_drawn(ami_round.round_dir(key), "", table[key], names, code)
                if failed:
                    return 1
            stats = case_stats(leaves, targets, src, case_src, cell)   # 外形の差と雪で消える細部（#1077）
            save_stats(pick_dir, stats)
            for (v, c), st in stats.items():
                print(f"[combine] {L.case_key(n, v, c)}: 外形の差 {report.outline_text(st)}｜雪/夏の変化画素 {report.snow_text(st)}")
            if not args.no_draw:
                drawn = _read(os.path.join(ami_round.round_dir(n), "picks.txt"))   # 前に描いた組のコマンドも記録に残す
                update_record(args.family, n, leaves, targets, drawn.strip() if drawn else None, pick_dir, stats)
            path = build_pick(leaves, pick_dir, src, lambda v, c: os.path.join(ami_round.round_dir(L.case_key(n, v, c)), "src"),
                              f"{args.family} のラウンド {n}", cell, targets, stats)
            return subprocess.call([sys.executable, "-X", "utf8", os.path.join(TOOLS, "pick_sheet.py"), path,
                                    os.path.join(pick_dir, "pick.html")])

        # 選んだ組（全部が土台のままでも、前の組の pak が残らないように pak は作り直す）
        picked = L.parse_picks(picks, leaves)
        union = sorted({t for v in picked for t in targets[v]})
        round_dir = ami_round.round_dir(n)
        suffix = sheet_settings.SUFFIX
        env = dict(env, AMI_PICKS=picks)
        if not suffix:   # 前の組の比べ画像を残さない（256 は作り直さないので消さない）
            for old in glob.glob(os.path.join(pick_dir, "compare_*.png")):
                os.remove(old)
        if args.no_draw:
            require_drawn(round_dir, suffix, table[n], union, code)
        else:
            prepare_round(round_dir, suffix, table[n], union)
            _write(os.path.join(round_dir, f"picks{suffix}.txt"), picks + "\n")
            begun = time.time()
            if union and render_cases([(n, union, dict(env, AMI_ROUND=n))], os.path.join(pick_dir, "logs")):
                return 1
            mark_drawn(round_dir, suffix, table[n], union, code)
            os.makedirs(pick_dir, exist_ok=True)
            add_time(pick_dir, f"組 {picks or '（全部土台）'}（{sheet_settings.PAK_SIZE}）を描いた回: {time.time() - begun:.0f} 秒")
            update_record(args.family, n, leaves, targets, picks, pick_dir,
                          {**load_stats(pick_dir), **({} if suffix else case_stats(leaves, targets, src, case_src, cell))})
        print(f"[combine] 選んだ組 {picks or '（全部土台のまま）'} → {os.path.join(round_dir, 'src' + suffix)}")
        if suffix:
            print("[combine] pak と比べ画像は 128 だけ作る")
            return 0

        build_compare(leaves, picked, pick_dir, src, case_src, os.path.join(round_dir, "src"), cell, args.scale, targets)
        return subprocess.call([sys.executable, "-X", "utf8", os.path.join("blender", "refine", "round.py"), n], cwd=ROOT, env=env)
    except L.LeavesError as e:
        print(f"[combine] {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
