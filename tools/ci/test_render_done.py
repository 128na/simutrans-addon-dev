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

    def draw(self, target="t", read=("src/road.png", "work/cell.png")):
        """描いた回のまね: 読み書きの控えと出力を置いて、印を書く"""
        log = render_done.clear(self.folder, target)
        lines = [("w", put(self.addon, f"src/{target}.png", "sheet"))]
        lines += [("w", put(self.addon, "work/cell.png", "in"))]
        lines += [("r", put(self.addon, p, "in")) for p in read]
        with open(log, "w", encoding="utf8") as f:
            f.writelines(f"{k}\t{p}\n" for k, p in lines)
        return render_done.write(self.folder, target, self.key(), self.addon)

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
