"""pick_tests.py が、手元で流し忘れて CI で落ちた変更から、落ちた検査を選ぶこと（#1656）。選ぶだけで流さない。"""

import io
import re
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

import pick_tests

T, C = "addons/ami/tests/", "addons/ami"


class SelectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = pick_tests.Repo()

    def select(self, *files):
        return pick_tests.select(list(files), self.repo)

    def test_past_ci_failures(self):
        cases = (  # 変えたファイル, 選ぶテスト, 選ぶ検査
            (["addons/ami/ingame/market_sample.nut"], [T + "test_depot_start.py"], []),
            (["addons/ami/ingame/a_new_sample.nut"], [T + "test_depot_start.py"], []),
            (["addons/ami/src/ami_sidewalk.png"], [T + "test_sidewalk_weeds.py"], ["check_cells"]),
            (["addons/ami/blender/render_after.py"], ["tools/ci/test_render_order.py"], ["ruff"]),
            (["addons/ami/blender/catalog.py"], ["tools/ci/test_render_order.py"], ["lineup"]),
            (["addons/ami/src/ami_lighthouse_red.png", "addons/ami/src/ami_lighthouse_red.dat"],
             ["tools/ci/test_render_order.py"], ["check_depot", "dat の書き忘れ（128）"]),
            (["addons/ami/blender/quay.py"], [T + "test_module_refs.py"], ["ruff"]),
            (["addons/ami/checks/check_icon_cards.txt"], ["tools/ci/test_doc_lists.py"], ["check_icon_cards", "release"]),  # PR 1661: 字を足して icons.md の表が漏れた
            (["tools/blender/sheetlib/new_part.py"], ["tools/ci/test_doc_lists.py"], []),
            (["addons/ami/src/ami_x.dat"], ["tools/ci/test_doc_lists.py"], []),  # PR 1668: 物を足して README の名前の表が漏れた
            (["addons/ami/docs/objects/roadside.md"], ["tools/ci/test_doc_lists.py"], ["md_links"]),
        )
        for files, tests, checks in cases:
            with self.subTest(files=files):
                got_tests, got_checks, _ = self.select(*files)
                self.assertEqual([t for t in tests if t not in got_tests], [])
                self.assertEqual([c for c in checks if c not in got_checks], [])

    def test_does_not_pick_everything(self):
        tests, checks, _ = self.select("addons/ami/changes/v1.19-1.md")
        self.assertLess(len(tests), 6, tests)
        self.assertEqual(set(checks), {"changelog", "md_links"})

    def test_check_sh_scripts_are_listed(self):
        """check.sh が流す .py は、CHECKS にあるか、下の「流さない物」にある（検査を足したときの抜けを止める）"""
        text = (pick_tests.ROOT / "addons/ami/check.sh").read_text(encoding="utf-8")
        called = {f"addons/ami/{p}" for p in re.findall(r"\$AMI/([\w/]+\.py)", text)}
        called |= set(re.findall(r"\$ROOT/(tools/[\w/]+\.py)", text))
        skipped = {"addons/ami/blender/src_lock.py", "addons/ami/pack/build.py",  # ロックと pak 作り
                   "tools/ci/run_tests.py", "tools/ci/check_pak_load.py",
                   "tools/ci/check_pak_refs.py"}  # 作った pak が要る
        listed = {c[0].format(ami="addons/ami") for _, c, _ in pick_tests.CHECKS.values()}
        self.assertEqual(sorted(called - listed - skipped), [])
        self.assertIn('"--plan", "--out"', (pick_tests.ROOT / "tools/ci/pick_tests.py").read_text(encoding="utf-8"))

    def test_dat_and_gone_files(self):
        self.assertIn("checkmap --plan", self.select("addons/ami/src/ami_rail.dat")[1])
        self.assertIn("md_links", self.select("addons/ami/no_such_file.xyz")[1])

    def test_rules_alone(self):
        """名前・import を間にたどる規則が、ほかの規則なしで効く"""
        repo = pick_tests.Repo()
        repo.text = {"tools/a.py": "", "tools/b.py": "from x import (  # 注記\n    a,\n)", "tools/ci/test_a_more.py": "",
                     "tools/ci/test_c.py": "import b"}
        repo.modules = {"a", "b", "test_a_more", "test_c"}
        repo.imports = {p: pick_tests.imports(t, repo.modules) for p, t in repo.text.items()}
        repo.tests = ["tools/ci/test_a_more.py", "tools/ci/test_c.py"]
        tests = pick_tests.select(["tools/a.py"], repo)[0]
        self.assertTrue(tests["tools/ci/test_a_more.py"].startswith("名前"))
        self.assertTrue(tests["tools/ci/test_c.py"].startswith("import"))

    def test_commands(self):
        commands = pick_tests.command_of("check_cells", [])
        self.assertEqual([c[-1].endswith("--self-test") for c in commands], [True, False])
        with mock.patch.object(pick_tests.subprocess, "run") as run, \
                mock.patch.dict(pick_tests.os.environ, {"SHEET_PAK_SIZE": "256", "PYTHONDONTWRITEBYTECODE": "1", "KEEP_2144": "x"}):
            run.return_value = mock.Mock(returncode=1, stdout=b"", stderr=b"")
            ok, _, _ = pick_tests.run_check("check_cells", [])
        self.assertFalse(ok)
        self.assertNotIn("SHEET_PAK_SIZE", run.call_args.kwargs["env"])   # 手元に残った値で検査しない
        self.assertNotIn("PYTHONDONTWRITEBYTECODE", run.call_args.kwargs["env"])   # 翻訳の結果を残す（#2144）
        self.assertEqual(run.call_args.kwargs["env"]["KEEP_2144"], "x")
        self.assertIn("check_cells", self.select("addons/ami/checks/check_cells.allow.txt")[1])

    def test_changed_files_include_uncommitted_and_untracked(self):
        answers = {"merge-base": "abc\n", "diff": "a.py\0", "ls-files": "new.py\0"}
        with mock.patch.object(pick_tests, "git", side_effect=lambda *a: answers[a[0]]) as git:
            self.assertEqual(pick_tests.changed_files("origin/main"), ["a.py", "new.py"])
        self.assertNotIn("HEAD", git.call_args_list[1].args)  # 作業ツリーと比べる

    def test_reports_files_no_rule_matches(self):
        self.assertEqual(self.select("addons/ami/no_such_file.xyz")[2], ["addons/ami/no_such_file.xyz"])

    def test_name_and_import(self):
        tests, _, unknown = self.select("tools/ci/pick_tests.py")
        self.assertIn("tools/ci/test_pick_tests.py", tests)
        self.assertEqual(unknown, [])

    def test_every_listed_script_exists(self):
        """CHECKS・TABLE・SLOW に書いた名前が実在する（改名で黙って流れなくならないように）"""
        for name, (_, command, _) in pick_tests.CHECKS.items():
            self.assertTrue((pick_tests.ROOT / command[0].format(ami=pick_tests.AMI)).is_file(), name)
        for _, test in pick_tests.TABLE:
            self.assertIn(test, self.repo.text)
        names = {t.rsplit("/", 1)[1] for t in self.repo.tests} | set(pick_tests.CHECKS)
        self.assertEqual((set(pick_tests.SLOW) | set(pick_tests.SERIAL) | set(pick_tests.DIRECT)) - names, set())

    def test_failure_makes_exit_code_nonzero(self):
        with mock.patch.object(pick_tests, "run_test", return_value=(False, 0.0, "壊した")), \
                mock.patch.object(pick_tests, "run_check", return_value=(True, 0.0, "")), redirect_stdout(io.StringIO()) as out, \
                mock.patch("sys.stdout.reconfigure", create=True):
            rc = pick_tests.main(["--files", "addons/ami/changes/v1.19-1.md"])
        self.assertEqual(rc, 1, out.getvalue())
        self.assertIn("FAILED", out.getvalue())


