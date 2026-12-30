"""ingame/catalog.py の reuse_ok（見本の返り値の合否。#1921）。ゲームは起動しない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import importlib.util
import json
import os
import unittest

# blender/catalog.py と同じ名前なので、別の名前で読む
_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ingame", "catalog.py")
_spec = importlib.util.spec_from_file_location("ingame_catalog", _path)
shelf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shelf)


def out(result):
    return json.dumps({"result": result}, separators=(",", ":"), ensure_ascii=False)


class ReuseOkTest(unittest.TestCase):
    def test_success(self):
        for result in ("ok\n[check] a", "[d] ami_rail 0 (1,2)\n[v] rail 0 (3,4) x\n", "start=[in depot]\n[v] ship\n"):
            with self.subTest(result=result):
                self.assertTrue(shelf.reuse_ok(out(result)))

    def test_no_tram_in_the_era_is_information(self):
        # 本体の年代に電化の要らない路面電車が無いと depot.nut がこの行を出す。車庫は建っている（#1778）
        self.assertTrue(shelf.reuse_ok(out("[d] ami_tram 0 (1,2)\nno vehicle tram\n")))
        for result in ("no vehicle road\n", "no vehicle tram\nno ship\n"):
            with self.subTest(result=result):
                self.assertFalse(shelf.reuse_ok(out(result)))

    def test_failure(self):
        # 理由だけの行（canal.nut・depot.nut の早い return と未建設）は、name=[…] の形でなくても失敗
        for result in ("no ami_canal_depot\n", "[v] a\nno ship\n", "no depot CarDepot\n", "no vehicle rail\n",
                       "G depot=[x]\n[v] ship\n", "check\nfoo\n", "desc=[missing] road\n", "[d] a missing\n",
                       "schedule_entry_x is broken: the game's script/ folder is not OTRP's\n"):
            with self.subTest(result=result):
                self.assertFalse(shelf.reuse_ok(out(result)))

    def test_script_error(self):
        self.assertFalse(shelf.reuse_ok('{"result":"ok","error":"boom"}'))


if __name__ == "__main__":
    unittest.main()
