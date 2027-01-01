"""変えたファイルから、push の前に流すテストと検査を選んで並べて流す（#1656）。

    python -X utf8 tools/ci/pick_tests.py                  # origin/main からの差分（未コミット・未追跡も）
    python -X utf8 tools/ci/pick_tests.py --list           # 選んだ物と理由だけを出す（流さない）
    python -X utf8 tools/ci/pick_tests.py --files a b ...  # 差分の代わりに、ファイルを名指しする
    python -X utf8 tools/ci/pick_tests.py --all            # 長い物も CI に任せずに、選んだ物を全部流す
    オプション: --base <比べる先>（既定 origin/main）、--jobs <並べる本数>

手元の早い気付きのための道具で、CI の代わりにしない。CI は check.sh と各 workflow で全部を流す。
dat_linter・pak 作り・本体での読み込み（check_pak_load.py）・作った pak の欠けと参照先（check_pak_refs.py）と、check.sh の中に直に書いた sh の検査は、ここでは流さない。
1 つでも落ちたら終了コード 1。

選び方（下から順に直す。検査を足したときは CHECKS に 1 行足す。テストは足すだけで選ばれる。長い物は DIRECT）:
  1. テスト（test_*.py）: 変えたファイル自身、名前（foo.py → test_foo*.py）、import（間に入るモジュールもたどる）、
     中身に変えたファイルの名前か、AMI のデータのフォルダ（src・ingame など。DATA_DIRS）が書いてある。
  2. 検査: CHECKS の行。パターンに当たるか、検査のスクリプトが変えたモジュールを import していれば流す。
  3. TABLE: 1 と 2 で拾えないテスト。
  どれにも当たらないファイルは、名前を出して知らせる。

長い物（DIRECT。#2068）は、選んでも、直接の対象かテスト・検査自身を変えていなければ手元では流さず、「CI で流す: …」と名前を出す。
その変更で PR の CI が流れないとき（workflow の paths に当たらない）は、手元で流す。
"""

import argparse
import fnmatch
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_tests

ROOT = Path(__file__).resolve().parents[2]
AMI = "addons/ami"
TEST_DIRS = (f"{AMI}/tests", "tools/ci")
DATA_DIRS = ("src", "ingame", "release", "changes", "script_tools", "docs")  # AMI の直下。テストが中身に書くフォルダの名前
CODE_DIRS = (AMI, "tools")  # import をたどる範囲

SRC = f"{AMI}/src/*"
DATS = (f"{AMI}/src/*.dat", f"{AMI}/blender/*.py")  # ami_dat の出力と dat を読む検査が見る物
SHEETS = (SRC,)

