"""check_pak_refs.py の欠けと参照先の判定。小さい pak を組み立てて確かめる（makeobj と本体は使わない）。"""
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_pak_refs  # noqa: E402


def node(kind, body=b"", *kids):
    # 本体は大きさが 0xFFFF 以上のノードを、大きさの欄に 0xFFFF を書き、続く 4 バイトに大きさを書く
    size = struct.pack("<H", len(body)) if len(body) < 0xFFFF else struct.pack("<HI", 0xFFFF, len(body))
    return kind + struct.pack("<H", len(kids)) + size + body + b"".join(kids)


def obj(kind, name, *refs):
    xrefs = [node(b"XREF", k + b"\x00" + n.encode() + b"\0") for k, n in refs]
    return node(kind, b"", node(b"TEXT", name.encode() + b"\0"), *xrefs)


def pak(*objs):
    return b"Simutrans object file\n\x1a" + struct.pack("<I", 1003) + node(b"ROOT", b"", *objs)


WAY = obj(b"WAY\0", "w")
TUNNEL = obj(b"TUNL", "t", (b"WAY\0", "w"))
# 名前が空の参照（「無し」を表す）と、pakset の貨物を指す参照
CAR = obj(b"VHCL", "c", (b"VHCL", ""), (b"GOOD", "g"))
GOODS = {("GOOD", "g"): "理由"}


class Check(unittest.TestCase):
    def check(self, want, *paks, external=GOODS, complete=False):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i, data in enumerate(paks):
                paths.append(os.path.join(d, f"{i}.pak"))
                with open(paths[-1], "wb") as f:
                    f.write(data)
            bad = check_pak_refs.check(paths, external, complete)
        self.assertEqual(len(bad), len(want), bad)
        for w, b in zip(want, bad):
            self.assertIn(w, b)

    def test_references_resolve_across_paks(self):
        self.check([], pak(TUNNEL, CAR), pak(WAY), complete=True)

    def test_missing_target_fails(self):
        self.check(["参照先の無い名前: WAY w"], pak(TUNNEL, CAR))

    def test_same_name_of_another_type_does_not_count(self):
        self.check(["参照先の無い名前: WAY w"], pak(TUNNEL, CAR, obj(b"BRDG", "w")))

    def test_every_truncation_fails(self):
        data = pak(WAY, TUNNEL, CAR)
        check_pak_refs.walk(data)
        for n in range(len(data)):
            with self.assertRaises(check_pak_refs.Broken, msg=n):
                check_pak_refs.walk(data[:n])
        self.check(["欠けている"], data[:-1])

    def test_large_node(self):
        data = pak(node(b"IMG\0", b"x" * 0x10000), WAY)
        self.assertIn(("WAY", "w"), check_pak_refs.collect(check_pak_refs.walk(data))[0])
        head = data.index(b"IMG\0")
        for n in (head + 10, head + 20, len(data) - 1):  # 大きさの 4 バイトの途中・本体の途中・末尾
            with self.assertRaises(check_pak_refs.Broken, msg=n):
                check_pak_refs.walk(data[:n])

    def test_built_in_vehicle_needs_no_target(self):
        self.check([], pak(obj(b"VHCL", "c", (b"VHCL", "any"))), external={})

    def test_external_list_must_stay_current(self):
        self.check(["pak の中にある"], pak(CAR, obj(b"GOOD", "g")))
        self.check([], pak(WAY))
        self.check(["どこからも参照されない"], pak(WAY), complete=True)


if __name__ == "__main__":
    unittest.main()
