"""断りの抜けの一覧（pack/new_marks.py。#1845）が、「v<番号> から」を 1 つ消すと、その節を出すこと。
公開済みの版の物・改名した物・古い物の長い名前の中の語は出さないこと。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pack"))
import new_marks as N  # noqa: E402

JA = {"old_wire": "送電線 66kV", "new_wire": "送電線（景観用）", "new_house": "母屋", "old_shop": "古い母屋の店",
      "renamed": "茶屋", "compat_renamed": "番屋", "unlisted": "鐘楼（木）"}
ROWS = [["building", "old_shop", "ami-v1.0", "", "", "", "", "-"],
        ["building", "old_wire", "ami-v1.0", "", "", "", "", "-"],
        ["building", "teahouse", "ami-v1.20", "", "", "renamed", "#1", "-"],
        ["building", "new_house", "ami-v1.21", "", "", "", "", "-"],
        ["building", "hut", "ami-v1.20", "", "", "", "", "-"]]
CURRENT = {("building", k) for k in JA}

DOC = """# 敷き方
## 母屋

![母屋の絵](a.png)

**v1.21 から**（v1.20 までの版にはありません）。母屋です。

### 置き方

母屋を置きます。

## 村

- （v1.21 から）母屋を置けます。
- 古い母屋の店と茶屋は、[送電線](#母屋)の下に置けます。

## 変更履歴

- v1.21: 母屋を足した
"""


def run(doc, since=(1, 20)):
    new = N.new_names(CURRENT, ROWS, since, {"hut": "compat_renamed"})
    all_terms, new_terms = N.terms(JA, new)
    return [(head, hit) for _, head, hit in N.unmarked(doc, all_terms, new_terms, since)]


class NewMarks(unittest.TestCase):
    def test_marked_passes(self):
        self.assertEqual(run(DOC), [])

    def test_removed_section_mark_is_listed(self):
        self.assertEqual(run(DOC.replace("**v1.21 から**（v1.20 までの版にはありません）。", "")),
                         [("母屋", ["母屋"])] * 2 + [("置き方", ["母屋"])])

    def test_removed_line_mark_is_listed(self):
        self.assertEqual(run(DOC.replace("（v1.21 から）母屋", "母屋")), [("村", ["母屋"])])

    def test_older_mark_does_not_cover(self):
        self.assertEqual(run(DOC.replace("（v1.21 から）母屋", "（v1.20 から）母屋")), [("村", ["母屋"])])

    def test_name_not_in_list_is_new_in_short_form(self):
        self.assertEqual(run("## 寺\n\n鐘楼を建てます。\n"), [("寺", ["鐘楼"])])

    def test_renamed_is_not_new(self):
        self.assertEqual(run("## 町\n\n茶屋と番屋を建てます。\n"), [])

    def test_item_of_the_since_version_is_not_new(self):
        self.assertEqual(run("## 村\n\n母屋を建てます。\n", since=(1, 21)), [])

    def test_mark_after_the_first_sentence_does_not_cover_the_section(self):
        self.assertEqual(run("## 町\n\n古い説明です。鐘楼（v1.21 から）もあります。\n\n母屋も建ちます。\n"), [("町", ["母屋"])])

    def test_mark_on_a_leading_list_item_does_not_cover_the_section(self):
        self.assertEqual(run("## 町\n\n- （v1.21 から）鐘楼\n- 母屋\n"), [("町", ["母屋"])])


if __name__ == "__main__":
    unittest.main()
