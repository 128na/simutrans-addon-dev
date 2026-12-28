"""check_icons.py の影の黒い塊の検査（#1811）"""
import os
import sys
import unittest
from unittest import mock

_ADDON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(_ADDON, "checks"))
import check_icons  # noqa: E402
from check_icons import black_blob  # noqa: E402


def rows_with(black, size=8):
    return [bytearray(b"".join(bytes(3) if (x, y) in black else bytes((9, 9, 9)) for x in range(size))) for y in range(size)]


class BlackBlobTest(unittest.TestCase):
    def test_3x3_block_is_found(self):
        block = {(x, y) for x in range(2, 5) for y in range(4, 7)}
        self.assertEqual(black_blob(rows_with(block), 0, 0, 8), (2, 4))

    def test_position_is_relative_to_the_cell(self):
        block = {(x, y) for x in range(9, 12) for y in range(13, 16)}
        rows = rows_with(block, size=24)
        self.assertEqual(black_blob(rows, 8, 12, 8), (1, 1))
        self.assertIsNone(black_blob(rows, 0, 0, 8))

    def test_thin_lines_pass(self):
        lines = {(x, y) for x in range(8) for y in (1, 2)} | {(5, y) for y in range(8)}
        self.assertIsNone(black_blob(rows_with(lines), 0, 0, 8))

    def test_collect_reports_the_blob_unless_known(self):
        size = check_icons.CELL
        rows = rows_with({(x, y) for x in range(40, 43) for y in range(50, 53)}, size=size)
        for name, reported in (("ami_new_thing", True), ("ami_known_body", False)):
            obj = {"name": name, "file": "x.dat", "obj": "way", "waytype": "road", "keys": {"obj": "way", "cursor": "sheet.0.0"}}
            with mock.patch.object(check_icons, "read_dats", return_value=[obj]), \
                    mock.patch.object(check_icons, "drop_missing", return_value=([obj], 0)), \
                    mock.patch.object(check_icons, "sheet_rows", return_value=(size, size, rows)), \
                    mock.patch.object(check_icons, "size_error", return_value=None), \
                    mock.patch.object(check_icons.os.path, "exists", return_value=True), \
                    mock.patch.object(check_icons, "SHADOW_BLOB_KNOWN", {"ami_known_body"}):
                errors = check_icons.collect("src")["errors"]
            self.assertEqual(any("黒い塊" in e for e in errors), reported, name)


if __name__ == "__main__":
    unittest.main()
