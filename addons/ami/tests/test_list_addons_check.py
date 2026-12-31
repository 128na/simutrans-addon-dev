"""list_addons の一覧と dat の照合（ingame/list_addons_check.py。#2051）を、ゲームなしで確かめる。"""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("ami_list_addons_check", os.path.join(HERE, "ingame", "list_addons_check.py"))
lac = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = lac
_spec.loader.exec_module(lac)

TICKS = 1 << 19  # pak128 の月の長さ（維持費が 2 倍になる）


def way(**extra):
    keys = {"obj": "way", "name": "ami_w", "cost": "300", "maintenance": "50", "topspeed": "80",
            "intro_year": "1930", "intro_month": "4", "retire_year": "2999"}
    keys.update(extra)
    return (keys, True)


def listed(**extra):
    got = {"name": "ami_w", "cost": 300, "maintenance": 100, "topspeed_kmh": 80, "intro": "1930-04", "retire": "2999-01"}
    got.update(extra)
    return got


class CompareTest(unittest.TestCase):
    def problems(self, items, found):
        return lac.compare(items, found, TICKS)[0]

    def test_same(self):
        self.assertEqual(self.problems([way()], {"way": [listed()]}), [])

    def test_each_value_is_compared(self):
        for field, value in (("cost", 301), ("maintenance", 50), ("topspeed_kmh", 81), ("intro", "1930-01"), ("retire", "2000-01")):
            with self.subTest(field):
                found = self.problems([way()], {"way": [listed(**{field: value})]})
                self.assertEqual(len(found), 1)
                self.assertIn(f"way ami_w: {field} ", found[0])

    def test_missing_and_extra_names(self):
        found = self.problems([way()], {"way": [listed(name="ami_gone"), {"name": "pak128_way"}]})
        self.assertEqual(found, ["way ami_w: 一覧に無い", "way ami_gone: dat に無い物が一覧にある"])

    def test_not_in_paks_is_not_expected(self):
        keys, _ = way()
        self.assertEqual(self.problems([(keys, False)], {"way": []}), [])

    def test_key_absent_from_dat_is_not_compared(self):
        keys = {"obj": "building", "type": "stop", "name": "ami_s"}
        got = {"name": "ami_s", "cost": 80000, "maintenance": 7200, "intro": "1900-01", "retire": "2999-01"}
        self.assertEqual(self.problems([(keys, True)], {"station": [got]}), [])

    def test_sign_cost_is_hundredfold(self):
        keys = {"obj": "roadsign", "name": "ami_sign", "cost": "500"}
        self.assertEqual(self.problems([(keys, True)], {"sign": [{"name": "ami_sign", "cost": 50000}]}), [])
        self.assertEqual(len(self.problems([(keys, True)], {"sign": [{"name": "ami_sign", "cost": 500}]})), 1)

    def test_vehicle_fields(self):
        keys = {"obj": "vehicle", "name": "ami_v", "speed": "60", "runningcost": "15"}
        got = {"name": "ami_v", "topspeed_kmh": 61, "running_cost": 14}
        self.assertEqual(self.problems([(keys, True)], {"vehicle": [got]}),
                         ["vehicle ami_v: topspeed_kmh が dat からは 60、ゲームは 61",
                          "vehicle ami_v: running_cost が dat からは 15、ゲームは 14"])

    def test_topspeed_of_each_kind(self):
        for obj, kind in (("way-object", "wayobj"), ("bridge", "bridge"), ("tunnel", "tunnel")):
            with self.subTest(obj):
                keys = {"obj": obj, "name": "ami_x", "topspeed": "80"}
                self.assertEqual(len(self.problems([(keys, True)], {kind: [{"name": "ami_x", "topspeed_kmh": 81}]})), 1)

    def test_types_not_in_the_list_are_counted(self):
        items = [({"obj": "crossing", "name": "ami_crossing_x"}, True),
                 ({"obj": "building", "type": "cur", "name": "ami_c"}, True),
                 ({"obj": "building", "type": "extension", "name": "ami_ground_fuel"}, True),
                 ({"obj": "way-object", "name": "ami_ropeway_tower_x"}, True)]
        problems, compared, unchecked = lac.compare(items, {}, TICKS)
        self.assertEqual((problems, compared), ([], 0))
        self.assertEqual(unchecked, {"crossing": 1, "名所の建物": 1, "メニューに出さない物": 2})

    def test_building_without_icon_is_still_missing(self):
        """一覧に無いのは、意図して隠した名前だけを許す（icon の付け忘れは抜けとして出す）"""
        items = [({"obj": "building", "type": "extension", "name": "ami_airport_lounge_stop"}, True)]
        self.assertEqual(self.problems(items, {}), ["station ami_airport_lounge_stop: 一覧に無い"])

    def test_dats_of_the_repository_are_read(self):
        items = lac.read_items(os.path.join(HERE, "src"), ["dist/ami_road.pak"])
        expected = [k for k, e in items if e]
        self.assertTrue(expected)
        self.assertTrue(all(k["name"].startswith(("ami_road_", "ami_mark_", "ami_stop_")) for k in expected))


class FakeGame:
    def __init__(self, tools=("list_addons",), timeline=False):
        self.tools, self.timeline = list(tools), timeline

    def tool_names(self):
        return self.tools

    def call(self, name, arguments):
        return json.dumps({"result": TICKS})

    def json_call(self, name, arguments):
        return {"use_timeline": self.timeline, "addons": []}


class MainExitTest(unittest.TestCase):
    """beta_check.sh を落とすのは終了コードだけなので、食い違いあり・なし・道具なし・比べられないときの値を見る"""

    def run_main(self, read):
        def fake(game):
            if isinstance(read, Exception):
                raise read
            return read
        paks = ["dist/ami_road.pak"]
        with mock.patch.object(lac, "Game"), mock.patch.object(lac.mcp_run, "load_client"), \
                mock.patch.object(lac, "read_game", fake), mock.patch.dict(os.environ, {"MCP_CLIENT": "x"}), \
                mock.patch.object(lac, "compare", return_value=self.compared), contextlib.redirect_stdout(io.StringIO()):
            return lac.main(["--port", "1", *paks])

    def test_exit_codes(self):
        self.compared = ([], 1, {})
        self.assertEqual(self.run_main((TICKS, {})), 0)
        self.assertEqual(self.run_main(None), 0)
        self.assertEqual(self.run_main(lac.CannotCheck("x")), 1)
        self.compared = (["way ami_w: 一覧に無い"], 1, {})
        self.assertEqual(self.run_main((TICKS, {})), 1)


class ReadGameTest(unittest.TestCase):
    def test_read(self):
        ticks, found = lac.read_game(FakeGame())
        self.assertEqual(ticks, TICKS)
        self.assertEqual(sorted(found), sorted(lac.LIST_TYPES))

    def test_old_game_is_skipped(self):
        self.assertIsNone(lac.read_game(FakeGame(tools=["run_squirrel"])))

    def test_timeline_is_refused(self):
        with self.assertRaises(lac.CannotCheck):
            lac.read_game(FakeGame(timeline=True))

    def test_no_item_fails_before_connecting(self):
        with tempfile.TemporaryDirectory() as empty, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(lac.main(["--port", "1", "--dat-dir", empty, "dist/ami.pak"]), 1)


if __name__ == "__main__":
    unittest.main()
