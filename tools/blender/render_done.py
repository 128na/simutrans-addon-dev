"""render_parallel.py の「済み」の印（#571）。止まった回を、描き終えた対象を飛ばして続けるためのもの。Blender は使わない。

印は work/render_done/<pak の大きさ>/<対象>.json。対象が成功した（Blender が終了コード 0 で、ログに Traceback が無い）ときに書き、
描き始める前に消す。次の全部がそろうときだけ「済み」と数える。
- 描くコードと設定の鍵（input_key）が今と同じ: tools/blender/（sheetlib と、描く処理が import でたどり着く物だけ。#603）、アドオンの blender/・直下の .py・入口のフォルダ、src の dat、
  出力が変わる環境変数（SHEET_・AMI_ で始まる物。SHEET_DIMS はファイルの中身も）、Blender の実行ファイル
- その対象が書いた PNG と、読んだ PNG（work の途中の物は除く）が、描き終えたときと同じ中身（sha256）
読み書きした PNG は、sheetlib の load_rgba8・save_rgb・save_rgba が、環境変数 SHEET_FILE_LOG のファイルに書き足す。
"""
import ast
import hashlib
import json
import os
import re

LOG_ENV = "SHEET_FILE_LOG"
# 出力を変えない環境変数（描く並べ方・場所の指定）
IGNORED_ENV = {"SHEET_JOBS", "SHEET_SLOTS", "SHEET_SLOT_DIR", "SHEET_PRIORITY", "SHEET_BLENDER", "SHEET_COMPARE_CACHE", "SHEET_CELL_SUB", LOG_ENV,
               "AMI_REPO", "AMI_SRC_LOCK"}  # AMI_ の 2 つは、道具の場所とロックの受け渡し


def file_sha(path):
    """ファイルの中身の sha256。読めなければ None"""
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


def _walk(folder):
    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in files:
            yield os.path.join(base, name)


# 描く処理（icons.py）が import しても、絵を変えない道具（枠を待つだけ。#604）。import でたどり着いても鍵に入れない
NOT_DRAWING = {"render_slots"}
# 構文を読めない .py の予備（ast が使えないときだけ。行頭の import 文と import_module("…")・__import__("…")）
_IMPORT_RE = re.compile(r"^[ \t]*(?:from[ \t]+([\w.]+)[ \t]+import\b|import[ \t]+([\w.]+(?:[ \t]+as[ \t]+\w+)?(?:[ \t]*,[ \t]*[\w.]+(?:[ \t]+as[ \t]+\w+)?)*))",
                        re.M)
_DYNAMIC_RE = re.compile(r"(?:import_module|__import__)\(\s*[\"']([\w.]+)")


def _imported_ast(tree):
    """構文木から、import 文（try の中・1 行に複数の文・継続行も）と、文字列を直に渡した import_module・__import__ を拾う。
    変数で渡す import_module や exec は拾えない（今の tools/blender・アドオンには無い。足すときはその行き先を鍵に入れる）"""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                names.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
            f = node.func
            if (getattr(f, "id", None) or getattr(f, "attr", None)) in ("import_module", "__import__"):
                names.add(node.args[0].value.split(".")[0])
    return names


def _imported(path):
    """.py ファイルが import する最上位のモジュール名の集まり（import 文と import_module("…")・__import__("…")）"""
    try:
        with open(path, encoding="utf8", errors="replace") as f:
            text = f.read()
    except OSError:
        return set()
    try:
        return _imported_ast(ast.parse(text))
    except (SyntaxError, ValueError):
        pass
    names = set()
    for m in _IMPORT_RE.finditer(text):
        if m.group(1):
            names.add(m.group(1).split(".")[0])
        else:
            for part in m.group(2).split(","):
                names.add(part.split()[0].split(".")[0])
    names.update(m.group(1).split(".")[0] for m in _DYNAMIC_RE.finditer(text))
    return names