# 検査: 名前 -> (当たるパターン, コマンドの列, 前に自己テスト（--self-test）も流すか。check.sh と同じ)
# コマンドの最初が検査のスクリプト（import をたどる起点。{ami} は addons/ami）
CHECKS = {
    "check_cells": (SHEETS + (f"{AMI}/src/*.dat", f"{AMI}/checks/check_cells.allow.txt"), ["{ami}/checks/check_cells.py"], True),
    "check_released_names": ((f"{AMI}/src/*.dat", f"{AMI}/blender/landmark_names.py", f"{AMI}/checks/released_names.tsv"),
                             ["{ami}/checks/check_released_names.py"], False),
    "check_depot": (SHEETS, ["{ami}/checks/check_depot.py"], False),
    "check_embankment": (SHEETS, ["{ami}/checks/check_embankment.py"], False),
    "check_planter_seam": (SHEETS, ["{ami}/checks/check_planter_seam.py"], False),
    "check_tunnel": (SHEETS, ["{ami}/checks/check_tunnel.py"], False),
    "check_snow_edge": (SHEETS, ["{ami}/checks/check_snow_edge.py"], True),
    "check_curve_join": (SHEETS, ["{ami}/checks/check_curve_join.py"], True),
    "check_slope_seam": (SHEETS, ["{ami}/checks/check_slope_seam.py"], True),
    "check_wall_foot": (SHEETS, ["{ami}/checks/check_wall_foot.py"], True),
    "check_wall_corner": (SHEETS, ["{ami}/checks/check_wall_corner.py"], True),
    "check_deck_edge": (SHEETS, ["{ami}/checks/check_deck_edge.py"], True),
    "check_flat": (SHEETS + (f"{AMI}/src/*.dat", f"{AMI}/checks/check_flat.txt"), ["{ami}/checks/check_flat.py", "--base", "origin/main"], False),
    "check_crossing": (SHEETS, ["{ami}/checks/check_crossing.py"], False),
    "check_icons": (SHEETS, ["{ami}/checks/check_icons.py", "--jobs", "auto"], False),
    "check_icon_cards": (SHEETS + (f"{AMI}/checks/check_icon_cards.txt",), ["{ami}/checks/check_icon_cards.py"], True),
    "check_ground_mask": (("tools/blender/sheetlib/*",), ["tools/blender/check_ground_mask.py"], False),
    "check_tram_band": ((), ["{ami}/checks/check_tram_band.py"], False),
    "check_texts": (DATS + (f"{AMI}/release/*",), ["{ami}/checks/check_texts.py"], True),
    "check_beta": (DATS + (f"{AMI}/ingame/beta_check.*",), ["{ami}/checks/check_beta.py"], True),
    "check_crossing_sample": ((f"{AMI}/ingame/crossing*", f"{AMI}/ingame/sample_spots.sh"), ["{ami}/checks/check_crossing_sample.py"], True),
    "dat の書き忘れ（128）": ((f"{AMI}/src/*.dat", f"{AMI}/blender/*", "tools/blender/*.py"), ["{ami}/blender/dat_check.py", "{ami}/src", "128"], False),
    "dat_lint_extra（src/）": ((f"{AMI}/src/*.dat", "tools/dat_lint_extra/*"), ["tools/dat_lint_extra/dat_lint_extra.py", "{ami}/src"], True),
    "lineup": (DATS, ["{ami}/pack/lineup.py", "--check"], True),
    "lineup_page": (DATS + (f"{AMI}/release/readme.txt",), ["{ami}/pack/lineup_page.py", "--check"], False),
    "gallery_page": (DATS + (f"{AMI}/gallery/*", f"{AMI}/release/text/*"), ["{ami}/pack/gallery_page.py", "--check"], False),
    "release": (DATS + (f"{AMI}/release/*", f"{AMI}/checks/check_icon_cards.txt", f"{AMI}/ingame/game_lib.sh"), ["{ami}/pack/release.py", "--check"], True),
    "changelog": ((f"{AMI}/changes/*",), ["{ami}/pack/changelog.py", "--version", "v0.0", "--check"], False),
    "icons_config": ((), ["{ami}/blender/icons_config.py"], False),
    "checkmap": (DATS + (f"{AMI}/ingame/checkmap*", f"{AMI}/ingame/catalog.py", f"{AMI}/ingame/beta_check.nut"), ["{ami}/ingame/checkmap.py", "--self-test"], False),
    "checkmap --plan": (DATS + (f"{AMI}/ingame/checkmap*", f"{AMI}/ingame/catalog.py", f"{AMI}/ingame/beta_check.nut"),
                        ["{ami}/ingame/checkmap.py", "--plan", "--out", "{ami}/work/checkmap/plan"], False),
    "check_lib": ((), ["{ami}/blender/check_lib.py", "--self-test"], False),
    "catalog（ingame）": ((), ["{ami}/ingame/catalog.py", "--self-test"], False),
    "checkmap_shot": ((), ["{ami}/ingame/checkmap_shot.py", "--self-test"], False),
    "month_wait": ((), ["{ami}/ingame/month_wait.py", "--self-test"], False),
    "shoot": ((), ["{ami}/ingame/shoot.py", "--self-test"], False),
    "vehicle_shot": ((), ["{ami}/ingame/vehicle_shot.py", "--self-test"], False),
    "screen_lines": ((), ["tools/blender/screen_lines.py", "--self-test"], False),
    "screen_cells": ((), ["tools/blender/screen_cells.py", "--self-test"], False),
    "md_links": (("*.md", "addons/*/docs/*", "docs/*"), ["tools/ci/check_md_links.py"], False),
}
# 1・2 で拾えないテスト（パターン -> テスト）
TABLE = (
    ((f"{AMI}/blender/*.py", "tools/blender/*.py"), f"{AMI}/tests/test_module_refs.py"),
    ((f"{AMI}/src/*",), "tools/ci/test_render_order.py"),  # 画像の有無から描く対象を作る
    (("*.md", f"{AMI}/src/*.dat", f"{AMI}/checks/check_icon_cards.txt", "tools/blender/sheetlib/*.py"), "tools/ci/test_doc_lists.py"),  # 手で写した一覧（icons.md の字・README の名前の表・sheetlib の説明）
)
ALWAYS = ("tools/ci/test_line_endings.py",)
SAMPLES = ("test_pick_tests.py",)  # 見本のファイル名が中身にあるだけのテスト（中身の一致では選ばない）

