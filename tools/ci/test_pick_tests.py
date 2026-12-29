"""pick_tests.py が、手元で流し忘れて CI で落ちた変更から、落ちた検査を選ぶこと（#1656）。選ぶだけで流さない。"""

import io
import re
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
        loops = re.findall(r"for c in ([\w ]+); do\n\s+try \"256:", text)
        self.assertEqual(len(loops), 2)
        for c in ["icons", *loops[-1].split()]:
            self.assertIn(f"check_{c}{pick_tests.SIZE256}", pick_tests.CHECKS)
        self.assertIn('"--plan", "--out"', (pick_tests.ROOT / "tools/ci/pick_tests.py").read_text(encoding="utf-8"))

    def test_256_dat_and_gone_files(self):
        checks = self.select("addons/ami/src256/ami_road_local.png")[1]
        self.assertIn("check_cells（256）", checks)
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
        with mock.patch.object(pick_tests.subprocess, "run") as run:
            run.return_value = mock.Mock(returncode=1, stdout=b"", stderr=b"")
            ok, _, _ = pick_tests.run_check("check_cells（256）", [])
        self.assertFalse(ok)
        self.assertEqual(run.call_args.kwargs["env"]["SHEET_PAK_SIZE"], "256")
        self.assertEqual(run.call_args.kwargs["env"]["CHECK_SKIP_MISSING"], "1")
        self.assertIn("check_cells（256）", self.select("addons/ami/checks/check_cells.allow.txt")[1])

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
        self.assertEqual((set(pick_tests.SLOW) | set(pick_tests.SERIAL)) - names, set())

    def test_failure_makes_exit_code_nonzero(self):
        with mock.patch.object(pick_tests, "run_test", return_value=(False, 0.0, "壊した")), \
                mock.patch.object(pick_tests, "run_check", return_value=(True, 0.0, "")), redirect_stdout(io.StringIO()) as out, \
                mock.patch("sys.stdout.reconfigure", create=True):
            rc = pick_tests.main(["--files", "addons/ami/changes/v1.19-1.md"])
        self.assertEqual(rc, 1, out.getvalue())
        self.assertIn("FAILED", out.getvalue())


if __name__ == "__main__":
    unittest.main()
