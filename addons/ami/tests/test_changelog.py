"""pack/changelog.py（公開していない版の変更の行をまとめる。#1406）の確かめ。"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pack"))
import changelog  # noqa: E402

GUIDE = """# 敷き方

## 変更履歴

日付の説明。

- v1.13（2026-01-02）
  - 古い行

## 次の節
"""


class ChangelogTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.changes = Path(tmp.name) / "changes"
        self.changes.mkdir()
        self.guide = Path(tmp.name) / "guide.md"
        self.guide.write_bytes(GUIDE.encode("utf-8"))

    def put(self, name, text):
        (self.changes / name).write_bytes(text.encode("utf-8"))

    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            changelog.main(list(args), str(self.changes), str(self.guide))

    def text(self):
        return self.guide.read_bytes().decode("utf-8")

    def test_collect_new_section_then_append(self):
        self.put("v1.14-2.md", "- 二（[建て方](../docs/player-guide.md#盛土)）\n  - 内訳\n")
        self.put("v1.14-1.md", "- 一\r\n")
        self.put("v1.15-3.md", "- 次の版\n")
        self.run_main("--version", "v1.14", "--date", "2026-02-03")
        self.assertIn("日付の説明。\n\n- v1.14（2026-02-03）\n  - 一\n  - 二（[建て方](#盛土)）\n    - 内訳\n- v1.13（", self.text())
        self.assertEqual([p.name for p in self.changes.iterdir()], ["v1.15-3.md"])
        self.put("v1.14-4.md", "- 後から\n")
        self.run_main("--version", "v1.14")
        self.assertIn("    - 内訳\n  - 後から\n- v1.13（2026-01-02）\n  - 古い行\n\n## 次の節\n", self.text())
        self.assertEqual(self.text().count("- v1.14（2026-02-03）"), 1)
        self.assertNotIn("\r", self.text())

    def test_order_of_sections(self):
        """後の版を先にまとめても、新しい版が上に並ぶ（v1.9 と v1.13 は数で比べる）"""
        self.put("v1.9-1.md", "- 九\n")
        self.run_main("--version", "v1.9", "--date", "2026-02-03")
        self.assertIn("  - 古い行\n\n- v1.9（2026-02-03）\n  - 九\n## 次の節", self.text())

    def test_check(self):
        self.run_main("--version", "v1.14", "--check")
        self.put("v1.15-1.md", "- 次の版\n")
        self.run_main("--version", "v1.14", "--check")
        for version in ("v1.15", "v1.15.1", "v1.16"):  # 同じ版と、前の版の残り
            with self.assertRaises(SystemExit) as e:
                self.run_main("--version", version, "--check")
            self.assertIn("v1.15-1.md", str(e.exception.code))
        self.assertEqual(self.text(), GUIDE)

    def test_bad_file_stops_both(self):
        for name, text in (("1406.md", "- 版が無い\n"), ("v1.14-1.md", ""), ("v1.14-1.md", "印の無い行\n"), ("v1.14-1.md", "  - 字下げで始まる\n")):
            with self.subTest(name=name, text=text):
                self.put(name, text)
                for args in (("--check",), ()):
                    with self.assertRaises(SystemExit) as e:
                        self.run_main("--version", "v1.14", *args)
                    self.assertIn(name, str(e.exception.code))
                self.assertTrue((self.changes / name).exists())
                (self.changes / name).unlink()
        self.assertEqual(self.text(), GUIDE)

    def test_nothing_to_collect(self):
        with self.assertRaises(SystemExit):
            self.run_main("--version", "v1.14")
        self.assertEqual(self.text(), GUIDE)

    def test_repository_files(self):
        """置いてあるファイルの形（名前と中身）と、敷き方の頁の見出し"""
        changelog.fragments(changelog.CHANGES)
        with open(changelog.GUIDE, encoding="utf-8") as f:
            self.assertIn(changelog.HEADING, f.read().split("\n"))


if __name__ == "__main__":
    unittest.main()
