"""check_flat.py（のっぺりした面の割合。#1735）が、平らに塗った絵で落ち、背景を面に数えず、一覧の書き漏れで落ちるか。"""
import contextlib
import io
import re
import subprocess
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


def one_cell(a):
    """a 全体を 1 つの窓の集まりとして測った割合（面が足りなければ None）"""
    flat, face = check_flat.counts(a)
    return flat / face if face >= check_flat.FACE_MIN else None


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


class Counts(unittest.TestCase):
    def test_flat_paint_fails(self):
        a = sheet()
        a[10:110, 10:110] = GREY
        self.assertEqual(one_cell(a), 1.0)
        errors, _ = check_flat.judge([("x", 1.0, None)], {}, {"x"})
        self.assertEqual(len(errors), 1)
        self.assertIn("x:", errors[0])

    def test_textured_face_passes(self):
        a = sheet()
        noisy(a, (slice(10, 110), slice(10, 110)))
        self.assertLess(one_cell(a), check_flat.LOOK)

    def test_transparent_background_is_not_a_face(self):
        for background in (check_flat.KEY + (255,), (80, 80, 80, 0)):  # 透明色と、アルファの透明
            a = sheet(background)
            noisy(a, (slice(10, 110), slice(10, 110)))
            self.assertLess(one_cell(a), check_flat.LOOK, background)
        self.assertEqual(check_flat.counts(sheet()), (0, 0))


class Thresholds(unittest.TestCase):
    """しきい値の前後。値を変えたら、根拠（pak-image-color.md）と合わせて直す"""

    def painted(self, colors, size=100):
        """縦の 1 画素の縞で colors（明るさ）を順に塗った size 四方の面の割合"""
        a = sheet()
        for x in range(size):
            v = colors[x % len(colors)]
            a[10:10 + size, 10 + x] = (v, v, v, 255)
        return one_cell(a)

    def test_standard_deviation(self):
        self.assertEqual(self.painted((100, 103)), 1.0)  # 標準偏差 1.47
        self.assertEqual(self.painted((100, 104)), 0.0)  # 1.96

    def test_face_width(self):
        self.assertEqual(self.painted((100, 160)), 0.0)
        self.assertIsNone(self.painted((100, 161)))

    def test_bright_face_counts(self):
        self.assertEqual(self.painted((230,)), 1.0)  # 白い面も、夏の dat のセルなら夏に数える

    def test_smallest_face(self):
        self.assertEqual(self.painted((150,), 43), 1.0)  # 窓 1521
        self.assertIsNone(self.painted((150,), 42))  # 1444

    def test_stop(self):
        self.assertEqual(check_flat.judge([("x", 0.30, None)], {}, {"x"})[0], [])
        self.assertEqual(len(check_flat.judge([("x", 0.3001, None)], {}, {"x"})[0]), 1)


DAT = """obj=building
name=x
icon=x.0.3
backimage[0][0][0][0][0][0]=x.0.0
backimage[0][0][0][0][0][1]=x.0.1
---
obj=way
name=w
image[ns]=x.1.0
image[ew][0]=x.1.1
image[ew][1]=x.1.1
---
obj=building
name=r
backimage[0][0][0][0][0][0]=x.2.0
backimage[0][0][0][0][0][1]=x.2.1
backimage[0][0][0][0][0][4]=x.2.2
"""


class Cells(unittest.TestCase):
    def test_seasons_from_dat(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "x.dat").write_text(DAT, encoding="utf-8")
            sheets, files = check_flat.cells_of(Path(d))
        # icon は読まない。雪は添字の最大が 1 の 1 と、4 の 4。夏と雪の両方が指すセル（1.1）は夏
        self.assertEqual(sheets, {"x": [(0, 0, False), (0, 1, True), (1, 0, False), (1, 1, False),
                                        (2, 0, False), (2, 1, False), (2, 2, True)]})
        self.assertEqual(files, {"x.dat": {"x"}})


def git(d, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=d, capture_output=True, check=True)


C = check_flat.CELL


def paint(path, flat, textured=(), rows=6, cols=8):
    """flat のセルは平らに、textured のセルは濃淡のある面に塗ったシートを書く"""
    a = np.empty((rows * C, cols * C, 4), np.uint8)
    a[:] = check_flat.KEY + (255,)
    for r, c in flat:
        a[r * C + 10:r * C + 110, c * C + 10:c * C + 110] = GREY
    for r, c in textured:
        noisy(a, (slice(r * C + 10, r * C + 110), slice(c * C + 10, c * C + 110)))
    Image.fromarray(a).save(path)
    return a


class Seasons(unittest.TestCase):
    def test_summer_and_snow_are_counted_apart(self):
        with tempfile.TemporaryDirectory() as d:
            a = paint(Path(d) / "x.png", flat=[(0, 0), (1, 0)], textured=[(0, 1), (1, 1)], rows=2, cols=2)
        cells = [(0, 0, False), (0, 1, False), (1, 0, True), (1, 1, True)]
        summer, snow = check_flat.shares(a, cells)
        self.assertAlmostEqual(summer, 0.5, delta=0.01)  # 2 つのセルの窓を合わせる
        self.assertAlmostEqual(snow, 0.5, delta=0.01)
        self.assertEqual(check_flat.shares(a, [(0, 0, False), (0, 1, True)]), (1.0, 0.0))


