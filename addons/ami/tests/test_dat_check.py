"""dat の書き忘れの比べ（blender/dat_check.py。#952）の確かめ。Blender なし。"""
import os
import sys
import tempfile
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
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


if __name__ == "__main__":
    unittest.main()
