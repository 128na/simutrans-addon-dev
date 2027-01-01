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
game_defaults() { SAVE=${SAVE:-flat_a}; }
game_up() { [ -f running ]; }
game_start() { [ ! -f running ] || return 1; rm -rf "$WORK"; mkdir -p "$WORK"; : > "$WORK/alive"; }
game_alive() { [ -f "$1/alive" ]; }
game_stop() { rm -rf "$WORK"; rm -f running; }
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


@unittest.skipIf(
    BASH is None or "system32" in BASH.lower(),
    "bash が無い（Windows は Git Bash の PATH で流す）",
)
class RunningGameTest(unittest.TestCase):
    """同じ PORT で別の地図のゲームが動いていて起動を断った後は、RUN・CAPTURE を流さない（#2226）。続けて流す使い方は通る"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "ingame").mkdir()
        shutil.copy(INGAME / "game.sh", self.root / "ingame")
        (self.root / "ingame" / "game_lib.sh").write_bytes(STUB_LIB.encode("utf-8"))
        (self.root / "ingame" / "nut_lib.sh").write_bytes(b"")
        self.work = self.root / "work" / "game" / "1"
        (self.root / "x.nut").write_bytes(b"return 1;\n")
        (self.root / "ingame" / "nut_lib.sh").write_bytes(b'snow_env_check() { :; }\nnut_script() { cat "$1"; }\nguard_nut() { cat; }\n')

    def game(self, *args, **extra):
        drop = ("NUT", "MONTH", "STOP", "RUN", "CAPTURE", "SAVE", "SAVE_FILE", "OUT")
        env = {k: v for k, v in os.environ.items() if k not in drop}
        env.update(PORT="1", SPOTS="a:1:2", **extra)
        done = subprocess.run([BASH, "ingame/game.sh", *args], cwd=self.root, env=env, capture_output=True, timeout=60, check=False)
        return done.returncode, done.stderr.decode("utf-8", errors="replace")

    def boot(self, **extra):
        code, err = self.game(**extra)
        if code == 0:
            (self.root / "running").write_bytes(b"")
        return code, err

    def test_refused_boot_of_another_map_blocks_following_calls(self):
        self.assertEqual(self.boot()[0], 0)
        code, err = self.boot(SAVE="flat_b")
        self.assertEqual(code, 1)
        self.assertIn("flat_b", err)
        self.assertEqual(self.game("CAPTURE")[0], 1)
        self.assertEqual(self.game("CAPTURE", SAVE="flat_b")[0], 1)
        code, err = self.game("RUN", NUT="x.nut")
        self.assertEqual(code, 1)
        self.assertIn("断った", err)
        # 動いている地図を名指しすれば続けられ、その後は今までどおり
        self.assertEqual(self.game("CAPTURE", SAVE="flat_a")[0], 0)
        self.assertEqual(self.game("CAPTURE")[0], 0)

    def test_unknown_running_game_blocks_following_calls(self):
        (self.root / "running").write_bytes(b"")
        self.assertEqual(self.boot()[0], 1)
        self.assertEqual(self.game("CAPTURE")[0], 1)

    def test_stale_record_of_a_dead_game_is_not_trusted(self):
        self.assertEqual(self.boot()[0], 0)
        (self.work / "alive").unlink()   # 落ちた後に、ほかの場所が同じ PORT で起動した
        self.assertEqual(self.boot()[0], 1)
        code, err = self.game("CAPTURE", SAVE="flat_a")
        self.assertEqual(code, 1)
        self.assertNotIn("SAVE=", err)

    def test_stop_clears_the_refusal(self):
        (self.root / "running").write_bytes(b"")
        self.assertEqual(self.boot()[0], 1)
        self.assertEqual(self.game("STOP")[0], 0)
        self.assertEqual(self.game("CAPTURE")[0], 0)

    def test_save_name_continues_a_game_booted_with_save_file(self):
        self.assertEqual(self.boot(SAVE="flat_a", SAVE_FILE="x/y.sve")[0], 0)
        self.assertEqual(self.game("CAPTURE", SAVE="flat_a")[0], 0)
        self.assertEqual(self.game("CAPTURE", SAVE_FILE="x/z.sve")[0], 1)

    def test_continuing_the_running_game_is_unchanged(self):
        self.assertEqual(self.boot()[0], 0)
        self.assertEqual(self.game("CAPTURE")[0], 0)
        self.assertEqual(self.boot()[0], 1)   # 同じ地図の二重起動は断るが、続けて流せる
        self.assertEqual(self.game("CAPTURE")[0], 0)
        self.assertEqual(self.game("CAPTURE", SAVE="flat_b")[0], 1)


if __name__ == "__main__":
    unittest.main()
