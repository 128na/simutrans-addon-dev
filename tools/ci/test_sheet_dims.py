"""寸法の設定（tools/blender/sheet_dims.py）の読み込み・差し替え・読み忘れの確認"""
import ast
import glob
import importlib
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import sheet_dims  # noqa: E402


class SheetDimsTest(unittest.TestCase):
    def tearDown(self):
        with mock.patch.dict(os.environ, {"SHEET_DIMS": ""}):
            importlib.reload(sheet_dims)

    def reload_with(self, values):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dims.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(values, f)
            with mock.patch.dict(os.environ, {"SHEET_DIMS": path}):
                return importlib.reload(sheet_dims)

    def test_without_setting_returns_default_object(self):
        with mock.patch.dict(os.environ, {"SHEET_DIMS": ""}):
            m = importlib.reload(sheet_dims)
        default = 10 / 16
        self.assertIs(m.dim("rail.sleeper_pitch", default), default)
        m.check()

    def test_override_is_converted_from_meters(self):
        m = self.reload_with({"rail.in": 1.32})
        self.assertEqual(m.dim("rail.in", 0.417), 0.5)
        m.check()

    def test_unread_key_stops(self):
        m = self.reload_with({"rail.inn": 1.0})
        m.dim("rail.in", 0.417)
        with self.assertRaises(SystemExit):
            m.check()

    def test_addon_only_key_does_not_stop(self):
        self.reload_with({"rail.ladder_beam_in": 1.0, "bridge.road_girder_d": 1.0}).check()

    def test_non_number_stops(self):
        for bad in ("1.0", True, None):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                self.reload_with({"rail.in": bad})

    def test_negative_stops(self):
        for key in ("rail.in", "road.half", "rail.sleeper_pitch", "crossing.gate_in", "rail.foot", "unknown.key"):
            with self.subTest(key=key), self.assertRaises(SystemExit):
                self.reload_with({key: -0.1})

    def test_zero_stops_except_zero_ok_keys(self):
        for key in ("rail.sleeper_pitch", "road.line_w", "wall.h"):
            with self.subTest(key=key), self.assertRaises(SystemExit):
                self.reload_with({key: 0})
        self.reload_with({key: 0 for key in sheet_dims.ZERO_OK_KEYS | sheet_dims.SIGNED_KEYS})

    def test_signed_keys_accept_negative(self):
        self.reload_with({"canal.water_z": -1.19, "canal.wall_bottom": -1.85})

    def test_dim_is_not_called_inside_functions(self):
        """check() は import の後に呼ぶので、関数の中で読むキーは「どの寸法でもないキー」で止まる"""
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
        paths = glob.glob(os.path.join(root, "tools", "blender", "sheetlib", "*.py"))
        paths += glob.glob(os.path.join(root, "addons", "*", "blender", "render.py"))
        self.assertTrue(paths)
        for path in paths:
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for func in ast.walk(tree):
                if isinstance(func, (ast.FunctionDef, ast.Lambda)):
                    body = func.body if isinstance(func.body, list) else [func.body]
                    calls = [n.lineno for b in body for n in ast.walk(b)
                             if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "dim"]
                    self.assertEqual(calls, [], path)


if __name__ == "__main__":
    unittest.main()
