"""版を配る前の組み立てと確かめを 1 本で流す（#1322。アドオンのディレクトリで）。

    python -X utf8 pack/release_check.py --version v1.9 --prev v1.7 --game-dir <addon_check> --base-port 47300 --std-dir <本家のフォルダ>

--game-dir・--base-port・--std-dir は環境変数 GAME_DIR・PORT・STD_DIR でも渡せる。ポートは base-port から 5 つ使う。
どちらのフォルダにも書き込まない（写しで起動する）。GitHub からは前の版の zip を取るだけで、リリースの作成・公開・タグ付けはしない。

段（順に流す）:
  prepare   前の版の zip（ami-<前の版> のリリース）を取って展開し、その版のタグの dat と敷く台本を work/old_dat/<前の版> に出す
  build     pack/build.py
  zip・zip-old        配る zip と旧描画位置の zip を組む（pack/release.py）
  verify・verify-old  zip を元のファイルと照らす（release.py --verify --prev）
  beta・beta-old      zip の pak を読ませて全部の物を敷く（ingame/beta_check.sh）
  save・save-old      前の版の保存データを開いて物の数を比べる（ingame/save_compare.sh）
  checkmap  zip の pak で、すべての物を見て回る検証マップを作る（ingame/checkmap.sh。#1349）。保存データと一覧は work/release/check/<版>/checkmap/
            （1 枚に入らない版は保存データが 2 つ以上になる。#1573）
  std       本家で起動できるか（pack/std_start.py）。--std-dir が無ければ「流していない」
prepare・build・zip・zip-old が落ちたら、後の段は使う物が無いので流さない。ほかの段は落ちても次を流す。
--only <段>... はその段だけを流す（前の回に作った物を使う。やり直し用。ほかの段は「流していない」）。

CI が組んだ zip を確かめる（#1368）: --zips <フォルダ> に ami-<版>.zip と ami-<版>-old.zip を置いて渡すと、自分では組まず、その zip を
確かめる。組む段と照合の段（build・zip・zip-old・verify・verify-old）は「流していない」になり、代わりに次の段が入る。
  unzip     渡した 2 つの zip を work/release/given/ に展開する。壊れた zip と、pak の並びが KINDS と違う zip は不合格。--only を付けても必ず流す
照合は CI が Release の下書きを作る前に済ませている前提で、ここでは流さない（手元で組んだ pak が CI の物と同じバイト列になるかは分かって
いないので、手元の dist/ とは照らせない）。流していない段が残るので、ほかが全部合格でも終了コードは 2。
beta・save・checkmap は手元の src/ の dat も読むので、その版のタグを持ち出した作業ツリーで流す。

Linux でゲームを動かす段を流す（#1369。.github/workflows/addon-ami-game-check.yml）: --game-dir に setup-cloud-game.sh --check が作ったフォルダを
渡す。起動の違いは ingame/game_lib.sh が OS で分ける。段ごとのゲームのログは <段>.simu/ に残し、数えない表示（EXPECTED）の件数を結果に添える。

手元と CI の比べ: 段の結果を、決まった順のテキストで work/release/check/<版>/compare/ に出す（どの OS でも同じ形。diff -r で比べる）。
  stages.tsv（段・合否・敷けた物の数）、save.tsv・save-old.tsv（物の名前〔車両と送電線の電線の升の行もある〕・前の版で敷いた数・開き直した数）、index.tsv・missing.tsv（検証マップ）
ゲームの 5 段を全部流す回は、始めに compare/ を消す。一部だけの回（--only）の合否は stages-only.tsv に出し、stages.tsv は上書きしない。

CI が配る zip を組む（.github/workflows/addon-ami-release.yml）: --pack は組む段と照合の段だけを流す。--prev は渡さない（前の版の zip を取る prepare の段を流さないので）。
終了コードは、その 5 つの段が全部合格なら 0、不合格があれば 1。

最後に段ごとの合否と zip の SHA-256 を出し、work/release/check/<版>/result.txt（--only・--pack は result-only.txt）にも書く（段の出力は同じ
フォルダの <段>.log）。
終了コード: 0 = 全部の段が合格（--pack は上のとおり）、1 = 不合格の段がある、2 = 不合格は無いが流していない段がある。
"""
import argparse
import glob
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile

