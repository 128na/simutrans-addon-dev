"""render_parallel.py の描く順（render_order.py。#539）と、AMI の render_after.py の中身。Blender は使わない。"""
import os
import subprocess
import sys
import tempfile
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


class UncoveredTest(unittest.TestCase):
    def test_reports_reads_not_covered_by_after(self):
        cross = {"div": {"back": ["src/back.png"]}, "base": {"wall": ["src/wall.png"], "back": ["src/b.png"]}}
        after = {"base": ("wall",)}
        self.assertEqual(render_order.uncovered(cross, after),
                         [("base", "back", ["src/b.png"]), ("div", "back", ["src/back.png"])])

    def test_chain_of_after_covers(self):
        self.assertEqual(render_order.uncovered({"a": {"c": ["x.png"]}}, {"a": ("b",), "b": ("c",)}), [])

    def test_cycle_does_not_hang(self):
        self.assertEqual(render_order.uncovered({"a": {"c": ["x.png"]}}, {"a": ("b",), "b": ("a",)}),
                         [("a", "c", ["x.png"])])


class AmiRenderAfterTest(unittest.TestCase):
    def test_sheet_readers_wait_for_their_writers(self):
        """別の対象のシートを読む対象は、その対象の後に描く（#611）。読む物の組は pak256 の印から拾った物の代表"""
        code = ("import render_after as a;"
                "need = [('ami_wall_road_front_divider', 'ami_wall_road_back'),"
                "('ami_wall_rail_twin_catenary_back', 'ami_wall_rail_twin_catenary_front'),"
                "('ami_wall_rail_old_twin_catenary_back', 'ami_wall_rail_old_twin_catenary_front'),"
                "('ami_wall_road_back', 'ami_wall_road_front'),"
                "('ami_wall_rail_pole_back_catenary', 'ami_wall_rail_pole_front_catenary'),"
                "('ami_wall_rail_woodpole_back_catenary', 'ami_wall_rail_woodpole_front_catenary'),"
                "('ami_wall_rail_gate_back_catenary', 'ami_wall_rail_gate_front_catenary'),"
                "('ami_embankment_back_closed', 'ami_embankment_back'),"
                "('ami_embankment_front_pyramid', 'ami_embankment_front'),"
                "('ami_sign_traffic_light_stop', 'ami_sign_traffic_light'),"
                "('ami_temple_main_hall', 'ami_sidewalk_gravel_white'),"
                "('ami_temple_belfry', 'ami_sidewalk_gravel_white'),"
                "('ami_beach_parasol', 'ami_sidewalk_beach'), ('ami_beach_tower', 'ami_sidewalk_beach'),"
                "('ami_beach_hut', 'ami_sidewalk_beach'), ('ami_beach_house', 'ami_sidewalk_beach')];"
                "miss = [(t, b) for t, b in need if b not in a.AFTER.get(t, ())]; assert not miss, miss")
        for size in ("128", "256"):
            env = dict(os.environ, SHEET_PAK_SIZE=size, PYTHONPATH=os.pathsep.join((AMI, TOOLS)))
            r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_hangar_bay_waits_for_its_building(self):
        """3×3 の格納庫の車庫のアイコンは建物のシートを読むので、128 では建物の後に描く（#1046。pak256 の大きさでは足さない）"""
        code = ("import catalog, sheet_settings, render_after as a;"
                "w = a.AFTER.get(catalog.AIRPORT_HANGAR_BAY, ());"
                "assert (catalog.AIRPORT_HANGAR in w) == (sheet_settings.SCALE == 1), w")
        for size in ("128", "256"):
            env = dict(os.environ, SHEET_PAK_SIZE=size, PYTHONPATH=os.pathsep.join((AMI, TOOLS)))
            r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_bench_tree_waits_for_the_walk(self):
        """広場のベンチの木は敷石の歩道の画素を写すので、128 では歩道の後に描く（#2065。pak256 の大きさでは足さない）"""
        code = ("import sheet_settings, render_after as a;"
                "w = a.AFTER.get('ami_nature_bench_tree_zelkova', ());"
                "assert ('ami_sidewalk_tile' in w) == (sheet_settings.SCALE == 1), w")
        for size in ("128", "256"):
            env = dict(os.environ, SHEET_PAK_SIZE=size, PYTHONPATH=os.pathsep.join((AMI, TOOLS)))
            r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_sidewalk_road_icons_wait_for_the_walk(self):
        """道路の属性の歩道のアイコンは元の歩道のシートから作る（#1180）"""
        code = ("import catalog, render_after as a;"
                "assert all(b in a.AFTER.get(n, ()) for n, b in catalog.SIDEWALK_ROADS.items()), a.AFTER")
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code],
                           env=dict(os.environ, PYTHONPATH=os.pathsep.join((AMI, TOOLS))), capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_names_are_targets(self):
        """順に書いた名前が、描く対象（pak128 の絵のある物）にある（打ち間違いは、待たずに始まるので気づけない）"""
        code = ("import catalog, sheet_settings, render_after as a; n = {x for k, v in a.AFTER.items() for x in (k, *v)};"
                "t = set(catalog.PICTURED_TARGETS);"
                "assert set(catalog.CROSSING_SHEETS) <= set(a.AFTER), 'crossing';"
                "assert n <= t, sorted(n - t)")
        for size in ("128", "256"):
            env = dict(os.environ, SHEET_PAK_SIZE=size, PYTHONPATH=os.pathsep.join((AMI, TOOLS)))
            r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_catenary_and_tunnel_icons_wait_for_their_way(self):
        """導出の本体: 架線・電力のアイコンは下の way、トンネルのアイコンは中の way の後（#611）"""
        code = ("import catalog, sheet_settings, render_after as a;"
                "cat = [t for t in catalog.PICTURED_TARGETS if catalog.catenary_track(t)];"
                "assert cat, 'no catenary';"
                "miss = [t for t in cat if catalog.catenary_track(t) not in a.AFTER.get(t, ())];"
                "tun = [t for t in catalog.PICTURED_TARGETS if t.endswith('_tunnel')];"
                "assert tun, 'no tunnel';"
                "miss += [t for t in tun if not a.AFTER.get(t) and (sheet_settings.SCALE == 1 or t != catalog.GUIDEWAY_TUNNEL)];"
                "assert not miss, miss")
        for size in ("128", "256"):
            env = dict(os.environ, SHEET_PAK_SIZE=size, PYTHONPATH=os.pathsep.join((AMI, TOOLS)))
            r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_load_after_reads_the_ami_entry(self):
        """入口の隣の render_after.py の中身を読めること。踏切の道路と、128 の車庫の分を確かめる。
        水路の踏切（#1056）と船の車庫は、下地の運河のシートの後に描く"""
        code = ("import os, render_order as o; a = o.load_after(os.path.join(r'%s', 'render.py'));"
                "assert a['ami_crossing_road_general'] == ('ami_road_general', 'ami_rail_ballast'), a;"
                "assert a['ami_crossing_canal_road_general'] == ('ami_canal', 'ami_road_general'), a;"
                "assert a['ami_crossing_canal_rail'] == ('ami_canal',), a;"
                "assert a['ami_canal_depot'] == ('ami_canal',), a;"
                "assert a['ami_road_depot'] == ('ami_road_general',), a") % AMI
        env = dict(os.environ, SHEET_PAK_SIZE="128", PYTHONPATH=TOOLS)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_load_after_reads_the_refine_entry(self):
        """blender/refine/ の入口（round.py など）でも本番と同じ順を読む（#653）。blender/ を先に読んでいない別のプロセスで確かめる"""
        code = ("import os, render_order as o; a = o.load_after(os.path.join(r'%s', 'refine', 'round.py'));"
                "assert a['ami_road_depot'] == ('ami_road_general',), a") % AMI
        env = dict(os.environ, SHEET_PAK_SIZE="128", PYTHONPATH=TOOLS)
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], env=env, capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))


class StaleMarkerTest(unittest.TestCase):
    """名前の変わった古い対象の印（#1448）"""

    def test_only_marked_unknown_names_are_stale(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("old_json.json", "old_files.files", "live.json"):
                open(os.path.join(d, name), "w").close()
            targets = ["old_json", "old_files", "live", "typo", "new"]
            self.assertEqual(render_order.stale_markers(d, targets, {"live", "new"}), ["old_json", "old_files"])

    def test_warning_drops_names_not_in_list(self):
        findings = [("reader", "old", ["a.png"]), ("reader", "live", ["a.png"]), ("gone", "live", ["b.png"])]
        kept, stale = render_order.drop_stale(findings, {"reader", "live"})
        self.assertEqual(kept, [("reader", "live", ["a.png"])])
        self.assertEqual(stale, ["gone", "old"])


if __name__ == "__main__":
    unittest.main()
