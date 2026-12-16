"""前後の撮影の道具（ingame/mcp_result.py と ba_pairs.py の差の数え方。#729）。ゲームは使わない。"""
import contextlib
import io
import json
import os
import sys
import tempfile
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


class SampleSummaryTest(unittest.TestCase):
    """sample_parallel.sh の見本の報告の要約（#737）"""

    def run_sample(self, raw, out=True):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "report.txt")
            text = io.StringIO()
            with mock.patch("sys.stdin", io.StringIO(raw)), contextlib.redirect_stdout(text):
                code = mcp_result.main(["--sample", "--who", "1"] + (["--out", path] if out else []))
            full = None
            if os.path.exists(path):
                with open(path, encoding="utf8") as f:
                    full = f.read()
        return code, text.getvalue().splitlines(), full

    def test_ok_prints_one_line_and_keeps_full_text(self):
        code, lines, full = self.run_sample(json.dumps({"result": "ok\n" + "[check] a\n" * 30}))
        self.assertEqual((code, len(lines)), (0, 1))
        self.assertIn("確かめた値 30 行", lines[0])
        self.assertEqual(full.count("[check] a"), 30)

    def test_check_lists_failures_only_and_caps_them(self):
        body = "check\n" + "".join("x%d desc=[missing]\n" % i for i in range(12)) + "[check] c\n"
        code, lines, _ = self.run_sample(json.dumps({"result": body}))
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 12)  # 見出し、10 件、残りの件数
        self.assertNotIn("[check] c", "".join(lines))
        self.assertEqual(lines[-1], "[parallel]   ほか 2 行")

    def test_missing_names_and_errors_fail(self):
        for raw, word in ((json.dumps({"result": "missing\nami_typo desc=[missing]\n"}), "ami_typo"),
                          ('{"error":"Call function failed"}', "Call function failed"), ("", "応答が無い")):
            for out in (True, False):
                with self.subTest(raw=raw, out=out):
                    code, lines, _ = self.run_sample(raw, out)
                    self.assertEqual(code, 1)
                    self.assertIn(word, "\n".join(lines))
                    self.assertIn("1 台目: 見本を敷けない", lines[0])
                    self.assertTrue(all(x.startswith("[parallel] ") for x in lines))

    def test_other_workers_are_quiet_when_laid(self):
        self.assertEqual(self.run_sample(json.dumps({"result": "ok\n"}), out=False)[:2], (0, []))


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
