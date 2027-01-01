"""script_tools/verify*.py は、ゲームの起動を断られたら、MCP に送らずに 0 でない終了コードで止まる（#2244）。ゲームは使わない。"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ADDON = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")

# ゲームの代わり。running があれば同じポートで別のゲームが動いている
STUB_LIB = """\
month_env_check() { :; }
game_defaults() { SAVE=${SAVE:-flat_a}; }
game_up() { [ -f running ]; }
game_start() { [ ! -f running ] || { echo "ポート $PORT で既にゲームが動いている" >&2; return 1; }; mkdir -p "$WORK"; : > "$WORK/alive"; }
game_alive() { [ -f "$1/alive" ]; }
game_stop() { [ ! -f stop_fails ]; }
"""

# verify.py を読み、置き場を仮のアドオンに向けて、起動の後の 1 行まで進むかを見る
DRIVER = """\
import sys
sys.path.insert(0, sys.argv[1])
import verify as v
v.ADDON = sys.argv[2]
v.sh(["ingame/game.sh"] + sys.argv[3:], {"PORT": "1", "SAVE": "flat_b", "NUT": ""})
print("PASSED")
"""


@unittest.skipIf(
    BASH is None or "system32" in BASH.lower(),
    "bash が無い（Windows は Git Bash の PATH で流す）",
)
class VerifyLaunchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "ingame").mkdir()
        shutil.copy(ADDON / "ingame" / "game.sh", self.root / "ingame")
        (self.root / "ingame" / "game_lib.sh").write_bytes(STUB_LIB.encode("utf-8"))
        (self.root / "ingame" / "nut_lib.sh").write_bytes(b"snow_env_check() { :; }\n")
        (self.root / "mcp_client.py").write_text("", encoding="utf-8")

    def sh(self, *args, extra=()):
        env = dict(os.environ, PORT="1", MCP_CLIENT=str(self.root / "mcp_client.py"), BASH_EXE=BASH, PYTHONUTF8="1")
        for k in ("STOP", "RUN", "CAPTURE", "SNOW", "OX", "MONTH", "SAVE_FILE"):
            env.pop(k, None)
        env.update(extra)
        return subprocess.run([sys.executable, "-c", DRIVER, str(ADDON / "script_tools"), str(self.root), *args],
                              env=env, capture_output=True, timeout=60, check=False)

    def test_other_map_on_same_port_stops(self):
        (self.root / "running").touch()
        work = self.root / "work" / "game" / "1"
        work.mkdir(parents=True)
        (work / "alive").touch()
        (work / ".save").write_bytes(b"flat_a\n")
        done = self.sh()
        err = done.stderr.decode("utf-8", "replace")
        self.assertEqual(done.returncode, 1, err)
        self.assertNotIn(b"PASSED", done.stdout)
        self.assertIn("起動していない。指定の地図は flat_b", err)

    def test_refused_start_shows_only_this_run(self):
        (self.root / "work").mkdir()
        (self.root / "work" / "script_tools_game.log").write_bytes("前の回の出力\n".encode("utf-8"))
        (self.root / "running").touch()
        err = self.sh().stderr.decode("utf-8", "replace")
        self.assertIn("既にゲームが動いている", err)
        self.assertNotIn("前の回の出力", err)

    def test_successful_start_goes_on(self):
        done = self.sh()
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        self.assertIn(b"PASSED", done.stdout)

    def test_leftover_mode_env_is_ignored(self):
        (self.root / "running").touch()
        done = self.sh(extra={"RUN": "1"})
        self.assertEqual(done.returncode, 1, done.stderr.decode("utf-8", "replace"))
        self.assertNotIn(b"PASSED", done.stdout)

    def test_failed_stop_goes_on(self):
        (self.root / "stop_fails").touch()
        done = self.sh("STOP")
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        self.assertIn(b"PASSED", done.stdout)


if __name__ == "__main__":
    unittest.main()
