"""描き比べを、対象の組ごとに分けて流し、止まったら済んだ組を飛ばして続けるための道具（#571）。Blender は使わない。

描き比べは「直す前」と「直した後」にそれぞれ全対象を描き、出力が同じかを見る（同じなら、直しは絵を変えていない）。全対象は 15 分を超えるので、
render_parallel.py を対象の組（--shard など）に分けて流し、組を描き終えるたびに、その組が書いた PNG の sha256 を控え（snapshot）、
前と後の控えを対象ごとに比べる（compare）。控えは PNG そのものではなく sha256 だけなので、前の絵を別の場所に写さなくてよい。
バイトが同じなら同じ絵。違った対象だけ、sheet_diff.py などで画素を見る（その対象は、前後どちらかの絵を残して流し直す）。

使い方（アドオンのディレクトリで。128 は何も付けず、256 は SHEET_PAK_SIZE=256 を付けて render_parallel.py と同じ環境で）:
    python -X utf8 ../../tools/blender/render_snapshot.py snapshot before 対象1 対象2 ...   # 組を描き終えるたびに。直す前
    python -X utf8 ../../tools/blender/render_snapshot.py snapshot after 対象1 対象2 ...    # 直した後に、同じ組を描き終えるたびに
    python -X utf8 ../../tools/blender/render_snapshot.py compare before after [対象 ...]   # 対象を省くと、前後どちらかにある対象すべて（片側だけなら「控え無し」で失敗）
snapshot は描き終えた印（work/render_done/<大きさ>/<対象>.json）がある対象だけ控える。控えの名前は実験ごとに変える（使い回すと前の控えが混ざる）。
描き比べにアイコン・カーソルは含めない（render_parallel.py は icons.py の全部を流す前の PNG を書く）。含めるなら icons.py を流してから snapshot する。

控えは work/compare/<名前>/<対象>.json（256 は work256/compare/…）。比べた結果は work/compare/<前>_vs_<後>/<対象>.json で、
前後の控えが前に比べたときと同じ対象は比べ直さず、残した結果を使う（止まった回の続き）。違う対象・控えが無い対象があれば終了コード 1。
控えるのは render_parallel.py が対象ごとに残す書き込みの控え（work/render_done/<大きさ>/<対象>.files）の、書いた PNG（work/・work256/ の途中の物は除く）。
"""
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_done  # noqa: E402


def compare_dir(addon, pak_size):
    return os.path.join(addon, "work" + ("" if str(pak_size) == "128" else str(pak_size)), "compare")


def snapshot_target(addon, pak_size, name, target):
    """対象 1 つの控えを書く。書いた PNG が無ければ（描いていない）失敗として None を返す"""
    log = os.path.join(render_done.marker_dir(addon, pak_size), target + ".files")
    written, _ = render_done.read_file_log(addon, log)
    if not os.path.exists(os.path.join(render_done.marker_dir(addon, pak_size), target + ".json")):
        return None  # 描き終えた印（render_done.write）が無い = 失敗か途中。途中の PNG を控えない
    files = {os.path.relpath(p, addon).replace(os.sep, "/"): render_done.file_sha(p) for p in sorted(written)}
    files = {p: sha for p, sha in files.items() if sha is not None}  # 描いた後に消した一時の絵は数えない（render_done.write と同じ）
    if not files:
        return None
    folder = os.path.join(compare_dir(addon, pak_size), name)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, target + ".json")
    with open(path + ".tmp", "w", encoding="utf8") as f:
        json.dump({"files": files}, f, indent=1)
    os.replace(path + ".tmp", path)
    return files


