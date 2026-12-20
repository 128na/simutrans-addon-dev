"""追跡しているファイルが index に CRLF・混在で入っていないことの検査（#948）。

直下の .gitattributes の text=auto は、index に CRLF で入ってしまったファイルを直さない（add し直しても残る）ので、ここで止める。
直すときは git add --renormalize -- <ファイル>。

    python -X utf8 -m unittest discover -s tools/ci -p "test_*.py"
"""

import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class LineEndingTest(unittest.TestCase):
    def test_index_has_no_crlf(self):
        out = subprocess.run(["git", "ls-files", "--eol", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        rows = [r for r in out.decode("utf-8", "surrogateescape").split("\0") if r]
        self.assertTrue(rows)
        bad = [r.split("\t", 1)[1] for r in rows if r.split()[0] in ("i/crlf", "i/mixed")]
        self.assertEqual(bad, [], "CRLF・混在で入っている。git add --renormalize -- <ファイル> で直す")


if __name__ == "__main__":
    unittest.main()
