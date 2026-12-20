"""render_parallel.py の「済み」の印（render_done.py。#571）。Blender は使わない。"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import render_done  # noqa: E402


def put(root, name, text):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf8") as f:
        f.write(text)
    return path


class RenderDoneTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addon = os.path.join(tmp.name, "addon")
        self.tools = os.path.join(tmp.name, "tools")
        put(self.tools, "sheetlib/cells.py", "a")
        put(self.addon, "blender/render.py", "a")
        put(self.addon, "check_lib.py", "a")
        put(self.addon, "src/x.dat", "a")
        self.folder = render_done.marker_dir(self.addon, 128)

    def key(self, env=None):
        return render_done.input_key(self.addon, "blender/render.py", self.tools, "", "no-blender", env or {})

    def draw(self, target="t", read=("src/road.png", "work/cell.png"), output="src/t.png", extra=()):
        """描いた回のまね: 読み書きの控えと出力を置いて、印を書く。extra は控えに足す (種類, パス, sha)"""
        log = render_done.clear(self.folder, target)
        lines = [("w", put(self.addon, output, "sheet"), "")]
        lines += [("w", put(self.addon, "work/cell.png", "in"), "")]
        for p in read:
            path = put(self.addon, p, "in")
            lines.append(("r", path, render_done.file_sha(path)))
        lines += [(k, os.path.join(self.addon, p), sha) for k, p, sha in extra]
        with open(log, "w", encoding="utf8") as f:
            f.writelines(f"{k}\t{p}\t{sha}\n" for k, p, sha in lines)
        return render_done.write(self.folder, target, self.key(), self.addon)

    def test_cross_reads_finds_sheets_written_by_another_target(self):
        self.draw("back", read=(), output="src/back.png")
        self.draw("div", read=("src/back.png", "src/own_in.png"), output="src/div.png")
        found = render_done.cross_reads(self.addon, self.folder)
        # work/cell.png は途中の物なので数えない。src/own_in.png は誰も書いていないので数えない
        self.assertEqual(found, {"div": {"back": ["src/back.png"]}})
        self.assertEqual(render_done.cross_reads(self.addon, os.path.join(self.addon, "nothing")), {})

    def test_cross_reads_ignores_own_sheet_and_counts_every_writer(self):
        # 自分で書いて自分で読んだシートは数えない。2 つの対象が書いたシートは、どちらも持ち主
        self.draw("a", read=("src/a.png",), output="src/a.png")
        self.draw("b", read=(), output="src/shared.png")
        self.draw("c", read=(), output="src/shared.png")
        self.draw("d", read=("src/shared.png",), output="src/d.png")
        found = render_done.cross_reads(self.addon, self.folder)
        self.assertNotIn("a", found)
        self.assertEqual(found, {"d": {"b": ["src/shared.png"], "c": ["src/shared.png"]}})

    def test_read_version_is_the_one_at_read_time(self):
        # 読んだ後にほかの対象が書き換えたシートは、印を書いた時に中身が合わないので描き直す
        self.assertTrue(self.draw(read=(), extra=[("r", "src/t_in.png", "old")]))
        put(self.addon, "src/t_in.png", "new")
        self.assertFalse(self.done())

    def test_missing_input_stays_done_until_it_appears(self):
        self.assertTrue(self.draw(read=(), extra=[("r", "src/tunnel.png", "")]))
        self.assertTrue(self.done())
        put(self.addon, "src/tunnel.png", "now")
        self.assertFalse(self.done())

    def test_temporary_sheet_removed_by_the_target_is_ignored(self):
        extra = [("w", "src/t__glass.png", ""), ("r", "src/t__glass.png", "x")]
        self.assertTrue(self.draw(extra=extra))
        self.assertTrue(self.done())

    def test_layout_and_only_outputs_are_checked(self):
        for output in ("work/layout/t.png", "work256/only/t.png"):
            self.assertTrue(self.draw(read=(), output=output), output)
            put(self.addon, output, "other")
            self.assertFalse(self.done(), output)

    def test_round_sheets_under_work_are_outputs(self):
        # AMI の round.py は work/rounds/ の下にシートを描く。途中の物と数えると印が付かず、続きから流せない（#886）
        for output in ("work/rounds/rail_slab/round1/src/t.png", "work/rounds/rail_slab/round1/src256/t.png"):
            self.assertTrue(self.draw(read=(), output=output), output)
            self.assertTrue(self.done(), output)

    def test_dims_blender_and_scaled_dat_are_in_the_key(self):
        render_done.input_key(self.addon, "blender/render.py", self.tools, "", None, {})  # Blender の場所が無くても落ちない

        def key(env=None, blender="no-blender", suffix=""):
            return render_done.input_key(self.addon, "blender/render.py", self.tools, suffix, blender, env or {})

        dims = put(self.addon, "dims.json", "1")
        before = key({"SHEET_DIMS": dims})
        put(self.addon, "dims.json", "2")
        self.assertNotEqual(key({"SHEET_DIMS": dims}), before)
        exe = put(self.tools, "..//blender.exe", "1")
        before = key(blender=exe)
        put(self.tools, "..//blender.exe", "22")
        self.assertNotEqual(key(blender=exe), before)
        put(self.addon, "src256/y.dat", "1")
        before = key(suffix="256")
        put(self.addon, "src256/y.dat", "2")
        self.assertNotEqual(key(suffix="256"), before)
        self.assertEqual(key({"AMI_REPO": "x"}), key())

    def done(self, target="t", env=None):
        return render_done.is_done(self.folder, target, self.key(env), self.addon)

    def test_done_after_success_and_work_files_do_not_matter(self):
        self.assertTrue(self.draw())
        os.remove(os.path.join(self.addon, "work", "cell.png"))
        self.assertTrue(self.done())

    def test_code_change_invalidates(self):
        for root, name in ((self.tools, "sheetlib/cells.py"), (self.addon, "blender/render.py"),
                           (self.addon, "check_lib.py"), (self.addon, "src/x.dat")):
            self.draw()
            put(root, name, "b" + name)
            self.assertFalse(self.done(), name)

    def test_entry_in_subfolder_counts_each_file_once(self):
        put(self.addon, "blender/refine/round.py", "a")
        files = render_done.input_files(self.addon, "blender/refine/round.py", self.tools, "")
        self.assertEqual(len(files), len(set(files)))

    def test_tools_that_do_not_draw_are_not_in_the_key(self):
        # 描く処理が import しない道具（比べ・枠・控え。#603）を直しても「済み」は残る。import する物（直接・sheetlib 経由）は失効する
        put(self.addon, "blender/render.py", "import sheet_settings\nfrom sheetlib import core\n")
        put(self.tools, "sheetlib/cells.py", "import render_done\n")
        for name in ("sheet_settings.py", "render_done.py", "render_snapshot.py", "render_slots.py", "compare_flaky.txt"):
            put(self.tools, name, "a")
        put(self.tools, "render_snapshot.py", "import render_slots\n")
        for name, effect in (("render_snapshot.py", True), ("render_slots.py", True), ("compare_flaky.txt", True),
                             ("sheet_settings.py", False), ("render_done.py", False)):
            self.draw()
            put(self.tools, name, "b" + name)
            self.assertEqual(self.done(), effect, name)
        # 途中の物（描く処理が import する物の import 先）もたどる
        put(self.tools, "sheet_settings.py", "import sheet_dims\n")
        put(self.tools, "sheet_dims.py", "a")
        self.draw()
        put(self.tools, "sheet_dims.py", "b")
        self.assertFalse(self.done())

    def test_import_forms_are_followed(self):
        # try の中・1 行に複数の文・継続行・as・import_module("…") も、描く処理が読む道具として鍵に入る
        for name in ("a.py", "b.py", "c.py", "d.py", "e.py", "sub_x.py"):
            put(self.tools, name, "a")
        put(self.addon, "blender/render.py",
            "try:\n    import a\nexcept ImportError:\n    pass\nx = 1; import b\nimport os, \\\n    c as cc\n"
            "import importlib\nimporlib = importlib.import_module('d')\nimport sub_x.y\n")
        for name in ("a.py", "b.py", "c.py", "d.py", "sub_x.py"):
            self.draw()
            put(self.tools, name, "b" + name)
            self.assertFalse(self.done(), name)
        put(self.addon, "blender/render.py", "import os\n")  # e.py は import されない
        self.draw()
        put(self.tools, "e.py", "b")
        self.assertTrue(self.done())

    def test_waiting_only_tool_imported_by_drawing_code_is_not_in_the_key(self):
        # icons.py が import する render_slots（枠を待つだけ。#604）を直しても済みは残る
        put(self.tools, "render_slots.py", "a")
        put(self.addon, "blender/icons.py", "import render_slots\n")
        self.draw()
        put(self.tools, "render_slots.py", "b")
        self.assertTrue(self.done())

    def test_env_invalidates_but_parallel_settings_do_not(self):
        self.draw()
        self.assertTrue(self.done(env={"SHEET_JOBS": "2", "SHEET_SLOTS": "4"}))
        self.assertFalse(self.done(env={"SHEET_PAK_SIZE": "256"}))
        self.assertFalse(self.done(env={"AMI_ROUND": "1"}))

    def test_changed_or_missing_png_invalidates(self):
        for name in ("src/t.png", "src/road.png"):
            self.draw()
            put(self.addon, name, "other")
            self.assertFalse(self.done(), name)
            os.remove(os.path.join(self.addon, name))
            self.assertFalse(self.done(), name)

    def test_no_marker_when_nothing_written_and_clear_removes_marker(self):
        render_done.clear(self.folder, "t")
        self.assertFalse(render_done.write(self.folder, "t", self.key(), self.addon))
        self.assertFalse(self.done())
        self.draw()
        render_done.clear(self.folder, "t")
        self.assertFalse(self.done())

    def test_dependent_of_redrawn_target_is_not_skipped(self):
        after = {"crossing": ("road",), "icon": ("crossing",)}
        targets = ["road", "crossing", "icon", "other"]
        self.assertEqual(render_done.skippable(targets, after, lambda t: t != "road"), ["other"])
        self.assertEqual(render_done.skippable(targets, after, lambda t: True), targets)
        # 先に描く対象がこの回に無ければ、そのままのシートを読むので飛ばせる
        self.assertEqual(render_done.skippable(["crossing"], after, lambda t: True), ["crossing"])


if __name__ == "__main__":
    unittest.main()
