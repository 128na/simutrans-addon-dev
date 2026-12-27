"""pick_tests.py が、手元で流し忘れて CI で落ちた変更から、落ちた検査を選ぶこと（#1656）。選ぶだけで流さない。"""

import io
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
            (["addons/ami/checks/check_icon_cards.txt"], ["tools/ci/test_doc_lists.py"], ["check_icon_cards"]),  # PR 1661: 字を足して icons.md の表が漏れた
            (["tools/blender/sheetlib/new_part.py"], ["tools/ci/test_doc_lists.py"], []),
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
