"""game.sh CAPTURE は、大文字と小文字だけが違う名前（Windows で同じファイルになる）を撮る前に止める（#2105・#2226）。ゲームは使わない。"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

INGAME = Path(__file__).resolve().parents[1] / "ingame"
BASH = shutil.which("bash")

# ゲームと MCP を使わない代わり。M は撮った回数を数える
STUB_LIB = """\
month_env_check() { :; }
jump_nut() { :; }
stub_m() { echo x >> calls; }
M=stub_m
sleep() { :; }
"""


@unittest.skipIf(
    BASH is None or "system32" in BASH.lower(),
    "bash が無い（Windows は Git Bash の PATH で流す）",
)
class CaptureNameTest(unittest.TestCase):
    def capture(self, spots, old=()):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        ingame = root / "ingame"
        ingame.mkdir()
        shutil.copy(INGAME / "game.sh", ingame)
        (ingame / "game_lib.sh").write_bytes(STUB_LIB.encode("utf-8"))
        (ingame / "nut_lib.sh").write_bytes(b"")
        (root / "shots").mkdir()
        for name in old:
            (root / "shots" / name).write_bytes(b"")
        env = {k: v for k, v in os.environ.items() if k not in ("NUT", "MONTH", "STOP", "RUN", "CAPTURE")}
        env.update(PORT="1", SPOTS=spots, OUT="shots")
        done = subprocess.run([BASH, "ingame/game.sh", "CAPTURE"], cwd=root, env=env, capture_output=True, timeout=60, check=False)
        return done.returncode, done.stderr.decode("utf-8", errors="replace"), (root / "calls").exists()

    def test_names_that_differ_only_in_case_stop_before_shooting(self):
        for spots in ("a3:1:2 A3:3:4", "a3:1:2 b:1:1 a3:3:4"):
            with self.subTest(spots=spots):
                code, err, shot = self.capture(spots)
                self.assertEqual((code, shot), (1, False))
                self.assertIn("a3", err)

    def test_old_file_that_differs_only_in_case_stops_before_shooting(self):
        code, err, shot = self.capture("b:1:1 a3:1:2", old=("A3.png",))
        self.assertEqual((code, shot), (1, False))
        self.assertIn("A3.png", err)

    def test_retake_and_other_old_files_are_shot(self):
        code, err, shot = self.capture("a3:1:2 b:1:1", old=("a3.png", "a30.png", "A.png", "a3.txt"))
        self.assertEqual((code, shot), (0, True), err)

    def test_distinct_names_are_shot(self):
        code, err, shot = self.capture("a3:1:2 a5:3:4 A4:1:1")
        self.assertEqual((code, shot), (0, True), err)


if __name__ == "__main__":
    unittest.main()
