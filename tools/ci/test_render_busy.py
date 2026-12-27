"""render_parallel.py が、ほかの回が描画中の対象（#949）と --shard の二重がけ（#953）を、描く前に止めること。

Blender の代わりに、下の DRIVER が起こす python の代役（STUB）を使う。代役は started_<対象> を置き、go ができるまで待つ。
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import render_busy  # noqa: E402
NAMES = ["a", "b", "c", "d"]

STUB = """import os, sys, time
if sys.argv[sys.argv.index("--python") + 1].endswith("list_targets.py"):
    for n in %r:
        print("[target] " + n)
    sys.exit(0)
# 回ごとの別の名前で作って閉じてから started_ に改名する（started_ が見えた後は、代役はそのファイルを開いていない。#1255）。
# 同じ対象を描く回が並ぶテストがあるので、改名が重なって失敗しても、started_ があればよい
tmp = "starting_" + sys.argv[-1] + "_" + str(os.getpid())
open(tmp, "w").close()
try:
    os.replace(tmp, "started_" + sys.argv[-1])
except OSError:
    if not os.path.exists("started_" + sys.argv[-1]):
        raise
end = time.time() + 60
while not (os.path.exists("go") or os.path.exists("go_" + sys.argv[-1])) and time.time() < end:
    time.sleep(0.05)
""" % (NAMES,)

DRIVER = """import os, runpy, subprocess, sys, time
_sleep = time.sleep
time.sleep = lambda s: _sleep(min(s, 0.05))  # 回の 1 秒おきの見回りを、テストの間だけ短くする（#1278）
script, stub = sys.argv[1], sys.argv[2]
class Popen(subprocess.Popen):
    def __init__(self, cmd, *a, **k):
        if cmd[0] == "stub-blender":
            cmd = [sys.executable, stub, *cmd[1:]]
        super().__init__(cmd, *a, **k)
subprocess.Popen = Popen
sys.argv = [script, *sys.argv[3:]]
sys.path.insert(0, os.path.dirname(script))
runpy.run_path(script, run_name="__main__")
"""


class Tree:
    """代役で描く作業ツリー 1 つ分のアドオンのディレクトリ。script は render_parallel.py"""

    def __init__(self, folder, script):
        self.dir = folder
        self.script = script
        os.makedirs(os.path.join(folder, "blender", "refine"))
        for entry in ("blender/render.py", "blender/refine/round.py"):
            open(os.path.join(folder, entry), "w").close()
        for name, text in (("stub.py", STUB), ("driver.py", DRIVER)):
            with open(os.path.join(folder, name), "w", encoding="utf8") as f:
                f.write(text)
        self.running = []

    def start(self, *args, **env):
        # 代役は優先度「通常」で起こす。既定の「低」は本番の Blender 用で、全コアが「通常」の処理で埋まると代役の起動が待ちの上限を超える（#1662）
        cmd = [sys.executable, "-X", "utf8", os.path.join(self.dir, "driver.py"), self.script, os.path.join(self.dir, "stub.py"),
               "--blender", "stub-blender", "--priority", "normal", "--slot-dir", os.path.join(self.dir, "slots"), "--slots", "8", "--jobs", "8", *args]
        base = {k: v for k, v in os.environ.items() if not k.startswith(("SHEET_", "AMI_"))}
        p = subprocess.Popen(cmd, cwd=self.dir, env=dict(base, **env), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.running.append(p)
        return p

    def wait_started(self, p, *targets):
        end = time.time() + 30
        while not all(os.path.exists(os.path.join(self.dir, "started_" + t)) for t in targets):
            if p.poll() is not None or time.time() > end:
                raise AssertionError(f"描き始めない: {targets}: {p.communicate()[0].decode(errors='replace')}")
            time.sleep(0.05)

    def started(self):
        return sorted(os.path.basename(p)[len("started_"):] for p in glob.glob(os.path.join(self.dir, "started_*")))

    def finish(self, p):
        open(os.path.join(self.dir, "go"), "w").close()
        return self.result(p)

    def result(self, p):
        out = p.communicate(timeout=60)[0].decode("utf-8", errors="replace")
        return p.returncode, out

    def close(self):
        open(os.path.join(self.dir, "go"), "w").close()
        for p in self.running:
            if p.poll() is None:
                p.communicate(timeout=60)
            p.stdout.close()


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        # 道具は一時の場所に写して使う（render_done の鍵は、道具がアドオンと別のドライブにあると作れない）
        tools = os.path.join(self.tmp, "tools")
        shutil.copytree(os.path.join(ROOT, "tools", "blender"), tools, ignore=shutil.ignore_patterns("__pycache__"))
        self.script = os.path.join(tools, "render_parallel.py")
        self.tree = self.new_tree("one")

    def new_tree(self, name):
        tree = Tree(os.path.join(self.tmp, name), self.script)
        self.addCleanup(tree.close)
        return tree


class StaleMarkerRunTest(Base):
    """--skip-existing で、今の一覧に無い名前の印がある対象だけを描かない（#1448）"""

    def run_resume(self, *targets):
        folder = os.path.join(self.tree.dir, "work", "render_done", "128")
        os.makedirs(folder)
        for ext, text in ((".json", '{"key": "x", "files": {}}'), (".files", "")):
            with open(os.path.join(folder, "old" + ext), "w", encoding="utf8") as f:
                f.write(text)
        return self.tree.finish(self.tree.start("--skip-existing", *targets))

    def test_stale_name_is_not_drawn(self):
        code, out = self.run_resume("old", "a")
        self.assertEqual(code, 0, out)
        self.assertIn("一覧に無い名前なので描かない", out)
        self.assertEqual(self.tree.started(), ["a"])

    def test_unknown_name_without_marker_is_still_drawn(self):
        code, out = self.run_resume("zzz")
        self.assertEqual(self.tree.started(), ["zzz"], out)


