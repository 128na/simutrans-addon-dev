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
            for extra, word in ((["--list", "target"], "--list"), ([], "--list")):
                cmd = [sys.executable, "-X", "utf8", SCRIPT, "--blender", sys.executable, *extra]
                r = subprocess.run(cmd, cwd=d, capture_output=True, timeout=60)
                self.assertEqual(r.returncode, 2, r.stderr.decode(errors="replace"))
                self.assertIn(word, r.stderr.decode("utf-8", errors="replace"))
            self.assertEqual(os.listdir(d), [])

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
