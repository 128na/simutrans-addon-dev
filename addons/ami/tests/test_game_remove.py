"""写しを消すときの守り（ingame/game_lib.sh の game_remove。#1276）。

ジャンクションが外せないときに rm -rf へ進むと、PAKSET_SRC の元の pak を壊しうる。
呼ぶ側の確かめは game_unlink_all を差し替え、game_unlink_all の確かめは仮のフォルダ同士のジャンクション（Linux は symlink）で行う。
本物の pak のフォルダは使わない。
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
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
            GAME_OS="windows",  # Windows の道を、代わりの cmd.exe で確かめる
        )
        base.update(env)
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
        self.assertFalse((self.tmp / "work/beta_game").exists())  # 敷くところへ進まない

    def links(self, script):
        """置き場 work の深さ 1 と 2 に、元のフォルダ src へのリンクを作ってから script を流す"""
        keep = self.write("src/keep", "")
        self.write("other/keep", "")
        self.write("work/game/file", "")
        setup = (
            ". ingame/real.sh\n"
            'if command -v cygpath > /dev/null; then link() { game_junction "$1" "$2"; }\n'
            "else\n"
            '  link() { ln -s "$PWD/$2" "$1"; }\n'
            '  cygpath() { echo "$2"; }\n'
            '  cmd.exe() { rm -- "${@: -1}"; }\n'
            "fi\n"
            "link src/inner other && link work/pak128 src && link work/game/pak128 src || exit 9\n"
        )
        self.write("ingame/real.sh", 'source "$REAL_LIB"\n')
        return self.bash(["-c", setup + script]), keep

    def test_unlink_real_links(self):
        done, keep = self.links("game_remove work")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse((self.tmp / "work").exists())
        self.assertTrue(keep.exists())
        self.assertTrue(
            (self.tmp / "src/inner/keep").exists()
        )  # 元の中のリンクは外さない

    def test_unlink_failure_keeps_everything(self):
        for depth, path in ((1, "work/pak128"), (2, "work/game/pak128")):
            with self.subTest(depth=depth):
                other = "work/game/pak128" if depth == 1 else "work/pak128"
                done, keep = self.links(
                    f"rm -d {other} || exit 9\ncmd.exe() {{ echo ${{@: -1}} >> tried; return 1; }}\ngame_remove work"
                )
                self.assertEqual(done.returncode, 1, done.stderr)
                self.assertTrue((self.tmp / path / "keep").exists())
                self.assertTrue((self.tmp / "src/inner/keep").exists())
                self.assertTrue((self.tmp / "work/game/file").exists())
                tried = (self.tmp / "tried").read_text(
                    encoding="utf-8", errors="replace"
                )
                self.assertNotIn(
                    "inner", tried
                )  # 残ったリンクの先の物は、外そうとしない
                (self.tmp / "tried").unlink()
                shutil.rmtree(self.tmp / "src")  # 次の回のために作り直す
                subprocess.run(
                    [BASH, "-c", f"rm -d {path} 2> /dev/null || rm {path}"],
                    cwd=self.tmp,
                    check=False,
                )

    @unittest.skipUnless(sys.platform == "linux", "Linux の道（#1369）")
    def test_linux_unlink(self):
        (self.tmp / "src").mkdir()
        self.write("src/keep", "")
        (self.tmp / "work").mkdir()
        self.write("ingame/real.sh", 'source "$REAL_LIB"\n')
        done = self.bash(
            ["-c", ". ingame/real.sh; game_junction work/pak128 src && [ -L work/pak128 ] && game_remove work"], GAME_OS="linux"
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse((self.tmp / "work").exists())
        self.assertTrue((self.tmp / "src/keep").exists())

    @unittest.skipUnless(sys.platform == "linux", "Linux の道（#1369）")
    def test_linux_kill_only_own_game(self):
        """写しの中の実行ファイルだけを止める。引数に写しの場所を含むだけのプロセスは止めない"""
        (self.tmp / "work").mkdir()
        shutil.copy(shutil.which("sleep"), self.tmp / "work/sim")
        own = subprocess.Popen([(self.tmp / "work/sim").as_posix(), "60"])
        other = subprocess.Popen(["tail", "-f", (self.tmp / "work/sim").as_posix()], stdout=subprocess.DEVNULL)
        self.addCleanup(lambda: (own.kill(), own.wait(), other.kill(), other.wait()))
        self.write("ingame/real.sh", 'source "$REAL_LIB"\n')
        waiter = threading.Thread(target=own.wait)  # 終わった子を回収する（残ると /proc に見え続ける）
        waiter.start()
        done = self.bash(["-c", ". ingame/real.sh; game_kill work"], GAME_OS="linux")
        waiter.join(20)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIsNotNone(own.returncode)
        self.assertIsNone(other.poll())

    @unittest.skipUnless(sys.platform == "linux", "Linux の道（#1369）")
    def test_linux_usage_log_guard(self):
        self.write("ingame/real.sh", 'source "$REAL_LIB"\n')
        for text, want in (("statistics log is not send.\n", 0), ("", 1), ("statistics log is not send.\nsent query: x\n", 1)):
            with self.subTest(text=text):
                self.write("copy/simu.log", text)
                done = self.bash(["-c", ". ingame/real.sh; game_no_usage_log copy"], GAME_OS="linux")
                self.assertEqual(done.returncode, want, done.stderr)

    @unittest.skipUnless(sys.platform == "linux", "Linux の道（#1369）")
    def test_linux_copy(self):
        """exe と dll が無くても写せ、送信用の記録を空にし、保存データは控えを使う"""
        self.write("game/sim", "")
        self.write("game/font/m+10r.bdf", "")
        self.write("game/settings.xml.v64", "<![CDATA[/registerOTRPUsage?x]]>")
        self.write("ingame/real.sh", 'source "$REAL_LIB"\n')
        done = self.bash(["-c", ". ingame/real.sh; game_copy copy old.pak"], GAME_OS="linux", GAME_DIR=(self.tmp / "game").as_posix())
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual((self.tmp / "copy/settings.xml").read_text(), "<![CDATA[]]>")
        self.assertEqual((self.tmp / "copy/save/flat_1024_left_3.sve").read_bytes(), (INGAME / "maps/flat_1024_left_3.sve").read_bytes())
        self.assertIn("fontname", (self.tmp / "copy/simuconf.tab").read_text())
        self.assertTrue((self.tmp / "copy/addons/pak128/old.pak").exists())

    def test_save_compare_keeps_lay_copy(self):
        done = self.compare(FAIL_ON="beta_game")
        self.assertEqual(done.returncode, 1)
        self.assertTrue((self.tmp / "work/beta_game/1/keep").exists(), done.stderr)
        self.assertEqual(self.compare().returncode, 1)
        self.assertFalse((self.tmp / "work/beta_game/1").exists())


@unittest.skipIf(
    BASH is None or "system32" in BASH.lower(),
    "bash が無い（Windows は Git Bash の PATH で流す）",
)
class StopExitCodeTest(unittest.TestCase):
    """STOP=1（game.sh は引数 STOP）で閉じる呼び出しは、写しが外せなければ 0 以外で終わる（#1278）"""

    def test_stop_reports_a_copy_that_stays(self):
        scripts = sorted(p.name for p in INGAME.glob("*.sh") if "game_stop || exit 1; echo" in p.read_text(encoding="utf-8"))
        direct = sorted(
            p.name for p in INGAME.glob("*.sh")
            if re.search(r'"\$STOP" = 1 \]; then game_stop|^\s*STOP\) game_stop', p.read_text(encoding="utf-8"), re.M)
        )
        self.assertEqual(scripts, direct)  # 閉じる行を持つのに終了コードを返さないスクリプトが無い
        self.assertIn("game.sh", scripts)
        with tempfile.TemporaryDirectory() as tmp:
            ingame = Path(tmp) / "ingame"
            shutil.copytree(INGAME, ingame, ignore=shutil.ignore_patterns("__pycache__"))
            (ingame / "game_lib.sh").write_bytes(STUB_LIB.encode("utf-8"))
            env = dict(os.environ, REAL_LIB=(INGAME / "game_lib.sh").as_posix(), MCP_CLIENT=(ingame / "game_lib.sh").as_posix(), PORT="1", STOP="1", OUT="out", PAKDIR="paks")  # before_after.sh は OUT と PAKDIR が要る
            env.pop("GAME_DIR", None)  # 閉じる前に進んでもゲームは起こせない
            for name in scripts:
                for fail_on, want in (("work", 1), ("", 0)):
                    with self.subTest(script=name, fail_on=fail_on):
                        done = subprocess.run(
                            [BASH, (ingame / name).as_posix(), *(["narrow"] if name == "waytype_sample.sh" else [])], cwd=tmp, env=dict(env, FAIL_ON=fail_on),
                            capture_output=True, timeout=60,
                        )
                        self.assertEqual(done.returncode, want, done.stderr.decode(errors="replace"))


if __name__ == "__main__":
    unittest.main()
