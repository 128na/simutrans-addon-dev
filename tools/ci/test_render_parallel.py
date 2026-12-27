"""render_parallel.py が、呼ぶ場所の違い（#512）と Blender の場所が無いことを、何も書く前に止めること。Blender は使わない。"""
import os
import shutil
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
            cmd = [sys.executable, "-X", "utf8", SCRIPT, "--blender", sys.executable, "--priority", "normal", "--list"]
            r = subprocess.run(cmd, cwd=d, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 1, r.stderr.decode(errors="replace"))
            self.assertEqual(r.stdout, b"")
            self.assertEqual(os.listdir(d), ["blender"])

    def test_targets_drawn_together_do_not_share_intermediate_files(self):
        """2 つの対象が同じ名前の途中の絵（行灯の灯のマスクなど）を扱っても、ぶつからない（#1631）。
        Blender の代わりの子が、「a が書く → b が消して描き直す → a が読む」の順を待ち合わせて起こす"""
        child = """import os, sys, time
sys.path.insert(0, "tools")
import cell_dirs

def wait(name):
    end = time.time() + 30
    while not os.path.exists(name):
        if time.time() > end:
            raise SystemExit("timeout: " + name)
        time.sleep(0.05)

def mark(name):
    open(name, "w").close()

folder = cell_dirs.cell_dir("work")
os.makedirs(folder, exist_ok=True)
mask = os.path.join(folder, "wa_lamp_andon_mask.png")
if sys.argv[-1] == "a":
    mark(mask)
    mark("a_wrote")
    wait("b_removed")
    try:
        open(mask).close()
    finally:
        mark("a_read")
else:
    wait("a_wrote")
    if os.path.exists(mask):
        os.remove(mask)
    mark("b_removed")
    wait("a_read")
    mark(mask)
"""
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "blender"))
            open(os.path.join(d, "blender", "render.py"), "w").close()
            # 道具は写しを流す（印の鍵がアドオンからの相対パスを作るので、Windows で一時フォルダと別のドライブにあると止まる）
            tools = os.path.join(d, "tools")
            shutil.copytree(os.path.dirname(SCRIPT), tools, ignore=shutil.ignore_patterns("__pycache__"))
            script = os.path.join(d, "child.py")
            with open(script, "w", encoding="utf8") as f:
                f.write(child)
            if os.name == "nt":
                fake = os.path.join(d, "fake.cmd")
                with open(fake, "w", encoding="mbcs") as f:
                    f.write(f'@"{sys.executable}" -X utf8 "{script}" %*\n')
            else:
                fake = os.path.join(d, "fake.sh")
                with open(fake, "w", encoding="utf8") as f:
                    f.write(f'#!/bin/sh\nexec "{sys.executable}" -X utf8 "{script}" "$@"\n')
                os.chmod(fake, 0o755)
            env = dict(os.environ, SHEET_GAME_COLORS="0")
            env.pop("SHEET_CELL_SUB", None)
            # 代役は優先度「通常」で起こす（全コアが「通常」の処理で埋まると「低」では起動が時間切れになる。#1662）
            cmd = [sys.executable, "-X", "utf8", os.path.join(tools, "render_parallel.py"), "--blender", fake, "--slot-dir", os.path.join(d, "slots"),
                   "--priority", "normal", "--slots", "2", "--jobs", "2", "a", "b"]
            r = subprocess.run(cmd, cwd=d, env=env, capture_output=True, timeout=90)
            logs = ""
            for t in ("a", "b"):
                path = os.path.join(d, "work", f"render_{t}.log")
                if os.path.exists(path):
                    with open(path, encoding="utf8", errors="replace") as f:
                        logs += f.read()
            self.assertEqual(r.returncode, 0, (r.stdout + r.stderr).decode("utf-8", errors="replace") + logs)

    def test_cell_dir_is_per_target_and_outputs_stay_shared(self):
        base = os.path.join("x", "work")
        driver = ("import sys; sys.path.insert(0, sys.argv[1]); import cell_dirs; d = cell_dirs.cell_dir(sys.argv[2]);"
                  "print(d); print(cell_dirs.shared_dir(d))")
        for sub, want in (("a", os.path.join(base, "c", "a")), ("", base)):
            r = subprocess.run([sys.executable, "-X", "utf8", "-c", driver, os.path.dirname(SCRIPT), base],
                               env=dict(os.environ, SHEET_CELL_SUB=sub), capture_output=True, timeout=60)
            self.assertEqual(r.stdout.decode("utf-8").splitlines(), [want, base], r.stderr.decode(errors="replace"))

    def test_sheetlib_uses_the_per_target_folder(self):
        """sheetlib は bpy が要るので読み込まず、置き場を決める行を字で確かめる（#1631）"""
        for name, lines in (("core.py", ["WORK = cell_dir(os.path.join(ROOT,"]),
                            ("sheetlib.py", ['os.path.join(shared_dir(WORK), "layout")', 'os.path.join(shared_dir(WORK), "only")'])):
            with open(os.path.join(os.path.dirname(SCRIPT), "sheetlib", name), encoding="utf8") as f:
                text = f.read()
            for line in lines:
                self.assertIn(line, text)


if __name__ == "__main__":
    unittest.main()
