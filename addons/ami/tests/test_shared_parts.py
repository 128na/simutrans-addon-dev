"""共有の部品の値を変えたのに、使うシートを描き直していないと落ちる（#1617）。Blender は使わない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_shared_parts.py"`。
"""
import ast
import contextlib
import glob
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ADDON = os.path.join(ROOT, "addons", "ami")
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import part_users  # noqa: E402
import render_done  # noqa: E402
import shared_parts  # noqa: E402

TOOLS = os.path.join(ROOT, "tools", "blender")


def read(path):
    with open(path, encoding="utf8") as f:
        return f.read()


def functions(path):
    return {n.name: ast.dump(n) for n in ast.walk(ast.parse(read(path))) if isinstance(n, ast.FunctionDef)}


class SharedParts(unittest.TestCase):
    def test_values_match_the_committed_list(self):
        listed = shared_parts.load_list(ADDON)
        self.assertEqual(set(listed), set(shared_parts.PARTS), "shared_parts.json の部品が shared_parts.py と違う")
        for part, entry in listed.items():
            with self.subTest(part):
                self.assertTrue(entry["users"], f"{part} の使うシートが空")
                self.assertEqual(entry["digest"], shared_parts.digest(part),
                                 f"{part} の値を変えた。次を描き直して part_users.py --update を流す: {' '.join(entry['users'])}")

    def test_every_listed_user_has_a_sheet(self):
        for part, entry in shared_parts.load_list(ADDON).items():
            for user in entry["users"]:
                self.assertTrue(os.path.isfile(os.path.join(ADDON, "src", user + ".png")), f"{part}: {user} のシートが無い")

    def test_update_stops_until_every_user_is_redrawn(self):
        old = {p: {"digest": shared_parts.digest(p), "users": ["a", "b"]} for p in shared_parts.PARTS}
        old["roof"]["digest"] = "changed"
        now = shared_parts.digest("roof")
        _, errors = part_users.update(old, {"a"}, {"roof": {"a": now}})
        self.assertEqual(len(errors), 1)
        self.assertIn("b", errors[0])
        out, errors = part_users.update(old, {"a", "b"}, {"roof": {"a": now, "b": now}})
        self.assertEqual(errors, [])
        self.assertEqual(out["roof"], {"digest": now, "users": ["a", "b"]})

    def test_update_adds_and_removes_users(self):
        now = shared_parts.digest("roof")
        old = {p: {"digest": shared_parts.digest(p), "users": ["a"]} for p in shared_parts.PARTS}
        out, errors = part_users.update(old, {"a", "c"}, {"roof": {"c": now}})
        self.assertEqual(errors, [])
        self.assertEqual(out["roof"]["users"], ["c"])

    def test_note_writes_the_part_and_warns_about_unlisted_sheet(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, shared_parts.LIST_NAME), "w", encoding="utf8") as f:
                f.write('{"deck_track": {"users": ["other"]}}')
            before, cwd, out = os.environ.get("SHEET_FILE_LOG"), os.getcwd(), io.StringIO()
            os.environ["SHEET_FILE_LOG"] = os.path.join(d, "x.files")
            try:
                os.chdir(d)
                with contextlib.redirect_stdout(out):
                    shared_parts.begin("x")
                    shared_parts.note("turntable_sleeper")
                self.assertEqual(part_users.read_logs(d), (set(), {}), "成功の印が無い控えは数えない")
                open(os.path.join(d, "x.json"), "w").close()
                drawn, used = part_users.read_logs(d)
            finally:
                os.chdir(cwd)
                shared_parts.begin("x", partial=True)
                if before is None:
                    del os.environ["SHEET_FILE_LOG"]
                else:
                    os.environ["SHEET_FILE_LOG"] = before
        self.assertEqual(drawn, {"x"})
        self.assertEqual(used, {"deck_track": {"x": shared_parts.digest("deck_track")}})
        self.assertIn("一覧に無い", out.getvalue())

    def test_update_asks_for_unlisted_user_and_drops_deleted_sheet(self):
        old = {p: {"digest": "changed", "users": ["a", "gone"]} for p in shared_parts.PARTS}
        now = {p: {"a": shared_parts.digest(p), "c": "old"} for p in shared_parts.PARTS}
        _, errors = part_users.update(old, {"a"}, now, lambda t: t != "gone")
        self.assertTrue(errors and all(e.endswith(" c") for e in errors), errors)

    def test_hooks_are_connected(self):
        core = functions(os.path.join(TOOLS, "sheetlib", "core.py"))
        for name in ("material", "noisy_material", "tiled_concrete_material"):
            self.assertIn("attr='note'", core[name], f"core.{name} が shared_parts.note を呼んでいない")
        self.assertIn("attr='begin'", functions(os.path.join(TOOLS, "sheetlib", "sheetlib.py"))["run_targets"])
        with tempfile.TemporaryDirectory() as d:
            stale = os.path.join(d, "x.parts")
            open(stale, "w").close()
            render_done.clear(d, "x")
            self.assertFalse(os.path.exists(stale), "描き始めに前の回の .parts を消していない")

    def test_material_names_exist_in_the_sources(self):
        files = glob.glob(os.path.join(TOOLS, "sheetlib", "*.py")) + glob.glob(os.path.join(ADDON, "blender", "*.py"))
        texts = "".join(read(f) for f in files)
        for part, (_, names) in shared_parts.PARTS.items():
            for name in names:
                # 使う側が前置きを足すので、定義の文字列は前置きを除いた形（depot_・station_・対象ごとの名前）で探す
                tails = (name, name.removeprefix("depot_"), name.removeprefix("station_"))
                suffix = name.removeprefix("canal_crossing").removeprefix("turntable")
                self.assertTrue(any(f'"{x}"' in texts for x in tails) or f'"{suffix}"' in texts or f'+ "{suffix}"' in texts,
                                f"{part}: 材質の名前 {name} がソースに無い")


if __name__ == "__main__":
    unittest.main()
