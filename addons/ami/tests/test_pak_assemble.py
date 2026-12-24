"""種類別の pak から ami.pak をまとめる並べ直し（pack/build.py の assemble。#1278）の確かめ。makeobj は使わない。"""
import os
import sys
import tempfile
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
sys.path.insert(0, os.path.join(AMI, "pack"))
sys.path.insert(0, os.path.join(AMI, "..", "..", "tools", "blender"))
import build  # noqa: E402
import ex_graft  # noqa: E402

HEAD = b"pak\x1a\x00\x00\x00\x00"


def obj(name):
    return ex_graft.Node(b"WAY\x00", b"", [ex_graft.Node(ex_graft.TEXT, name.encode() + b"\x00", [])])


class AssembleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.dats = []
        for stem, names in (("a", ["a2", "a1"]), ("b", ["b1"]), ("c", ["c1"])):
            path = os.path.join(self.dir, stem + ".dat")
            with open(path, "w", encoding="utf8", newline="\n") as f:
                f.write("".join(f"obj=way\nname={n}\n---\n" for n in names))
            self.dats.append(path)

    def pak(self, file, *names):
        ex_graft.write_pak(os.path.join(self.dir, file), HEAD, ex_graft.Node(b"ROOT", b"", [obj(n) for n in names]))

    def assemble(self):
        build.assemble("all.pak", ["x.pak", "y.pak"], self.dats, dist=self.dir)
        _, root = ex_graft.read_pak(os.path.join(self.dir, "all.pak"))
        return [ex_graft.name_of(n) for n in root.children]

    def test_objects_are_in_dat_order(self):
        self.pak("x.pak", "a1", "c1", "a2")
        self.pak("y.pak", "b1")
        self.assertEqual(self.assemble(), ["a2", "a1", "b1", "c1"])

    def test_missing_or_doubled_object_stops(self):
        for x, y in ((("a1", "c1"), ("b1",)), (("a1", "a2", "c1"), ("b1", "a1"))):
            with self.subTest(x=x, y=y):
                self.pak("x.pak", *x)
                self.pak("y.pak", *y)
                with self.assertRaises(SystemExit):
                    self.assemble()


if __name__ == "__main__":
    unittest.main()
