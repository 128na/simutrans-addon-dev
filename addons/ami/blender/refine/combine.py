"""精細化のラウンドで、観点 × 案をまとめて描く・選んだ組を描く（#886）。Blender を使わない Python で流す。

アドオンのディレクトリ（addons/ami）で:

    python -X utf8 blender/refine/combine.py <系統>                     # 観点 × 案を全部描いて、選ぶ画面を作る
    python -X utf8 blender/refine/combine.py <系統> "joint=2,snow=1"    # 選んだ組（pick_sheet.py の答え）を描き、pak を作る

LEAVES の形は leaves.py の冒頭。描いた案は work/rounds/<系統>/round<鍵>/src/、選ぶ画面は work/rounds/<系統>/pick<n>/
（<観点>_<案>.png〔土台は <観点>_0.png〕・pick.json・pick.html・logs/）。途中で落ちたら同じコマンドを流し直す（描き終えた
対象は飛ばす）。--no-draw は描かずに、描いてある絵から選ぶ画面を作り直す（おすすめの書き換えなど）。
選んだ組は SHEET_PAK_SIZE=256 でも描ける（round<n>/src256/。pak は 128 だけ）。
"""
import argparse
import fnmatch
import glob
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


def cell_strip(sheet_dir, group, cell):
    """(シート, 行, 列) の一覧のセルを切り出して、横に並べる。"""
    from PIL import Image
    tiles = []
    for sheet, row, col in group:
        path = os.path.join(sheet_dir(sheet), sheet + ".png")
        if not os.path.isfile(path):
            raise L.LeavesError(f"cells のシートが無い（その案の targets が描いていない）: {path}")
        with Image.open(path) as im:
            box = (col * cell, row * cell, (col + 1) * cell, (row + 1) * cell)
            if row < 0 or col < 0 or box[2] > im.width or box[3] > im.height:
                raise L.LeavesError(f"cells の ({row}, {col}) がシート {sheet}（{im.width}x{im.height}）の外")
            tile = im.convert("RGBA").crop(box)
        if all(a == 0 or (r, g, b) == (0xE7, 0xFF, 0xFF) for _, (r, g, b, a) in tile.getcolors(cell * cell)):
            raise L.LeavesError(f"cells の ({sheet}, {row}, {col}) は空のセル")
        tiles.append(tile)
    strip = Image.new("RGBA", (cell * len(tiles), cell))
    for i, tile in enumerate(tiles):
        strip.paste(tile, (i * cell, 0))
    return strip


def build_pick(leaves, out, base_dir, case_dir, title, cell):
    """選ぶ画面の画像と pick.json を out に作る。base_dir は土台のシート、case_dir(観点, 案) は案のシートの置き場。"""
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
                strip = cell_strip(find, group, cell)
                name = f"{vid}_{cid}.png" if season == "temperate" else f"{vid}_{cid}_{season}.png"
                strip.save(os.path.join(out, name))
                images[cid][season] = name
                pixels.setdefault(cid, []).append(strip.tobytes())
        same += [f"{vid} の案 {c}" for c in leaf["cases"] if pixels[c] == pixels["0"]]
        aspect = {"id": vid, "label": leaf["label"], "note": leaf.get("note", ""), "why": leaf.get("why", ""),
                  "base": images["0"],
                  "options": [{"id": c, "label": case[0], "images": images[c]} for c, case in leaf["cases"].items()]}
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
    ap.add_argument("--no-draw", action="store_true", help="描かない（描いてある絵から、選ぶ画面か pak を作り直す）")
    args = ap.parse_args(argv)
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
            raise L.LeavesError(f"{module}.py に LEAVES が無い")
        picks = None if args.picks is None else L.picks_text(L.parse_picks(args.picks, leaves), leaves)
        L.settings(mod, picks)   # 鍵の重なり・合成の衝突を、描く前に止める
        names = [os.path.basename(p)[:-4] for p in sorted(glob.glob(os.path.join(ROOT, "src", "*.png")))]
        targets = viewpoint_targets(leaves, ami_round.family_targets(names))
        env = dict(os.environ, PYTHONUTF8="1")
        env.pop("AMI_PICKS", None)
        env.pop("AMI_ROUND", None)
        n = mod.ROUND
        pick_dir = os.path.join(ROOT, "work", "rounds", args.family, f"pick{n}")
        if picks is None:
            jobs = [(L.case_key(n, v, c), targets[v], dict(env, AMI_ROUND=L.case_key(n, v, c)))
                    for v in leaves for c in leaves[v]["cases"]]
            if not args.no_draw and render_cases(jobs, os.path.join(pick_dir, "logs")):
                return 1
            path = build_pick(leaves, pick_dir, os.path.join(ROOT, "src"),
                              lambda v, c: os.path.join(ami_round.round_dir(L.case_key(n, v, c)), "src"),
                              f"{args.family} のラウンド {n}", 2 * sheet_settings.PAK_SIZE)
            return subprocess.call([sys.executable, "-X", "utf8", os.path.join(TOOLS, "pick_sheet.py"), path,
                                    os.path.join(pick_dir, "pick.html")])

        # 選んだ組
        picked = L.parse_picks(picks, leaves)
        union = sorted({t for v in picked for t in targets[v]})
        round_dir = ami_round.round_dir(n)
        note = os.path.join(round_dir, "picks.txt")
        old = None
        if os.path.isfile(note):
            with open(note, encoding="utf8") as f:
                old = f.read().strip()
        if old != picks:   # 前の組で描いたシートが残ると、pak に混ざる
            if args.no_draw:
                raise L.LeavesError(f"--no-draw だが、描いてある組（{old!r}）が違う")
            for folder in glob.glob(os.path.join(round_dir, "src*")):
                shutil.rmtree(folder)
        os.makedirs(round_dir, exist_ok=True)
        with open(note, "w", encoding="utf8", newline="\n") as f:
            f.write(picks + "\n")
        if not union:
            print("[combine] 全部の観点が土台のまま。描く物は無い")
            return 0
        env = dict(env, AMI_PICKS=picks)
        if not args.no_draw and render_cases([(n, union, dict(env, AMI_ROUND=n))], os.path.join(pick_dir, "logs")):
            return 1
        print(f"[combine] 選んだ組 {picks} → {os.path.join(round_dir, 'src' + sheet_settings.SUFFIX)}")
        if sheet_settings.SUFFIX:
            print("[combine] pak は 128 だけ作る")
            return 0
        return subprocess.call([sys.executable, "-X", "utf8", os.path.join("blender", "refine", "round.py"), n], cwd=ROOT, env=env)
    except L.LeavesError as e:
        print(f"[combine] {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
