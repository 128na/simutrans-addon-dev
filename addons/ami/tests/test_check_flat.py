"""check_flat.py（のっぺりした面の割合。#1735）が、平らに塗った絵で落ち、背景を面に数えず、一覧の書き漏れで落ちるか。"""
import sys
import unittest
from pathlib import Path

import numpy as np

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