import build  # pak の表（KINDS）は build.py を引く
import release  # zip の読みと差（read_zip・zip_diff）

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
sys.path.append(os.path.join(HERE, "ingame"))
import save_compare  # noqa: E402  物の数の読み（parse）

ADDON = "addons/ami"  # リポジトリの中の場所（前の版のタグから dat を取り出す）
STAGES = ("prepare", "build", "zip", "zip-old", "verify", "verify-old", "beta", "beta-old", "save", "save-old", "checkmap", "std")
PACK = ("build", "zip", "zip-old", "verify", "verify-old")  # 組む段と照合の段。--pack はこれだけを流し、--zips はこれを流さない
FATAL = ("prepare", "unzip", "build", "zip", "zip-old")  # 落ちたら後の段を流さない
GAME = ("beta", "beta-old", "save", "save-old", "checkmap")  # OTRP を動かす段
# 害が無いと分かっていて、合否では数えない表示（件数だけ残す。README の「カタログ」）
EXPECTED = (("踏切の読み込みの途中の表示", r"crossing_t::finish_rd:\s*way/ground missing"),)
PASS, FAIL, SKIP = "合格", "不合格", "流していない"
OLD = build.OLD_PAK[:-4]
MAIN = [k[:-4] for k in build.KINDS if k != build.OLD_PAK and k not in build.UNRELEASED]  # 配らない pak は zip に無い（#1702）
# 中で流す道具の動きを変える環境変数。残っていると、別の dat・pak・台本を使って「合格」になりうるので、外してから流す
DROP_ENV = ("SHEET_PAK_SIZE", "SHEET_LAYOUT", "BUILD_SKIP_MISSING", "PAKS", "BETA_NUT", "DAT_DIR", "SAVE_AS", "COUNT_OUT", "OLD_DAT_DIR",
            "OLD_NUT", "SAVE", "SAVE_FILE", "SETTINGS", "EXE", "GAME_ARGS", "PAKSET", "PAKSET_SRC", "COPY_DIRS", "NO_SETTINGS",
            "EXTRA_TEXTS", "DAYNIGHT_LEVEL", "GAME_KEEP", "OUT", "PREV", "BASE", "GAME_OS", "GAME_LOG_DIR", "CHECKMAP_MAX_ROWS")


class StageError(Exception):
    pass


def find_bash():
    """Git for Windows の bash（素の "bash" は、Windows では WSL の物に当たることがある）。環境変数 BASH があればそれを使う"""
    if os.environ.get("BASH"):
        return os.environ["BASH"]
    if os.name != "nt":
        return "bash"
    git = shutil.which("git")
    d = os.path.dirname(git) if git else ""
    while d and os.path.dirname(d) != d:
        path = os.path.join(d, "bin", "bash.exe")
        if os.path.isfile(path):
            return path
        d = os.path.dirname(d)
    return "bash"