# 15 秒ほどを超える物の目安（秒。2026-12-31、手元の Windows 24 コアで 12 本並べ、ほかの作業と重なった 2〜3 回から）。始める前に出し、長い物から始める
SLOW = {"test_paddy_sheet.py": 232, "test_check_sh.py": 210, "test_worn_road.py": 170, "test_sheet_dims_defaults.py": 160, "test_airport_marks.py": 122,
        "test_airport_grain.py": 80, "test_render_snapshot.py": 80, "check_wall_foot": 77, "test_render_busy.py": 73, "test_check_flat.py": 70,
        "test_old_slope_spill.py": 60, "check_icons": 55, "test_module_refs.py": 49, "test_round_leaves.py": 48, "test_station_dat.py": 40,
        "test_game_remove.py": 40, "test_fixed_art.py": 37, "test_sidewalk_weeds.py": 36, "lineup_page": 35, "test_catenary_switch.py": 35,
        "dat の書き忘れ（128）": 32, "check_depot": 31, "test_airport_hangar_trim.py": 30, "check_embankment": 29, "shoot": 28,
        "test_render_parallel.py": 25, "test_median_light_sheets.py": 24, "test_catalog_dat.py": 23, "check_curve_join": 23, "check_flat": 16,
        "check_snow_edge": 16, "check_cells": 16, "test_airport_edge_shoulders.py": 16, "check_slope_seam": 15}

# 待ちに秒の上限があり、負荷がかかると落ちるテスト。ほかが終わってから 1 本ずつ流す（addons/ami/README.md の「ビルド」）
SERIAL = ("test_render_busy.py", "test_game_remove.py")

# 長いので、直接の対象を変えたときだけ手元で流す物（#2068）: 名前 -> 対象のパターン。テスト・検査自身と、テストが import する共通のテストは書かなくてよい。
# 絵は、その検査が実際に読む物だけを書く（test_pick_tests.py が、検査の側の一覧と突き合わせる）
DIRECT = {
    "test_worn_road.py": (f"{AMI}/blender/worn_road.py", "tools/blender/sheetlib/narrow_road.py", "tools/blender/sheetlib/core.py",
                          f"{AMI}/src/ami_mark_worn_*.png", f"{AMI}/src/ami_mark_cracks_*.png", f"{AMI}/src/ami_mark_weeds.png",
                          f"{AMI}/src/ami_road_general.png"),  # catalog.py の ROAD_WEARS は CI に任せる（入れるとほとんどの回で当たる）
    "test_sheet_dims_defaults.py": (f"{AMI}/blender/*.py", "tools/blender/*.py"),  # sheetlib/ も当たる
    "test_check_sh.py": (f"{AMI}/check.sh", f"{AMI}/ci.env", f"{AMI}/ingame/*.sh", f"{AMI}/ingame/*.nut",
                         ".github/workflows/addon-ami.yml", f"{AMI}/src/ami_rail_ballast.dat"),
    "test_airport_marks.py": ("tools/blender/sheetlib/airport*.py",),
    "test_airport_grain.py": ("tools/blender/sheetlib/airport*.py", "tools/blender/airport_grain.py"),
    "test_old_slope_spill.py": tuple(f"{AMI}/src/ami_rail_{kind}{version}.png" for kind in ("wood", "ballast", "concrete", "ladder", "slab")
                                     for version in ("", "_old", "_base_single", "_old_base_single")),
    "test_paddy_sheet.py": (f"{AMI}/blender/paddy.py", f"{AMI}/blender/field.py"),  # 絵と dat は読まない
    "check_wall_foot": (f"{AMI}/blender/check_lib.py",
                        *(f"{AMI}/src/{name}.{ext}" for ext in ("png", "dat")
                          for name in ("ami_wall_*", "ami_maglev_guideway_*", "ami_maglev_tube_*", "ami_rail_ballast*_base_*",
                                       "ami_road_general_base_single", "ami_road_general_elev_single", "ami_road_expressway_lane_*"))),
    "test_render_busy.py": ("tools/blender/render_*", "tools/blender/sheet_settings.py"),
    "test_game_remove.py": (f"{AMI}/ingame/*.sh", f"{AMI}/ingame/game*", f"{AMI}/ingame/save_compare*"),
}
WORKFLOWS = {"tools/ci": ".github/workflows/md-links.yml", AMI: ".github/workflows/addon-ami.yml"}  # テスト・検査の場所 -> PR で流す workflow
PATHS_LIMIT = 300  # GitHub は、差分の先頭のこの本数だけを paths と比べる

