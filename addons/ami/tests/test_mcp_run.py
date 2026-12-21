"""ingame/mcp_run.py（squirrel を標準入力で受けて MCP のクライアントに渡す道具。#1063）を守る。

長い squirrel（コマンドラインの上限 32,767 文字を超える物）が欠けずに渡ること、渡せないとき（空・クライアントが無い・クライアントが落ちる）は
0 でない終了コードで終わることを、偽のクライアントで確かめる。ゲームは起動しない。check.sh が流す。
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

INGAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ingame")
sys.path.insert(0, INGAME)
import mcp_run  # noqa: E402

# 偽のクライアント: --run-squirrel の文字数と末尾を出す。--fail で例外を投げる
FAKE = '''
import argparse, sys
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--timeout", type=float, default=8.0)
    p.add_argument("--run-squirrel")
    p.add_argument("--fail", action="store_true")
    p.add_argument("--silent", action="store_true")
    p.add_argument("--rc", type=int, default=0)
    a = p.parse_args()
    if a.fail:
        raise ConnectionRefusedError("no server")
    if a.silent:
        return 0  # 実物の mcp_client.py は、時間内に返事が無いと何も出さずに 0 で終わる
    if a.rc:
        print("rc")
        return a.rc
    print("len=%d tail=%s port=%d timeout=%s" % (len(a.run_squirrel), a.run_squirrel[-6:], a.port, a.timeout))
'''


class McpRunTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.client = os.path.join(self.dir.name, "fake_client.py")
        with open(self.client, "w", encoding="utf8") as f:
            f.write(FAKE)

    def run_main(self, argv, code, client=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = mcp_run.main(argv, io.StringIO(code), self.client if client is None else client)
        return rc, out.getvalue(), err.getvalue()

    def test_long_squirrel_is_passed_whole(self):
        code = "local a = 1;\n" * 5000 + "return 7;"  # 65,000 文字以上。コマンドラインの引数では渡せない長さ
        self.assertGreater(len(code), 40000)
        rc, out, _ = self.run_main(["--port", "47401", "--timeout", "300"], code)
        self.assertEqual(rc, 0)
        self.assertEqual(out.strip(), "len=%d tail=urn 7; port=47401 timeout=300.0" % len(code))

    def test_japanese_and_leading_dash_are_passed(self):
        rc, out, _ = self.run_main(["--port", "1"], "-1;//日本語")  # - で始まる式でも別のオプションと取り違えない
        self.assertEqual(rc, 0)
        self.assertIn("len=8 tail=;//日本語 ", out)

    def test_silent_client_fails(self):
        rc, out, err = self.run_main(["--port", "1", "--silent"], "return 1;")
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("返事が無かった", err)

    def test_client_exit_code_is_kept(self):
        rc, out, _ = self.run_main(["--port", "1", "--rc", "3"], "return 1;")
        self.assertEqual(rc, 3)
        self.assertIn("rc", out)

    def test_sys_argv_is_restored(self):
        before = list(sys.argv)
        self.run_main(["--port", "1"], "return 1;")
        self.assertEqual(sys.argv, before)

    def test_empty_squirrel_fails(self):
        rc, _, err = self.run_main(["--port", "1"], "  \n")
        self.assertEqual(rc, 1)
        self.assertIn("空", err)

    def test_missing_client_fails(self):
        rc, _, err = self.run_main(["--port", "1"], "return 1;", client=os.path.join(self.dir.name, "none.py"))
        self.assertEqual(rc, 1)
        self.assertIn("MCP のクライアントが無い", err)

    def test_client_exception_fails(self):
        rc, _, err = self.run_main(["--port", "1", "--fail"], "return 1;")
        self.assertEqual(rc, 1)
        self.assertIn("ConnectionRefusedError", err)

    def test_bad_argument_fails(self):
        rc, _, _ = self.run_main(["--nope"], "return 1;")
        self.assertNotEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