class Run:
    def __init__(self, a):
        self.a = a
        self.log_dir = os.path.join(HERE, "work", "release", "check", a.version)
        folder = os.path.abspath(a.zips) if a.zips else "work/release"  # --zips は呼んだ場所からの相対で読む
        self.zips = {suffix: f"{folder}/ami-{a.version}{suffix}.zip" for suffix in ("", "-old")}
        self.unpacked = "work/release/given" if a.zips else "work/release"  # 展開した zip の置き場。渡された物と自分で組んだ物を混ぜない
        self.log = None
        self.compare = os.path.join(self.log_dir, "compare")
        self.laid = {}  # 段 → 敷けた物の数

    def cmd(self, args, env=None, cwd=HERE):
        """args を流し、出力を段のログに足す。終了コードが 0 でなければ StageError"""
        with open(self.log, "ab") as f:
            f.write(("$ " + " ".join(args) + "\n").encode("utf8"))
            f.flush()
            code = subprocess.run(args, cwd=cwd, env={**os.environ, "PYTHONUTF8": "1", **(env or {})},
                                  stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
        if code != 0:
            raise StageError(f"{os.path.basename(args[0])} が終了コード {code}")

    def py(self, script, *args):
        self.cmd([sys.executable, "-X", "utf8", script, *args])

    def paks(self, folder):
        """展開した zip の pak（アドオンのディレクトリからの相対。無ければ StageError）"""
        found = sorted(glob.glob(f"{folder}/pak128/*.pak", root_dir=HERE))
        if not found:
            raise StageError(f"{folder}/pak128/ に pak が無い（zip・unzip・prepare の段を先に流す）")
        return [p.replace("\\", "/") for p in found]

    def new_paks(self, suffix):
        return self.paks(f"{self.unpacked}/ami-{self.a.version}{suffix}")

    def prev_paks(self, suffix):
        return self.paks(f"work/release/prev/ami-{self.a.prev}{suffix}")

    # ここから段

    def prepare(self):
        prev, tag = self.a.prev, f"ami-{self.a.prev}"
        dest = os.path.join(HERE, "work", "release", "prev")
        names = [f"ami-{prev}.zip", f"ami-{prev}-old.zip"]
        os.makedirs(dest, exist_ok=True)
        self.cmd(["gh", "release", "download", tag, "-R", self.a.repo, "--dir", dest, "--clobber",
                  *[x for n in names for x in ("-p", n)]])
        for n in names:
            folder = os.path.join(dest, n[:-4])
            shutil.rmtree(folder, ignore_errors=True)
            with zipfile.ZipFile(os.path.join(dest, n)) as z:
                z.extractall(folder)
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=HERE, capture_output=True, check=True).stdout.decode("utf8").strip()
        if subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}"], cwd=top, capture_output=True).returncode:
            self.cmd(["git", "fetch", "origin", "tag", tag, "--no-tags"], cwd=top)
        r = subprocess.run(["git", "archive", f"refs/tags/{tag}:{ADDON}", "src", "ingame/beta_check.nut"], cwd=top, capture_output=True)
        if r.returncode:
            raise StageError(f"git archive {tag} が失敗: {r.stderr.decode('utf8', 'replace').strip()}")
        old = os.path.join(HERE, "work", "old_dat", prev)
        shutil.rmtree(old, ignore_errors=True)
        with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
            t.extractall(old, filter="data")

    def unzip(self):
        """--zips の 2 つの zip を展開する。どちらも読めて、pak の並びが合うと分かってから、前の回の展開を消す"""
        notes, files = [], {}
        for suffix, path in self.zips.items():
            files[suffix] = self.read_zip(path)
            paks = sorted(n[len("pak128/"):-len(".pak")] for n in files[suffix] if re.fullmatch(r"pak128/[^/]+\.pak", n))
            want = sorted([OLD] if suffix else MAIN)
            if paks != want:
                raise StageError(f"{path} の pak が KINDS と合わない: 足りない {sorted(set(want) - set(paks))}・余分 {sorted(set(paks) - set(want))}")
        for suffix, path in self.zips.items():
            folder = os.path.join(HERE, self.unpacked, f"ami-{self.a.version}{suffix}")
            shutil.rmtree(folder, ignore_errors=True)
            with zipfile.ZipFile(path) as z:
                z.extractall(folder)
            note = f"{os.path.basename(path)} {len(files[suffix])} ファイル"
            prev = os.path.join(HERE, "work", "release", "prev", f"ami-{self.a.prev}{suffix}.zip")
            if os.path.isfile(prev):
                gone = release.zip_diff(self.read_zip(prev), files[suffix])[1]
                with open(self.log, "a", encoding="utf8") as f:
                    f.write("".join(f"{os.path.basename(path)} で無くなった: {n}\n" for n in gone))
                note += f"（前の版から無くなった {len(gone)}。名前は {self.log}）"
            notes.append(note)
        return "・".join(notes)

    @staticmethod
    def read_zip(path):
        try:
            return release.read_zip(path)
        except SystemExit as e:  # release.py は読めないと終わるので、段の不合格に直す
            raise StageError(str(e.code)) from None

    def build(self):
        self.py("pack/build.py")

    def zip(self, suffix="", extra=()):
        paks = [OLD] if suffix else MAIN
        self.py("pack/release.py", "--version", self.a.version + suffix, "--paks", *paks, *extra, "--extract")

    def zip_old(self):
        self.zip("-old", ("--readme", "release/readme_old.txt", "--no-thumbnail"))

    def verify(self, suffix="", extra=()):
        paks = [OLD] if suffix else MAIN
        self.py("pack/release.py", "--version", self.a.version + suffix, "--paks", *paks, *extra, "--verify",
                *(["--prev", f"work/release/prev/ami-{self.a.prev}{suffix}.zip"] if self.a.prev else []))
        with open(self.log, encoding="utf8", errors="replace") as f:
            found = re.search(r"無くなった (\d+)", f.read())
        return f"前の版から無くなったファイル {found.group(1)}（名前は {self.log}）" if found else ""

    def verify_old(self):
        return self.verify("-old", ("--readme", "release/readme_old.txt", "--no-thumbnail"))

    def game(self, script, offset, env):
        """ゲームの段を流し、結果に添える文字を返す"""
        if not self.a.game_dir or not self.a.base_port:
            raise StageError("--game-dir と --base-port が要る")
        env = {"GAME_DIR": self.a.game_dir.replace("\\", "/"), "PORT": str(self.a.base_port + offset), "GAME_KEEP": "", **env}
        if os.name == "nt":
            self.cmd([find_bash(), "-o", "igncr", script], env=env)
            return self.count_laid()
        logs = os.path.splitext(self.log)[0] + ".simu"
        shutil.rmtree(logs, ignore_errors=True)
        try:
            self.cmd([find_bash(), script], env={**env, "GAME_LOG_DIR": logs})  # igncr は Windows の bash だけにある
        finally:
            seen = self.count_expected(logs)
        return "・".join(x for x in (self.count_laid(), seen) if x)

    def count_laid(self):
        """段のログから、敷けた物の数（beta_check.nut の返り値の 1 行目）を読む"""
        with open(self.log, encoding="utf8", errors="replace") as f:
            found = re.search(r"^ok (\d+) items", f.read(), flags=re.M)
        if not found:
            return ""
        self.laid[os.path.splitext(os.path.basename(self.log))[0]] = found.group(1)
        return f"敷けた物 {found.group(1)}"

    def count_expected(self, logs):
        """数えない表示の件数を段のログに足し、結果に添える文字を返す"""
        notes = []
        for path in sorted(glob.glob(os.path.join(logs, "*.log"))):
            with open(path, encoding="utf8", errors="replace") as f:
                text = f.read()
            counts = [(label, len(re.findall(pattern, text))) for label, pattern in EXPECTED]
            notes += [f"{label} {n} 件（{os.path.basename(path)}）" for label, n in counts if n]
        with open(self.log, "a", encoding="utf8") as f:
            f.write("".join(f"[check] 合否では数えない: {n}\n" for n in notes))
        return "数えない表示: " + "・".join(notes) if notes else ""

    def write_compare(self, name, rows):
        os.makedirs(self.compare, exist_ok=True)
        with open(os.path.join(self.compare, name), "w", encoding="utf8", newline="\n") as f:
            f.write("".join("\t".join(str(v) for v in row) + "\n" for row in rows))

    def clear(self, *paths):
        """前の回の結果が、落ちた回の物として残らないように消す"""
        for path in paths:
            if os.path.isfile(path):
                os.remove(path)

    def beta(self, suffix="", offset=0):
        return self.game("ingame/beta_check.sh", offset, {"PAKS": " ".join(self.new_paks(suffix))})

    def beta_old(self):
        return self.beta("-old", 1)

    def save(self, suffix="", offset=2):
        name = f"save{suffix}.tsv"
        out = os.path.join(HERE, "work", "save_compare", str(self.a.base_port + offset))  # save_compare.sh の出力
        texts = [os.path.join(out, n) for n in ("before.txt", "after.txt")]
        self.clear(os.path.join(self.compare, name), *texts)
        compat = f"{self.unpacked}/ami-{self.a.version}{suffix}/pak128/compat.tab"  # 旧描画位置の zip には無い
        try:
            return self.game("ingame/save_compare.sh", offset, {
                "OLD_DAT_DIR": f"work/old_dat/{self.a.prev}/src", "OLD_NUT": f"work/old_dat/{self.a.prev}/ingame/beta_check.nut",
                "OLD_PAKS": " ".join(self.prev_paks(suffix)), "NEW_PAKS": " ".join(self.new_paks(suffix)),
                "COMPAT": compat if os.path.isfile(os.path.join(HERE, compat)) else "",
                "REMOVED": "checks/released_names.tsv"})
        finally:
            counts = []
            for path in texts:
                if os.path.isfile(path):
                    with open(path, encoding="utf8", errors="replace") as f:
                        counts.append(save_compare.parse(f.read()))
            if len(counts) == 2:
                self.write_compare(name, [("name", "before", "after"),
                                          *((k, counts[0][k], counts[1][k]) for k in sorted(set(counts[0]) | set(counts[1])))])

    def save_old(self):
        return self.save("-old", 3)

    def checkmap(self):
        out = f"work/release/check/{self.a.version}/checkmap"
        lists = ("index.tsv", "missing.tsv")
        self.clear(*[os.path.join(d, n) for d in (self.compare, os.path.join(HERE, out)) for n in lists])
        try:
            note = self.game("ingame/checkmap.sh", 4, {"VERSION": self.a.version, "PREV": f"ami-{self.a.prev}", "OUT": out,
                                                       "PAKS": " ".join(self.new_paks("") + self.new_paks("-old"))})
        finally:
            for n in lists:
                path = os.path.join(HERE, out, n)
                if os.path.isfile(path):
                    os.makedirs(self.compare, exist_ok=True)
                    shutil.copy(path, os.path.join(self.compare, n))
        saves = len(glob.glob("*.sve", root_dir=os.path.join(HERE, out)))
        return "・".join(x for x in (f"保存データ {saves} 枚と一覧は {out}/", note) if x)

    def std(self):
        # 遊ぶ人は両方の zip を同じフォルダに入れることがあるので、旧描画位置の pak も一緒に読ませる
        paks = self.new_paks("") + self.new_paks("-old")
        self.py("pack/std_start.py", "--game-dir", self.a.std_dir, "--paks", *paks,
                "--work", "work/release/check/std_start", "--wait", str(self.a.std_wait))


