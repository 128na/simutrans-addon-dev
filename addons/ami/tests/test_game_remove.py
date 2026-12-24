"""写しを消すときの守り（ingame/game_lib.sh の game_remove。#1276）。

ジャンクションが外せないときに rm -rf へ進むと、PAKSET_SRC の元の pak まで消える。
「外せない」は game_unlink_all を差し替えて作り、本物のジャンクションと pak のフォルダは使わない。
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

INGAME = Path(__file__).resolve().parents[1] / "ingame"
BASH = shutil.which("bash")

# 本物の game_lib.sh を読んだ後に、ゲームと外部の道具を差し替える。FAIL_ON を含むパスは「外せない」
STUB_LIB = """\
source "$REAL_LIB"
game_unlink_all() { [ -n "${FAIL_ON:-}" ] && [[ $1 == *"$FAIL_ON"* ]] && return 1; return 0; }
game_up() { return 1; }
game_kill() { :; }
game_copy() { mkdir -p "$1"; }
game_launch() { :; }
game_wait() { :; }
makeobj() { :; }
sleep() { :; }
"""


@unittest.skipIf(
    BASH is None or "system32" in BASH.lower(),
    "bash が無い（Windows は Git Bash の PATH で流す）",
)
class GameRemoveTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        ingame = self.tmp / "ingame"
        ingame.mkdir()
        shutil.copy(INGAME / "save_compare.sh", ingame)
        self.write("ingame/game_lib.sh", STUB_LIB)
        self.write("ingame/nut_lib.sh", "")
        self.write("ingame/count_lib.sh", "")
        # 敷くスクリプトの代わり。写しを残して失敗する
        self.write(
            "ingame/beta_check.sh",
            'mkdir -p "work/beta_game/$PORT" && touch "work/beta_game/$PORT/keep"\nexit 1\n',
        )
        self.write("mcp.py", "")
        self.write("old.pak", "")

    def write(self, name, text):
        path = self.tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def bash(self, args, **env):
        drop = (
            "GAME_KEEP",
            "GAME_DIR",
            "PAKSET",
            "PAKSET_SRC",
            "SAVE",
            "SAVE_FILE",
            "WORK",
            "PORT",
        )
        base = {k: v for k, v in os.environ.items() if k not in drop}
        base.update(
            REAL_LIB=(INGAME / "game_lib.sh").as_posix(),
            MCP_CLIENT=(self.tmp / "mcp.py").as_posix(),
            **env,
        )
        return subprocess.run(
            [BASH, *args],
            cwd=self.tmp,
            env=base,
            capture_output=True,
            timeout=60,
            check=False,
        )

    def lib(self, script, fail):
        marker = self.write("copy/keep", "")
        env = {"WORK": "copy", "PORT": "1"}
        if fail:
            env["FAIL_ON"] = "copy"
        done = self.bash(["-c", ". ingame/game_lib.sh\n" + script], **env)
        return done.returncode, marker.exists()

    def test_game_stop(self):
        self.assertEqual(self.lib("game_stop", fail=False), (0, False))
        self.assertEqual(self.lib("game_stop", fail=True), (1, True))

    def test_game_start(self):
        self.assertEqual(self.lib("game_start", fail=False), (0, False))
        # 前の回の写しが外せないときは、起動もせず、終わりの trap でも消さない
        self.assertEqual(
            self.lib("trap game_cleanup EXIT; game_start || exit 1", fail=True),
            (1, True),
        )

    def compare(self, **env):
        return self.bash(
            ["ingame/save_compare.sh"],
            PORT="1",
            GAME_DIR=self.tmp.as_posix(),
            OLD_PAKS="old.pak",
            NEW_PAKS="old.pak",
            **env,
        )

    def test_save_compare_keeps_output(self):
        marker = self.write("work/save_compare/1/game/keep", "")
        self.assertEqual(self.compare(FAIL_ON="save_compare").returncode, 1)
        self.assertTrue(marker.exists())

    def test_save_compare_keeps_lay_copy(self):
        done = self.compare(FAIL_ON="beta_game")
        self.assertEqual(done.returncode, 1)
        self.assertTrue((self.tmp / "work/beta_game/1/keep").exists(), done.stderr)
        self.assertEqual(self.compare().returncode, 1)
        self.assertFalse((self.tmp / "work/beta_game/1").exists())


if __name__ == "__main__":
    unittest.main()
