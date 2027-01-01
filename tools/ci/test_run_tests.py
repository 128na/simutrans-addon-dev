"""run_tests.py が、落ちる物・途中で抜ける物・1 件も流れない物を見落とさないこと（#1278）。"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import run_tests

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_tests.py")
OK = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n"


class RunTestsTest(unittest.TestCase):
    def run_folder(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in files.items():
                path = Path(tmp) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            done = subprocess.run([sys.executable, "-X", "utf8", SCRIPT, "--jobs", "2", tmp], capture_output=True, check=False)
        return done.returncode, done.stdout.decode("utf-8")

    def test_all_pass(self):
        rc, out = self.run_folder({"test_a.py": OK, "test_b.py": OK})
        self.assertEqual(rc, 0, out)
        self.assertIn("Ran 2 tests", out)

    def test_bad_file_fails(self):
        cases = {
            "失敗": OK.replace("pass", "self.fail('壊した')"),
            "読み込めない": "import no_such_module\n",
            "件数の行の前に抜ける": "import os\nos._exit(0)\n",
            "0 件": "",
        }
        for label, text in cases.items():
            with self.subTest(label):
                rc, out = self.run_folder({"test_a.py": OK, "test_b.py": text})
                self.assertEqual(rc, 1, out)
                self.assertIn("FAILED: test_b.py", out)

    def test_writing_tracked_file_fails(self):
        """テストのフォルダの外の追跡ファイルは、中身が同じ書き直しでも落ちる。追跡していないファイルに書くのは通す（#2036）"""
        write = OK.replace("pass", "from pathlib import Path\n        Path(__file__).parents[1].joinpath('{}').write_bytes(b'same')")
        for target, want in (("kept.txt", 1), ("new.txt", 0)):
            with self.subTest(target), tempfile.TemporaryDirectory() as tmp:
                for name in ("kept.txt", "new.txt", "gone.txt"):  # gone.txt は、CI で取っていない追跡ファイルの形
                    path = Path(tmp) / name
                    path.write_bytes(b"same")
                    os.utime(path, (0, 0))  # 時刻の刻みより早く書いても、変わったと分かるように古くする
                tests = Path(tmp) / "tests"
                tests.mkdir()
                (tests / "test_a.py").write_text(write.format(target), encoding="utf-8")
                for cmd in (["init", "-q"], ["add", "kept.txt", "gone.txt", "tests"]):
                    subprocess.run(["git", "-C", tmp, *cmd], check=True)
                (Path(tmp) / "gone.txt").unlink()
                done = subprocess.run([sys.executable, "-X", "utf8", SCRIPT, str(tests)], capture_output=True, check=False)
                out = done.stdout.decode("utf-8")
                self.assertEqual(done.returncode, want, out)
                self.assertEqual("追跡しているファイルに書いた" in out, bool(want), out)
                self.assertEqual("kept.txt" in out, bool(want), out)

    def test_child_writes_bytecode(self):
        """子に PYTHONDONTWRITEBYTECODE を渡さず、翻訳の結果を残す（#2144）。ほかの変数は渡り、呼んだ側の環境は変わらない"""
        text = OK.replace("pass", "import os, helper\n        self.assertNotIn('PYTHONDONTWRITEBYTECODE', os.environ)\n"
                                  "        self.assertEqual(os.environ['KEEP_2144'], 'x')")
        for given in ({"PYTHONDONTWRITEBYTECODE": "1"}, {}):
            with self.subTest(given), tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"KEEP_2144": "x"}):
                os.environ.pop("PYTHONDONTWRITEBYTECODE", None)
                os.environ.pop("PYTHONPYCACHEPREFIX", None)
                os.environ.update(given)
                before = dict(os.environ)
                (Path(tmp) / "helper.py").write_text("", encoding="utf-8")
                (Path(tmp) / "test_a.py").write_text(text, encoding="utf-8")
                ok, _, _, _, out = run_tests.run(tmp, "test_a.py")
                self.assertTrue(ok, out)
                self.assertTrue(list(Path(tmp).glob("__pycache__/helper.*.pyc")))
                self.assertEqual(dict(os.environ), before)

    def test_nothing_to_run_fails(self):
        self.assertEqual(self.run_folder({})[0], 1)
        self.assertEqual(self.run_folder({"test_a.py": OK, "sub/__init__.py": "", "sub/test_b.py": OK})[0], 1)


if __name__ == "__main__":
    unittest.main()