def run_stages(run, only, std_dir, zips=None, why="--only に無い"):
    """段を順に流して {段: (合否, 理由)} を返す。why は only に無い段の理由"""
    results, stopped = {}, None
    # unzip は --zips のときだけある。渡した zip と違う物を確かめないように、--only に無くても流す
    for name in STAGES if not zips else (STAGES[0], "unzip", *STAGES[1:]):
        if zips and name in PACK:
            results[name] = (SKIP, "--zips の zip は CI で組んで照合した前提。ここでは確かめていない")
        elif only and name not in only and name != "unzip":
            results[name] = (SKIP, why)
        elif stopped:
            results[name] = (SKIP, f"{stopped} が落ちた")
        elif name == "std" and not std_dir:
            results[name] = (SKIP, "--std-dir が無い")
        else:
            print(f"[check] {name} …", flush=True)
            run.log = os.path.join(run.log_dir, name + ".log")
            open(run.log, "wb").close()
            try:
                results[name] = (PASS, getattr(run, name.replace("-", "_"))() or "")
            except Exception as e:  # 段が落ちた理由は何でも不合格にする
                results[name] = (FAIL, f"{e}（{run.log}）")
                with open(run.log, encoding="utf8", errors="replace") as f:
                    print("".join(f.readlines()[-20:]), end="")
                if name in FATAL:
                    stopped = name
            print(f"[check] {name}: {results[name][0]}", flush=True)
    return results


