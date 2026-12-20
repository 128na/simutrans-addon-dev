"""描き比べを、対象の組ごとに分けて流し、止まったら済んだ組を飛ばして続けるための道具（#571・#558）。Blender は使わない。

描き比べは「直す前」と「直した後」の全対象の出力が同じかを見る（同じなら、直しは絵を変えていない）。全対象は 15 分を超えるので、
render_parallel.py を対象の組（--shard など）に分けて流し、その対象が書いた PNG の sha256 を控え（snapshot）、
前と後の控えを対象ごとに比べる（compare）。控えは PNG そのものではなく sha256 だけなので、前の絵を別の場所に写さなくてよい。
バイトが同じなら同じ絵。違った対象だけ、sheet_diff.py などで画素を見る（その対象は、前後どちらかの絵を残して流し直す）。

使い方（アドオンのディレクトリで。128 は何も付けず、256 は SHEET_PAK_SIZE=256 を付けて render_parallel.py と同じ環境で）:
    python -X utf8 ../../tools/blender/render_snapshot.py snapshot after 対象1 対象2 ... [--icons]   # 直した後を描き終えたら
    python -X utf8 ../../tools/blender/render_snapshot.py compare before after [対象 ...]            # 対象を省くと、前後どちらかにある対象すべて

「前」の作り方は 2 つ（描き比べ 4 回のうち、128 の前は描かず、256 の前は使い回す。#558）:
  案 B（128）: 前はコミット済みの絵。直した後を描いた後に、コミットの版の同じ PNG を読んで控える（前を描かない）:
    python -X utf8 ../../tools/blender/render_snapshot.py snapshot-git before <コミット> 対象1 対象2 ...
    コミットの版にその PNG が無ければ「後だけ」の差になる。前だけにある PNG（直しで書かなくなった物）は、対象が書く物の一覧が後の描画から
    取れないので見えない（その対象は compare で同じに見える。書く物を変える直しなら、前を描く）。
  案 C（256 など）: 前を基点のコミットの版で 1 回描いて控え（snapshot --base）、鍵（基点のコミットと描く環境）つきで共有の置き場に入れる。
    次の回からは、置き場から作業ツリーへ写して使う。鍵が合わない物は使わず、描き直す対象として出す:
    python -X utf8 ../../tools/blender/render_snapshot.py snapshot before 対象... --base <基点のコミット> --icons   # 基点の版で描いた作業ツリーで
    python -X utf8 ../../tools/blender/render_snapshot.py cache-save before --base <基点のコミット>               # 置き場へ
    python -X utf8 ../../tools/blender/render_snapshot.py cache-load before --base <基点のコミット> [対象 ...]    # 別の回・別の作業ツリーで。出力の最後の行「描き直す: …」が前を描く対象
  置き場は環境変数 SHEET_COMPARE_CACHE（既定は ホームの .cache/simutrans-addon-dev-compare）。作業ツリーをまたいで使える。
  鍵: 基点のコミット（完全な SHA に直す）、描く環境（SHEET_・AMI_ で始まる環境変数のうち出力を変えない物を除く、Blender の実行ファイル）、pak の大きさ。
  snapshot --base は、描くコードと設定（render_done.input_files）が基点のコミットのままのときだけ控える（直した後の版で描いた物を前にしない）。

アイコン・カーソルは render_parallel.py が描く PNG に入らない。前と後のどちらも、全部を描いた後に icons.py を流してから snapshot する
（流さないと、アイコンの欄だけに偽の差が出る）。流した後の控えには --icons を付ける。--icons を付けると、書いたシートが icons.py を流した後の物かを中身で確かめ、
違えば控えを書かずに止める（stale_icons。#951）。--icons が無い控えを含む比べで違いが出たら、
compare は「アイコン前の控えが混ざる（偽の差かも）」と印を付ける。コミット済みの版（snapshot-git）は --icons 付きと同じに扱う。

描くたびに絵が変わる既知の対象（tools/blender/compare_flaky.txt。#590）は、違っても失敗にせず「揺れ（既知）」と数える。
その対象を直したときは、sheet_diff.py で画素を見て確かめる。

控えは work/compare/<名前>/<対象>.json（256 は work256/compare/…）。比べた結果は work/compare/<前>_vs_<後>/<対象>.json で、
前後の控えが前に比べたときと同じ対象は比べ直さず、残した結果を使う（止まった回の続き）。違う対象・控えが無い対象があれば終了コード 1。
控えるのは render_parallel.py が対象ごとに残す書き込みの控え（work/render_done/<大きさ>/<対象>.files）の、書いた PNG（work/・work256/ の途中の物は除く）。
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_done  # noqa: E402

FLAKY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "compare_flaky.txt")


def compare_dir(addon, pak_size):
    return os.path.join(addon, "work" + ("" if str(pak_size) == "128" else str(pak_size)), "compare")


def read_flaky(path=None):
    """描くたびに絵が変わる既知の対象 {対象: 理由}。1 行 1 対象「対象 # 理由」"""
    path = path or FLAKY_FILE
    out = {}
    try:
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                name, _, why = line.partition("#")
                if name.strip():
                    out[name.strip()] = why.strip()
    except OSError:
        pass
    return out


