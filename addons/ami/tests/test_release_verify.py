"""pack/release.py --verify（配る zip の照合。#1193）。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
import warnings
import zipfile
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pack"))
import release  # noqa: E402

OLD_ARGS = ["--version", "t-old", "--paks", "ami_rail_old", "--readme", os.path.join(release.TEMPLATE, "readme_old.txt"), "--no-thumbnail"]


@unittest.skipIf(release.sheet_settings.SCALE != 1, "pak128 の zip の確かめ")
class VerifyZip(unittest.TestCase):
    """旧描画位置の zip（スクリプトツールを作らない）を、中身が偽の pak で組んで照らす"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        with open(os.path.join(self.tmp, "ami_rail_old.pak"), "wb") as f:
            f.write(b"pak" * 100)
        for name, value in (("DIST", self.tmp), ("OUT", self.tmp)):
            patcher = mock.patch.object(release, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.zip = os.path.join(self.tmp, "ami-t-old.zip")
        self.run_main(OLD_ARGS)

    def run_main(self, args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            release.main(args)
        return out.getvalue()

    def rewrite(self, path, change):
        """self.zip の {名前: 中身} を change で変えて path に書く"""
        with zipfile.ZipFile(self.zip) as z:
            files = {n: z.read(n) for n in z.namelist()}
        change(files)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for n, data in files.items():
                z.writestr(n, data)
        return path

    def fails(self, change, *words):
        bad = self.rewrite(os.path.join(self.tmp, "bad.zip"), change)
        with self.assertRaises(SystemExit) as cm:
            self.run_main(OLD_ARGS + ["--verify", bad])
        for w in words:
            self.assertIn(w, str(cm.exception.code))

    def test_main_zip_contents(self):
        """本体の zip の中身（pak・文書・訳・サムネイル・guide/・スクリプトツール）を落とすと分かる"""
        paks = ["ami_rail", "ami_road"]
        for p in paks:
            with open(os.path.join(self.tmp, p + ".pak"), "wb") as f:
                f.write(p.encode())
        args = ["--version", "t", "--paks", *paks, "--omit", *[k for k in release.MAIN_KINDS if k not in paks]]
        with mock.patch.object(release, "script_tools", return_value=[("pak128/tool/x/tool.nut", b"nut")]):
            self.run_main(args)
            self.assertIn("照合 ok", self.run_main(args + ["--verify"]))
        with zipfile.ZipFile(os.path.join(self.tmp, "ami-t.zip")) as z:
            names = z.namelist()
            expected = ["pak128/ami_rail.pak", "pak128/ami_road.pak", "pak128/compat.tab", "pak128/compat_ami.tab", "ami_readme.txt", "ami_license.txt", "ami_lineup.txt"]
            expected += ["pak128/text/" + t for t in sorted(os.listdir(release.TEXTS))]
            expected += ["thumbnail.png"] + ["guide/" + os.path.basename(g) for g in release.guide_files()]
            self.assertEqual(names, expected + ["pak128/tool/x/tool.nut"])
            for p in paks:
                self.assertEqual(z.read(f"pak128/{p}.pak"), p.encode())
            for name in ("ami_readme.txt", "ami_license.txt", "ami_lineup.txt"):
                data = z.read(name)
                self.assertTrue(data.startswith(b"\xef\xbb\xbf"), name)
                self.assertEqual(data.count(b"\n"), data.count(b"\r\n"), name)

    def test_check_tools(self):
        """成果物に入る dist/tool/ の欠け・余分・中身の違いで止まる（#1923）"""
        dist = os.path.join(self.tmp, "d")
        tools = [("pak128/tool/a/tool.nut", b"a"), ("pak128/tool/b/tool.nut", b"b")]
        for arc, data in tools:
            path = os.path.join(dist, arc[len("pak128/"):])
            os.makedirs(os.path.dirname(path))
            with open(path, "wb") as f:
                f.write(data)
        with mock.patch.object(release, "script_tools", return_value=tools), contextlib.redirect_stdout(io.StringIO()):
            release.check_tools(dist)
        for want, word in (
            (tools + [("pak128/tool/c/tool.nut", b"c")], "足りない: tool/c/tool.nut"),
            (tools[:1], "余分: tool/b/tool.nut"),
            ([tools[0], (tools[1][0], b"x")], "中身が違う: tool/b/tool.nut"),
        ):
            with mock.patch.object(release, "script_tools", return_value=want), self.assertRaises(SystemExit) as cm:
                release.check_tools(dist)
            self.assertIn(word, str(cm.exception.code))

    def test_duplicate_name(self):
        bad = os.path.join(self.tmp, "dup.zip")
        with zipfile.ZipFile(bad, "w") as z, warnings.catch_warnings():
            warnings.simplefilter("ignore")
            z.writestr("a", b"1")
            z.writestr("a", b"2")
        with self.assertRaises(SystemExit) as cm:
            self.run_main(OLD_ARGS + ["--verify", bad])
        self.assertIn("同じ名前", str(cm.exception.code))

    def test_built_zip_passes(self):
        self.assertIn("照合 ok", self.run_main(OLD_ARGS + ["--verify"]))

    def test_one_byte_changed(self):
        def change(files):
            files["pak128/ami_rail_old.pak"] = b"Pak" + files["pak128/ami_rail_old.pak"][3:]
        self.fails(change, "中身が違う: pak128/ami_rail_old.pak")

    def test_readme_changed(self):
        self.fails(lambda f: f.update({"ami_readme.txt": f["ami_readme.txt"] + b" "}), "中身が違う: ami_readme.txt")

    def test_missing_file(self):
        self.fails(lambda f: f.pop("ami_license.txt"), "足りない: ami_license.txt")

    def test_extra_file(self):
        self.fails(lambda f: f.update({"stray.txt": b""}), "余分: stray.txt")

    def test_broken_zip(self):
        bad = os.path.join(self.tmp, "broken.zip")
        with open(bad, "wb") as f:
            f.write(b"not a zip")
        with self.assertRaises(SystemExit) as cm:
            self.run_main(OLD_ARGS + ["--verify", bad])
        self.assertIn("読めない", str(cm.exception.code))

    def test_prev_diff(self):
        def change(files):
            files.pop("ami_license.txt")
            files["gone.txt"] = b""
            files["ami_lineup.txt"] = b"x"
        prev = self.rewrite(os.path.join(self.tmp, "prev.zip"), change)
        out = self.run_main(OLD_ARGS + ["--verify", "--prev", prev])
        for line in ("足した: ami_license.txt", "無くなった: gone.txt", "変わった: ami_lineup.txt"):
            self.assertIn(line, out)


if __name__ == "__main__":
    unittest.main()
