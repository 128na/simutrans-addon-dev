"""check_flat.py（のっぺりした面の割合。#1735）が、平らに塗った絵で落ち、背景を面に数えず、一覧の書き漏れで落ちるか。"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "checks"))
import check_flat  # noqa: E402

GREY = (150, 150, 150, 255)


def sheet(rgba=check_flat.KEY + (255,)):
    a = np.empty((128, 256, 4), np.uint8)
    a[:] = rgba
    return a


def noisy(a, box):
    """box の中を、明るさ 120〜179 の市松より細かい濃淡にする"""
    part = a[box]
    values = np.random.default_rng(0).integers(120, 180, part.shape[:2], dtype=np.uint8)
    part[..., :3] = values[..., None]
    part[..., 3] = 255


class Shares(unittest.TestCase):
    def test_flat_paint_fails(self):
        a = sheet()
        a[10:110, 10:110] = GREY
        summer, snow = check_flat.shares(a)
        self.assertEqual(summer, 1.0)
        self.assertIsNone(snow)
        errors, _ = check_flat.judge([("x", summer, snow)], {})
        self.assertEqual(len(errors), 1)
        self.assertIn("x:", errors[0])

    def test_textured_face_passes(self):
        a = sheet()
        noisy(a, (slice(10, 110), slice(10, 110)))
        summer, _ = check_flat.shares(a)
        self.assertLess(summer, check_flat.LOOK)

    def test_transparent_background_is_not_a_face(self):
        for background in (check_flat.KEY + (255,), (80, 80, 80, 0)):  # 透明色と、アルファの透明
            a = sheet(background)
            noisy(a, (slice(10, 110), slice(10, 110)))
            self.assertLess(check_flat.shares(a)[0], check_flat.LOOK, background)

    def test_bright_flat_face_is_snow_and_small_face_is_skipped(self):
        a = sheet()
        a[10:110, 10:110] = (230, 230, 230, 255)
        self.assertEqual(check_flat.shares(a), (None, 1.0))
        a = sheet()
        a[10:40, 10:40] = GREY
        self.assertEqual(check_flat.shares(a), (None, None))
        self.assertEqual(check_flat.shares(sheet()), (None, None))


class Thresholds(unittest.TestCase):
    """しきい値の前後。値を変えたら、根拠（pak-image-color.md）と合わせて直す"""

    def painted(self, colors, size=100):
        """縦の 1 画素の縞で colors（明るさ）を順に塗った size 四方の面の (夏, 雪)"""
        a = sheet()
        for x in range(size):
            v = colors[x % len(colors)]
            a[10:10 + size, 10 + x] = (v, v, v, 255)
        return check_flat.shares(a)

    def test_standard_deviation(self):
        self.assertEqual(self.painted((100, 103))[0], 1.0)  # 標準偏差 1.47
        self.assertEqual(self.painted((100, 104))[0], 0.0)  # 1.96

    def test_face_width(self):
        self.assertEqual(self.painted((100, 160))[0], 0.0)
        self.assertEqual(self.painted((100, 161)), (None, None))

    def test_snow_border(self):
        self.assertEqual(self.painted((189,)), (1.0, None))
        self.assertEqual(self.painted((191,)), (None, 1.0))

    def test_smallest_face(self):
        self.assertEqual(self.painted((150,), 43)[0], 1.0)  # 窓 1521
        self.assertIsNone(self.painted((150,), 42)[0])  # 1444

    def test_stop(self):
        self.assertEqual(check_flat.judge([("x", 0.30, None)], {})[0], [])
        self.assertEqual(len(check_flat.judge([("x", 0.3001, None)], {})[0]), 1)


class Main(unittest.TestCase):
    """入口の終了コード（check.sh が見る物）"""

    def run_main(self, listed):
        with tempfile.TemporaryDirectory() as d:
            a = sheet()
            a[10:110, 10:110] = GREY
            Image.fromarray(a).save(Path(d) / "x.png")
            path = Path(d) / "check_flat.txt"
            path.write_text(listed, encoding="utf-8")
            with mock.patch.object(check_flat, "SRC", Path(d)), mock.patch.object(check_flat, "LIST", path), \
                    contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
                return check_flat.main(["--jobs", "1"])

    def test_exit_code(self):
        self.assertEqual(self.run_main(""), 1)
        self.assertEqual(self.run_main("x 平ら 試し\n"), 0)
        self.assertEqual(self.run_main("x 直す #1 試し\n"), 0)
        self.assertEqual(self.run_main("x 直す 試し\n"), 1)
        self.assertEqual(self.run_main("x 平ら 試し\ny\n"), 1)


class List(unittest.TestCase):
    def test_entries(self):
        entries, errors = check_flat.read_list("# 注\n\nami_a 平ら ガラス\nami_b 直す #12 岸壁\n")
        self.assertEqual(errors, [])
        self.assertEqual(entries, {"ami_a": ("平ら", "ガラス"), "ami_b": ("直す #12", "岸壁")})

    def test_missing_reason_or_issue_fails(self):
        for line in ("ami_a", "ami_a 平ら", "ami_a 直す 岸壁", "ami_a 直す #12", "ami_a 例外 ガラス"):
            self.assertEqual(len(check_flat.read_list(line)[1]), 1, line)
        self.assertEqual(len(check_flat.read_list("ami_a 平ら x\nami_a 平ら y")[1]), 1)

    def test_listed_sheets(self):
        rows = [("done", 0.1, None), ("bad", 0.5, None), ("flat", 0.5, None), ("snowy", None, 0.9)]
        entries = {"done": ("直す #1", "x"), "bad": ("直す #1", "x"), "flat": ("平ら", "x"), "gone": ("平ら", "x")}
        errors, notes = check_flat.judge(rows, entries)
        self.assertEqual([e.split(":")[0] for e in errors], ["gone"])  # 雪は落とさない
        self.assertEqual([n.split(":")[0] for n in notes], ["done"])


if __name__ == "__main__":
    unittest.main()
