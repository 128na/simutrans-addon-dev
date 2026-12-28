"""check_icons.py の影の黒い塊の検査（#1811）"""
import os
import sys
import unittest

_ADDON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(_ADDON, "checks"))
from check_icons import black_blob  # noqa: E402


def rows_with(black, size=8):
    return [bytearray(b"".join(bytes(3) if (x, y) in black else bytes((9, 9, 9)) for x in range(size))) for y in range(size)]


class BlackBlobTest(unittest.TestCase):
    def test_3x3_block_is_found(self):
        block = {(x, y) for x in range(2, 5) for y in range(4, 7)}
        self.assertEqual(black_blob(rows_with(block), 0, 0, 8), (2, 4))

    def test_thin_lines_pass(self):
        lines = {(x, y) for x in range(8) for y in (1, 2)} | {(5, y) for y in range(8)}
        self.assertIsNone(black_blob(rows_with(lines), 0, 0, 8))


if __name__ == "__main__":
    unittest.main()