class BusyTest(Base):
    def test_second_run_with_a_shared_target_draws_nothing(self):
        t = self.tree
        first = t.start("a")
        t.wait_started(first, "a")
        code, out = t.result(t.start("b", "a"))
        self.assertEqual(code, 1, out)
        self.assertIn(f"a（PID {first.pid}）", out)
        self.assertNotIn("b（PID", out)
        self.assertNotIn("[render] done in", out)
        self.assertEqual(t.started(), ["a"])  # 重ならない b も描かない
        code, out = t.finish(first)
        self.assertEqual(code, 0, out)

    def test_mark_is_kept_until_the_run_ends(self):
        t = self.tree
        first = t.start("a", "b")
        t.wait_started(first, "a", "b")
        open(os.path.join(t.dir, "go_a"), "w").close()
        self.assertIn(b"a: ok", self.lines_until(first, b"] a: ")[-1])
        code, out = t.result(t.start("a"))
        self.assertEqual(code, 1, out)
        code, out = t.finish(first)
        self.assertEqual(code, 0, out)

    def lines_until(self, p, word):
        seen = []
        for line in iter(p.stdout.readline, b""):
            seen.append(line)
            if word in line:
                break
        return seen

    def test_runs_without_shared_targets_run_together(self):
        t = self.tree
        first = t.start("a")
        t.wait_started(first, "a")
        second = t.start("b")
        t.wait_started(second, "b")
        for p in (first, second):
            code, out = t.finish(p)
            self.assertEqual(code, 0, out)

    def test_killed_run_leaves_no_mark(self):
        t = self.tree
        first = t.start("a")
        t.wait_started(first, "a")
        first.kill()
        first.communicate(timeout=60)
        # 代役は親の後から終わることがある（Windows の Job は子を非同期に止める）。started_a は開いていないので消せる
        os.remove(os.path.join(t.dir, "started_a"))
        again = t.start("a")
        t.wait_started(again, "a")
        code, out = t.finish(again)
        self.assertEqual(code, 0, out)

    def test_same_run_and_next_run_are_not_stopped(self):
        t = self.tree
        open(os.path.join(t.dir, "go"), "w").close()
        for args in (("a", "a"), ("a",), ("--skip-existing", "a")):
            code, out = t.result(t.start(*args))
            self.assertEqual(code, 0, out)

    def test_other_size_output_round_and_tree_are_not_stopped(self):
        t = self.tree
        first = t.start("a")
        t.wait_started(first, "a")
        round_1 = t.start("--entry", "blender/refine/round.py", "a", AMI_FAMILY="road", AMI_ROUND="1")
        others = [round_1,
                  t.start("a", SHEET_PAK_SIZE="256"),
                  t.start("--entry", "blender/refine/round.py", "a", AMI_FAMILY="road", AMI_ROUND="2")]
        other_tree = self.new_tree("two")
        elsewhere = other_tree.start("a")
        other_tree.wait_started(elsewhere, "a")
        # 同じ鍵のラウンドと、試し描きは止める
        end = time.time() + 30
        while not glob.glob(os.path.join(t.dir, "work", "render_busy", "128", "*road+1", "a", "pid")) and time.time() < end:
            time.sleep(0.05)
        for args, env in ((("--entry", "blender/refine/round.py", "a"), {"AMI_FAMILY": "road", "AMI_ROUND": "1"}),
                          (("a",), {"SHEET_ONLY": "ns"}), (("a",), {"SHEET_LAYOUT": "1"})):
            code, out = t.result(t.start(*args, **env))
            self.assertEqual(code, 1, out)
        for tree, p in [(t, first), *((t, p) for p in others), (other_tree, elsewhere)]:
            code, out = tree.finish(p)
            self.assertEqual(code, 0, out)
        # ラウンドの回のログと印は出力先ごと、render.py の回は work/ の直下（#886）
        work = os.path.join(t.dir, "work")
        self.assertTrue(os.path.isfile(os.path.join(work, "render_a.log")))
        for key in ("1", "2"):
            sub = f"blender-refine-round.py+road+{key}"
            self.assertTrue(os.path.isfile(os.path.join(work, "render_logs", sub, "render_a.log")), sub)
            self.assertTrue(os.path.isdir(os.path.join(work, "render_done", "128", sub)), sub)

    def test_only_render_parallel_takes_marks(self):
        # render.py が最後に呼ぶ icons.py --own など、回の中の子が印を取ると自分の回で止まる
        users = []
        for top in ("tools/blender", "addons"):
            for path in glob.glob(os.path.join(ROOT, top, "**", "*.py"), recursive=True):
                # work/・work256/（git 管理外）は数えない。描画の後の work/render_busy/ には入口の名前（blender-render.py など）の
                # フォルダが残り、work/ の下には道具の写しを置くことがある
                if {"work", "work256"} & set(os.path.relpath(path, ROOT).split(os.sep)) or not os.path.isfile(path):
                    continue
                with open(path, encoding="utf8", errors="replace") as f:
                    if "import render_busy" in f.read():
                        users.append(os.path.basename(path))
        self.assertEqual(users, ["render_parallel.py"])


