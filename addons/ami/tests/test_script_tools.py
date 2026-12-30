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
import build_tools as build  # noqa: E402  script_tools/build_tools.py
sys.path.insert(0, os.path.join(ADDON, "..", "..", "tools", "blender"))
import marking_kinds  # noqa: E402  tools/blender/marking_kinds.py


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
                for n in set(re.findall(r'"(ami_(?:road|mark|rail|pier|stayed|wall|sign)_[a-z0-9_]+)"', nut)) - prefixes:
                    self.assertTrue(n in names, f"{t['name']}: dat に無い名前 {n}")

    def test_auto_rules_match_scenes(self):
        """ami_place_auto の規則表（#819）の景観名が、自動の景観の一覧にあり、生成物に含まれる"""
        import auto_rules
        ids = set(build.AUTO["ids"])
        for key, r in auto_rules.RULES.items():
            self.assertIn(r[0], ids, f"規則 {key} の景観 {r[0]} が AUTO['ids'] に無い")
        for trim in (0, 3):
            nut = build.auto_text(trim)
            self.assertIn("function work(", nut)
            self.assertIn("ami_rules <-", nut)

    def test_windows_tool(self):
        """窓を開くツール（#1851）は、架線など（38）・停留所（39）・標識（40）を開き、地図を押しても何も置かない"""
        nut = build.windows_text()
        self.assertIn("[38, 39, 40]", nut)
        self.assertIn("gui.open_dialog_tool(nr)", nut)
        self.assertIn("return false", nut)
        self.assertIn("置く道具を選び直してください", nut)
        self.assertIn("type=one_click\n", build.windows_desc())

    def test_names_unique(self):
        self.assertEqual(len({t["name"] for t in build.TOOLS}), len(build.TOOLS))

    def test_readme_lists_tools(self):
        with open(os.path.join(ADDON, "release", "readme.txt"), encoding="utf-8") as f:
            text = f.read()
        for name in [t["name"] for t in build.shipped_tools()] + [build.AUTO["name"], build.SIGNAL["name"], build.WINDOWS["name"], build.SHOULDER["name"]]:
            self.assertIn(name, text, f"readme に {name} が無い")
        for t in build.TOOLS:
            if t["name"] not in build.SHIPPED:
                self.assertNotIn(t["name"] + " ", text, f"配らない {t['name']} が readme にある")

    def test_build_writes_tool_folders(self):
        with tempfile.TemporaryDirectory() as d:
            old, sys.argv = sys.argv, ["build_tools.py", "--out", d]
            try:
                build.main()
            finally:
                sys.argv = old
            self.assertEqual(sorted(os.listdir(d)), sorted([t["name"] for t in build.shipped_tools()] + [build.AUTO["name"], build.SIGNAL["name"], build.WINDOWS["name"], build.SHOULDER["name"]]))
            for n in os.listdir(d):
                for f in ("tool.nut", "description.tab"):
                    self.assertTrue(os.path.isfile(os.path.join(d, n, f)), f"{n}/{f}")

    def test_build_all_writes_every_single_tool(self):
        with tempfile.TemporaryDirectory() as d:
            old, sys.argv = sys.argv, ["build_tools.py", "--out", d, "--all"]
            try:
                build.main()
            finally:
                sys.argv = old
            for t in build.TOOLS:
                self.assertTrue(os.path.isfile(os.path.join(d, t["name"], "tool.nut")), t["name"])

    def test_auto_way_names_exist_in_dat(self):
        """自動設置の生成物（バイパス付きの景観を含む）が使う way の名前が、pak の dat にある"""
        names = dat_names()
        nut = build.auto_text(0)
        prefixes = set(re.findall(r'find\("(ami_[a-z0-9_]+)"\)', nut))
        for n in set(re.findall(r'"(ami_(?:road|mark|rail|pier|stayed|wall|sign)_[a-z0-9_]+)"', nut)) - prefixes:
            if n.endswith("_"):   # 名前の先頭（後ろに向きを足して組む。junction6_cl_ など）
                continue
            self.assertTrue(n in names, f"自動設置: dat に無い名前 {n}")

    def test_signal_names_exist_in_dat(self):
        """信号機を置く道具（ami_place_signal）が使う名前が、pak の dat にある（#1276）"""
        used = set(re.findall(r'"(ami_sign_[a-z0-9_]+)"', build.signal_text(0)))
        self.assertIn("ami_sign_traffic_light", used)
        self.assertEqual(used - dat_names(), set())

    def test_shoulder_names_exist_in_dat(self):
        """誘導路の路肩を敷く道具（ami_place_taxiway_shoulder）が使う名前が、pak の dat にある（#1899）"""
        used = set(re.findall(r'"(ami_(?:taxiway|runway)[a-z0-9_]*)"', build.shoulder_text())) - {"ami_taxiway_shoulder_"}
        self.assertIn("ami_taxiway_shoulder_back", used)
        self.assertEqual(used - dat_names(), set())

    def test_auto_includes_bypass(self):
        """自動設置に左折バイパス付きの十字（4 車線は #918、6 車線は #1090）が入っている"""
        nut = build.auto_text(0)
        for n in ("ami_scene_x4bp", "ami_mark_bypass_a", "ami_mark_bypass_sw", "ami_mark_bypass_se", "ami_mark_junction4_in_bp", "x4bps",
                  "ami_scene_x46bp", "ami_scene_x6bp", "ami_mark_junction6_in_bp", "ami_mark_junction6_out_bp", "ami_mark_junction6_in_t"):
            self.assertIn(n, nut)

    def test_one_tile_bypass_matches_corner_table(self):
        """1 マス手前の形は、角の番号の順の部品を斜めの 1 マスだけに置く（#1166）"""
        nut = build.auto_text(0)
        m = re.search(r'local SINGLE = \[([^\]]*)\]', nut)
        self.assertIsNotNone(m)
        corners = sorted(marking_kinds.BYPASS_SINGLE, key=marking_kinds.BYPASS_SINGLE.get)
        self.assertEqual(re.findall(r'"ami_mark_([a-z_]+)"', m.group(1)), corners)
        self.assertIn("ami_ops.append([SINGLE[r], q, q]);", nut)


if __name__ == "__main__":
    unittest.main()