def tool_files(tools, roots):
    """tools/blender/ のうち、描く処理（roots の .py）が import でたどり着く物。絵を描かない道具（render_snapshot.py・render_slots.py・
    比べ・検査の道具、compare_flaky.txt など）は入れない（直しても全対象の「済み」が失効しない。#603）。
    たどり着いた最上位のモジュール（tools/blender/<名前>.py）と、パッケージ（tools/blender/<名前>/__init__.py。sheetlib）は
    その物から、さらに import する物も数える。パッケージは中身を全部入れる"""
    modules = {n[:-3]: os.path.join(tools, n) for n in os.listdir(tools) if n.endswith(".py") and n[:-3] not in NOT_DRAWING}
    packages = {n: os.path.join(tools, n) for n in os.listdir(tools) if os.path.isfile(os.path.join(tools, n, "__init__.py"))}
    found, pending = set(), []
    for root in roots:
        pending.extend(_imported(root))
    seen = set()
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        if name in modules:
            found.add(modules[name])
            pending.extend(_imported(modules[name]))
        elif name in packages:
            for path in _walk(packages[name]):
                found.add(path)
                if path.endswith(".py"):
                    pending.extend(_imported(path))
    return found


def input_files(addon, entry, tools, suffix):
    """鍵に入れるファイル。addon はアドオンのディレクトリ、entry は入口（addon からの相対）、tools は tools/blender、
    suffix は出力の大きさの後ろ（pak128 は空、256 は "256"）。tools/blender/ は、描く処理が import でたどり着く物だけ（tool_files）。
    sheetlib は、描く処理から import されなくても入れる（描く部品の置き場。入口が sys.path に入れて読む）"""
    found = set()
    for folder in (os.path.join(addon, "blender"), os.path.dirname(os.path.join(addon, entry))):
        found.update(_walk(folder))
    found.update(os.path.join(addon, n) for n in os.listdir(addon) if n.endswith(".py"))
    sheetlib = os.path.join(tools, "sheetlib")
    if os.path.isdir(sheetlib):
        found.update(_walk(sheetlib))
    found.update(tool_files(tools, [p for p in found if p.endswith(".py")]))
    for src in {"src", "src" + suffix}:  # dat はアイコンと車庫の床が読む
        folder = os.path.join(addon, src)
        if os.path.isdir(folder):
            found.update(os.path.join(folder, n) for n in os.listdir(folder) if n.endswith(".dat"))
    # 入口を blender/refine/x.py のように渡すと、区切りが混ざった同じファイルが 2 回入るので、abspath でそろえてから重ねを除く（#653）
    return sorted({os.path.abspath(p) for p in found if os.path.isfile(p)})


def input_key(addon, entry, tools, suffix, blender, env):
    """描くコードと設定の鍵（16 進の文字列）"""
    h = hashlib.sha256()

    def add(*parts):
        for p in parts:
            h.update(str(p).encode("utf8", "surrogateescape") + b"\0")

    for path in input_files(addon, entry, tools, suffix):
        add(os.path.relpath(path, addon).replace(os.sep, "/"), file_sha(path))
    add("entry", entry.replace(os.sep, "/"))
    for name in sorted(env):
        if name.startswith(("SHEET_", "AMI_")) and name not in IGNORED_ENV:
            add(name, env[name])
    if env.get("SHEET_DIMS"):
        add("dims", file_sha(os.path.join(addon, env["SHEET_DIMS"])))
    try:
        st = os.stat(blender)
        add("blender", blender, st.st_size, st.st_mtime_ns)
    except (OSError, TypeError):  # TypeError は Blender の場所が無い（None）とき
        add("blender", blender)
    return h.hexdigest()


def marker_dir(addon, pak_size):
    return os.path.join(addon, "work", "render_done", str(pak_size))


def clear(folder, target):
    """描き始める前に、印と読み書きの控えを消す。控えのパスを返す（子の環境変数 SHEET_FILE_LOG に渡す）"""
    os.makedirs(folder, exist_ok=True)
    log = os.path.join(folder, target + ".files")
    for path in (os.path.join(folder, target + ".json"), log, os.path.join(folder, target + ".parts")):
        if os.path.exists(path):
            os.remove(path)
    return log


