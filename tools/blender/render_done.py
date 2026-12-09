"""render_parallel.py の「済み」の印（#571）。止まった回を、描き終えた対象を飛ばして続けるためのもの。Blender は使わない。

印は work/render_done/<pak の大きさ>/<対象>.json。対象が成功した（Blender が終了コード 0 で、ログに Traceback が無い）ときに書き、
描き始める前に消す。次の全部がそろうときだけ「済み」と数える。
- 描くコードと設定の鍵（input_key）が今と同じ: tools/blender/、アドオンの blender/・直下の .py・入口のフォルダ、src の dat、
  出力が変わる環境変数（SHEET_・AMI_ で始まる物。SHEET_DIMS はファイルの中身も）、Blender の実行ファイル
- その対象が書いた PNG と、読んだ PNG（work の途中の物は除く）が、描き終えたときと同じ中身（sha256）
読み書きした PNG は、sheetlib の load_rgba8・save_rgb・save_rgba が、環境変数 SHEET_FILE_LOG のファイルに書き足す。
"""
import hashlib
import json
import os

LOG_ENV = "SHEET_FILE_LOG"
# 出力を変えない環境変数（描く並べ方・場所の指定）
IGNORED_ENV = {"SHEET_JOBS", "SHEET_SLOTS", "SHEET_SLOT_DIR", "SHEET_PRIORITY", "SHEET_BLENDER", LOG_ENV}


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


def input_files(addon, entry, tools, suffix):
    """鍵に入れるファイル。addon はアドオンのディレクトリ、entry は入口（addon からの相対）、tools は tools/blender、
    suffix は出力の大きさの後ろ（pak128 は空、256 は "256"）"""
    found = set()
    for folder in (tools, os.path.join(addon, "blender"), os.path.dirname(os.path.join(addon, entry))):
        found.update(_walk(folder))
    found.update(os.path.join(addon, n) for n in os.listdir(addon) if n.endswith(".py"))
    for src in {"src", "src" + suffix}:  # dat はアイコンと車庫の床が読む
        folder = os.path.join(addon, src)
        if os.path.isdir(folder):
            found.update(os.path.join(folder, n) for n in os.listdir(folder) if n.endswith(".dat"))
    return sorted(os.path.abspath(p) for p in found if os.path.isfile(p))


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
    except OSError:
        add("blender", blender)
    return h.hexdigest()


def marker_dir(addon, pak_size):
    return os.path.join(addon, "work", "render_done", str(pak_size))


def clear(folder, target):
    """描き始める前に、印と読み書きの控えを消す。控えのパスを返す（子の環境変数 SHEET_FILE_LOG に渡す）"""
    os.makedirs(folder, exist_ok=True)
    log = os.path.join(folder, target + ".files")
    for path in (os.path.join(folder, target + ".json"), log):
        if os.path.exists(path):
            os.remove(path)
    return log


def _middle(addon, path):
    """work/・work256/ の下の途中の物か。SHEET_LAYOUT・SHEET_ONLY の出力（work/layout・work/only）は途中の物にしない"""
    parts = os.path.normcase(os.path.relpath(path, addon)).split(os.sep)
    return parts[0].startswith("work") and not (len(parts) > 2 and parts[1] in ("layout", "only"))


def read_file_log(addon, log):
    """控えの行（"w\\t<パス>"・"r\\t<パス>"）から、(印に残すパス, 出力を書いたか)。途中の物（_middle）は数えない"""
    written, read = set(), set()
    if os.path.exists(log):
        with open(log, encoding="utf8", errors="replace") as f:
            for line in f:
                kind, _, path = line.rstrip("\n").partition("\t")
                if path:
                    (written if kind == "w" else read).add(os.path.abspath(path))
    written = {p for p in written if not _middle(addon, p)}
    return sorted(written | {p for p in read if not _middle(addon, p)}), bool(written)


def write(folder, target, key, addon):
    """成功した対象の印を書く。PNG を何も書いていなければ（描いていないかもしれないので）印を置かない。置いたら True"""
    paths, wrote = read_file_log(addon, os.path.join(folder, target + ".files"))
    if not wrote:
        return False
    files = {os.path.relpath(p, addon).replace(os.sep, "/"): file_sha(p) for p in paths}
    if None in files.values():
        return False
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