class Main(unittest.TestCase):
    """入口の終了コード（check.sh が見る物）と、--base で測る範囲"""

    def build(self, d, listed=""):
        """(src, 一覧) を作る。x は 1600x1000 の外のセル（行 5・列 7）だけが平ら。y は濃淡のある別のシート。
        dat の名前は、シートの名前と違う"""
        src, checks, blender = Path(d) / "src", Path(d) / "checks", Path(d) / "blender"
        for p in (src, checks, blender):
            p.mkdir()
        paint(src / "x.png", flat=[(5, 7)])
        paint(src / "y.png", flat=[], textured=[(0, 0)], rows=1, cols=1)
        (src / "a.dat").write_text("obj=way\nname=x\nimage[ns]=x.5.7\n", encoding="utf-8")
        (src / "b.dat").write_text("obj=way\nname=y\nimage[ns]=y.0.0\n", encoding="utf-8")
        (src / "d.dat").write_text("obj=way\nname=x2\nimage[ns]=x.5.7\n", encoding="utf-8")  # x を指す dat は 2 つ
        (checks / "check_flat.py").write_text("", encoding="utf-8")
        (blender / "check_lib.py").write_text("", encoding="utf-8")
        path = checks / "check_flat.txt"
        path.write_text(listed, encoding="utf-8")
        return src, path

    def run_main(self, src, path, *args):
        """(終了コード, 出力)"""
        raw = io.BytesIO()
        out = io.TextIOWrapper(raw, encoding="utf-8")
        with mock.patch.object(check_flat, "SRC", src), mock.patch.object(check_flat, "LIST", path), \
                mock.patch.object(check_flat, "AMI", src.parent), contextlib.redirect_stdout(out):
            code = check_flat.main(["--jobs", "1", *args])
        out.flush()
        return code, raw.getvalue().decode("utf-8")

    def test_exit_code(self):
        for listed, code in (("", 1), ("x 平ら 試し\n", 0), ("x 直す #1 試し\n", 0), ("x 直す 試し\n", 1),
                             ("x 平ら 試し\nz 平ら 無い\n", 1)):
            with tempfile.TemporaryDirectory() as d:
                self.assertEqual(self.run_main(*self.build(d, listed))[0], code, listed)

    def test_base_measures_only_changes(self):
        with tempfile.TemporaryDirectory() as d:
            src, path = self.build(d, "x 平ら 試し\n")
            git(d, "init", "-q")
            git(d, "add", ".")
            git(d, "commit", "-qm", "base")

            def measured(code):
                """前の状態との差を測り、測った枚数を返す。そのあと、今の状態を次の基点にする"""
                got, out = self.run_main(src, path, "--base", "HEAD")
                self.assertEqual(got, code, out)
                git(d, "add", "-A")
                git(d, "commit", "-qm", "next", "--allow-empty")
                return int(re.search(r"(\d+) 枚だけ", out)[1]) if "枚だけ" in out else "全部"

            self.assertEqual(measured(0), 0)
            paint(src / "y.png", flat=[(0, 0)], rows=1, cols=1)  # 絵だけを変えた
            self.assertEqual(measured(1), 1)
            paint(src / "y.png", flat=[], textured=[(0, 0)], rows=1, cols=1)
            self.assertEqual(measured(0), 1)
            path.write_text("", encoding="utf-8")  # 一覧の行を外しただけ
            self.assertEqual(measured(1), 1)
            (src / "a.dat").write_text("obj=way\nname=x\nimage[ew]=x.5.7\n", encoding="utf-8")  # dat が指すシートを測る
            self.assertEqual(measured(1), 1)
            (src / "a.dat").write_text("obj=way\nname=x\nimage[ew]=y.0.0\n", encoding="utf-8")  # 外した先の x は dat が指さなくなる
            self.assertEqual(measured(1), 2)  # 参照を外した x も（ほかの dat が指すので割合が変わり得る）
            path.write_text("x 平ら 試し\n", encoding="utf-8")
            self.assertEqual(measured(0), 1)
            paint(src / "z.png", flat=[(0, 0)], rows=1, cols=1)  # 追跡していない絵と dat
            (src / "c.dat").write_text("obj=way\nname=z\nimage[ns]=z.0.0\n", encoding="utf-8")
            got, out = self.run_main(src, path, "--base", "HEAD")
            self.assertEqual(got, 1, out)
            self.assertIn("z:", out)
            (src / "z.png").unlink()
            (src / "c.dat").unlink()
            for name in ("checks/check_flat.py", "blender/check_lib.py"):  # 測り方が変われば全部
                (Path(d) / name).write_text("# changed\n", encoding="utf-8")
                self.assertEqual(measured(0), "全部", name)


class List(unittest.TestCase):
    def test_limit_of_exception(self):
        entries, errors = check_flat.read_list("a 平ら 上限 0.35 内壁")
        self.assertEqual(errors, [])
        for line in ("a 平ら 上限0.35 内壁", "a 平ら 上限 .35 内壁"):
            self.assertEqual(len(check_flat.read_list(line)[1]), 1, line)
        self.assertEqual(entries["a"], ("平ら 上限 0.35", "内壁"))
        rows = [("a", 0.34, None)]
        self.assertEqual(check_flat.judge(rows, {"a": entries["a"]}, {"a"}), ([], []))
        errors, notes = check_flat.judge([("a", 0.36, None)], {"a": entries["a"]}, {"a"})
        self.assertEqual((errors, len(notes)), ([], 1))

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
        errors, notes = check_flat.judge(rows, entries, {"done", "bad", "flat", "snowy"})
        self.assertEqual([e.split(":")[0] for e in errors], ["gone"])  # 雪は落とさない
        self.assertEqual([n.split(":")[0] for n in notes], ["done"])


if __name__ == "__main__":
    unittest.main()
