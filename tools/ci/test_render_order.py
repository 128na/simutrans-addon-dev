"""render_parallel.py の描く順（render_order.py。#539）と、AMI の render_after.py の中身。Blender は使わない。"""
import os
import subprocess
import sys
import unittest

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")
AMI = os.path.join(TOOLS, "..", "..", "addons", "ami", "blender")
sys.path.insert(0, TOOLS)
import render_order  # noqa: E402

AFTER = {"crossing": ("canal", "road")}


class SplitQueueTest(unittest.TestCase):
    def test_waits_for_queued_or_running_prerequisite(self):
        self.assertEqual(render_order.split_queue(["crossing", "road"], [], [], AFTER), (["road"], []))
        self.assertEqual(render_order.split_queue(["crossing"], ["canal"], [], AFTER), ([], []))

    def test_ignores_prerequisite_outside_this_run(self):
        self.assertEqual(render_order.split_queue(["crossing"], [], [], AFTER), (["crossing"], []))

    def test_fails_dependent_of_failed_prerequisite(self):
        self.assertEqual(render_order.split_queue(["crossing"], ["road"], ["canal"], AFTER), ([], ["crossing"]))


class AmiRenderAfterTest(unittest.TestCase):
    def test_names_are_targets(self):
        """順に書いた名前が、描く対象にある（打ち間違いは、待たずに始まるので気づけない）。128 は車庫も含む"""
        code = ("import catalog, render_after as a; n = {x for k, v in a.AFTER.items() for x in (k, *v)};"
                "assert set(catalog.SCALED_CROSSING_SHEETS) <= set(a.AFTER), 'crossing';"
                "assert n <= set(catalog.SCALED_TARGETS), sorted(n - set(catalog.SCALED_TARGETS))")
        for size in ("128", "256"):
            env = dict(os.environ, SHEET_PAK_SIZE=size, PYTHONPATH=os.pathsep.join((AMI, TOOLS)))
            r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_load_after_reads_the_ami_entry(self):
        """入口の隣の render_after.py の中身を読めること。水路の踏切の道路と、128 の車庫の分も確かめる"""
        code = ("import os, render_order as o; a = o.load_after(os.path.join(r'%s', 'render.py'));"
                "assert a['ami_crossing_road_general'] == ('ami_road_general',), a;"
                "assert a['ami_crossing_canal_road_local'] == ('ami_canal', 'ami_road_local'), a;"
                "assert a['ami_crossing_canal_rail'] == ('ami_canal',), a;"
                "assert a['ami_road_depot'] == ('ami_road_general',), a") % AMI
        env = dict(os.environ, SHEET_PAK_SIZE="128", PYTHONPATH=TOOLS)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))


if __name__ == "__main__":
    unittest.main()
