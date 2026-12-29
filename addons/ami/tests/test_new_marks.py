"""断りの抜けの一覧（pack/new_marks.py。#1845）が、「v<番号> から」を 1 つ消すと、その節を出すこと。
公開済みの版の物・改名した物・古い物の長い名前の中の語は出さないこと。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pack"))
import new_marks as N  # noqa: E402

JA = {"old_wire": "送電線 66kV", "new_wire": "送電線（景観用）", "new_house": "母屋", "old_shop": "古い母屋の店",
      "renamed": "茶屋"}
ROWS = [["building", "old_shop", "ami-v1.0", "", "", "", "", "-"],
        ["building", "old_wire", "ami-v1.0", "", "", "", "", "-"],
        ["building", "teahouse", "ami-v1.20", "", "", "renamed", "#1", "-"],
        ["building", "new_house", "ami-v1.21", "", "", "", "", "-"]]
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


def run(doc):
    new = N.new_names(CURRENT, ROWS, (1, 20), {})
    all_terms, new_terms = N.terms(JA, new)
    return [(head, hit) for _, head, hit in N.unmarked(doc, all_terms, new_terms, (1, 20))]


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


if __name__ == "__main__":
    unittest.main()
