"""手で写した一覧が、元の物と同じかの検査（#1030）。md だけの PR でも走るように tools/ci に置く（md-links の workflow が流す）。

    python -X utf8 -m unittest discover -s tools/ci -p "test_doc_lists.py"

突き合わせるのは、元が機械で引ける次の 2 つだけ。文章の中の名前・数は見ない（除く一覧が要るため。比べた結果は #1030）。

- sheetlib のモジュール: tools/blender/sheetlib/ の .py と、sheetlib/__init__.py の先頭の説明の一覧
- AMI のアイコンの左上の字: 控え check_icon_cards.txt（路面表示 ami_mark_* と数字を除く）と、docs/objects/icons.md の「物 × 左上」の表の「…」
  路面表示の字は、表が catalog.MARK_LABELS を指していて写していないので見ない
"""
import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEETLIB = ROOT / "tools/blender/sheetlib"
CARDS = ROOT / "addons/ami/checks/check_icon_cards.txt"
ICONS_MD = ROOT / "addons/ami/docs/objects/icons.md"


def listed_modules(docstring):
    """「モジュール…」の行から次の空行までの、行の頭が空白 4 つで始まる「名前 説明」の名前。続きの行は深く下げるので当たらない"""
    section = re.search(r"^モジュール.*?(?=\n\n|\Z)", docstring, re.M | re.S)
    return set(re.findall(r"^ {4}([a-z][a-z0-9_]*) ", section[0] if section else "", re.M))


def card_heads(text):
    """控えの物の行の左上の字（路面表示・数字・空欄を除く）"""
    rows = (x.split() for x in text.splitlines() if x and not x.startswith(("#", "色 ", "ami_mark_")))
    return {r[3] for r in rows if r[3] != "-" and not r[3].isdigit()}


def table_heads(md):
    """「| 物 | 左上 |…」の表の、左上の列の「字」"""
    lines = md.splitlines()
    start = next((i for i, x in enumerate(lines) if x.startswith("| 物 | 左上 |")), None)
    if start is None:
        raise ValueError("「| 物 | 左上 |」で始まる表が無い（表の見出しを変えたら、この検査も直す）")
    heads = set()
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        heads |= set(re.findall(r"「(.{1,2})」", line.split("|")[2]))
    return heads


class SelfTest(unittest.TestCase):
    def test_listed_modules(self):
        doc = "モジュール:\n    core         設定\n    roadsign     標識\n                 信号機（続きの行）\n    road_ex      ex\n\n使い方:\n    import sheetlib as R\n"
        self.assertEqual(listed_modules(doc), {"core", "roadsign", "road_ex"})

    def test_card_heads(self):
        text = "# 注\n色 rail 1,2,3 4,5,6\na rail way 160 - - - 160\nb wall way 緑 - - 単 緑\nami_mark_x road way 線 - - - 線\nc sign x - - - - -\n"
        self.assertEqual(card_heads(text), {"緑"})

    def test_table_heads(self):
        md = "| 物 | 左上 | 右下 |\n|---|---|---|\n| 壁 | 「分」と「緑」 | 「版」 |\n| way | 最高速度 | |\n\n| 別 | 「他」 |\n"
        self.assertEqual(table_heads(md), {"分", "緑"})
        with self.assertRaises(ValueError):
            table_heads("表が無い")


class RepositoryTest(unittest.TestCase):
    def test_sheetlib_modules(self):
        modules = {p.stem for p in SHEETLIB.glob("*.py")} - {"__init__"}
        listed = listed_modules(ast.get_docstring(ast.parse((SHEETLIB / "__init__.py").read_text(encoding="utf-8"))))
        self.assertEqual(sorted(modules - listed), [], "sheetlib/__init__.py の先頭の説明に無いモジュール")
        self.assertEqual(sorted(listed - modules), [], "sheetlib/__init__.py の先頭の説明にあるが、ファイルが無い")

    def test_icon_head_letters(self):
        cards = card_heads(CARDS.read_text(encoding="utf-8"))
        table = table_heads(ICONS_MD.read_text(encoding="utf-8"))
        self.assertEqual(sorted(cards - table), [], "アイコンの左上にあるが、icons.md の表に無い字")
        self.assertEqual(sorted(table - cards), [], "icons.md の表にあるが、どのアイコンの左上にも無い字")


if __name__ == "__main__":
    unittest.main()
