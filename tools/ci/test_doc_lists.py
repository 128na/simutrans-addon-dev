"""手で写した一覧が、元の物と同じかの検査（#1030）。md だけの PR でも走るように tools/ci に置く（md-links の workflow が流す）。

    python -X utf8 -m unittest discover -s tools/ci -p "test_doc_lists.py"

突き合わせるのは、元が機械で引ける次の 3 つだけ。文章の中の名前・数は見ない（除く一覧が要るため。比べた結果は #1030）。

- sheetlib のモジュール: tools/blender/sheetlib/ の .py と、sheetlib/__init__.py の先頭の説明の一覧
- AMI のアイコンの左上の字: 控え check_icon_cards.txt（路面表示 ami_mark_* と数字を除く）と、docs/objects/icons.md の「物 × 左上」の表の「…」
  路面表示の字は、表が catalog.MARK_LABELS を指していて写していないので見ない
- AMI の物の名前: addons/ami/src/*.dat の name= と、addons/ami/README.md の「| もの | 名前 |」の表（#1669）。
  「dat にあるのに表に無い」だけを見る。表の `…` の読み方:
    `ami_…`      名前そのもの。`*`・`[_road]`（あっても無くてもよい）・`{a,b}`・`<a|b>` はそのまま読む
    `<版>`       single・back・center・front・twin と、同じ行の語
    `<way の名前>` 表に書いた `ami_…` の名前。`<線路>`・`<道路>` はその rail_・road_ の物と、同じ行の `rail_…`・`road_…`
    `<ほか>`     同じ行の `ami_` で始まらない語（値の並び）。行に無ければ、同じ `<ほか>` を使う行の語
    `_…`・`……`   同じ行で直前に書いた `ami_…` の名前（か、その前の方）に付けた名前
"""
import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHEETLIB = ROOT / "tools/blender/sheetlib"
CARDS = ROOT / "addons/ami/checks/check_icon_cards.txt"
ICONS_MD = ROOT / "addons/ami/docs/objects/icons.md"
AMI_README = ROOT / "addons/ami/README.md"
AMI_SRC = ROOT / "addons/ami/src"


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


def name_rows(md):
    """「| もの | 名前 |」の表の行ごとの `…` の語"""
    lines = md.splitlines()
    start = next((i for i, x in enumerate(lines) if x == "| もの | 名前 |"), None)
    if start is None:
        raise ValueError("「| もの | 名前 |」の表が無い（表の見出しを変えたら、この検査も直す）")
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        rows.append([t.replace("\\|", "|") for t in re.findall(r"`([^`]+)`", line)])
    return rows


def name_patterns(rows):
    """表の語 -> 名前に当てる正規表現（読み方は先頭の説明）"""
    literals = {t for row in rows for t in row if re.fullmatch(r"(?:zz_)?ami_\w+", t)}
    bare = [[t for t in row if re.fullmatch(r"[a-z0-9]\w*", t) and not t.startswith("ami_")] for row in rows]
    words = {}  # <ほか> -> その語を使う行の値
    for row, values in zip(rows, bare):
        for name in {p for t in row for p in re.findall(r"<([^<>|]+)>", t)}:
            words.setdefault(name, set()).update(values)

    def any_of(values, where):
        if not values:
            raise ValueError(f"{where}: <…> に入る値が表に無い。同じ行に `値` を並べて書く")
        return "(?:%s)" % "|".join(sorted(map(re.escape, values), key=len, reverse=True))

    def regex(token, values):
        out = ""
        for part in re.split(r"(<[^<>]*>|\{[^{}]*\}|\[[^][]*\]|\*)", token):
            inner = part[1:-1]
            if part.startswith("<"):
                if inner == "版":
                    out += any_of({"single", "back", "center", "front", "twin", *values}, token)
                elif inner == "way の名前":
                    out += any_of(literals, token)
                elif set(inner.split("|")) <= {"線路", "道路"}:
                    kinds = tuple({"線路": "rail_", "道路": "road_"}[k] for k in inner.split("|"))
                    ways = {n[4:] for n in literals if n[4:].startswith(kinds)} | {v for v in values if v.startswith(kinds)}
                    out += any_of(ways, token)
                elif "|" in inner:
                    out += any_of(inner.split("|"), token)
                else:
                    out += any_of(set(values) or words.get(inner, set()), token)
            elif part.startswith("{"):
                out += any_of(inner.split(","), token)
            elif part.startswith("["):
                out += "(?:%s)?" % regex(inner, values)
            else:
                out += ".+" if part == "*" else re.escape(part)
        return out

    patterns = []
    for row, values in zip(rows, bare):
        full = [t for t in row if t.startswith(("ami_", "zz_ami_", "<way の名前>"))]  # zz_ami_ は名前順の最後に置く置物（ADR 0081）
        short, last = [], ""  # 省いて書いた名前は、直前の名前の前の方に付ける
        for t in row:
            if t in literals:
                last = t
            elif t.startswith(("_", "…")):
                parts = last.split("_")
                short += ["_".join(parts[:n]) + t.lstrip("…") for n in range(2, len(parts) + 1)]
        patterns += [regex(t, values) for t in full + short]
    return [re.compile(p) for p in patterns]


def unlisted_names(names, md):
    """names のうち、名前の表のどの型にも当たらない物"""
    patterns = name_patterns(name_rows(md))
    return sorted(n for n in names if not any(p.fullmatch(n) for p in patterns))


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

    def test_unlisted_names(self):
        md = ("| もの | 名前 |\n|---|---|\n| way | `ami_rail_a`・`ami_road_b` |\n| 版 | `<way の名前>_elev_<版>` |\n"
              "| 灯 | `ami_light_<版>[_road]` |\n| 踏切 | `ami_crossing_<線路\\|道路>_canal`（`road_walk`） |\n"
              "| 色 | `ami_bed_<色>`（`pink`） |\n| 網 | `ami_fishing_net`・`…_pots`・`_boat`・`ami_sign_a` |\n\n| 別 | `ami_other` |\n")
        listed = ["ami_rail_a", "ami_road_b_elev_back", "ami_light_front_road", "ami_crossing_rail_a_canal",
                  "ami_crossing_road_walk_canal", "ami_bed_pink", "ami_fishing_pots", "ami_fishing_boat"]
        missing = ["ami_bed_red", "ami_light_quay", "ami_other", "ami_rail_a_new", "ami_rail_c_elev_back", "ami_sign_pots"]
        self.assertEqual(unlisted_names(listed + missing, md), missing)
        with self.assertRaises(ValueError):
            unlisted_names([], "| もの | 名前 |\n|---|---|\n| 値が無い | `ami_bed_<色>` |\n")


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

    def test_object_names(self):
        names = {n for p in AMI_SRC.glob("*.dat") for n in re.findall(r"^name=(\S+)", p.read_text(encoding="utf-8"), re.M)}
        names = {n for n in names if not n.endswith("__ex_donor")}  # 分岐の追加画像の提供用（配らない）
        self.assertTrue(names, "addons/ami/src に dat が無い（置き場を変えたら、この検査も直す）")
        self.assertEqual(unlisted_names(names, AMI_README.read_text(encoding="utf-8")), [],
                         "dat にあるが、addons/ami/README.md の名前の表に無い物")


if __name__ == "__main__":
    unittest.main()