def _middle(addon, path):
    """work/・work256/ の下の途中の物か。SHEET_LAYOUT・SHEET_ONLY の出力（work/layout・work/only）と、ラウンドの版の
    シート（work/rounds/…/src・src256。AMI の round.py。#886）は途中の物にしない"""
    parts = os.path.normcase(os.path.relpath(path, addon)).split(os.sep)
    if parts[:2] == ["work", "rounds"] and len(parts) > 3 and parts[-2] in ("src", "src256"):
        return False
    return parts[0].startswith("work") and not (len(parts) > 2 and parts[1] in ("layout", "only"))


def read_file_log(addon, log):
    """控えの行（"w\\t<パス>\\t"・"r\\t<パス>\\t<読んだ時の sha256>"）から、(書いたパスの集まり, {読んだパス: 最初に読んだ時の sha256})。
    途中の物（_middle）は数えない。無かった物の sha256 は None"""
    written, read = set(), {}
    if os.path.exists(log):
        with open(log, encoding="utf8", errors="replace") as f:
            for line in f:
                parts = line.rstrip("\n").split("\t")
                if len(parts) != 3 or _middle(addon, os.path.abspath(parts[1])):
                    continue
                path = os.path.abspath(parts[1])
                if parts[0] == "w":
                    written.add(path)
                else:
                    read.setdefault(path, parts[2] or None)
    return written, read


def cross_reads(addon, folder):
    """印の控え（folder の <対象>.files）から、{対象: {読んだシートを書いた別の対象: [そのシートの相対パス]}}。
    ほかの対象が書いたシートを読む対象は、描く順（render_after.py の AFTER）でその対象の後に並べる（#611）。
    途中の物（work/）は数えない（read_file_log と同じ）。書いた物が 2 つの対象にまたがるシートは、どちらも持ち主にする"""
    writers, reads = {}, {}
    if not os.path.isdir(folder):
        return {}
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".files"):
            continue
        target = name[:-len(".files")]
        written, read = read_file_log(addon, os.path.join(folder, name))
        for path in written:
            writers.setdefault(path, set()).add(target)
        reads[target] = read
    found = {}
    for target, read in reads.items():
        for path in read:
            for owner in writers.get(path, ()):
                if owner != target:
                    found.setdefault(target, {}).setdefault(owner, []).append(os.path.relpath(path, addon).replace(os.sep, "/"))
    return found


def write(folder, target, key, addon):
    """成功した対象の印を書く。出力の PNG が無ければ（描いていないかもしれないので）印を置かない。置いたら True。
    書いた物は描き終えた時の中身、読んだだけの物は読んだ時の中身を残す。書いた後に消した物（途中の一時の絵）は数えない"""
    written, read = read_file_log(addon, os.path.join(folder, target + ".files"))
    outputs = {p: file_sha(p) for p in written}
    temporary = {p for p, sha in outputs.items() if sha is None}
    if len(temporary) == len(outputs):
        return False
    kept = {p: sha for p, sha in {**read, **outputs}.items() if p not in temporary}
    files = {os.path.relpath(p, addon).replace(os.sep, "/"): sha for p, sha in kept.items()}
    path = os.path.join(folder, target + ".json")
    with open(path + ".tmp", "w", encoding="utf8") as f:
        json.dump({"key": key, "files": files}, f, indent=1)
    os.replace(path + ".tmp", path)
    return True


def is_done(folder, target, key, addon):
    try:
        with open(os.path.join(folder, target + ".json"), encoding="utf8") as f:
            data = json.load(f)
        files = data["files"]
        return data["key"] == key and bool(files) and all(file_sha(os.path.join(addon, p)) == s for p, s in files.items())
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return False


def skippable(targets, after, done):
    """飛ばせる対象（targets の順）。done(対象) が真でも、先に描く対象（after）をこの回に描き直すなら飛ばさない"""
    skip = {t for t in targets if done(t)}
    while True:
        redraw = set(targets) - skip
        drop = {t for t in skip if redraw.intersection(after.get(t, ()))}
        if not drop:
            return [t for t in targets if t in skip]
        skip -= drop
