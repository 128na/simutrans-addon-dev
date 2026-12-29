"""名所の建物の名前の対応表（blender/landmark_names.py。#1823・ADR 0066）と dat・compat.tab の食い違いを落とす。

tests/data/released_landmarks.txt は、改名の前に配った版（v1.19.1・v1.20）と改名の直前の main にあった、一覧に出る名所の建物の名前。
ここの物は、同じ名前で dat に残るか、対応表で読み替えられなければならない。
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
import check_lib  # noqa: E402
import landmark_names as L  # noqa: E402

# 読み替えずに消した配布済みの名前（理由は checks/released_names.tsv）
REMOVED = {"ami_temple_hall"}  # #1856


def landmarks(folder):
    """一覧に出る名所の建物の name="""
    names = set()
    for path in check_lib.dat_files(os.path.join(AMI, folder)):
        for block in check_lib.dat_blocks(path):
            kv = {k.lower(): v for k, v in block}
            if kv.get("type") == "cur" and kv.get("climates") != "hidden":
                names.add(kv["name"])
    return names


def compat_pairs(text):
    """compat.tab の中身 → [(古い名前, 新しい名前)]。形が違えば AssertionError"""
    assert text.isascii(), "ASCII でない字（BOM を含む）"
    assert text.endswith("\n"), "末尾の改行が無い"
    pairs, old = [], None
    for line in text[:-1].split("\n"):
        assert line and line == line.strip(), f"空行か前後の空白: {line!r}"
        if line.startswith("#"):
            assert old is None, "注記は組と組の間だけ"
        elif old is None:
            old = line
        else:
            pairs.append((old, line))
            old = None
    assert old is None, "組になっていない行がある"
    assert len({o for o, _ in pairs}) == len(pairs), "古い名前が重なる"
    return pairs


def dat_names(folder):
    return {v for path in check_lib.dat_files(os.path.join(AMI, folder)) for block in check_lib.dat_blocks(path)
            for k, v in block if k.lower() == "name"}


class LandmarkNames(unittest.TestCase):
    def test_every_landmark_has_a_group(self):
        for folder in ("src", "src256"):
            self.assertEqual(sorted(n for n in landmarks(folder) if not L.group(n)), [], folder)

    def test_table_matches_the_dats(self):
        names = landmarks("src")
        self.assertEqual(sorted(set(L.RENAMES.values()) - names), [], "対応表の新しい名前が dat に無い")
        self.assertEqual(sorted(set(L.RENAMES) & names), [], "古い名前が dat に残っている")
        self.assertEqual(len(set(L.RENAMES.values())), len(L.RENAMES), "新しい名前が重なる")

    def test_released_names_are_still_read(self):
        names = landmarks("src")
        with open(os.path.join(HERE, "data", "released_landmarks.txt"), encoding="utf-8") as f:
            released = f.read().split()
        self.assertEqual([n for n in released if n not in REMOVED and L.new_name(n) not in names], [])

    def test_compat_tab(self):
        self.assertEqual(compat_pairs(L.compat_tab()), list(L.compat_pairs().items()))

    def test_compat_tab_format(self):
        """形が崩れると本体は後の組がずれて読み、遊ぶ人の更新の道具は AMI の pak も入れずに止まる"""
        for bad in ("a\nb\n\nc\nd\n", "\ufeffa\nb\n", "a\nb\nc\n", "a\n# x\nb\n", "a\nb\na\nc\n", "a\nあ\n", "a\nb"):
            with self.subTest(bad=bad), self.assertRaises(AssertionError):
                compat_pairs(bad)
        self.assertEqual(compat_pairs("# x\na\nb\n# y\nc\nd\n"), [("a", "b"), ("c", "d")])

    def test_new_names_add_only_the_group(self):
        for old, new in L.RENAMES.items():
            old = old.replace("ami_embankment_", "ami_embank_", 1)
            tail = old[len("ami_"):]
            group = L.group(new)
            self.assertEqual(new, f"ami_{group}_{tail.removeprefix(group + '_')}", old)

    def test_old_names_are_gone_from_every_dat(self):
        """本体は、古い名前の物がどの種類でも pak にあると読み替えない。ある物を古い名前に書くと、その物まで読み替える"""
        for folder in ("src", "src256"):
            self.assertEqual(sorted(set(L.compat_pairs()) & dat_names(folder)), [], folder)

    def test_replaced_ways_end_in_a_way_that_stays(self):
        self.assertEqual(sorted(L.REPLACED_WAYS), sorted(
            [f"ami_sidewalk_gate_romon_{d}" for d in "nesw"] + [f"ami_sidewalk_gate_romon_white_{d}" for d in "nesw"]
            + [f"ami_sidewalk_torii_{c}" for c in ("red", "stone", "wood")]))  # #1822 で消した 11 物
        names = dat_names("src")
        self.assertEqual(sorted(set(L.REPLACED_WAYS.values()) - names), [])


if __name__ == "__main__":
    unittest.main()
