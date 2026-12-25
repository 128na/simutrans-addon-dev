"""配る前の道具 pack/release_check.py と pack/std_start.py（#1322）。段の合否と終了コード、本家の起動の判定、写しの消し方。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pack"))
import release_check as rc  # noqa: E402
import std_start  # noqa: E402


class FakeRun:
    """段の中身を呼ぶ代わりに、呼んだ段を覚える。fail の段は落ちる"""

    def __init__(self, log_dir, fail=()):
        self.log_dir, self.fail, self.called, self.log = log_dir, fail, [], None

    def __getattr__(self, name):
        def stage():
            step = name.replace("_", "-")
            self.called.append(step)
            if step in self.fail:
                raise rc.StageError("わざと落とした")
        return stage


class Stages(unittest.TestCase):
    def run_stages(self, fail=(), only=None, std_dir="std"):
        with tempfile.TemporaryDirectory() as tmp:
            run = FakeRun(tmp, fail)
            with contextlib.redirect_stdout(io.StringIO()):
                results = rc.run_stages(run, only, std_dir)
            return run.called, results

    def test_all_pass(self):
        called, results = self.run_stages()
        self.assertEqual(called, list(rc.STAGES))
        self.assertEqual(rc.exit_code(results), 0)

    def test_fatal_stage_stops(self):
        called, results = self.run_stages(fail=("build",))
        self.assertEqual(called, ["prepare", "build"])
        self.assertEqual(results["beta"][0], rc.SKIP)
        self.assertEqual(rc.exit_code(results), 1)

    def test_other_stage_goes_on(self):
        called, results = self.run_stages(fail=("verify",))
        self.assertEqual(called, list(rc.STAGES))
        self.assertEqual(results["verify"][0], rc.FAIL)
        self.assertEqual(rc.exit_code(results), 1)

    def test_no_std_dir_is_not_pass(self):
        _, results = self.run_stages(std_dir=None)
        self.assertEqual(results["std"][0], rc.SKIP)
        self.assertEqual(rc.exit_code(results), 2)

    def test_only(self):
        called, results = self.run_stages(only=["verify"])
        self.assertEqual(called, ["verify"])
        self.assertEqual(rc.exit_code(results), 2)


class Judge(unittest.TestCase):
    OK = f"{std_start.ADDONS_LINE}\\'\nami_crossing\n{std_start.READY_LINE}\n"

    def test_judge(self):
        self.assertTrue(std_start.judge(None, 60, self.OK, "log")[0])
        for code, text in ((0xC0000005, self.OK), (0, self.OK), (None, self.OK + "FATAL ERROR: x\n"),
                           (None, self.OK.replace(std_start.ADDONS_LINE, "")), (None, self.OK.replace(std_start.READY_LINE, "")),
                           (None, self.OK.replace("ami_", ""))):
            with self.subTest(code=code, text=text):
                self.assertFalse(std_start.judge(code, 60, text, "log")[0])


class Work(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = os.path.join(tmp.name, "game")
        self.work = os.path.join(tmp.name, "work")
        os.makedirs(os.path.join(self.game, "pak128"))
        self.kept = os.path.join(self.game, "pak128", "kept.txt")
        open(self.kept, "w").close()

    def test_refuses_game_dir_and_foreign_folder(self):
        os.makedirs(self.work)  # 目印の無いフォルダ
        for work in (self.game, os.path.join(self.game, "sub"), os.path.dirname(self.game), self.work):
            with self.subTest(work=work), self.assertRaises(OSError):
                std_start.prepare_work(self.game, work)
        self.assertTrue(os.path.isfile(self.kept))

    @unittest.skipUnless(os.name == "nt", "ジャンクションは Windows だけ")
    def test_remove_keeps_junction_target(self):
        std_start.prepare_work(self.game, self.work)
        std_start.make_junction(os.path.join(self.work, "pak128"), os.path.join(self.game, "pak128"))
        std_start.prepare_work(self.game, self.work)  # 2 回目は前の写しを消して作り直す
        self.assertEqual(os.listdir(self.work), [std_start.MARKER])
        self.assertTrue(os.path.isfile(self.kept))


if __name__ == "__main__":
    unittest.main()
