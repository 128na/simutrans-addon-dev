"""tools/pick_sheet.py のテスト。Pillow が無い環境（md-links の CI）では飛ばす。"""
import base64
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

    def test_select(self):
        data = {"mode": "select", "candidates": [{"id": "1", "label": "a", "excluded": "理由"}]}
        d = payload(self.build(data)[0])
        self.assertEqual((d["mode"], d["items"][0]["excluded"]), ("select", "理由"))


if __name__ == "__main__":
    unittest.main()
