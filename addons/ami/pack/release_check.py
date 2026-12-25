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
  std       本家で起動できるか（pack/std_start.py）。--std-dir が無ければ「流していない」
prepare・build・zip・zip-old が落ちたら、後の段は使う物が無いので流さない。ほかの段は落ちても次を流す。
--only <段>... はその段だけを流す（前の回に作った物を使う。やり直し用。ほかの段は「流していない」）。

最後に段ごとの合否と zip の SHA-256 を出し、work/release/check/<版>/result.txt（--only は result-only.txt）にも書く（段の出力は同じ
フォルダの <段>.log）。
終了コード: 0 = 全部の段が合格、1 = 不合格の段がある、2 = 不合格は無いが流していない段がある。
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

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
ADDON = "addons/ami"  # リポジトリの中の場所（前の版のタグから dat を取り出す）
STAGES = ("prepare", "build", "zip", "zip-old", "verify", "verify-old", "beta", "beta-old", "save", "save-old", "checkmap", "std")
FATAL = ("prepare", "build", "zip", "zip-old")  # 落ちたら後の段を流さない
PASS, FAIL, SKIP = "合格", "不合格", "流していない"
OLD = build.OLD_PAK[:-4]
MAIN = [k[:-4] for k in build.KINDS if k != build.OLD_PAK]
# 中で流す道具の動きを変える環境変数。残っていると、別の dat・pak・台本を使って「合格」になりうるので、外してから流す
DROP_ENV = ("SHEET_PAK_SIZE", "SHEET_LAYOUT", "BUILD_SKIP_MISSING", "PAKS", "BETA_NUT", "DAT_DIR", "SAVE_AS", "COUNT_OUT", "OLD_DAT_DIR",
            "OLD_NUT", "SAVE", "SAVE_FILE", "SETTINGS", "EXE", "GAME_ARGS", "PAKSET", "PAKSET_SRC", "COPY_DIRS", "NO_SETTINGS",
            "EXTRA_TEXTS", "DAYNIGHT_LEVEL", "GAME_KEEP", "OUT", "PREV", "BASE")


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
        self.zips = {"": f"work/release/ami-{a.version}.zip", "-old": f"work/release/ami-{a.version}-old.zip"}
        self.log = None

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
            raise StageError(f"{folder}/pak128/ に pak が無い（zip・prepare の段を先に流す）")
        return [p.replace("\\", "/") for p in found]

    def new_paks(self, suffix):
        return self.paks(f"work/release/ami-{self.a.version}{suffix}")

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
                "--prev", f"work/release/prev/ami-{self.a.prev}{suffix}.zip")
        with open(self.log, encoding="utf8", errors="replace") as f:
            found = re.search(r"無くなった (\d+)", f.read())
        return f"前の版から無くなったファイル {found.group(1)}（名前は {self.log}）" if found else ""

    def verify_old(self):
        return self.verify("-old", ("--readme", "release/readme_old.txt", "--no-thumbnail"))

    def game(self, script, offset, env):
        if not self.a.game_dir or not self.a.base_port:
            raise StageError("--game-dir と --base-port が要る")
        env = {"GAME_DIR": self.a.game_dir.replace("\\", "/"), "PORT": str(self.a.base_port + offset), "GAME_KEEP": "", **env}
        self.cmd([find_bash(), "-o", "igncr", script], env=env)

    def beta(self, suffix="", offset=0):
        self.game("ingame/beta_check.sh", offset, {"PAKS": " ".join(self.new_paks(suffix))})

    def beta_old(self):
        self.beta("-old", 1)

    def save(self, suffix="", offset=2):
        self.game("ingame/save_compare.sh", offset, {
            "OLD_DAT_DIR": f"work/old_dat/{self.a.prev}/src", "OLD_NUT": f"work/old_dat/{self.a.prev}/ingame/beta_check.nut",
            "OLD_PAKS": " ".join(self.prev_paks(suffix)), "NEW_PAKS": " ".join(self.new_paks(suffix))})

    def save_old(self):
        self.save("-old", 3)

    def checkmap(self):
        out = f"work/release/check/{self.a.version}/checkmap"
        self.game("ingame/checkmap.sh", 4, {"VERSION": self.a.version, "PREV": f"ami-{self.a.prev}", "OUT": out,
                                            "PAKS": " ".join(self.new_paks("") + self.new_paks("-old"))})
        return f"保存データと一覧は {out}/"

    def std(self):
        # 遊ぶ人は両方の zip を同じフォルダに入れることがあるので、旧描画位置の pak も一緒に読ませる
        paks = self.new_paks("") + self.new_paks("-old")
        self.py("pack/std_start.py", "--game-dir", self.a.std_dir, "--paks", *paks,
                "--work", "work/release/check/std_start", "--wait", str(self.a.std_wait))


def run_stages(run, only, std_dir):
    """段を順に流して {段: (合否, 理由)} を返す"""
    results, stopped = {}, None
    for name in STAGES:
        if only and name not in only:
            results[name] = (SKIP, "--only に無い")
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
    lines = [f"[check] AMI {run.a.version}（前の版 {run.a.prev}）の結果"]
    lines += [f"[check]   {name:<10} {state}{'  ' + why if why else ''}" for name, (state, why) in results.items()]
    for suffix, path in run.zips.items():
        full = os.path.join(HERE, path)
        stage = "zip" + suffix
        if results[stage][0] == FAIL or results.get("build", ("",))[0] == FAIL:
            continue  # 組めなかったときに、前の回の zip の値を出さない
        if os.path.isfile(full):
            with open(full, "rb") as f:
                note = "" if results[stage][0] == PASS else "（前の回に組んだ物）"
                lines.append(f"[check] SHA-256 {hashlib.sha256(f.read()).hexdigest()}  {os.path.basename(path)}{note}")
    code = exit_code(results)
    lines.append("[check] 合否: " + {0: PASS, 1: FAIL, 2: "不合格の段は無いが、流していない段がある"}[code])
    return lines, code


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", required=True, help="配る版（例 v1.9）")
    ap.add_argument("--prev", required=True, help="比べる前の版（例 v1.7。タグ ami-<版> のリリースがある物）")
    ap.add_argument("--game-dir", default=os.environ.get("GAME_DIR"), help="OTRP の検証用のフォルダ（addon_check）")
    ap.add_argument("--base-port", type=int, default=int(os.environ.get("PORT") or 0), help="MCP のポート（ここから 5 つ）")
    ap.add_argument("--std-dir", default=os.environ.get("STD_DIR"), help="本家のフォルダ（無ければ std の段は流さない）")
    ap.add_argument("--std-wait", type=float, default=60, help="本家が落ちないことを見る秒数")
    ap.add_argument("--repo", default="128na/simutrans-addon-dev", help="前の版の zip を取るリポジトリ")
    ap.add_argument("--only", nargs="+", choices=STAGES, help="この段だけを流す")
    a = ap.parse_args(argv)

    dropped = [k for k in DROP_ENV if os.environ.pop(k, None) is not None]
    if dropped:
        print(f"[check] 環境変数は外して流す: {' '.join(dropped)}")

    run = Run(a)
    os.makedirs(run.log_dir, exist_ok=True)
    # --only の結果は、全部の段を流した回の結果に上書きしない
    result = os.path.join(run.log_dir, "result-only.txt" if a.only else "result.txt")
    if os.path.exists(result):
        os.remove(result)  # 途中で止まったときに、前の回の結果が残らないようにする
    lines, code = report(run, run_stages(run, a.only, a.std_dir))
    with open(result, "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(code)


if __name__ == "__main__":
    main()