IMPORT = re.compile(r"\bfrom[ \t]+([\w.]+)[ \t]+import[ \t]+\(?([\w \t,]+)|\bimport[ \t]+([\w.]+(?:[ \t]+as[ \t]+\w+)?(?:[ \t]*,[ \t]*[\w.]+(?:[ \t]+as[ \t]+\w+)?)*)")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")


def changed_files(base):
    merge_base = git("merge-base", base, "HEAD").strip()
    names = git("diff", "--name-only", "--no-renames", "-z", merge_base).split("\0")
    names += git("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return sorted({n for n in names if n})


PARENS = re.compile(r"(\bimport[ \t]*)\(((?:#[^\n]*\n|[^)#])*)\)")  # 複数行の from x import (…)


def imports(text, modules):
    """text が import する名前（モジュールの stem）。文字列の中のコードも数える"""
    found = set()
    text = PARENS.sub(lambda m: m[1] + " ".join(re.sub(r"#[^\n]*", "", m[2]).split()), text)
    for src, names, plain in IMPORT.findall(text):
        if src:
            parts = [n.split()[0] for n in names.split(",") if n.strip()]
            subs = {n for n in parts if n in modules}
            found |= subs or {src.split(".")[-1]}
        else:
            found |= {n.split()[0].split(".")[-1] for n in plain.split(",")}
    return found


class Repo:
    def __init__(self, root=ROOT):
        self.text = {}
        for top in CODE_DIRS:
            for path in (root / top).rglob("*.py"):
                rel = path.relative_to(root).as_posix()
                if "/work/" in rel or "/work256/" in rel:
                    continue
                self.text[rel] = path.read_text(encoding="utf-8", errors="replace")
        self.modules = {Path(p).stem for p in self.text}
        self.imports = {p: imports(t, self.modules) for p, t in self.text.items()}
        self.tests = [p for p in self.text if Path(p).parent.as_posix() in TEST_DIRS and Path(p).name.startswith("test_")]

    def closure(self, path):
        """path のモジュールと、それを import する本体側のモジュール（テストは含めない）の stem"""
        if not path.endswith(".py"):
            return {}
        stems = {Path(path).stem: path}  # stem -> たどる元
        queue = [Path(path).stem]
        while queue:
            stem = queue.pop()
            for p, names in self.imports.items():
                s = Path(p).stem
                if stem in names and s not in stems and not s.startswith("test_"):
                    stems[s] = stem
                    queue.append(s)
        return stems

    def test_text(self, path):
        """テストと、それが import するテスト（共通の手）の中身"""
        folder = Path(path).parent.as_posix()
        helpers = [f"{folder}/{n}.py" for n in self.imports[path] if n.startswith("test_")]
        return "\n".join(self.text[p] for p in [path, *helpers] if p in self.text)


def select(files, repo=None):
    """(選んだテスト {パス: 理由}, 選んだ検査 {名前: 理由}, どれにも当たらないファイル)"""
    repo = repo or Repo()
    tests, checks, hit = {}, {}, set()

    def pick(table, key, reason, path):
        table.setdefault(key, reason)
        hit.add(path)

    for f in files:
        name = Path(f).name
        parts = f.split("/")
        data = parts[2] if f.startswith(AMI + "/") and len(parts) > 3 and parts[2] in DATA_DIRS else None
        stems = repo.closure(f)
        for t in repo.tests:
            test = Path(t).name
            stem = Path(f).stem
            if t == f:
                pick(tests, t, "変えた", f)
            elif f.endswith(".py") and (test == f"test_{stem}.py" or test.startswith(f"test_{stem}_")):
                pick(tests, t, f"名前: {name}", f)
            elif repo.imports[t] & set(stems):
                pick(tests, t, f"import: {name}", f)
            elif name not in ("__init__.py", "README.md") and test not in SAMPLES and name in repo.test_text(t):
                pick(tests, t, f"中身に {name}", f)
            elif data and t.startswith(AMI) and re.search(rf"[\"'/]{data}[\"'/]", repo.test_text(t)):
                pick(tests, t, f"{data}/ を読む: {name}", f)
        for check, (patterns, command, _) in CHECKS.items():
            script = command[0].format(ami=AMI)
            if script == f or any(fnmatch.fnmatch(f, p) for p in patterns):
                pick(checks, check, name, f)
            elif repo.imports.get(script, set()) & set(stems):
                pick(checks, check, f"import: {name}", f)
        for patterns, test in TABLE:
            if test in repo.text and any(fnmatch.fnmatch(f, p) for p in patterns):
                pick(tests, test, f"表: {name}", f)
    gone = [f for f in files if not (ROOT / f).exists()]
    if gone:  # 消した・移したファイルは、md のリンク先が切れる（テストが無いことは別に知らせるので hit には入れない）
        checks.setdefault("md_links", f"消した: {Path(gone[0]).name}")
    if files:
        for t in ALWAYS:
            tests.setdefault(t, "いつも")
    py = [f for f in files if f.endswith(".py") and f.startswith((AMI + "/", "tools/", "addons/blender-poc/"))]
    if py or any(f.endswith("ruff.toml") for f in files):
        checks["ruff"] = f".py {len(py)} 本"  # hit には入れない（構文だけなので、テストが無いことは知らせる）
        hit.update(f for f in files if f.endswith("ruff.toml"))
    docs = [f for f in files if f.endswith(".md") and (f.startswith("docs/") or "/" not in f)]
    if docs:
        checks["docs-lint"] = Path(docs[0]).name
    return tests, checks, [f for f in files if f not in hit]


def pr_paths(text):
    """workflow の pull_request の paths の列。絞っていなければ []、読めない書き方なら None"""
    lines = [line.split(" #")[0].rstrip() for line in text.splitlines()]
    lines = [line for line in lines if line.strip() and not line.lstrip().startswith("#")]
    if "  pull_request:" not in lines:
        return None
    paths = []
    body = lines[lines.index("  pull_request:") + 1:]
    for i, line in enumerate(body):
        if not line.startswith("   "):
            break
        item = re.fullmatch(r"""      - (["'])([^"']+)\1""", line)
        if i == 0 and line == "    paths:":
            continue
        if i == 0 or not item or re.search(r"[?+\[\]\\]", item[2]):
            return None
        paths.append(item[2])
    return paths


def ci_runs(files, paths):
    """files を変えた PR で、paths で絞った workflow が流れるか（1 つのファイルでは後ろの行が勝つ。! は外す）"""
    if not paths:
        return paths is not None
    rules = []
    for path in paths:
        parts = re.split(r"(\*\*/|\*\*|\*)", path.lstrip("!"))
        glob = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*"}
        rules.append((re.compile("".join(glob.get(p, re.escape(p)) for p in parts)), not path.startswith("!")))
    for f in sorted(files)[:PATHS_LIMIT]:
        hits = [keep for rule, keep in rules if rule.fullmatch(f)]
        if hits and hits[-1]:
            return True
    return False


def leave_to_ci(files, tests, checks, repo=None):
    """選んだ長い物のうち、直接の対象を変えていなくて、PR の CI で流れる物を tests・checks から外し、その名前を返す"""
    repo = repo or Repo()
    left = []
    for table in (tests, checks):
        for key in list(table):
            name = Path(key).name
            if name not in DIRECT:
                continue
            own = key if table is tests else CHECKS[key][1][0].format(ami=AMI)
            folder = Path(own).parent.as_posix()
            shared = {f"{folder}/{n}.py" for n in repo.imports.get(own, ()) if n.startswith("test_")}
            if any(f == own or f in shared or any(fnmatch.fnmatch(f, p) for p in DIRECT[name]) for f in files):
                continue
            workflow = ROOT / WORKFLOWS["tools/ci" if own.startswith("tools/ci/") else AMI]
            if ci_runs(files, pr_paths(workflow.read_text(encoding="utf-8"))):
                del table[key]
                left.append(name)
    return left


def command_of(check, files):
    """検査の名前 -> 流すコマンドの列"""
    if check == "ruff":
        version = re.search(r"^RUFF=(\S+)", (ROOT / AMI / "ci.env").read_text(encoding="utf-8"), re.M).group(1)
        if shutil.which("uvx"):
            tool = [shutil.which("uvx"), f"ruff@{version}"]
        elif shutil.which("pipx"):
            tool = [shutil.which("pipx"), "run", f"ruff=={version}"]
        else:
            return [["uvx-or-pipx-not-found"]]
        targets = [AMI, "tools"] + (["addons/blender-poc"] if any(f.startswith("addons/blender-poc/") for f in files) else [])
        return [tool + ["check", *targets]]
    if check == "docs-lint":
        workflow = (ROOT / ".github/workflows/docs-lint.yml").read_text(encoding="utf-8")
        package = re.search(r"github:128na/docs-lint#v[\d.]+", workflow).group(0)
        return [[shutil.which("npx") or "npx", "--yes", "-p", package, "docs-lint"]]
    patterns, command, has_selftest = CHECKS[check]
    command = [c.format(ami=AMI) for c in command]
    full = [sys.executable, "-X", "utf8", *command]
    if has_selftest:
        return [[sys.executable, "-X", "utf8", command[0], "--self-test"], full]
    return [full]


def run_check(check, files):
    start = time.time()
    env = {k: v for k, v in run_tests.child_env().items() if k != "SHEET_PAK_SIZE"}
    out, ok = "", True
    for command in command_of(check, files):
        try:
            done = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, check=False)
        except OSError as e:
            return False, time.time() - start, f"流せなかった: {command[0]}: {e}"
        out += (done.stdout + done.stderr).decode("utf-8", errors="replace")
        if done.returncode != 0:
            ok = False
            break
    return ok, time.time() - start, out


