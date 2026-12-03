"""寸法の設定（tools/blender/sheet_dims.py）の読み込み・差し替え・読み忘れの確認"""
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
        self.reload_with({"rail.ladder_beam_in": 1.0}).check()

    def test_non_number_stops(self):
        for bad in ("1.0", True, None):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                self.reload_with({"rail.in": bad})


if __name__ == "__main__":
    unittest.main()