def written_files(addon, pak_size, target):
    """対象が書いた PNG（アドオンからの相対パスの昇順）。描き終えた印が無ければ None（失敗か途中。途中の PNG を控えない）"""
    mdir = render_done.marker_dir(addon, pak_size)
    if not os.path.exists(os.path.join(mdir, target + ".json")):
        return None
    written, _ = render_done.read_file_log(addon, os.path.join(mdir, target + ".files"))
    return sorted(os.path.relpath(p, addon).replace(os.sep, "/") for p in written)


def _write_snapshot(addon, pak_size, name, target, files, meta):
    folder = os.path.join(compare_dir(addon, pak_size), name)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, target + ".json")
    with open(path + ".tmp", "w", encoding="utf8") as f:
        json.dump({"files": files, "meta": meta}, f, indent=1)
    os.replace(path + ".tmp", path)


def snapshot_target(addon, pak_size, name, target, meta=None):
    """対象 1 つの控えを書く。書いた PNG が無ければ（描いていない）失敗として None を返す"""
    paths = written_files(addon, pak_size, target)
    if paths is None:
        return None
    files = {p: render_done.file_sha(os.path.join(addon, p)) for p in paths}
    files = {p: sha for p, sha in files.items() if sha is not None}  # 描いた後に消した一時の絵は数えない（render_done.write と同じ）
    if not files:
        return None
    _write_snapshot(addon, pak_size, name, target, files, meta or {})
    return files


def stale_icons(addon, pak_size, targets):
    """--icons を付けた控えの前の確かめ（#951）。対象が書いたシートが icons.py を流した後の物でなければ、その文の並び（流した後なら空）。
    見分けるのはアドオンの checks/check_icons.py の --fresh（icons.py が書いたセルの控えと中身を比べる。更新時刻は見ない）。
    その道具が無いアドオンは見ない"""
    script = os.path.join(addon, "checks", "check_icons.py")
    src = "src" + ("" if str(pak_size) == "128" else str(pak_size))
    owners = {}  # シートの名前 → それを書いた対象
    for t in targets:
        for p in written_files(addon, pak_size, t) or ():
            folder, name = os.path.split(p)
            if folder == src and name.endswith(".png"):
                owners.setdefault(name[:-4], []).append(t)
    if not owners or not os.path.isfile(script):
        return []
    p = subprocess.run([sys.executable, "-X", "utf8", script, os.path.join(addon, src), "--fresh", *sorted(owners)],
                       cwd=addon, env=dict(os.environ, SHEET_PAK_SIZE=str(pak_size)), capture_output=True)
    out = p.stdout.decode("utf8", "replace")
    if p.returncode == 0:
        return []
    lines = out.splitlines()
    stale = [line.split("\t", 1)[1] for line in lines if line.startswith("STALE\t")]
    reasons = [line for line in lines if not line.startswith("STALE\t")]
    if not stale and not reasons:
        return ["アイコンの確かめ（check_icons.py --fresh）が失敗した: " + p.stderr.decode("utf8", "replace")[-2000:]]
    names = sorted({t for s in stale for t in owners.get(s, ())})
    more = [f"ほか {len(reasons) - 5} 件"] if len(reasons) > 5 else []
    size = "" if str(pak_size) == "128" else f"（環境変数 SHEET_PAK_SIZE={pak_size} を付ける）"
    return [f"icons.py を流していない対象: {' '.join(names) or '（下の理由を見る）'}", *reasons[:5], *more,
            f"流すコマンド{size}: blender -b --factory-startup --python-exit-code 1 --python blender/icons.py"]


