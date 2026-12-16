"""前後の撮影の道具（ingame/mcp_result.py と ba_pairs.py の差の数え方。#729）。ゲームは使わない。"""
import contextlib
import io
import os
import sys
import unittest
from unittest import mock

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ingame"))  # 末尾に足す。先頭だと ingame/catalog.py が blender/catalog.py を隠す
import mcp_result  # noqa: E402

try:
    from PIL import Image
except ImportError:  # Pillow が無い手元では、差の数え方だけを飛ばす
    Image = None
else:
    import ba_pairs


def run_result(raw):
    out = io.StringIO()
    with mock.patch("sys.stdin", io.StringIO(raw)), contextlib.redirect_stdout(out):
        code = mcp_result.main()
    return code, out.getvalue()


class McpResultTest(unittest.TestCase):
    def test_result_is_printed_whole_with_newlines(self):
        line = "x" * 200
        self.assertEqual(run_result('{"result":"%s\\nok"}' % line), (0, line + "\nok\n"))

    def test_failures_exit_1(self):
        for raw in ("", '{"error":"Call function failed"}', "Traceback (most recent call last):"):
            with self.subTest(raw=raw):
                self.assertEqual(run_result(raw)[0], 1)


@unittest.skipIf(Image is None, "Pillow が無い")
class DiffPixelsTest(unittest.TestCase):
    def test_counts_one_step_differences_and_box(self):
        a = Image.new("RGB", (40, 30), (10, 20, 30))
        b = a.copy()
        for xy, color in (((5, 5), (11, 20, 30)), ((6, 5), (10, 21, 30)), ((30, 25), (10, 20, 31))):  # R・G・B を 1 つずつ
            b.putpixel(xy, color)
        self.assertEqual(ba_pairs.diff_pixels(a, b), (3, (5, 5, 31, 26)))
        self.assertEqual(ba_pairs.diff_pixels(a, b, (2, 3, 10, 10)), (2, (5, 5, 7, 6)))
        self.assertEqual(ba_pairs.diff_pixels(a, a), (0, None))


if __name__ == "__main__":
    unittest.main()