def run_test(path):
    ok, count, _, took, out = run_tests.run(ROOT / Path(path).parent, Path(path).name)
    return ok, took, out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--files", nargs="+", help="差分の代わりに見るファイル（リポジトリの直下からのパス）")
    parser.add_argument("--list", action="store_true", help="選んだ物を出すだけ")
    parser.add_argument("--all", action="store_true", help="長い物も CI に任せずに流す")
    parser.add_argument("--jobs", type=int, default=max(1, min(12, (os.cpu_count() or 2) // 2)))
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    files = [f.replace("\\", "/") for f in args.files] if args.files else changed_files(args.base)
    if not files:
        print(f"{args.base} からの差分が無い")
        return 0
    repo = Repo()
    tests, checks, unknown = select(files, repo)
    left = [] if args.all else leave_to_ci(files, tests, checks, repo)
    # 長い物を先に始める
    jobs = [(Path(t).name, reason, lambda t=t: run_test(t)) for t, reason in tests.items()]
    jobs += [(c, reason, lambda c=c: run_check(c, files)) for c, reason in checks.items()]
    jobs.sort(key=lambda j: -SLOW.get(j[0], 0))
    print(f"変えたファイル {len(files)} 本 -> テスト {len(tests)} 本・検査 {len(checks)} 本")
    for name, reason, _ in sorted(jobs, key=lambda j: j[0]):
        print(f"  {name}  （{reason}）")
    if left:
        print(f"CI で流す: {'、'.join(left)}（長いので、直接の対象を変えたときだけ手元で流す。手元でも流すなら --all）")
    if unknown:
        print(f"テストにも検査にも当たらないファイル {len(unknown)} 本（手で確かめる）:")
        print("".join(f"  ? {f}\n" for f in unknown), end="")
    slow = [(n, SLOW[n]) for n, _, _ in jobs if n in SLOW]
    if slow:
        total = sum(s for _, s in slow)
        print(f"長い物（目安。ほかの作業と重なった回の秒。合計 {total} 秒）: " + "、".join(f"{n} {s} 秒" for n, s in slow))
    if args.list:
        return 0
    sys.stdout.flush()
    start = time.time()
    failed = []
    def report(name, result):
        ok, took, out = result
        if not ok:
            failed.append(name)
            print(f"FAILED {name}（{took:.1f} 秒）\n{out}", flush=True)
        elif took >= 10:
            print(f"  ok {name} {took:.1f} 秒", flush=True)

    together = [j for j in jobs if j[0] not in SERIAL]
    with ThreadPoolExecutor(max(1, args.jobs)) as pool:
        for (name, _, _), result in zip(together, pool.map(lambda j: j[2](), together)):
            report(name, result)
    for name, _, job in (j for j in jobs if j[0] in SERIAL):
        report(name, job())
    print(f"{len(jobs)} 本を {time.time() - start:.1f} 秒で流した。dat_linter・pak 作り・本体の読み込みは CI で見る")
    print(f"FAILED: {' '.join(failed)}" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
