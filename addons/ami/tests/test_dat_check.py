"""dat の書き忘れの比べ（blender/dat_check.py。#952）の確かめ。Blender なし。"""
import os
import sys
import tempfile
import unittest
from unittest import mock

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
sys.path.insert(0, os.path.join(AMI, "pack"))
sys.path.insert(0, os.path.join(AMI, "..", "..", "tools", "blender"))
import build  # noqa: E402
import dat_check  # noqa: E402


class DatCheckTest(unittest.TestCase):
    def run_compare(self, src, gen):
        with tempfile.TemporaryDirectory() as d:
            for sub, files in (("src", src), ("gen", gen)):
                os.mkdir(os.path.join(d, sub))
                for name, data in files.items():
                    with open(os.path.join(d, sub, name), "wb") as f:
                        f.write(data)
            return dat_check.compare(os.path.join(d, "src"), os.path.join(d, "gen"))

    def test_same_dats_pass_ignoring_line_endings(self):
        self.assertEqual(self.run_compare({"a.dat": b"cost=1\r\n"}, {"a.dat": b"cost=1\n"}), [])

    def test_changed_value_is_reported_with_the_line(self):
        report = self.run_compare({"a.dat": b"cost=1\n"}, {"a.dat": b"cost=2\n"})
        self.assertEqual(report[0], "中身が違う: a.dat")
        self.assertIn("-cost=1", report)
        self.assertIn("+cost=2", report)

    def test_missing_and_extra_dats_are_reported(self):
        self.assertEqual(self.run_compare({"old.dat": b""}, {"new.dat": b""}),
                         ["生成されたが src/ に無い: new.dat", "src/ にあるが生成されない: old.dat"])

    def test_trailing_newline_is_a_difference(self):
        self.assertEqual(self.run_compare({"a.dat": b"cost=1"}, {"a.dat": b"cost=1\n"})[0], "中身が違う: a.dat")

    def test_stale_passes_the_pak_size_and_stops_when_ami_dat_fails(self):
        with mock.patch.object(dat_check.subprocess, "run", return_value=mock.Mock(returncode=1, stderr=b"boom")) as run:
            with self.assertRaisesRegex(RuntimeError, "boom"):
                dat_check.stale("src256", 256)
        self.assertEqual(run.call_args.kwargs["env"]["SHEET_PAK_SIZE"], "256")

    def test_exit_codes(self):
        for result, code in (([], 0), (["中身が違う: a.dat"], 1), (RuntimeError("boom"), 2)):
            kwargs = {"side_effect": result} if isinstance(result, Exception) else {"return_value": result}
            with mock.patch.object(dat_check, "stale", **kwargs), mock.patch.object(sys, "argv", ["dat_check.py", "src", "128"]), \
                    mock.patch("builtins.print"):
                self.assertEqual(dat_check.main(), code)

    def test_build_stops_before_makeobj_on_stale_dats(self):
        with mock.patch.object(dat_check, "stale", return_value=["中身が違う: a.dat"]), mock.patch.object(build, "LAYOUT", False), \
                mock.patch.object(build, "makeobj") as makeobj, mock.patch.object(sys, "argv", ["build.py"]), mock.patch("builtins.print"):
            with self.assertRaisesRegex(SystemExit, "ami_dat.py"):
                build.main()
        makeobj.assert_not_called()


class MakeobjAllTest(unittest.TestCase):
    def test_runs_every_pak_and_names_all_failed_ones(self):
        """並べて流した makeobj の、警告と終了コードの失敗を両方拾って pak の名前を出す（#961）"""
        results = {"a.pak": (0, "WARNING: x"), "b.pak": (0, "ok"), "c.pak": (1, "boom")}

        def run(cmd, **kwargs):
            code, out = results[os.path.basename(cmd[2])]
            return mock.Mock(returncode=code, stdout=out, stderr="")

        with mock.patch.object(build.subprocess, "run", side_effect=run) as runs, mock.patch("builtins.print"):
            with self.assertRaisesRegex(SystemExit, r"a\.pak c\.pak"):
                build.makeobj_all([(pak, ["x.dat"]) for pak in results])
        self.assertEqual(runs.call_count, 3)


if __name__ == "__main__":
    unittest.main()
