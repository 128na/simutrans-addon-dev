"""一覧のページ（pack/lineup_page.py。#1601）の確かめ。小さい dat と絵を一時のフォルダに作って流す。本物の dat の全部は check.sh の lineup_page.py --check が見る。"""
import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))
import lineup_page as page  # noqa: E402

RAIL = "obj=way\nname=ami_rail_t\nwaytype=track\ntopspeed=100\ncost=12300\nmaintenance=150\nintro_year=1900\nretire_year=2999\nicon=> s.0.1\n"
ROCK = ("obj=building\nname=ami_rock_t\ntype=cur\ndims=2,1,4\ncost=1000\nintro_year=1950\nretire_year=2010\n"
        "backimage[0][0][0][0][0][0]=s.1.0,-64,-32\nfrontimage[0][0][0][0][0][0]=-\nbackimage[0][0][1][0][0][0]=s.1.1,-64,-32\n")
JA = {"ami_rail_t": "線路Ｔ（AMI。<急>な坂に）", "ami_rock_t": "岩\\n\\n（AMI）"}
EN = {"ami_rail_t": "Track T (AMI, for hills)", "ami_rock_t": "Rock\\n\\n(AMI)"}


class LineupPage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src, self.out = os.path.join(tmp.name, "src"), os.path.join(tmp.name, "out")
        os.mkdir(self.src)
        art = np.full((512, 512, 3), page.zoom_preview.CLEAR, np.uint8)
        art[0:32, 256:288] = (100, 50, 25)
        art[0, 256] = (0xFF, 0x01, 0x7F)  # 紫の光
        art[1, 256] = page.zoom_preview.CLEAR
        art[256:266, 0:10] = (200, 0, 0)
        art[256:266, 256:266] = (0, 200, 0)
        Image.fromarray(art).save(os.path.join(self.src, "s.png"))
        self.put("ami_rail_t", RAIL)
        self.put("ami_rock_t", ROCK)
        self.put("ex_donors", "obj=way\nname=ami_rail_t__ex_donor\n---\nobj=way\nname=ami_rail_u__ex_donor\n")

    def put(self, name, text):
        with open(os.path.join(self.src, name + ".dat"), "w", encoding="utf8") as f:
            f.write(text)

    def tab(self, name, rows):
        path = os.path.join(self.src, name + ".tab")
        with open(path, "w", encoding="utf8") as f:
            f.write("§# 注\n" + "".join(f"{k}\n{v}\n" for k, v in rows.items()))
        return path

    def build(self, ja=JA, en=EN):
        return page.build(self.out, self.src, self.tab("ja", ja), self.tab("en", en))

    def html(self):
        with open(os.path.join(self.out, "index.html"), encoding="utf8") as f:
            return f.read()

    def test_values_come_from_dat_and_tab(self):
        rail, rock = self.build()
        self.assertEqual((rail.ja, rail.desc, rail.en, rail.desc_en), ("線路Ｔ", "<急>な坂に", "Track T", "for hills"))
        self.assertEqual((rail.kind, rail.ways, rail.speed, rail.cost, rail.upkeep, rail.intro, rail.retire, rail.pak),
                         ("線路", ("線路",), "100", "123", "1.50", "1900", "2999", "ami_rail.pak"))
        self.assertEqual((rock.ja, rock.en, rock.desc, rock.ways, rock.retire), ("岩", "Rock", "", (), "2010"))
        text = self.html()
        self.assertIn("&lt;急&gt;な坂に", text)
        self.assertNotIn("<急>", text)
        self.assertNotIn("ex_donor", text)
        self.assertNotRegex(text, r'(src|href)="(https?:)?//')  # 外の部品を使わない

    def test_icon_colours(self):
        self.build()
        with Image.open(os.path.join(self.out, "img", "ami_rail_t.png")) as im:
            self.assertEqual((im.size, im.mode), ((32, 32), "RGBA"))
            self.assertEqual(im.getpixel((5, 5)), (96, 48, 24, 255))  # 各色 5 ビットに落ちる
            self.assertEqual(im.getpixel((0, 1))[3], 0)  # 透明の色
            self.assertEqual(im.getpixel((0, 0)), (0xE0, 0, 0xE0, 255))  # 紫の光は E100E1 に見える

    def test_building_without_icon_is_composed_from_its_tiles(self):
        rock = self.build()[1]
        self.assertFalse(rock.icon)
        with Image.open(os.path.join(self.out, "img", "ami_rock_t.png")) as im:
            self.assertEqual(im.size, (74, 42))  # x の隣のタイルは右へ 64、下へ 32
            self.assertEqual((im.getpixel((0, 0)), im.getpixel((73, 41))), ((200, 0, 0, 255), (0, 200, 0, 255)))

    def test_new_dat_appears_and_removed_dat_leaves_no_picture(self):
        self.put("ami_rail_new", RAIL.replace("ami_rail_t", "ami_rail_new"))
        self.build({**JA, "ami_rail_new": "新しい線路（AMI）"}, {**EN, "ami_rail_new": "New track (AMI)"})
        self.assertIn('<tr id="ami_rail_new"', self.html())
        os.remove(os.path.join(self.src, "ami_rail_new.dat"))
        self.build()
        self.assertEqual(sorted(os.listdir(os.path.join(self.out, "img"))), ["ami_rail_t.png", "ami_rock_t.png"])

    def fails(self, pattern, **tabs):
        with self.assertRaisesRegex(ValueError, pattern):
            self.build(**tabs)

    def test_missing_names_fail(self):
        self.fails("ami_rock_t: .*ja_ami.tab", ja={"ami_rail_t": "線路（AMI）"})
        self.fails("ami_rail_t: .*en_ami.tab", en={**EN, "ami_rail_t": "(AMI)"})

    def test_objects_that_reach_no_pak_fail(self):
        self.put("ami_unknown", RAIL.replace("ami_rail_t", "ami_unknown"))
        self.fails("ami_unknown: dat にあるが、一覧に出ない")

    def test_bad_pictures_and_kinds_fail(self):
        for old, new, want in (("s.0.1", "s.0.0", "全部透明"), ("s.0.1", "s.2.0", "シートの外"), ("s.0.1", "none.0.0", "none.png"),
                               ("icon=> s.0.1\n", "", "代わりの絵の決め方も無い"), ("waytype=track", "waytype=space", "知らない waytype"), ("obj=way", "obj=tree", "知らない obj")):
            with self.subTest(want):
                self.put("ami_rail_t", RAIL.replace(old, new))
                self.fails("ami_rail_t: .*" + want)

    def test_verify_finds_missing_duplicate_and_lost_picture(self):
        self.build()
        text = self.html()
        row = next(line for line in text.splitlines() if line.startswith('<tr id="ami_rail_t"'))
        os.remove(os.path.join(self.out, "img", "ami_rail_t.png"))
        for changed, want in ((text.replace(row, ""), "一覧に出ない"), (text.replace(row, row + "\n" + row), "一覧に 2 回出る"), (text, "絵のファイルが無い")):
            with open(os.path.join(self.out, "index.html"), "w", encoding="utf8") as f:
                f.write(changed)
            self.assertTrue(any(want in e for e in page.verify(self.src, self.out)), want)


if __name__ == "__main__":
    unittest.main()
