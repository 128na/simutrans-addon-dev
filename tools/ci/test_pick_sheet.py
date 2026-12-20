"""tools/pick_sheet.py のテスト。Pillow が無い環境では飛ばす（CI の md-links は入れる）。"""
import base64
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

if Image:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import pick_sheet


def payload(page):
    return json.loads(re.search(r"^const DATA = (.*);$", page, re.M).group(1))


@unittest.skipUnless(Image, "Pillow が無い")
class PickSheetTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        im = Image.new("RGB", (4, 2), (231, 255, 255))
        im.putpixel((2, 0), (10, 20, 30))
        im.save(self.root / "a.png")

    def data(self, **extra):
        aspect = {"id": "窓", "recommend": "1", "base": "a.png", "options": [{"id": "1", "images": "a.png"}]}
        return dict({"aspects": [aspect]}, **extra)

    def build(self, data, max_bytes=10 ** 7):
        return pick_sheet.build(data, self.root, max_bytes)

    def test_crop_key_color_and_dedupe(self):
        data = self.data(transparent="#e7ffff")
        data["aspects"][0]["base"] = {"path": "a.png", "crop": [2, 0, 2, 2]}
        data["aspects"][0]["options"][0]["images"] = {"path": "a.png", "crop": [2, 0, 2, 2]}
        d = payload(self.build(data)[0])
        self.assertEqual(len(d["images"]), 1)
        self.assertEqual((d["images"][0]["w"], d["images"][0]["h"]), (2, 2))
        png = base64.b64decode(d["images"][0]["src"].split(",", 1)[1])
        out = Image.open(io.BytesIO(png)).convert("RGBA")
        self.assertEqual(out.getpixel((0, 0)), (10, 20, 30, 255))
        self.assertEqual(out.getpixel((1, 1))[3], 0)
        self.assertEqual([o["id"] for o in d["items"][0]["options"]], ["0", "1"])

    def test_axes_keys(self):
        axes = [{"id": "season", "label": "気候", "values": [{"id": "t", "label": "温暖"}, {"id": "s", "label": "雪"}]}]
        d = payload(self.build(self.data(axes=axes))[0])
        self.assertEqual(sorted(d["items"][0]["options"][0]["images"]), ["s", "t"])
        data = self.data(axes=axes)
        data["aspects"][0]["base"] = {"snow": "a.png"}
        with self.assertRaises(pick_sheet.InputError):
            self.build(data)

    def test_bad_input(self):
        for bad in (
            {"id": "a,b"},
            {"id": "窓", "recommend": "9"},
            {"id": "窓", "options": [{"id": "0", "images": "a.png"}]},
            {"id": "窓", "base": "none.png"},
            {"id": "窓", "base": {"path": "a.png", "crop": [3, 0, 2, 2]}},
        ):
            data = self.data()
            data["aspects"][0].update(bad)
            with self.subTest(bad=bad), self.assertRaises(pick_sheet.InputError):
                self.build(data)

    def test_split(self):
        data = self.data()
        data["aspects"].append(dict(data["aspects"][0], id="屋根"))
        one = len(self.build(data)[0].encode("utf-8"))
        pages = self.build(data, one - 1)
        self.assertEqual([[i["id"] for i in payload(p)["items"]] for p in pages], [["窓"], ["屋根"]])
        with self.assertRaises(pick_sheet.InputError):
            self.build(data, 100)

    def test_script_end_in_text(self):
        page = self.build(self.data(notes="</script><b>"))[0]
        self.assertEqual(page.count("</script>"), 1)
        self.assertEqual(payload(page)["notes"], "</script><b>")

    def test_two_axes_and_scale(self):
        im = Image.new("RGB", (4, 2), (1, 1, 1))
        im.save(self.root / "b.png")
        axes = [{"id": "season", "label": "気候", "values": [{"id": "t", "label": "温暖"}, {"id": "s", "label": "雪", "scale": 2}]},
                {"id": "dir", "label": "向き", "values": [{"id": "ns", "label": "南北"}]}]
        data = self.data(axes=axes, scale=3)
        data["aspects"][0]["base"] = {"t/ns": {"path": "a.png", "crop": [0, 0, 3, 1]}, "s/ns": "b.png"}
        d = payload(self.build(data)[0])
        base = d["items"][0]["options"][0]["images"]
        self.assertNotEqual(base["t/ns"], base["s/ns"])
        self.assertEqual((d["images"][base["t/ns"]]["w"], d["images"][base["t/ns"]]["h"]), (3, 1))
        self.assertEqual((d["scale"], d["axes"][0]["values"][1]["scale"], d["items"][0]["recommend"]), (3, 2, "1"))

    def test_more_bad_input(self):
        axis = {"id": "a", "label": "A", "values": [{"id": "x", "label": "X"}]}
        aspect = self.data()["aspects"][0]
        for extra in (
            {"scale": 0},
            {"scale": 2.5},
            {"axes": [dict(axis, values=[])]},
            {"axes": [dict(axis, values=[{"id": "a/b", "label": "X"}])]},
            {"aspects": []},
            {"aspects": [aspect, aspect]},
            {"aspects": [dict(aspect, id="a b")]},
            {"aspects": [dict(aspect, id="a=b")]},
            {"aspects": [dict(aspect, options=[{"id": "0", "images": "a.png"}], recommend=None)]},
            {"aspects": [dict(aspect, base={"path": "a.png", "crop": [0, 1, 1, 2]})]},
        ):
            with self.subTest(extra=extra), self.assertRaises(pick_sheet.InputError):
                self.build(self.data(**extra))

    def test_main_split_and_exit_code(self):
        data = self.data()
        data["aspects"].append(dict(data["aspects"][0], id="屋根"))
        src = self.root / "in.json"
        src.write_text(json.dumps(data), encoding="utf-8-sig")
        one = len(self.build(data)[0].encode("utf-8"))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(pick_sheet.main([str(src), str(self.root / "o.html"), "--max-mb", str((one - 1) / 2 ** 20)]), 0)
            src.write_text("[]", encoding="utf-8")
            self.assertEqual(pick_sheet.main([str(src), str(self.root / "p.html")]), 2)
        self.assertEqual(sorted(p.name for p in self.root.glob("*.html")), ["o-1.html", "o-2.html"])

    def test_tree(self):
        tree = {"label": "線路", "children": [{"label": "道床", "note": "外した", "children": ["砕石"]}]}
        d = payload(self.build(self.data(tree=tree))[0])
        leaf = {"label": "砕石", "note": "", "children": []}
        self.assertEqual(d["tree"], [{"label": "線路", "note": "", "children": [
            {"label": "道床", "note": "外した", "children": [leaf]}]}])
        two = payload(self.build(self.data(tree=["砕石", "砕石"]))[0])["tree"]
        self.assertEqual(two, [leaf, leaf])
        self.assertEqual(payload(self.build(self.data())[0])["tree"], [])
        for bad in ("線路\n└─ 道床", [{"note": "x"}], {"label": "a", "children": "b"}, {"label": ""}, {"label": 5},
                    {"label": "a", "note": 1}, {"label": "a", "childs": ["b"]}):
            with self.subTest(bad=bad), self.assertRaises(pick_sheet.InputError):
                self.build(self.data(tree=bad))

    def test_select(self):
        data = {"mode": "select", "candidates": [{"id": "1", "label": "a", "excluded": "理由"}]}
        d = payload(self.build(data)[0])
        self.assertEqual((d["mode"], d["items"][0]["excluded"]), ("select", "理由"))


if __name__ == "__main__":
    unittest.main()
