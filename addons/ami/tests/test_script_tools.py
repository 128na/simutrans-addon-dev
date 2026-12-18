"""スクリプトツール（script_tools/。#803）の生成物の確かめ。ゲームは使わない（置いた結果の突き合わせは script_tools/verify.py）。"""
import glob
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ADDON, "script_tools"))
import build  # noqa: E402  script_tools/build.py（pack/build.py ではない）


def dat_names():
    names = set()
    for p in glob.glob(os.path.join(ADDON, "src", "*.dat")):
        with open(p, encoding="utf-8", errors="replace") as f:
            names.update(m.group(1) for m in re.finditer(r"^name=(\S+)", f.read(), re.M))
    return names


class ScriptToolsTest(unittest.TestCase):
    def test_generated_files(self):
        names = dat_names()
        for trim in (0, 3):
            for t in build.TOOLS:
                nut = build.tool_text(t, trim if t.get("trim") else 0)
                desc = build.desc_text(t, trim if t.get("trim") else 0)
                self.assertIn("function work(", nut, t["name"])
                self.assertIn("function ami_scene(", nut, t["name"])
                self.assertIsNone(re.search(r"[A-Za-z]:[\\/]", nut), f"{t['name']}: 個人の絶対パスが入っている")
                for key in ("title=", "tooltip=", "type=one_click", "cursor_area=", "cursor_offset="):
                    self.assertIn(key, desc, t["name"])
                # 使う way の名前が、pak の dat にある（置けない名前を使わない）
                prefixes = set(re.findall(r'find\("(ami_[a-z0-9_]+)"\)', nut))  # 名前の先頭だけを見る文字列
                for n in set(re.findall(r'"(ami_(?:road|mark|rail|pier|stayed|wall)_[a-z0-9_]+)"', nut)) - prefixes:
                    self.assertTrue(n in names, f"{t['name']}: dat に無い名前 {n}")

    def test_names_unique(self):
        self.assertEqual(len({t["name"] for t in build.TOOLS}), len(build.TOOLS))

    def test_build_writes_tool_folders(self):
        with tempfile.TemporaryDirectory() as d:
            sys.argv = ["build.py", "--out", d]
            build.main()
            for t in build.TOOLS:
                for f in ("tool.nut", "description.tab"):
                    self.assertTrue(os.path.isfile(os.path.join(d, t["name"], f)), f"{t['name']}/{f}")


if __name__ == "__main__":
    unittest.main()
