"""配る前の道具 pack/release_check.py と pack/std_start.py（#1322）。段の合否と終了コード、本家の起動の判定、写しの消し方、CI の zip を渡す --zips（#1368）。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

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
    def run_stages(self, fail=(), only=None, std_dir="std", zips=None):
        with tempfile.TemporaryDirectory() as tmp:
            run = FakeRun(tmp, fail)
            with contextlib.redirect_stdout(io.StringIO()):
                results = rc.run_stages(run, only, std_dir, zips)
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


    def test_zips_skips_pack_stages_and_is_not_pass(self):
        called, results = self.run_stages(zips="ci")
        self.assertEqual(called, ["prepare", "unzip", "beta", "beta-old", "save", "save-old", "checkmap", "std"])
        for name in rc.PACK:
            self.assertEqual(results[name][0], rc.SKIP)
            self.assertIn("確かめていない", results[name][1])
        self.assertEqual(rc.exit_code(results), 2)

    def test_zips_only_still_unzips(self):
        called, _ = self.run_stages(only=["beta"], zips="ci")
        self.assertEqual(called, ["unzip", "beta"])

    def test_bad_zips_stop(self):
        called, results = self.run_stages(fail=("unzip",), zips="ci")
        self.assertEqual(called, ["prepare", "unzip"])
        self.assertEqual(results["beta"][0], rc.SKIP)
        self.assertEqual(rc.exit_code(results), 1)


class Main(unittest.TestCase):
    """main を、外の道具を呼ぶ所（Run.cmd）だけ差し替えて流す"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.here = os.path.join(tmp.name, "ami")
        self.given = os.path.join(tmp.name, "given")
        os.makedirs(self.given)
        self.write_zip("ami-v9.9.zip", rc.MAIN)
        self.write_zip("ami-v9.9-old.zip", [rc.OLD])
        self.cmds, self.fail = [], ()
        for patcher in (mock.patch.object(rc, "HERE", self.here), mock.patch.object(rc.Run, "cmd", self.cmd), mock.patch.dict(os.environ)):
            patcher.start()
            self.addCleanup(patcher.stop)
        for k in ("GAME_DIR", "PORT", "STD_DIR"):
            os.environ.pop(k, None)

    def cmd(self, args, env=None, cwd=None):
        self.cmds.append((args, env))
        if any(f in args for f in self.fail):
            raise rc.StageError("わざと落とした")

    def write_zip(self, name, paks, folder=None):
        with zipfile.ZipFile(os.path.join(folder or self.given, name), "w") as z:
            z.writestr("ami_readme.txt", name)
            for p in paks:
                z.writestr(f"pak128/{p}.pak", name)

    def main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), self.assertRaises(SystemExit) as cm:
            rc.main(["--version", "v9.9", *args])
        return cm.exception.code, out.getvalue()

    def game_args(self):
        return ("--prev", "v9.8", "--game-dir", "game", "--base-port", "47300", "--zips", self.given, "--only")

    def test_given_zips_reach_later_stages(self):
        # 前に自分で組んで展開した物が残っていても、渡した zip の pak を使う
        stale = os.path.join(self.here, "work", "release", "ami-v9.9", "pak128")
        os.makedirs(stale)
        open(os.path.join(stale, "stale.pak"), "w").close()
        for suffix, paks in (("", rc.MAIN), ("-old", [rc.OLD])):
            old = os.path.join(self.here, "work", "release", "prev")
            os.makedirs(old, exist_ok=True)
            self.write_zip(f"ami-v9.8{suffix}.zip", [*paks, "gone"] if not suffix else paks, old)
            os.makedirs(os.path.join(old, f"ami-v9.8{suffix}", "pak128"))
            open(os.path.join(old, f"ami-v9.8{suffix}", "pak128", "x.pak"), "w").close()
        with zipfile.ZipFile(os.path.join(self.given, "ami-v9.9.zip"), "a") as z:
            z.writestr("pak128/compat.tab", "ami_a\nami_b\n")  # 旧描画位置の zip には無い
        code, out = self.main(*self.game_args(), "beta", "beta-old", "save", "checkmap")
        self.assertEqual(code, 2, out)
        self.assertIn("無くなった 1。", out)
        self.assertRegex(out, r"verify +流していない")
        self.assertRegex(out, r"SHA-256 [0-9a-f]{64}  ami-v9\.9\.zip（--zips で渡した物）")
        main = [f"work/release/given/ami-v9.9/pak128/{p}.pak" for p in sorted(rc.MAIN)]
        old = [f"work/release/given/ami-v9.9-old/pak128/{rc.OLD}.pak"]
        envs = [env for _, env in self.cmds]
        self.assertEqual([envs[0]["PAKS"], envs[1]["PAKS"], envs[2]["NEW_PAKS"], envs[3]["PAKS"]],
                         [" ".join(x) for x in (main, old, main, main + old)])
        self.assertTrue(all(os.path.isfile(os.path.join(self.here, p)) for p in main + old))
        # save の段は、渡した zip の compat.tab と、消える物の一覧を save_compare.sh に渡す（#1778）
        self.assertEqual((envs[2]["COMPAT"], envs[2]["REMOVED"]),
                         ("work/release/given/ami-v9.9/pak128/compat.tab", "checks/released_names.tsv"))

    def test_compare_files(self):
        """段の結果を、比べやすい決まった順のテキストで出す。落ちた回に前の回の物を残さない（#1369）"""
        for suffix, paks in (("", rc.MAIN), ("-old", [rc.OLD])):
            folder = os.path.join(self.here, "work", "release", "prev", f"ami-v9.8{suffix}", "pak128")
            os.makedirs(folder)
            open(os.path.join(folder, "x.pak"), "w").close()
        run_cmd = self.cmd

        def cmd(run, args, env=None, cwd=None):
            run_cmd(args, env)
            with open(run.log, "a", encoding="utf8") as f:
                f.write("ok 3 items\n")
            if "GAME_LOG_DIR" in env:
                os.makedirs(env["GAME_LOG_DIR"])
                with open(os.path.join(env["GAME_LOG_DIR"], "save_compare.log"), "w", encoding="utf8") as f:
                    f.write("ERROR: crossing_t::finish_rd:\tway/ground missing at 1,2 => ignore\n" * 2)
            if "ingame/save_compare.sh" in args:
                out = os.path.join(self.here, "work", "save_compare", env["PORT"])
                os.makedirs(out, exist_ok=True)
                for name, text in (("before.txt", "7:b=2;7:a=1;"), ("after.txt", "7:b=1;")):
                    with open(os.path.join(out, name), "w", encoding="utf8") as f:
                        f.write(text)
            if "ingame/checkmap.sh" in args:
                out = os.path.join(self.here, env["OUT"])
                os.makedirs(out, exist_ok=True)
                for name in ("index.tsv", "missing.tsv"):
                    with open(os.path.join(out, name), "w", encoding="utf8") as f:
                        f.write(name)

        with mock.patch.object(rc.Run, "cmd", cmd):
            code, text = self.main(*self.game_args(), *rc.GAME)
        self.assertEqual(code, 2, text)
        if os.name != "nt":
            self.assertIn("踏切の読み込みの途中の表示 2 件", text)
        compare = os.path.join(self.here, "work", "release", "check", "v9.9", "compare")

        def read(name):
            with open(os.path.join(compare, name), encoding="utf8") as f:
                return f.read()

        self.assertEqual(read("save.tsv"), "name\tbefore\tafter\n7:a\t1\t0\n7:b\t2\t1\n")
        self.assertEqual(read("save-old.tsv"), read("save.tsv"))
        self.assertEqual((read("index.tsv"), read("missing.tsv")), ("index.tsv", "missing.tsv"))
        stages = read("stages.tsv")
        self.assertIn(f"save\t{rc.PASS}\t3\n", stages)
        # 1 段だけのやり直しは stages.tsv を残す。落ちた段の前の回の物は消す
        self.fail = ("ingame/save_compare.sh", "ingame/checkmap.sh")
        with mock.patch.object(rc.Run, "cmd", cmd):
            self.assertEqual(self.main(*self.game_args(), "save", "checkmap")[0], 1)
        self.assertEqual(read("stages.tsv"), stages)
        self.assertIn(f"beta\t{rc.SKIP}\t\n", read("stages-only.tsv"))
        for name in ("save.tsv", "index.tsv", "missing.tsv"):
            self.assertFalse(os.path.exists(os.path.join(compare, name)), name)
        self.assertTrue(os.path.exists(os.path.join(compare, "save-old.tsv")))
        # 5 段を流す回は、始めに前の回の compare/ を消す
        self.main(*self.game_args(), *rc.GAME)
        self.assertFalse(os.path.exists(os.path.join(compare, "save-old.tsv")))

    def test_bad_given_zips_fail(self):
        for label, change in (("並びが違う", lambda: self.write_zip("ami-v9.9.zip", rc.MAIN[1:])),
                              ("壊れている", lambda: open(os.path.join(self.given, "ami-v9.9.zip"), "w").close()),
                              ("無い", lambda: os.remove(os.path.join(self.given, "ami-v9.9.zip")))):
            with self.subTest(label):
                change()
                code, out = self.main(*self.game_args(), "beta")
                self.assertEqual(code, 1, out)
                self.assertRegex(out, r"unzip +不合格")
                self.assertEqual(self.cmds, [])

    def test_pack_runs_only_pack_stages(self):
        code, out = self.main("--pack")
        self.assertEqual(code, 0, out)
        self.assertEqual([args[3] for args, _ in self.cmds], ["pack/build.py"] + ["pack/release.py"] * 4)
        self.assertFalse(any("--prev" in args for args, _ in self.cmds))
        self.assertIn("ほかの段は流していない", out)

    def test_pack_fails_when_verify_fails(self):
        self.fail = ("--verify",)
        self.assertEqual(self.main("--pack")[0], 1)

    def test_verify_gets_prev_zips(self):
        code, out = self.main("--prev", "v9.8", "--only", "verify", "verify-old")
        self.assertEqual(code, 2, out)
        self.assertEqual([args[args.index("--prev") + 1] for args, _ in self.cmds],
                         ["work/release/prev/ami-v9.8.zip", "work/release/prev/ami-v9.8-old.zip"])

    def test_bad_arguments(self):
        for args in ((), ("--pack", "--only", "zip"), ("--pack", "--prev", "v9.8"), ("--pack", "--zips", self.given), ("--prev", "v9.8", "--zips", self.given, "--only", "verify")):
            with self.subTest(args):
                code, out = self.main(*args)
                self.assertEqual(code, 2)
                self.assertIn("usage:", out)
        self.assertEqual(self.cmds, [])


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
