"""check_icons.py の --shard・--only・--cross（#591）。絵のシートは使わない（icon・cursor の行が無い物と、dat に無い物の控えの行で、エラーを出す）。"""
import contextlib
import io
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "addons", "ami")
sys.path.insert(0, os.path.join(AMI, "checks"))
import check_icons  # noqa: E402
from check_lib import CELL  # noqa: E402  check_icons が blender/ を探す先に足す

NAMES = ["a_one", "b_two", "c_three", "d_four", "e_five"]


def objs(names):
    return [dict(name=n, obj="way", waytype="road", file=n + ".dat", keys={}) for n in names]


class PickUnitsTest(unittest.TestCase):
    def test_shards_partition_the_units(self):
        for n in (1, 2, 3, 5, 8):
            got = [u for i in range(1, n + 1) for u in sorted(check_icons.pick_units(objs(NAMES), (i, n), None))]
            self.assertEqual(sorted(got), sorted(NAMES), n)

    def test_only_accepts_unit_or_object_name_and_intersects_with_shard(self):
        o = objs(NAMES)
        o[1]["name"] = "obj_in_b"
        self.assertEqual(check_icons.pick_units(o, None, ["a_one", "obj_in_b"]), {"a_one", "b_two"})
        self.assertEqual(check_icons.pick_units(o, (1, 2), ["a_one", "e_five"]), {"a_one"})

    def test_unknown_only_name_stops(self):
        with self.assertRaises(SystemExit):
            check_icons.pick_units(objs(NAMES), None, ["nothing"])

    def test_no_filter_means_everything(self):
        self.assertIsNone(check_icons.pick_units(objs(NAMES), None, None))


class MergeTest(unittest.TestCase):
    """分けた流しと --cross の出力の行を合わせると、引数なしの出力の行と同じになる"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for n in NAMES:
            with open(os.path.join(self.tmp.name, n + ".dat"), "w", encoding="utf8") as f:
                f.write(f"obj=way\nname={n}\nwaytype=road\n")
        with open(os.path.join(self.tmp.name, "a_one.icon_cells.txt"), "w", encoding="utf8") as f:
            f.write("ghost icon 0 0 " + "0" * 64 + "\n")

    def run_main(self, **kw):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = check_icons.main(self.tmp.name, **kw)
        lines = buf.getvalue().splitlines()
        return rc, lines[:-1]

    def test_union_equals_full(self):
        rc, full = self.run_main()
        self.assertEqual(rc, 1)
        self.assertEqual(len(full), 2 * len(NAMES) + 1)  # icon・cursor が無い 10 件と、dat に無い物の控えの行 1 件
        for n in (1, 2, 3, 7):
            got, rcs = [], []
            for i in range(1, n + 1):
                r, lines = self.run_main(shard=(i, n))
                got += lines
                rcs.append(r)
            r, lines = self.run_main(cross=True)
            got += lines
            rcs.append(r)
            self.assertEqual(sorted(got), sorted(full), n)
            self.assertIn(1, rcs)

    def test_cross_alone_has_only_whole_checks(self):
        _, lines = self.run_main(cross=True)
        self.assertEqual(len(lines), 1)
        self.assertIn("ghost", lines[0])

    def test_shard_alone_skips_whole_checks(self):
        for i in (1, 2):
            _, lines = self.run_main(shard=(i, 2))
            self.assertFalse(any("ghost" in x for x in lines))


def write_png(path, width, height, rgb):
    raw = b"".join(bytes([0]) + bytes(rgb) * width for _ in range(height))

    def chunk(typ, body):
        return struct.pack(">I", len(body)) + typ + body + struct.pack(">I", zlib.crc32(typ + body))

    with open(path, "wb") as f:
        f.write(bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10]) + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class SharedSheetTest(unittest.TestCase):
    """別の dat の物が同じシートの別の行を指す・形の崩れた控えの行。分けた流しが落ちず、行の合計が 1 本と同じ（レビューの指摘）"""

    def test_union_equals_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_png(os.path.join(tmp, "shared.png"), CELL, 2 * CELL, (200, 50, 50))
            for n, row in (("a_one", 0), ("b_two", 1), ("c_three", 1)):
                with open(os.path.join(tmp, n + ".dat"), "w", encoding="utf8") as f:
                    f.write("\n".join(["obj=way", f"name={n}", "waytype=road", f"icon=> shared.{row}.0", f"cursor=shared.{row}.1,0,0", ""]))
            for suffix in (".icon_sources.txt", ".icon_cells.txt"):
                with open(os.path.join(tmp, "a_one" + suffix), "w", encoding="utf8") as f:
                    f.write("broken line" + chr(10))

            def run(**kw):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = check_icons.main(tmp, **kw)
                return rc, buf.getvalue().splitlines()[:-1]

            _, full = run()
            self.assertGreater(len(full), 4)
            for n in (1, 2, 3, 5):
                got = []
                for i in range(1, n + 1):
                    got += run(shard=(i, n))[1]
                got += run(cross=True)[1]
                self.assertEqual(sorted(got), sorted(full), n)


class SamePictureTest(unittest.TestCase):
    """同じ絵のアイコンの検査（#746）。画素が同じ別の物だけが落ち、提供用の物（__ex_donor）は落ちない"""

    def lines(self, colors):
        """colors: [(物の名前, 行, 色)]。行ごとの色のシートを作り、検査の「アイコンの絵が同じ」の行を返す"""
        rows = {row: color for _, row, color in colors}
        with tempfile.TemporaryDirectory() as tmp:
            raw = b"".join((bytes([0]) + bytes(rows[r]) * CELL) * CELL for r in sorted(rows))

            def chunk(typ, body):
                return struct.pack(">I", len(body)) + typ + body + struct.pack(">I", zlib.crc32(typ + body))

            with open(os.path.join(tmp, "s.png"), "wb") as f:
                f.write(bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10])
                        + chunk(b"IHDR", struct.pack(">IIBBBBB", CELL, len(rows) * CELL, 8, 2, 0, 0, 0))
                        + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
            for name, row, _ in colors:
                with open(os.path.join(tmp, name + ".dat"), "w", encoding="utf8") as f:
                    f.write(f"obj=way\nname={name}\nwaytype=road\nicon=> s.{row}.0\n")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                check_icons.main(tmp)
        return [x for x in buf.getvalue().splitlines() if x.startswith("アイコンの絵が同じ")]

    def test_same_pixels_of_different_objects_fail(self):
        got = self.lines([("a", 0, (200, 50, 50)), ("b", 1, (200, 50, 50))])
        self.assertEqual(len(got), 1)
        self.assertIn("a・b", got[0])

    def test_different_pixels_pass(self):
        self.assertEqual(self.lines([("a", 0, (200, 50, 50)), ("b", 1, (200, 50, 51))]), [])

    def test_donor_of_the_same_object_passes(self):
        donor = "a" + check_icons.SHARE_SUFFIX
        self.assertEqual(self.lines([("a", 0, (200, 50, 50)), (donor, 0, (200, 50, 50))]), [])


class CliTest(unittest.TestCase):
    def test_bad_shard_is_rejected(self):
        for bad in ("0/3", "4/3", "x", "1/0"):
            r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(AMI, "checks", "check_icons.py"), "--shard", bad],
                               capture_output=True, text=True, encoding="utf8")
            self.assertNotEqual(r.returncode, 0, bad)
            self.assertIn("--shard", r.stderr, bad)


if __name__ == "__main__":
    unittest.main()