def git_blob_sha(addon, rev, rel):
    """コミットの版の、アドオンからの相対パスのファイルの sha256。そのコミットに無ければ None"""
    p = subprocess.run(["git", "show", f"{rev}:./{rel}"], cwd=addon, capture_output=True)
    if p.returncode != 0:
        return None
    return hashlib.sha256(p.stdout).hexdigest()


def snapshot_git_target(addon, pak_size, name, rev_sha, rev, target):
    """案 B。対象が書いた PNG（今の作業ツリーの描画の一覧）を、コミットの版の中身で控える。一覧が取れなければ None"""
    paths = written_files(addon, pak_size, target)
    if not paths:
        return None
    files = {}
    for p in paths:
        sha = git_blob_sha(addon, rev_sha, p)
        if sha is not None:
            files[p] = sha
    # 後にだけある PNG（コミットに無い）は、控えに入れない = 「後だけ」の差になる
    meta = {"source": "git", "base": rev_sha, "rev": rev, "icons": True}
    _write_snapshot(addon, pak_size, name, target, files, meta)
    return files


def _marker_key(addon, pak_size, target):
    try:
        with open(os.path.join(render_done.marker_dir(addon, pak_size), target + ".json"), encoding="utf8") as f:
            return json.load(f).get("key")
    except (OSError, ValueError, AttributeError):
        return None


def _load(folder, target):
    try:
        with open(os.path.join(folder, target + ".json"), encoding="utf8") as f:
            return json.load(f)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _files(data):
    return None if data is None else data.get("files")


def _digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode("utf8")).hexdigest()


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


def icon_warning(da, db):
    """どちらかの控えがアイコンの後（icons.py を流した後）でなければ、偽の差の注意の文。両方そうなら None"""
    lacking = [side for side, d in (("前", da), ("後", db)) if not (d.get("meta") or {}).get("icons")]
    if not lacking:
        return None
    return "アイコン前の控えが混ざる（" + "・".join(lacking) + "。アイコンの欄だけの偽の差かも。icons.py の後に snapshot --icons で控え直す）"


def compare_target(addon, pak_size, before, after, target, flaky=None):
    """(結果, 前の回から引き継いだか, 違い)。結果は "same"・"diff"・"flaky"（既知の揺れ）・"missing"。
    控えが前の比べと同じなら残した結果を使う"""
    flaky = read_flaky() if flaky is None else flaky
    base = compare_dir(addon, pak_size)
    da, db = _load(os.path.join(base, before), target), _load(os.path.join(base, after), target)
    a, b = _files(da), _files(db)
    if a is None or b is None:
        return "missing", False, [(target, "控えが無い（" + ("前" if a is None else "") + ("後" if b is None else "") + "）")]
    key = _digest(a, b, sorted(flaky), [bool((d.get("meta") or {}).get("icons")) for d in (da, db)])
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
    result = "same"
    if diffs:
        # 揺れ扱いは、既知の対象で、違いが「中身が違う」だけのとき（前だけ・後だけの PNG という構造の変化は揺れにしない）
        result = "flaky" if target in flaky and all(why == "中身が違う" for _, why in diffs) else "diff"
        warn = icon_warning(da, db)
        if warn:
            diffs.append((target, warn))
        if result == "flaky":
            diffs.append((target, "既知の揺れ（" + (flaky[target] or "compare_flaky.txt") + "）。この対象を直したなら画素で確かめる"))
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