class OutputNameTest(unittest.TestCase):
    def name(self, entry, **env):
        return render_busy.output_name(os.path.abspath("addon"), entry, env)

    def test_entry_and_its_variables_decide_the_output(self):
        round_py, calib = "blender/refine/round.py", "blender/refine/surface_calib.py"
        different = [self.name("blender/render.py"), self.name("blender/other.py"),
                     self.name(round_py, AMI_FAMILY="road", AMI_ROUND="1"), self.name(round_py, AMI_FAMILY="rail", AMI_ROUND="1"),
                     self.name(round_py, AMI_FAMILY="road", AMI_ROUND="2"),
                     self.name(calib, AMI_SURFACE="1"), self.name(calib, AMI_SURFACE="2")]
        self.assertEqual(len(set(different)), len(different), different)

    def test_folder_of_markers_and_logs(self):
        # render.py の回の印とログの場所は変えない（#886）
        addon = os.path.abspath("addon")
        self.assertEqual(render_busy.output_folder(addon, "blender/render.py", {"AMI_ROUND": "1"}), "")
        self.assertEqual(render_busy.output_folder(addon, "blender/refine/round.py", {"AMI_FAMILY": "road", "AMI_ROUND": "1"}),
                         self.name("blender/refine/round.py", AMI_FAMILY="road", AMI_ROUND="1"))

    def test_same_output(self):
        self.assertEqual(self.name("blender/render.py", SHEET_ONLY="ns", SHEET_LAYOUT="1", AMI_ROUND="1"),
                         self.name("./blender/render.py"))
        self.assertEqual(self.name("blender/refine/round.py", AMI_ROUND="1"),
                         self.name("blender/refine/round.py", AMI_FAMILY="rail_ballast", AMI_ROUND="1"))


class DoubleShardTest(Base):
    def test_order_of_dependents_is_taken_into_account(self):
        t = self.tree  # a を b の後に描くと、組は b c / d a になる
        with open(os.path.join(t.dir, "blender", "render_after.py"), "w", encoding="utf8") as f:
            f.write("AFTER = {'a': ('b',)}\n")
        code, out = t.result(t.start("--shard", "2/2", "d", "a"))
        self.assertEqual(code, 2, out)
        self.assertEqual(t.started(), [])

    def test_shard_of_listed_shard_stops_before_drawing(self):
        t = self.tree
        code, out = t.result(t.start("--shard", "2/2", "c", "d"))
        self.assertEqual(code, 2, out)
        self.assertIn("--shard", out)
        self.assertEqual(t.started(), [])
        self.assertFalse(os.path.exists(os.path.join(t.dir, "work")))

    def test_correct_forms_still_draw(self):
        for name, args, drawn in (("all", ("--shard", "2/2", *NAMES), ["c", "d"]),
                                  ("listed", ("c", "d"), ["c", "d"]),
                                  ("some", ("--shard", "1/2", "b", "d"), ["b"]),
                                  ("one_group", ("--shard", "1/1", *NAMES), NAMES)):
            t = self.new_tree(name)
            open(os.path.join(t.dir, "go"), "w").close()
            code, out = t.result(t.start(*args))
            self.assertEqual(code, 0, out)
            self.assertEqual(t.started(), drawn, out)


if __name__ == "__main__":
    unittest.main()
