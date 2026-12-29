"""ゲームを起こす道具が強制終了されてもゲームが残らないこと（#1900）。

shoot.py と std_start.py が、ゲームを起こす前に render_slots.kill_children_with_parent() を呼ぶことと（OS を問わない）、
その Job で、起動役が先に終わった孫まで止まること（Windows だけ）。ゲームは起こさない。
"""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

AMI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(os.path.dirname(os.path.dirname(AMI)), "tools", "blender")
sys.path[:0] = [os.path.join(AMI, "ingame"), os.path.join(AMI, "pack"), TOOLS]
import render_slots  # noqa: E402
import shoot  # noqa: E402
import std_start  # noqa: E402


class Stop(Exception):
    pass


class Called(unittest.TestCase):
    def test_shoot_joins_job_before_running(self):
        argv = ["shoot.py", "--base-port", "1", "--game-dir", "nowhere", "ami_mark_roundabout"]
        with mock.patch.object(sys, "argv", argv), \
             mock.patch.object(render_slots, "kill_children_with_parent", side_effect=Stop), \
             mock.patch.object(shoot, "run", side_effect=AssertionError("Job に入る前に子を起こした")):
            with self.assertRaises(Stop):
                shoot.main()

    def test_std_start_joins_job_before_check(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("simutrans.exe", "a.pak"):
                open(os.path.join(d, name), "wb").close()
            with mock.patch.object(render_slots, "kill_children_with_parent", side_effect=Stop), \
                 mock.patch.object(std_start, "check", side_effect=AssertionError("Job に入る前に起動した")):
                with self.assertRaises(Stop):
                    std_start.main(["--game-dir", d, "--paks", os.path.join(d, "a.pak")])


# 道具の役: Job に入り、起動役（すぐ終わる）を通して「ゲーム」を起こし、その PID を出して待つ
LAUNCHER = ("import subprocess, sys; n = subprocess.DEVNULL; "
            "print(subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], stdin=n, stdout=n, stderr=n).pid)")
TOOL = ("import subprocess, sys, time; sys.path.insert(0, sys.argv[1]); import render_slots; "
        "assert render_slots.kill_children_with_parent(); "
        "print(subprocess.check_output([sys.executable, '-c', sys.argv[2]]).decode().strip(), flush=True); time.sleep(60)")


@unittest.skipUnless(os.name == "nt", "Job は Windows だけ")
class Killed(unittest.TestCase):
    def test_grandchild_stops_with_killed_tool(self):
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        k32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
        k32.CloseHandle.argtypes = (wintypes.HANDLE,)
        tool = subprocess.Popen([sys.executable, "-c", TOOL, TOOLS, LAUNCHER], stdout=subprocess.PIPE)
        handle = None
        try:
            pid = int(tool.stdout.readline())
            handle = k32.OpenProcess(0x00100000 | 0x0001, False, pid)  # SYNCHRONIZE | TERMINATE
            self.assertTrue(handle)
            tool.kill()
            tool.wait()
            self.assertEqual(k32.WaitForSingleObject(handle, 10000), 0, "孫が残っている")
        finally:
            tool.kill()
            tool.wait()
            tool.stdout.close()
            if handle:
                k32.TerminateProcess(handle, 1)  # 失敗したときに残さない
                k32.CloseHandle(handle)


if __name__ == "__main__":
    unittest.main()
