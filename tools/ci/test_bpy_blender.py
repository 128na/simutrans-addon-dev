"""tools/ci/bpy_blender.py の引数の読みの検査（bpy 無しで動く。#1243）。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy_blender as b  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_the_command_the_render_tools_use(self):
        got = b.parse(["-b", "--factory-startup", "--python-exit-code", "1", "--python", "blender/render.py",
                       "--", "ami_rail_depot", "-b"])
        self.assertEqual(got, {"script": "blender/render.py", "rest": ["ami_rail_depot", "-b"], "version": False})

    def test_the_script_sees_the_separator_only_when_given(self):
        base = ["-b", "--python", "x.py"]
        self.assertEqual(b.script_argv(b.parse(base)["rest"])[1:], [])
        self.assertEqual(b.script_argv(b.parse(base + ["--"])["rest"])[1:], ["--"])
        self.assertEqual(b.script_argv(b.parse(base + ["--", "a"])["rest"])[1:], ["--", "a"])

    def test_version_needs_no_script(self):
        self.assertTrue(b.parse(["--version"])["version"])

    def test_unknown_or_broken_arguments_stop(self):
        for argv in (["--gpu-backend", "vulkan"], ["-b"], ["--python"], ["--threads", "4", "--python", "x.py"],
                     ["--python-exit-code", "x", "--python", "x.py"]):
            with self.assertRaises(SystemExit, msg=argv):
                b.parse(argv)


if __name__ == "__main__":
    unittest.main()