class LeaveToCiTest(unittest.TestCase):
    """長い物は直接の対象を変えたときだけ手元で流し、ほかは CI に任せる（#2068）"""

    @classmethod
    def setUpClass(cls):
        cls.repo = pick_tests.Repo()

    def run_for(self, *files):
        """(手元で流す物の名前, CI に任せる物の名前)"""
        tests, checks, _ = pick_tests.select(list(files), self.repo)
        left = pick_tests.leave_to_ci(list(files), tests, checks, self.repo)
        return {t.rsplit("/", 1)[1] for t in tests} | set(checks), set(left)

    def test_past_failures_of_long_tests_stay(self):
        for issue, name, files in (  # 長い物が手元で落ちた変更（PR の変更から、きっかけのファイル）
                (2007, "test_sheet_dims_defaults.py", ["addons/ami/blender/render.py", "addons/ami/blender/apron_marking.py", "addons/ami/src/ami_apron_lane.dat"]),
                (1858, "test_sheet_dims_defaults.py", ["addons/ami/blender/render.py", "addons/ami/blender/heliport.py", "addons/ami/src/ami_heliport.dat"]),
                (1957, "test_sheet_dims_defaults.py", ["addons/ami/blender/catalog.py", "addons/ami/src/ami_rail_wood_old.dat"]),
                (1843, "test_check_sh.py", ["addons/ami/check.sh", "tools/ci/check_pak_load.py"])):
            with self.subTest(issue=issue):
                here, left = self.run_for(*files)
                self.assertIn(name, here)
                self.assertNotIn(name, left)

    def test_direct_files_and_the_test_itself_stay(self):
        for name, files in (
                ("test_worn_road.py", (C + "/blender/worn_road.py", "tools/blender/sheetlib/core.py", "tools/blender/sheetlib/narrow_road.py",
                                       C + "/src/ami_road_general.png", T + "test_worn_road.py", T + "test_sidewalk_weeds.py")),
                ("test_sheet_dims_defaults.py", ("tools/blender/sheet_dims.py", "tools/blender/sheetlib/crossing.py", "tools/ci/test_sheet_dims_defaults.py")),
                ("test_check_sh.py", (C + "/ci.env", C + "/ingame/beta_check.sh", C + "/ingame/market_sample.nut", ".github/workflows/addon-ami.yml",
                                      C + "/src/ami_rail_ballast.dat")),
                ("test_airport_marks.py", ("tools/blender/sheetlib/airport.py", T + "test_airport_marks.py")),
                ("test_airport_grain.py", ("tools/blender/airport_grain.py", "tools/blender/sheetlib/airport.py", T + "test_airport_marks.py")),
                ("test_old_slope_spill.py", (C + "/src/ami_rail_slab_old_base_single.png", T + "test_old_slope_spill.py")),
                ("test_paddy_sheet.py", (C + "/blender/paddy.py", C + "/blender/field.py")),
                ("check_wall_foot", (C + "/blender/check_lib.py", C + "/checks/check_wall_foot.py", C + "/src/ami_wall_road_front.png",
                                     C + "/src/ami_wall_road_front.dat", C + "/src/ami_maglev_tube_single.dat")),
                ("test_render_busy.py", ("tools/blender/render_parallel.py", "tools/blender/render_slots.py", "tools/blender/sheet_settings.py")),
                ("test_game_remove.py", (C + "/ingame/game_lib.sh", C + "/ingame/save_compare.py"))):
            for f in files:
                with self.subTest(name=name, file=f):
                    here, left = self.run_for(f)
                    self.assertIn(name, here)
                    self.assertNotIn(name, left)

    def test_long_ones_are_left_and_the_rest_is_unchanged(self):
        files = [C + "/src/ami_lighthouse_red.png", C + "/src/ami_lighthouse_red.dat"]
        tests, checks, _ = pick_tests.select(files, self.repo)
        everything = {t.rsplit("/", 1)[1] for t in tests} | set(checks)
        here, left = self.run_for(*files)
        self.assertEqual(left, {"test_worn_road.py", "test_check_sh.py", "test_airport_grain.py", "test_old_slope_spill.py", "check_wall_foot", "test_game_remove.py"})
        self.assertEqual(here, everything - left)

    def test_stays_when_ci_does_not_run(self):
        """選ぶが addon-ami.yml の paths に当たらない変更では、CI に任せない。当たる物が 1 本でも混ざれば任せる"""
        for f, name in (("addons/blender-poc/check.sh", "test_check_sh.py"), ("addons/ami/ingame/double_track/README.md", "test_game_remove.py")):
            with self.subTest(file=f):
                here, left = self.run_for(f)
                self.assertIn(name, here)
                self.assertEqual(left, set())
                self.assertIn(name, self.run_for(f, C + "/src/ami_lighthouse_red.dat")[1])

    def test_paths_of_the_workflows(self):
        ami, links = (pick_tests.pr_paths((pick_tests.ROOT / pick_tests.WORKFLOWS[k]).read_text(encoding="utf-8")) for k in (pick_tests.AMI, "tools/ci"))
        self.assertEqual(links, [])  # 絞っていない
        self.assertIn("addons/ami/**", ami)
        for f, want in (("addons/ami/check.sh", True), ("tools/ci/run_tests.py", True), (".github/workflows/addon-ami.yml", True),
                        ("addons/ami/README.md", False), ("AGENTS.md", False), ("addons/ami/docs/a/b.png", False), ("addons/ami/docs/b.jpg", False),
                        ("addons/ami/docs/thumbnail/thumbnail.png", True), ("addons/blender-poc/check.sh", False), ("docs/records/x/draw.py", False)):
            with self.subTest(file=f):
                self.assertEqual(pick_tests.ci_runs([f], ami), want)
                self.assertTrue(pick_tests.ci_runs([f], links))
        many = [f"AAA/{i:03}.md" for i in range(300)]  # GitHub が paths と比べるのは先頭の 300 本だけ
        self.assertFalse(pick_tests.ci_runs(["addons/ami/check.sh", *many], ami))

    def test_unreadable_workflow_is_not_trusted(self):
        for text in ("on: [push]\n", "on:\n  pull_request:\n    branches: [main]\n", "on:\n  pull_request:\n    paths:\n      - 'a?'\n",
                     "on:\n  pull_request:\n    paths:\n      - 'a'\n    types: [opened]\n"):
            with self.subTest(text=text):
                self.assertIsNone(pick_tests.pr_paths(text))
        self.assertFalse(pick_tests.ci_runs(["a"], None))

    def test_workflows_run_the_long_ones(self):
        """任せた先の workflow が、10 本を流す行を持つ（addon-ami は check.sh の tests と checks の側）"""
        text = {k: (pick_tests.ROOT / v).read_text(encoding="utf-8") for k, v in pick_tests.WORKFLOWS.items()}
        self.assertIn('unittest discover -v -s tools/ci -p "test_*.py"', text["tools/ci"])
        self.assertIn("run: bash addons/ami/check.sh", text[pick_tests.AMI])
        self.assertRegex(text[pick_tests.AMI], r"part: \[checks, tests,")
        check = (pick_tests.ROOT / "addons/ami/check.sh").read_text(encoding="utf-8")
        self.assertIn('run_tests.py" --jobs "$PAR_CAP" "$AMI/tests"', check)
        self.assertIn('"$AMI/checks/check_wall_foot.py"\n', check)
        for name in ("chk_tests", "chk_wall_foot"):  # 並べて流す一覧に登録してある
            self.assertRegex(check, rf'(?m)^par ".*" {name}$')

    def test_direct_covers_the_sheets_the_checks_read(self):
        """DIRECT に書いた絵が、検査の側の一覧から漏れていない（読む絵を足したときに、対象を足し忘れない）"""
        folders = [str(pick_tests.ROOT / pick_tests.AMI / d) for d in ("tests", "checks", "blender")]
        with mock.patch.object(sys, "path", folders + sys.path):
            import catalog
            import check_wall_foot
            import test_old_slope_spill as slope
        objs = check_wall_foot.read_dats(str(pick_tests.ROOT / pick_tests.AMI / "src"))
        cells = [c for p in check_wall_foot.pairs(objs) for c in p[2:4]] + [c for p in check_wall_foot.corners(objs) for c in p[2:5]]
        reads = {
            "check_wall_foot": {c[0] for c in cells},
            "test_worn_road.py": {*catalog.ROAD_WEARS, catalog.ROAD_WEAR_SOURCE},
            "test_old_slope_spill.py": {f"ami_rail_{k}{old}{v}" for k in slope.KINDS for v in slope.VERSIONS for old in ("", "_old")},
        }
        for name, sheets in reads.items():
            self.assertGreater(len(sheets), 5, name)
            for sheet in sorted(sheets):
                with self.subTest(name=name, sheet=sheet):
                    here, _ = self.run_for(f"{C}/src/{sheet}.png")
                    self.assertIn(name, here)

    def test_output_and_all(self):
        files = ["--files", C + "/src/ami_lighthouse_red.png", "--list"]
        for args, told in ((files, True), ([*files, "--all"], False)):
            with redirect_stdout(io.StringIO()) as out, mock.patch("sys.stdout.reconfigure", create=True):
                self.assertEqual(pick_tests.main(args), 0)
            with self.subTest(args=args):
                line = next((x for x in out.getvalue().splitlines() if x.startswith("CI で流す: ")), "")
                self.assertEqual("test_worn_road.py" in line, told)
                self.assertEqual("  test_worn_road.py  （" in out.getvalue(), not told)


if __name__ == "__main__":
    unittest.main()
