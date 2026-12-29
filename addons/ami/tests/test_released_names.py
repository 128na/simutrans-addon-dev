"""配った名前の検査（checks/check_released_names.py。#1829・#1844）が、名前が消えると落ち、読み替えか「消してよい物」に足すと通ること。
同じ名前のまま寸法・向きの数・道の種類が変わると落ち、shape_changes.tsv に足すと通ること。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "checks"))
import check_released_names as C  # noqa: E402


def row(name, target="", reason="", obj="way", shape="-"):
    return [obj, name, "ami-v1.0", C.FORMAL, "", target, reason, shape]


NOW = {("way", "a"): "-", ("way", "b"): "-", ("building", "c"): "-"}


class Problems(unittest.TestCase):
    def test_present_names_pass(self):
        self.assertEqual(C.problems([row("a"), row("c", obj="building")], NOW, {}), [])

    def test_removed_name_fails(self):
        self.assertEqual(len(C.problems([row("a"), row("gone")], NOW, {})), 1)
        self.assertEqual(len(C.problems([row("a", obj="building")], NOW, {})), 1, "同じ名前でも種類が違えば消えた物")

    def test_compat_passes(self):
        self.assertEqual(C.problems([row("gone")], NOW, {"gone": "b"}), [])
        self.assertEqual(C.problems([row("gone", "b", "#1")], NOW, {"gone": "b"}), [])

    def test_compat_target_must_exist_with_the_same_kind(self):
        self.assertTrue(C.problems([row("gone")], NOW, {"gone": "nothing"}))
        self.assertTrue(C.problems([row("gone")], NOW, {"gone": "c"}), "way を建物には読み替えられない")
        self.assertTrue(C.problems([row("a")], NOW, {"new_name_not_released": "nothing"}))
        self.assertTrue(C.problems([row("gone", "a")], NOW, {"gone": "b"}), "一覧の替わる物が compat.tab と違う")

    def test_allowed_removal_needs_the_mark_and_a_number(self):
        self.assertEqual(C.problems([row("gone", C.NONE, "#674 外した")], NOW, {}), [])
        self.assertEqual(C.problems([row("gone", C.NONE, "ADR 0021")], NOW, {}), [])
        for target, reason in ((C.NONE, ""), (C.NONE, "外した"), ("", "#674"), ("b", "#674")):
            with self.subTest(target=target, reason=reason):
                self.assertTrue(C.problems([row("gone", target, reason)], NOW, {}))

    def test_list_format(self):
        line = "\t".join(row("a"))
        self.assertEqual(C.read_list(f"# 注記\n{line}\n"), [row("a")])
        for bad in ("way\ta\n", f"{line}\n{line}\n"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                C.read_list(bad)
        self.assertTrue(C.problems([], NOW, {}), "空の一覧は通さない")


def now(obj, **kv):
    return {(obj, "a"): C.shape(dict(kv, obj=obj))}


def changes(obj, before, after, compat=None, allowed=()):
    return C.shape_problems([row("a", obj=obj, shape=C.shape(dict(before, obj=obj)))], now(obj, **after), compat or {}, set(allowed))


class Shape(unittest.TestCase):
    # v1.0 → v1.2 の盛土（#1839）
    V10 = dict(waytype="tram_track", system_type="0")
    V12 = dict(waytype="monorail_track", system_type="1")

    def test_embankment_way_kind_change_fails(self):
        found, notes = changes("way", self.V10, self.V12)
        self.assertEqual(len(found), 2)
        self.assertEqual(notes, [])

    def test_dims_change_and_fewer_layouts_fail(self):
        for before, after in (("2,1,4", "1,1,4"), ("1,1,4", "1,1,2"), ("2,1", "2,1,1"), ("1", "2,2")):
            with self.subTest(before=before, after=after):
                self.assertTrue(changes("building", {"dims": before}, {"dims": after})[0])

    def test_same_shape_and_more_layouts_pass(self):
        for before, after in (("2,1", "2,1,2"), ("1,1,0", "1,1,1"), ("1,1,4", "1,1,8")):
            with self.subTest(before=before, after=after):
                self.assertEqual(changes("building", {"dims": before}, {"dims": after}), ([], []))
        self.assertEqual(changes("way", {"waytype": "road"}, {"waytype": "road", "system_type": "0"}), ([], []))

    def test_building_waytype_change_fails(self):
        self.assertTrue(changes("building", {"waytype": "track"}, {"waytype": "road"})[0])

    def test_every_way_kind_key_is_watched(self):
        for obj, key in (("way-object", "own_waytype"), ("crossing", "waytype[0]"), ("crossing", "waytype[1]")):
            with self.subTest(key=key):
                self.assertEqual(len(changes(obj, {key: "track"}, {key: "road"})[0]), 1)

    def test_speed_is_only_told(self):
        found, notes = changes("way", {"waytype": "road", "topspeed": "60"}, {"waytype": "road", "topspeed": "80"})
        self.assertEqual((found, len(notes)), ([], 1))

    def test_allowed_change_passes(self):
        allowed = [("way", "a", "waytype", "tram_track", "monorail_track"), ("way", "a", "system_type", "0", "1")]
        self.assertEqual(changes("way", self.V10, self.V12, allowed=allowed)[0], [])
        self.assertEqual(len(changes("way", self.V10, self.V12, allowed=allowed[:1])[0]), 1)
        for other in (("bridge", "a"), ("way", "b")):
            with self.subTest(other=other):
                wrong = [other + r[2:] for r in allowed]
                self.assertEqual(len(changes("way", self.V10, self.V12, allowed=wrong)[0]), 2, "ほかの物の許可は効かない")

    def test_renamed_object_is_compared_with_the_compat_target(self):
        rows = [row("old", shape="waytype=track")]
        self.assertTrue(C.shape_problems(rows, {("way", "b"): "waytype=road"}, {"old": "b"}, set())[0])

    def test_empty_shape_fails(self):
        self.assertTrue(C.shape_problems([row("a", shape="")], {("way", "a"): "-"}, {}, set())[0])

    def test_allowed_format(self):
        line = "way\ta\twaytype\troad\ttrack\t#1 わけ"
        self.assertEqual(C.read_allowed(f"# 注記\n{line}\n"), {("way", "a", "waytype", "road", "track")})
        for bad in ("way\ta\n", line.replace("#1 ", "")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                C.read_allowed(bad)


class Real(unittest.TestCase):
    def test_removing_one_current_name_fails(self):
        with open(C.LIST, encoding="utf-8") as f:
            rows = C.read_list(f.read())
        compat = C.landmark_names.compat_pairs()
        now = C.current_names()
        self.assertEqual(C.problems(rows, now, compat), [])
        key = next((r[0], r[1]) for r in rows if (r[0], r[1]) in now)
        self.assertTrue(C.problems(rows, set(now) - {key}, compat))
        self.assertEqual(C.shape_problems(rows, now, compat, C.load_allowed())[0], [])
        key = next((r[0], r[1]) for r in rows if (r[0], r[1]) in now and r[0] == "building")
        broken = dict(now, **{})
        broken[key] = broken[key].replace("dims=", "dims=9")
        self.assertEqual(len(C.shape_problems(rows, broken, compat, set())[0]), 1)


class Command(unittest.TestCase):
    """main() の終了コードと --update（git と gh は差し替える）"""

    def run_main(self, text, *args, current=NOW, tags=None, published=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "list.tsv")
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            tags = tags or {}

            def git(*a, data=None):
                return ("\n".join(tags) if a[0] == "tag" else str(list(tags).index(a[-1]))).encode()

            with mock.patch.object(C, "LIST", path), mock.patch.object(C.landmark_names, "compat_pairs", dict), mock.patch.object(C, "current_names", lambda: current), \
                    mock.patch.object(C, "git", git), mock.patch.object(C, "releases", lambda: published or {}), \
                    mock.patch.object(C, "tag_names", lambda t, folders=(): tags[t]), \
                    mock.patch.object(sys, "argv", ["x", *args]), contextlib.redirect_stdout(io.StringIO()):
                try:
                    C.main()
                except SystemExit as e:
                    code = e.code
            with open(path, encoding="utf-8") as f:
                return code, f.read()

    def test_exit_code(self):
        self.assertEqual(self.run_main("\t".join(row("a")) + "\n")[0], 0)
        self.assertEqual(self.run_main("\t".join(row("gone")) + "\n")[0], 1)

    def test_require_listed(self):
        text = "\t".join(row("a")) + "\n"
        self.assertEqual(self.run_main(text, "--require-listed", current={("way", "a"): "-"})[0], 0)
        self.assertEqual(self.run_main(text, "--require-listed")[0], 1)

    def test_update(self):
        a, b = ("way", "a"), ("way", "b")
        tags = {"ami-v1.0": {a: "waytype=road"}, "ami-256-alpha.1": {a: "-"}, "ami-v1.2": {a: "waytype=track", b: "-"}}
        code, text = self.run_main("# 注記\n", "--update", "--next", "v1.3", current={a: "waytype=track", b: "-", ("way", "new"): "-"},
                                   tags=tags, published={"ami-v1.0": False, "ami-v1.2": True})
        self.assertEqual(code, 0)
        self.assertEqual(text.split("\n"), [
            "# 注記",
            "\t".join(["way", "a", "ami-v1.0", C.FORMAL, "", "", "", "waytype=track"]),
            "\t".join(["way", "b", "ami-v1.2", C.PRE, "", "", "", "-"]),
            "\t".join(["way", "new", "ami-v1.3", C.PRE, "", "", "", "-"]), ""])

    def test_update_stops(self):
        tags = {"ami-v1.0": {("way", "a"): "-"}}
        for args, published in ((("--update",), {"ami-v9.9": False}), (("--update", "--next", "v1.0"), {}),
                                (("--update", "--next", "1.3"), {})):
            with self.subTest(args=args, published=published):
                code, text = self.run_main("# 注記\n", *args, tags=tags, published=published)
                self.assertTrue(code)
                self.assertEqual(text, "# 注記\n")


    def test_update_next_stops_on_an_unlisted_shape_change(self):
        text = "\t".join(row("a", shape="waytype=road")) + "\n"
        code, after = self.run_main(text, "--update", "--next", "v1.3", current={("way", "a"): "waytype=track"},
                                    tags={"ami-v1.0": {("way", "a"): "waytype=road"}})
        self.assertTrue(code)
        self.assertEqual(after, text)


class Merge(unittest.TestCase):
    def test_columns_from_versions_and_hand_columns_stay(self):
        versions = [("ami-beta.1", {("way", "a"): "old", ("way", "b"): "b1"}), ("ami-v1.0", {("way", "a"): "new"}), ("ami-v1.2", {})]
        kept = ["way", "later", "ami-v1.3", C.PRE, "", "", "", "-"]
        rows = C.merge(versions, {"ami-v1.0"}, [["way", "b", "?", "?", "?", C.NONE, "#1", "?"], kept])
        self.assertEqual(rows, [
            ["way", "a", "ami-beta.1", C.FORMAL, "ami-v1.2", "", "", "new"],
            ["way", "b", "ami-beta.1", C.PRE, "ami-v1.0", C.NONE, "#1", "b1"],
            kept,
        ])


if __name__ == "__main__":
    unittest.main()
