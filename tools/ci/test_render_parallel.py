"""render_parallel.py が、呼ぶ場所の違い（#512）と Blender の場所が無いことを、何も書く前に止めること。Blender は使わない。"""
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender", "render_parallel.py")


def run(cwd):
    # Blender には無いパスを渡し、判定を通った場合も描画を始めない
    cmd = [sys.executable, "-X", "utf8", SCRIPT, "--blender", os.path.join(cwd, "no-blender"),
           "--slot-dir", os.path.join(cwd, "slots"), "target"]
    return subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=60)


class RenderParallelPlaceTest(unittest.TestCase):
    def test_stops_without_entry_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            r = run(d)
            self.assertEqual(r.returncode, 2, r.stderr.decode(errors="replace"))
            self.assertEqual(os.listdir(d), [])

    def test_passes_with_entry(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "blender"))
            open(os.path.join(d, "blender", "render.py"), "w").close()
            r = run(d)
            self.assertNotEqual(r.returncode, 2, r.stderr.decode(errors="replace"))
            self.assertTrue(os.path.isdir(os.path.join(d, "work")))

    def test_stops_without_blender_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "blender"))
            open(os.path.join(d, "blender", "render.py"), "w").close()
            env = {k: v for k, v in os.environ.items() if k.upper() != "SHEET_BLENDER"}
            env["PATH"] = d  # blender が PATH にも無い状態にする
            cmd = [sys.executable, "-X", "utf8", SCRIPT, "--slot-dir", os.path.join(d, "slots"), "target"]
            r = subprocess.run(cmd, cwd=d, env=env, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 2, r.stderr.decode(errors="replace"))
            self.assertIn("SHEET_BLENDER", r.stderr.decode("utf-8", errors="replace"))
            self.assertEqual(os.listdir(d), ["blender"])

    def test_list_takes_no_targets_and_rendering_needs_targets(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "blender"))
            open(os.path.join(d, "blender", "render.py"), "w").close()  # 入口が無いと、別の判定が先に 2 を返す
            for extra, word in ((["--list", "target"], "対象を渡さずに使う"), ([], "1 つ以上渡す")):
                cmd = [sys.executable, "-X", "utf8", SCRIPT, "--blender", sys.executable, *extra]
                r = subprocess.run(cmd, cwd=d, capture_output=True, timeout=60)
                self.assertEqual(r.returncode, 2, r.stderr.decode(errors="replace"))
                self.assertIn(word, r.stderr.decode("utf-8", errors="replace"))
            self.assertEqual(os.listdir(d), ["blender"])

    def test_list_targets_prints_the_names_the_entry_would_render(self):
        """list_targets.py は、入口の run_targets を差し替えて名前を出す。sheetlib（bpy が要る）は代わりの物にする"""
        lister = os.path.join(os.path.dirname(SCRIPT), "list_targets.py")
        driver = ("import runpy, sys, types; sys.modules['sheetlib'] = types.ModuleType('sheetlib');"
                  "sys.argv = ['blender', '--', sys.argv[2]]; runpy.run_path(%r, run_name='__main__')" % lister)
        call = "import sys, sheetlib as R\n%sR.run_targets({'a': None, 'b': None}, ['a'])\nraise SystemExit('drawn')\n"
        # 入口が `--` を足さなければ登録した全部、足せば（AMI の 256）その対象だけ
        for added, want in (("", ["a", "b"]), ("sys.argv += ['--', 'b']\n", ["b"])):
            with tempfile.TemporaryDirectory() as d:
                entry = os.path.join(d, "render.py")
                with open(entry, "w", encoding="utf8") as f:
                    f.write(call % added)
                r = subprocess.run([sys.executable, "-X", "utf8", "-c", driver, "-", entry], capture_output=True, timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))
                self.assertEqual(r.stdout.decode().splitlines(),
                                 ["[target] " + n for n in want])

    def test_list_fails_without_names_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "blender"))
            open(os.path.join(d, "blender", "render.py"), "w").close()
            # Blender の代わりの python は Blender の引数を知らないので失敗する
            cmd = [sys.executable, "-X", "utf8", SCRIPT, "--blender", sys.executable, "--list"]
            r = subprocess.run(cmd, cwd=d, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 1, r.stderr.decode(errors="replace"))
            self.assertEqual(r.stdout, b"")
            self.assertEqual(os.listdir(d), ["blender"])


if __name__ == "__main__":
    unittest.main()
