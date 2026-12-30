"""check.sh が、手元では落ちても残りを流して一覧を出し、CI では落ちた所で止まるか（#1405）。

check.sh を一時のフォルダに写し、python・道具の取得・uvx・dat_linter・makeobj を代わりに差し替えて、丸ごと流す。
シートも pak も作らない。FAIL に挙げたスクリプトの代わりだけが失敗する。
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

AMI = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")

# python の代わり。ロックの場所を聞かれたら AMI_SRC_LOCK と同じ値を返し、FAIL に挙げた物だけ失敗する（名前、または 名前:引数）
STUB_PYTHON = """\
#!/usr/bin/env bash
if [ "$1" = "-c" ]; then echo stublock; exit 0; fi
name=""
for a in "$@"; do
  case "$a" in *.py) [ -n "$name" ] || name="${a##*/}" ;; esac
done
for f in ${FAIL:-}; do
  [ "${f%%:*}" = "$name" ] || continue
  if [ "$f" != "$name" ]; then case " $* " in *" ${f#*:} "*) ;; *) continue ;; esac; fi
  echo "代わりの python: $f が失敗"; exit 3
done
case " $* " in *" --stage-sheeted "*) mkdir -p "${@: -1}" ;; esac
exit 0
"""
OK = "#!/usr/bin/env bash\nexit 0\n"
STUB_LINTER = '#!/usr/bin/env bash\ncase " ${FAIL:-} " in *" dat_linter "*) exit 1 ;; esac\nexit 0\n'
PARTS = ("checks", "tests", "pak", "lint")
ALL_OK = "AMI の検査はすべて通った"


@unittest.skipIf(
    BASH is None or "system32" in BASH.lower(),
    "bash が無い（Windows は Git Bash の PATH で流す）",
)
class CheckShTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ami = self.root / "addons" / "ami"
        ami.mkdir(parents=True)
        # 改行は LF にそろえる（古い作業ツリーの CRLF でも流せるように）
        self.copy(AMI / "check.sh", ami / "check.sh")
        self.copy(AMI / "ci.env", ami / "ci.env")
        (ami / "ingame").mkdir()
        for path in (AMI / "ingame").iterdir():
            if path.suffix in (".sh", ".nut"):
                self.copy(path, ami / "ingame" / path.name)
        for name in ("src", "src256"):
            (ami / name).mkdir()
        # beta_check.sh の確かめは、代わりの python が返す名前の dat を読む
        self.copy(AMI / "src" / "ami_rail_ballast.dat", ami / "src" / "ami_rail_ballast.dat")
        for name in ("setup-dat-linter.sh", "setup-makeobj.sh"):
            self.write(f"tools/ci/{name}", OK)
        self.python = self.script("bin/python-stub", STUB_PYTHON)
        for name in ("uvx", "makeobj"):
            self.script(f"bin/{name}", OK)
        self.script("bin/dat_linter", STUB_LINTER)
        self.check = ami / "check.sh"

    def copy(self, src, dst):
        dst.write_bytes(src.read_bytes().replace(b"\r\n", b"\n"))

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def script(self, name, text):
        path = self.write(name, text)
        path.chmod(0o755)
        return path

    def run_check(self, fail="", **env):
        drop = ("GITHUB_ACTIONS", "CHECK_PART", "SKIP_BUILD", "CHECK_256_FULL", "CHECK_JOBS", "GAME_DIR", "OX", "SNOW")
        full = {k: v for k, v in os.environ.items() if k not in drop}
        full.update(
            PYTHON=self.python.as_posix(),
            AMI_SRC_LOCK="stublock",
            TOOLS_DIR=(self.root / "cache").as_posix(),
            MAKEOBJ_FROM_PATH="1",
            HEADLESS_SIM_BIN="stub",
            HEADLESS_PAKSET="stub",
            PATH=str(self.root / "bin") + os.pathsep + full["PATH"],
            FAIL=fail,
        )
        full.update(env)
        done = subprocess.run([BASH, self.check.as_posix()], env=full, capture_output=True, timeout=600)
        return done.returncode, (done.stdout + done.stderr).decode("utf-8", errors="replace")

    def summary(self, out, head):
        """「== <head>: n 件」の下の「  - 」の行"""
        lines = out.splitlines()
        for i, line in enumerate(lines):
            if line.startswith(f"== {head}:"):
                items = []
                for item in lines[i + 1:]:
                    if not item.startswith("  - "):
                        break
                    items.append(item[4:])
                return items
        return []

    def test_all_ok(self):
        rc, out = self.run_check()
        self.assertEqual(rc, 0, out)
        self.assertIn(ALL_OK, out)
        self.assertNotIn("== 失敗した検査", out)
        self.assertNotIn("飛ばした（理由", out)

    def headings(self, part):
        """流した検査の見出し（「== 」の行）。道具の用意は側ごとに要るので除く"""
        rc, out = self.run_check(CHECK_PART=part)
        self.assertEqual(rc, 0, out)
        return [
            line for line in out.splitlines()
            if line.startswith("== ") and not line.startswith(("== 道具を用意する", "== AMI の検査は"))
        ]

    def test_parts_cover_every_check_once(self):
        # CI は側ごとに流すので、側を足し合わせると指定なしと同じで、重なりも無い（#1878）
        split = [h for part in PARTS for h in self.headings(part)]
        self.assertEqual(sorted(split), sorted(self.headings("")))
        self.assertEqual(len(split), len(set(split)))

    def test_workflow_runs_every_part(self):
        workflow = AMI.parents[1] / ".github" / "workflows" / "addon-ami.yml"
        line = next(x for x in workflow.read_text(encoding="utf-8").splitlines() if x.strip().startswith("part: ["))
        self.assertEqual(sorted(x.strip() for x in line.split("[")[1].split("]")[0].split(",")), sorted(PARTS))

    def test_local_lists_every_failure(self):
        # 裏で並べる検査（check_depot.py）、直列の検査（check_scaled.py）、2 行の段の 1 行目だけ（lineup.py の --self-test。2 行目は通る）
        rc, out = self.run_check(fail="check_depot.py check_scaled.py lineup.py:--self-test", CHECK_PART="checks")
        self.assertNotEqual(rc, 0, out)
        self.assertNotIn(ALL_OK, out)
        failed = self.summary(out, "失敗した検査")
        self.assertEqual(len(failed), 3, out)
        for name in ("check_depot.py", "check_scaled.py", "lineup.py"):
            self.assertTrue(any(name in f for f in failed), out)

    def test_local_lists_dat_linter_failure(self):
        # 裏の dat_linter だけが落ちても、通ったことにならない
        rc, out = self.run_check(fail="dat_linter", CHECK_PART="lint")
        self.assertNotEqual(rc, 0, out)
        self.assertNotIn(ALL_OK, out)
        failed = self.summary(out, "失敗した検査")
        self.assertTrue(any(f.startswith("dat_linter（128 の dat）") for f in failed), out)

    def test_local_skips_load_when_pak_build_fails(self):
        rc, out = self.run_check(fail="build.py", CHECK_PART="pak")
        self.assertNotEqual(rc, 0, out)
        self.assertNotIn(ALL_OK, out)
        self.assertTrue(any(f.startswith("pak を作る") for f in self.summary(out, "失敗した検査")), out)
        skipped = self.summary(out, "飛ばした検査")
        self.assertEqual(len(skipped), 2, out)  # 欠けと参照先・本体での読み込み
        self.assertIn("欠けと参照先", skipped[0])
        self.assertIn("画面を出さない本体", skipped[1])
        self.assertTrue(all("pak を作る" in x for x in skipped), out)

    def test_tools_check_failure_fails_pak_build(self):
        # 成果物に入る dist/tool/ の照合が落ちたら、CI でも手元でも通ったことにならない（#1923）
        for env in ({"GITHUB_ACTIONS": "true"}, {}):
            rc, out = self.run_check(fail="release.py:--check-tools", CHECK_PART="pak", **env)
            self.assertNotEqual(rc, 0, out)
            self.assertNotIn(ALL_OK, out)
            self.assertIn("pak を作る", out)

    def test_local_lists_pak_refs_failure(self):
        rc, out = self.run_check(fail="check_pak_refs.py", CHECK_PART="pak")
        self.assertNotEqual(rc, 0, out)
        failed = self.summary(out, "失敗した検査")
        self.assertEqual(len(failed), 3, out)  # 種類別の pak・ami.pak・自己テスト
        self.assertTrue(all("欠けと参照先" in x or "check_pak_refs.py" in x for x in failed), out)

    def test_local_skips_256_build_when_256_dat_is_stale(self):
        rc, out = self.run_check(fail="dat_check.py:256", CHECK_PART="pak")
        self.assertNotEqual(rc, 0, out)
        skipped = self.summary(out, "飛ばした検査")
        self.assertEqual(len(skipped), 1, out)
        self.assertTrue(skipped[0].startswith("256 の pak を作る"), out)

    def test_local_skips_build_and_load_when_dat_is_stale(self):
        rc, out = self.run_check(fail="dat_check.py:128", CHECK_PART="pak")
        self.assertNotEqual(rc, 0, out)
        skipped = self.summary(out, "飛ばした検査")
        self.assertEqual(len(skipped), 3, out)  # pak・欠けと参照先・本体での読み込み
        self.assertTrue(skipped[0].startswith("pak を作る"), out)

    def test_ci_stops_at_first_failure(self):
        rc, out = self.run_check(fail="check_scaled.py check_tram_band.py", GITHUB_ACTIONS="true", CHECK_PART="checks")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("落ちた検査: 256 の dat の名前", out)
        self.assertNotIn("check_tram_band.py が失敗", out)
        self.assertNotIn("== 失敗した検査", out)


if __name__ == "__main__":
    unittest.main()