# --- 案 C: 基点のコミットを鍵にした控えの使い回し -------------------------------------------------------------------

def cache_root(env=None):
    env = os.environ if env is None else env
    return env.get("SHEET_COMPARE_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "simutrans-addon-dev-compare")


def env_key(env, blender, pak_size):
    """描く環境の鍵: pak の大きさ、出力を変える環境変数（render_done と同じ決まり）、Blender の実行ファイル"""
    parts = [str(pak_size)]
    for n in sorted(env):
        if n.startswith(("SHEET_", "AMI_")) and n not in render_done.IGNORED_ENV and n not in ("SHEET_PAK_SIZE",):
            parts.append([n, env[n]])
    if env.get("SHEET_DIMS"):
        parts.append(["dims", render_done.file_sha(env["SHEET_DIMS"])])  # 中身も（render_done.input_key と同じ）
    try:
        st = os.stat(blender)
        parts.append(["blender", os.path.basename(blender), st.st_size])  # 場所と更新日時は作業ツリーで変わりうるので、名前と大きさ
    except (OSError, TypeError):
        parts.append(["blender", str(blender)])
    return _digest(parts)


def resolve_rev(addon, rev):
    """コミットの完全な SHA。引けなければ None"""
    p = subprocess.run(["git", "rev-parse", "--verify", rev + "^{commit}"], cwd=addon, capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def inputs_match_rev(addon, rev_sha, entry, tools, suffix):
    """描くコードと設定（render_done.input_files）が、コミットの版と同じか。違う物の一覧（空なら同じ）"""
    # 作業ツリーのコードは autocrlf で CRLF のことがあり、blob の sha256 とは比べられない。git の差分（改行を正規化する）に任せる。
    # 出力の PNG（src/ など）は差分に出うるので、入力のファイル（描くコード・dat）だけに絞る。無くなった入力・新しく足した入力も拾う
    def run(*args):
        p = subprocess.run(["git", *args], cwd=addon, capture_output=True)
        if p.returncode != 0:  # 失敗を「差なし」にしない
            raise RuntimeError("git " + " ".join(args[:3]) + " が失敗: " + p.stderr.decode("utf8", "replace").strip()[:200])
        return [os.path.normcase(os.path.realpath(os.path.join(top, n))) for n in p.stdout.decode("utf8", "replace").split("\0") if n]

    p = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=addon, capture_output=True, text=True)
    if p.returncode != 0 or not p.stdout.strip():
        raise RuntimeError("git のリポジトリの中ではない: " + addon)
    top = p.stdout.strip()
    for d_ in (tools, addon):  # 道具もアドオンも、同じリポジトリの中でなければ照合できない
        if not os.path.normcase(os.path.realpath(d_)).startswith(os.path.normcase(os.path.realpath(top))):
            raise RuntimeError(f"{d_} が git のリポジトリ {top} の外にある（基点の版と照合できない）")
    dirs = [os.path.realpath(d) for d in (tools, os.path.join(addon, "blender"), os.path.dirname(os.path.join(addon, entry)))]
    src_dirs = [os.path.realpath(os.path.join(addon, s)) for s in {"src", "src" + suffix}]
    probe = dirs + src_dirs + [os.path.realpath(addon)]
    changed = (run("diff", "-z", "--name-only", "--no-renames", rev_sha, "--", *probe)
               + run("ls-files", "-z", "--others", "--exclude-standard", "--full-name", "--", *probe))
    addon_abs = os.path.normcase(os.path.realpath(addon))

    def is_input(path):
        d = os.path.dirname(path)
        if any(os.path.normcase(x) == d or d.startswith(os.path.normcase(x) + os.sep) for x in dirs) and "__pycache__" not in path:
            return True
        if d == addon_abs and path.endswith(".py"):
            return True
        return any(d == os.path.normcase(x) for x in src_dirs) and path.endswith(".dat")

    return sorted({os.path.relpath(p, addon).replace(os.sep, "/") for p in changed if is_input(p)})


def cache_dir(addon, pak_size, rev_sha, env=None):
    return os.path.join(cache_root(env), os.path.basename(os.path.abspath(addon)), str(pak_size), rev_sha)


def main(argv, addon=None, pak_size=None, env=None, blender=None, entry=None, tools=None):
    addon = addon or os.getcwd()
    env = os.environ if env is None else env
    suffix = ""
    if pak_size is None:
        import sheet_settings
        pak_size = sheet_settings.PAK_SIZE
        suffix = sheet_settings.SUFFIX
        blender = blender or sheet_settings.BLENDER
    entry = entry or os.path.join("blender", "render.py")
    tools = tools or os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="描き比べの控えと比べ（#571・#558）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot", help="対象が書いた PNG の sha256 を控える")
    s.add_argument("name", type=_name)
    s.add_argument("targets", nargs="+")
    s.add_argument("--icons", action="store_true", help="icons.py（全部）を流した後の控え")
    s.add_argument("--base", help="基点のコミット。描くコードと設定がその版のままのときだけ控え、cache-save で使い回せる鍵を付ける")
    g = sub.add_parser("snapshot-git", help="案 B: コミットの版の PNG で控える（前を描かない）")
    g.add_argument("name", type=_name)
    g.add_argument("rev")
    g.add_argument("targets", nargs="+")
    cs = sub.add_parser("cache-save", help="案 C: 基点つきの控えを共有の置き場へ入れる")
    cs.add_argument("name", type=_name)
    cs.add_argument("--base", required=True)
    cl = sub.add_parser("cache-load", help="案 C: 置き場の控えを、鍵が合う物だけ作業ツリーへ写す")
    cl.add_argument("name", type=_name)
    cl.add_argument("--base", required=True)
    cl.add_argument("targets", nargs="*")
    c = sub.add_parser("compare", help="前後の控えを対象ごとに比べる")
    c.add_argument("before", type=_name)
    c.add_argument("after", type=_name)
    c.add_argument("targets", nargs="*")
    args = ap.parse_args(argv)

    if args.cmd == "snapshot":
        meta = {"icons": bool(args.icons)}
        if args.base:
            sha = resolve_rev(addon, args.base)
            if sha is None:
                print(f"[snapshot] 基点 {args.base} を引けない", file=sys.stderr)
                return 1
            try:
                bad = inputs_match_rev(addon, sha, entry, tools, suffix)
            except RuntimeError as e:
                print(f"[snapshot] 基点の版と照合できない: {e}", file=sys.stderr)
                return 1
            now_key = render_done.input_key(addon, entry, tools, suffix, blender, env)
            stale_draw = [t for t in args.targets if _marker_key(addon, pak_size, t) != now_key]
            if stale_draw:  # 描いた後にコード・設定・環境を替えた（今の状態は基点の版でも、描いた版は違うかもしれない）
                print(f"[snapshot] 描いたときのコード・設定・環境が今と違う（基点の版で描き直す）: {' '.join(stale_draw)}", file=sys.stderr)
                return 1
            if bad:
                print(f"[snapshot] 描くコード・設定が基点 {sha[:8]} の版と違う（前の控えにできない）: {' '.join(bad[:8])}"
                      + (f" ほか {len(bad) - 8} 件" if len(bad) > 8 else ""), file=sys.stderr)
                return 1
            meta.update(base=sha, env=env_key(env, blender, pak_size))
        if args.icons:
            stale = stale_icons(addon, pak_size, args.targets)
            if stale:
                for line in stale:
                    print(f"[snapshot] {line}", file=sys.stderr)
                print("[snapshot] 控えは書いていない", file=sys.stderr)
                return 1
        bad = [t for t in args.targets if snapshot_target(addon, pak_size, args.name, t, meta) is None]
        for t in args.targets:
            print(f"[snapshot] {args.name}/{t}: " + ("書いた PNG が無い・読めない（描き終えていない）" if t in bad else "ok"), flush=True)
        if bad:
            print(f"[snapshot] 控えられない: {' '.join(bad)}", file=sys.stderr)
            return 1
        if not args.icons:
            print("[snapshot] 注意: --icons が無い（icons.py の後でない）控え。前後の比べで、アイコンの欄だけの偽の差が出うる")
        return 0

    if args.cmd == "snapshot-git":
        sha = resolve_rev(addon, args.rev)
        if sha is None:
            print(f"[snapshot-git] コミット {args.rev} を引けない", file=sys.stderr)
            return 1
        bad = [t for t in args.targets if snapshot_git_target(addon, pak_size, args.name, sha, args.rev, t) is None]
        for t in args.targets:
            print(f"[snapshot-git] {args.name}/{t}: " + ("後の描画の書いた PNG の一覧が無い（描き終えていない）" if t in bad else f"ok（{sha[:8]}）"), flush=True)
        head = resolve_rev(addon, "HEAD")
        subject = subprocess.run(["git", "log", "-1", "--format=%s", sha], cwd=addon, capture_output=True, text=True).stdout.strip()
        print(f"[snapshot-git] 前 = {sha[:8]} {subject}")
        if sha == head:
            print("[snapshot-git] 注意: 前が HEAD。この変更の絵を既にコミットしていると、前 = 後で全部同じになる（基点は origin/main か、変更の最初のコミットの親）")
        if bad:
            print(f"[snapshot-git] 控えられない: {' '.join(bad)}", file=sys.stderr)
            return 1
        return 0

    if args.cmd == "cache-save":
        sha = resolve_rev(addon, args.base)
        if sha is None:
            print(f"[cache-save] 基点 {args.base} を引けない", file=sys.stderr)
            return 1
        names = targets_in(addon, pak_size, args.name)
        if not names:
            print(f"[cache-save] 控え {args.name} が無い", file=sys.stderr)
            return 1
        folder = os.path.join(compare_dir(addon, pak_size), args.name)
        want_env = env_key(env, blender, pak_size)
        out = cache_dir(addon, pak_size, sha, env)
        saved, refused = [], []
        for t in names:
            data = _load(folder, t)
            meta = (data or {}).get("meta") or {}
            if meta.get("base") != sha or meta.get("env") != want_env or not meta.get("icons"):
                refused.append(t)  # 基点か環境が違う・--icons が無い控えは、使い回さない
                continue
            os.makedirs(out, exist_ok=True)
            shutil.copyfile(os.path.join(folder, t + ".json"), os.path.join(out, t + ".json.tmp"))
            os.replace(os.path.join(out, t + ".json.tmp"), os.path.join(out, t + ".json"))
            saved.append(t)
        print(f"[cache-save] {out}: 入れた {len(saved)} 対象" + (f"、入れない {len(refused)}（基点・環境が違う、または --icons なし）: {' '.join(refused)}" if refused else ""))
        return 1 if refused or not saved else 0

    if args.cmd == "cache-load":
        sha = resolve_rev(addon, args.base)
        if sha is None:
            print(f"[cache-load] 基点 {args.base} を引けない", file=sys.stderr)
            return 1
        src = cache_dir(addon, pak_size, sha, env)
        want_env = env_key(env, blender, pak_size)
        names = list(args.targets)
        if not names and os.path.isdir(src):
            names = sorted(n[:-5] for n in os.listdir(src) if n.endswith(".json"))
        if not names:
            print(f"[cache-load] 基点 {sha[:8]} の控えが置き場に無い（{src}）。前を描いて snapshot --base → cache-save する", file=sys.stderr)
            return 1
        loaded, stale, redraw = [], [], []
        folder = os.path.join(compare_dir(addon, pak_size), args.name)
        if os.path.isdir(folder):  # 前の回に写した古い控え（別の基点・置き場から）を残さない。compare が前に使ってしまう
            for n in os.listdir(folder):
                if n.endswith(".json") and (not args.targets or n[:-5] in args.targets):
                    os.remove(os.path.join(folder, n))
        for t in names:
            data = _load(src, t)
            meta = (data or {}).get("meta") or {}
            if data is None:
                redraw.append(t)
            elif meta.get("base") != sha or meta.get("env") != want_env or not meta.get("icons"):
                stale.append(t)  # 置き場の物が、鍵と合わない（環境が違うなど）。使わない
                redraw.append(t)
            else:
                os.makedirs(folder, exist_ok=True)
                shutil.copyfile(os.path.join(src, t + ".json"), os.path.join(folder, t + ".json.tmp"))
                os.replace(os.path.join(folder, t + ".json.tmp"), os.path.join(folder, t + ".json"))
                loaded.append(t)
        for t in redraw:  # 前の回に写した古い控えを残さない（compare が使ってしまう）
            try:
                os.remove(os.path.join(folder, t + ".json"))
            except OSError:
                pass
        print(f"[cache-load] 基点 {sha[:8]}: 使う {len(loaded)} 対象、使わない（鍵が合わない）{len(stale)}、置き場に無い {len(redraw) - len(stale)}")
        for t in stale:
            print(f"[cache-load] {t}: 鍵（基点・環境）が合わないので使わない")
        print("[cache-load] 描き直す: " + (" ".join(redraw) if redraw else "なし"))
        return 0 if loaded or not names else 1

    # 対象を省くと前後どちらかにある対象すべて。片側にしか控えが無い対象は「控え無し」で失敗する（組の流し忘れを通さない）
    targets = args.targets or sorted(set(targets_in(addon, pak_size, args.before)) | set(targets_in(addon, pak_size, args.after)))
    if not targets:
        print("[compare] 比べる対象が無い（前後どちらにも控えが無い）。snapshot を先に流す", file=sys.stderr)
        return 1
    flaky = read_flaky()
    counts = {"same": 0, "diff": 0, "flaky": 0, "missing": 0}
    for t in targets:
        result, reused, diffs = compare_target(addon, pak_size, args.before, args.after, t, flaky)
        counts[result] += 1
        print(f"[compare] {t}: {result}" + (" (前の回の結果)" if reused else "")
              + "".join(f"\n  {p}: {why}" for p, why in diffs), flush=True)
    if any(((_load(os.path.join(compare_dir(addon, pak_size), args.before), t) or {}).get("meta") or {}).get("source") == "git" for t in targets):
        print("[compare] 注意: 前はコミットの版（snapshot-git）。前だけにある PNG（直しで書かなくなった物）は見えない（同じ = 後が書いた PNG はすべて前と同じ）")
    names = [t for t in targets if counts["flaky"] and compare_target(addon, pak_size, args.before, args.after, t, flaky)[0] == "flaky"]
    if names:
        print("[compare] 揺れ（既知）の対象: " + " ".join(names) + "（直した対象なら sheet_diff.py で画素を見る）")
    print(f"[compare] 同じ {counts['same']}、違う {counts['diff']}、揺れ（既知）{counts['flaky']}、控え無し {counts['missing']}（計 {len(targets)} 対象）")
    return 1 if counts["diff"] or counts["missing"] else 0


def _name(text):
    if not text or text in (".", "..") or any(ch in text for ch in "/\\:"):
        raise argparse.ArgumentTypeError(f"控えの名前に / \\ : . .. や空は使えない: {text!r}")
    return text


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