def exit_code(results):
    states = {state for state, _ in results.values()}
    return 1 if FAIL in states else 2 if SKIP in states else 0


def report(run, results):
    lines = [f"[check] AMI {run.a.version}（前の版 {run.a.prev or 'なし'}）の結果"]
    lines += [f"[check]   {name:<10} {state}{'  ' + why if why else ''}" for name, (state, why) in results.items()]
    for suffix, path in run.zips.items():
        full = os.path.join(HERE, path)
        stage = "zip" + suffix
        if results[stage][0] == FAIL or results.get("build", ("",))[0] == FAIL:
            continue  # 組めなかったときに、前の回の zip の値を出さない
        if os.path.isfile(full):
            with open(full, "rb") as f:
                note = "（--zips で渡した物）" if run.a.zips else "" if results[stage][0] == PASS else "（前の回に組んだ物）"
                lines.append(f"[check] SHA-256 {hashlib.sha256(f.read()).hexdigest()}  {os.path.basename(path)}{note}")
    code = exit_code({k: v for k, v in results.items() if k in PACK} if run.a.pack else results)
    passed = PASS + "（組み立てと照合だけ。ほかの段は流していない）" if run.a.pack else PASS
    lines.append("[check] 合否: " + {0: passed, 1: FAIL, 2: "不合格の段は無いが、流していない段がある"}[code])
    return lines, code


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", required=True, help="配る版（例 v1.9）")
    ap.add_argument("--prev", help="比べる前の版（例 v1.7。タグ ami-<版> のリリースがある物）。--pack のほかは要る")
    ap.add_argument("--game-dir", default=os.environ.get("GAME_DIR"), help="OTRP の検証用のフォルダ（addon_check）")
    ap.add_argument("--base-port", type=int, default=int(os.environ.get("PORT") or 0), help="MCP のポート（ここから 5 つ）")
    ap.add_argument("--std-dir", default=os.environ.get("STD_DIR"), help="本家のフォルダ（無ければ std の段は流さない）")
    ap.add_argument("--std-wait", type=float, default=60, help="本家が落ちないことを見る秒数")
    ap.add_argument("--repo", default="128na/simutrans-addon-dev", help="前の版の zip を取るリポジトリ")
    ap.add_argument("--only", nargs="+", choices=STAGES, help="この段だけを流す")
    ap.add_argument("--zips", metavar="フォルダ", help="自分では組まず、このフォルダの ami-<版>.zip・ami-<版>-old.zip（CI が組んだ物）を確かめる")
    ap.add_argument("--pack", action="store_true", help="zip を組んで照合する段だけを流す（CI 用。--prev は渡さない）")
    a = ap.parse_args(argv)
    if a.pack and (a.only or a.zips or a.prev):
        ap.error("--pack は --only・--zips・--prev と一緒に使えない")
    if not a.prev and not a.pack:
        ap.error("--prev が要る")
    if a.zips and set(a.only or ()) & set(PACK):
        ap.error(f"--zips では {'・'.join(PACK)} の段を流さない（--only から外す）")

    dropped = [k for k in DROP_ENV if os.environ.pop(k, None) is not None]
    if dropped:
        print(f"[check] 環境変数は外して流す: {' '.join(dropped)}")

    run = Run(a)
    os.makedirs(run.log_dir, exist_ok=True)
    # --only の結果は、全部の段を流した回の結果に上書きしない
    result = os.path.join(run.log_dir, "result-only.txt" if a.only or a.pack else "result.txt")
    if os.path.exists(result):
        os.remove(result)  # 途中で止まったときに、前の回の結果が残らないようにする
    full = not a.pack and set(GAME) <= set(a.only or STAGES)
    if full:
        shutil.rmtree(run.compare, ignore_errors=True)
    if a.pack:
        results = run_stages(run, PACK, a.std_dir, why="--pack では流さない")
    else:
        results = run_stages(run, a.only, a.std_dir, a.zips)
    lines, code = report(run, results)
    if not a.pack:
        run.write_compare("stages.tsv" if full else "stages-only.tsv", [("stage", "result", "laid"), *((n, results[n][0], run.laid.get(n, "")) for n in GAME)])
    with open(result, "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(code)


if __name__ == "__main__":
    main()