def _load(folder, target):
    try:
        with open(os.path.join(folder, target + ".json"), encoding="utf8") as f:
            return json.load(f)["files"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _digest(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode("utf8")).hexdigest()


def diff_files(a, b):
    """前後の控え（{パス: sha}）の違い: [(パス, 理由)]。前だけ・後だけ・中身が違う物"""
    out = []
    for p in sorted(set(a) | set(b)):
        if p not in b:
            out.append((p, "前だけ"))
        elif p not in a:
            out.append((p, "後だけ"))
        elif a[p] != b[p]:
            out.append((p, "中身が違う"))
    return out


def compare_target(addon, pak_size, before, after, target):
    """(結果, 前の回から引き継いだか)。結果は "same" か "diff" か "missing"。控えが前の比べと同じなら残した結果を使う"""
    base = compare_dir(addon, pak_size)
    a, b = _load(os.path.join(base, before), target), _load(os.path.join(base, after), target)
    if a is None or b is None:
        return "missing", False, [(target, "控えが無い（" + ("前" if a is None else "") + ("後" if b is None else "") + "）")]
    key = _digest([a, b])
    out_dir = os.path.join(base, f"{before}_vs_{after}")
    path = os.path.join(out_dir, target + ".json")
    try:
        with open(path, encoding="utf8") as f:
            prev = json.load(f)
        if prev["key"] == key:
            return prev["result"], True, [tuple(d) for d in prev["diffs"]]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    diffs = diff_files(a, b)
    result = "diff" if diffs else "same"
    os.makedirs(out_dir, exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf8") as f:
        json.dump({"key": key, "result": result, "diffs": diffs}, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)
    return result, False, diffs


def targets_in(addon, pak_size, name):
    folder = os.path.join(compare_dir(addon, pak_size), name)
    if not os.path.isdir(folder):
        return []
    return sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json"))


def _name(text):
    if not text or text in (".", "..") or any(ch in text for ch in "/\\:"):
        raise argparse.ArgumentTypeError(f"控えの名前に / \\ : . .. や空は使えない: {text!r}")
    return text


def main(argv, addon=None, pak_size=None):
    addon = addon or os.getcwd()
    if pak_size is None:
        import sheet_settings
        pak_size = sheet_settings.PAK_SIZE
    ap = argparse.ArgumentParser(description="描き比べの控えと比べ（#571）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot", help="対象が書いた PNG の sha256 を控える")
    s.add_argument("name", type=_name)
    s.add_argument("targets", nargs="+")
    c = sub.add_parser("compare", help="前後の控えを対象ごとに比べる")
    c.add_argument("before", type=_name)
    c.add_argument("after", type=_name)
    c.add_argument("targets", nargs="*")
    args = ap.parse_args(argv)

    if args.cmd == "snapshot":
        bad = [t for t in args.targets if snapshot_target(addon, pak_size, args.name, t) is None]
        for t in args.targets:
            print(f"[snapshot] {args.name}/{t}: " + ("書いた PNG が無い・読めない（描き終えていない）" if t in bad else "ok"), flush=True)
        if bad:
            print(f"[snapshot] 控えられない: {' '.join(bad)}", file=sys.stderr)
            return 1
        return 0

    # 対象を省くと前後どちらかにある対象すべて。片側にしか控えが無い対象は「控え無し」で失敗する（組の流し忘れを通さない）
    targets = args.targets or sorted(set(targets_in(addon, pak_size, args.before)) | set(targets_in(addon, pak_size, args.after)))
    if not targets:
        print("[compare] 比べる対象が無い（前後どちらにも控えが無い）。snapshot を先に流す", file=sys.stderr)
        return 1
    counts = {"same": 0, "diff": 0, "missing": 0}
    for t in targets:
        result, reused, diffs = compare_target(addon, pak_size, args.before, args.after, t)
        counts[result] += 1
        print(f"[compare] {t}: {result}" + (" (前の回の結果)" if reused else "")
              + "".join(f"\n  {p}: {why}" for p, why in diffs), flush=True)
    print(f"[compare] 同じ {counts['same']}、違う {counts['diff']}、控え無し {counts['missing']}（計 {len(targets)} 対象）")
    return 1 if counts["diff"] or counts["missing"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
