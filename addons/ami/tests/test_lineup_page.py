"""一覧のページ（pack/lineup_page.py。#1601）の確かめ。小さい dat と絵を一時のフォルダに作って流す。本物の dat の全部は check.sh の lineup_page.py --check が見る。"""
import os
import re
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))
import build  # noqa: E402
import lineup_page as page  # noqa: E402

RAIL = "obj=way\nname=ami_rail_t\nwaytype=track\ntopspeed=100\ncost=12300\nmaintenance=150\nintro_year=1900\nretire_year=2999\nicon=> s.0.1\n"
ROCK = ("obj=building\nname=ami_rock_t\ntype=cur\ndims=2,1,4\ncost=1000\nintro_year=1950\nretire_year=2010\n"
        "backimage[0][0][0][0][0][0]=s.1.0,-64,-32\nfrontimage[0][0][0][0][0][0]=-\nbackimage[0][0][1][0][0][0]=s.1.1,-64,-32\n")
# 建物の手前の絵、踏切の手前の絵と 2 つ目の waytype、車両の向きを確かめる物（絵は s.png の 2 行目より下の色の印）
HUT = ("obj=building\nname=ami_rock_front\ntype=cur\ndims=1,1,1\ncost=200\nintro_year=1960\n"
       "backimage[0][0][0][0][0][0]=s.2.0,0,0\nfrontimage[0][0][0][0][0][0]=s.2.1,0,0\n")
CROSS = ("obj=crossing\nname=ami_crossing_t\nwaytype[0]=road\nwaytype[1]=track\nspeed[0]=40\nspeed[1]=130\nintro_year=1920\n"
         "openimage[ns][0]=s.2.0\nfront_openimage[ns][0]=s.2.1\n")
CAR = ("obj=vehicle\nname=ami_ropeway_t\nwaytype=monorail_track\nspeed=20\ncost=500\nintro_year=1970\n"
       "emptyimage[s]=s.2.0\nemptyimage[w]=s.2.2\nemptyimage[e]=s.2.1\n")
COMPOSED = {"ami_rock_front": "小屋（AMI）", "ami_crossing_t": "踏切（AMI）", "ami_ropeway_t": "ゴンドラ（AMI）"}
RED, GREEN, BLUE = (200, 0, 0, 255), (0, 200, 0, 255), (0, 0, 200, 255)
JA = {"ami_rail_t": "線路Ｔ（AMI。<急>な坂に）", "ami_rock_t": "岩\\n\\n（AMI）"}
EN = {"ami_rail_t": "Track T (AMI, for hills)", "ami_rock_t": "Rock\\n\\n(AMI)"}


class LineupPage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src, self.out = os.path.join(tmp.name, "src"), os.path.join(tmp.name, "out")
        os.mkdir(self.src)
        art = np.full((768, 768, 3), page.zoom_preview.CLEAR, np.uint8)
        art[0:32, 256:288] = (100, 50, 25)
        art[0, 256] = (0xFF, 0x01, 0x7F)  # 紫の光
        art[1, 256] = page.zoom_preview.CLEAR
        art[256:266, 0:10] = (200, 0, 0)
        art[256:266, 256:266] = (0, 200, 0)
        art[512:522, 0:10] = RED[:3]
        art[522:532, 256:266] = GREEN[:3]
        art[532:542, 512:522] = BLUE[:3]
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

    def cells(self, name):
        """ページの 1 行の {欄の名前: 見える文}"""
        row = next(line for line in self.html().splitlines() if line.startswith(f'<tr id="{name}"'))
        return {label: re.sub("<[^>]*>", "", text) for label, text in re.findall(r'<td data-l="([^"]*)"[^>]*>(.*?)</td>', row)}

    def composed(self):
        for name, text in (("ami_rock_front", HUT), ("ami_crossing_t", CROSS), ("ami_ropeway_t", CAR)):
            self.put(name, text)
        return {i.name: i for i in self.build({**JA, **COMPOSED}, {**EN, **{n: "X (AMI)" for n in COMPOSED}})}

    def pixels(self, name):
        with Image.open(os.path.join(self.out, "img", name + ".png")) as im:
            return {c for _, c in im.getcolors() if c[3]}

    def test_each_column_shows_its_own_value(self):
        self.composed()
        self.assertEqual(self.cells("ami_rail_t"), {"種類": "線路", "メニュー": "鉄道", "waytype": "線路", "登場": "1900 年", "引退": "なし",
                                                     "購入費": "123 cr", "維持費": "1.50 cr/月", "最高速度": "100 km/h", "pak": "ami_rail.pak"})
        self.assertEqual(self.cells("ami_rock_t")["引退"], "2010 年")
        cross = self.cells("ami_crossing_t")
        self.assertEqual((cross["waytype"], cross["最高速度"], cross["登場"]), ("道路×線路", "40/130 km/h", "1920 年"))

    def test_headers_line_up_with_the_cells(self):
        self.build()
        heads = re.findall(r"<th(?: [^>]*)?>(.*?)</th>", self.html())
        row = next(line for line in self.html().splitlines() if line.startswith('<tr id="ami_rail_t"'))
        self.assertEqual(heads, ["絵", "名前"] + re.findall(r'<td data-l="([^"]*)"', row))

    def test_composed_pictures_keep_every_part(self):
        self.composed()
        self.assertEqual(self.pixels("ami_rock_front"), {RED, GREEN})  # 建物の手前
        self.assertEqual(self.pixels("ami_crossing_t"), {RED, GREEN})  # 踏切の手前
        self.assertEqual(self.pixels("ami_ropeway_t"), {BLUE})  # 車両は西向き

    def test_menu_and_public_mark(self):
        items = self.composed()
        self.assertEqual({n: (i.menu, i.public) for n, i in items.items()}, {
            "ami_rail_t": ("鉄道", False),
            "ami_rock_t": ("地図の編集ツールの「ランドマーク建設ツール」", True),
            "ami_rock_front": ("地図の編集ツールの「ランドマーク建設ツール」", True),
            "ami_crossing_t": ("なし（2 つの道を交差させると付く）", False),
            "ami_ropeway_t": ("モノレールの車庫で買う", False)})
        self.assertIn(page.PUBLIC, self.cells("ami_rock_t")["メニュー"])
        self.assertNotIn(page.PUBLIC, self.cells("ami_rail_t")["メニュー"])

    def test_menu_follows_the_dat(self):
        for o, want in (
            ({"obj": "way", "waytype": "tram_track", "icon": "x"}, "路面軌道"),
            ({"obj": "way-object", "waytype": "tram_track", "icon": "x"}, "鉄道（重ねる道具）"),
            ({"obj": "way", "waytype": "track", "system_type": "64", "icon": "x"}, "なし（トンネルの中に敷かれる）"),
            ({"obj": "way", "waytype": "water"}, "なし"),
            ({"obj": "building", "type": "harbour", "icon": "x"}, "船（停留所の道具）"),
            ({"obj": "building", "type": "depot", "waytype": "road", "icon": "x"}, "道路（車庫の道具）"),
            ({"obj": "roadsign", "waytype": "water", "is_signal": "1", "icon": "x"}, "船（信号の道具）"),
            ({"obj": "bridge", "waytype": "power", "icon": "x"}, "特別建築物（橋）"),
            ({"obj": "tunnel", "waytype": "road", "icon": "x"}, "道路（トンネル）"),
            ({"obj": "building", "type": "stop", "waytype": "track", "icon": "x"}, "鉄道（駅・停留所の道具）"),
            ({"obj": "roadsign", "waytype": "road", "icon": "x"}, "道路（標識の道具）"),
            ({"obj": "roadsign", "waytype": "tram_track", "icon": "x"}, "鉄道（標識の道具）"),
        ):
            with self.subTest(want):
                self.assertEqual(page.menu({"name": "ami_x", **o})[0], want)
        with self.assertRaisesRegex(ValueError, "メニューに無い組み合わせ"):
            page.menu({"name": "ami_x", "obj": "bridge", "waytype": "tram_track", "icon": "x"})
        with self.assertRaisesRegex(ValueError, "メニューが決まらない"):
            page.menu({"name": "ami_x", "obj": "building", "type": "res", "waytype": "road", "icon": "x"})

    def test_search_ignores_spellings_of_suspension_bridge(self):
        for spelling in ("つり橋", "吊橋", "吊り橋"):
            self.assertEqual(page.norm(spelling), "吊り橋")
        self.build({**JA, "ami_rail_t": "つり橋の線路（AMI）"})
        self.assertRegex(self.html(), r'data-s="吊り橋の線路')
        self.assertIn("norm=s=>SPELLINGS.reduce(", self.html())  # 打った語の側もそろえる
        self.assertIn('const SPELLINGS=[["つり橋", "吊り橋"], ["吊橋", "吊り橋"]];', self.html())

    def test_output_folder_keeps_files_it_did_not_make(self):
        img = os.path.join(self.out, "img")
        os.makedirs(img)
        mine = os.path.join(img, "photo.png")
        with open(mine, "wb") as f:
            f.write(b"x")
        self.put("ami_rail_new", RAIL.replace("ami_rail_t", "ami_rail_new"))
        self.build({**JA, "ami_rail_new": "新しい線路（AMI）"}, {**EN, "ami_rail_new": "New track (AMI)"})
        os.remove(os.path.join(self.src, "ami_rail_new.dat"))
        with open(os.path.join(self.out, page.MADE), "a", encoding="utf8") as f:
            f.write("../../src/s.png\n")  # img/ から見た s.png
        self.build()
        self.assertEqual(sorted(os.listdir(img)), ["ami_rail_t.png", "ami_rock_t.png", "photo.png"])
        self.assertTrue(os.path.isfile(os.path.join(self.src, "s.png")))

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

    def rows(self):
        return {m[1]: (m[2].split(), m[0]) for m in re.finditer(r'<tr id="([^"]*)"[^>]* data-p="([^"]*)".*', self.html())}

    def test_pak_filter_follows_build_rules(self):
        self.composed()
        for name in ("ami_rail_t_old", "ami_ropeway_t"):
            self.put(name, RAIL.replace("ami_rail_t", name))
        extra = {"ami_rail_t_old": "旧の線路（AMI）"}
        self.build({**JA, **COMPOSED, **extra}, {**EN, **{n: "X (AMI)" for n in (*COMPOSED, *extra)}})
        rows = self.rows()
        self.assertEqual({n: rows[n][0] for n in ("ami_rail_t", "ami_rock_t", "ami_rail_t_old", "ami_ropeway_t")}, {
            "ami_rail_t": ["ami_rail.pak"], "ami_rock_t": ["ami_scenery.pak"],
            "ami_rail_t_old": ["ami_rail_old.pak"], "ami_ropeway_t": ["ami_ropeway.pak"]})
        for name, (paks, row) in rows.items():
            self.assertEqual(page.APART in row, paks == ["ami_rail_old.pak"], name)
        text = self.html()
        options = dict(re.findall(r'<option value="(ami[^"]*\.pak)">([^<]*)</option>', text))
        self.assertNotIn("ami.pak", options)  # 配布の zip に無い
        self.assertNotIn("ami.pak", text)
        self.assertEqual(options["ami_rail.pak"], "ami_rail.pak：線路（1）")
        self.assertEqual(options["ami_ropeway.pak"], "ami_ropeway.pak：ロープウェイ（1）")
        self.assertNotIn("ami_road.pak", options)  # 物の無い pak は出さない

    def test_pak_select_is_wired_into_the_filter(self):
        self.build()
        text = self.html()
        self.assertIn('<select name="pak"', text)
        self.assertIn("const keys=['q','group','kind','way','pak'];", text)  # URL の ?pak= に残す
        self.assertIn("p=f.pak.value", text)
        self.assertIn("if(f[x].selectedIndex<0)f[x].value='';", text)  # ?pak=ami.pak は絞り込み無し
        self.assertIn("(!p||d.p===p)", text)  # ほかの絞り込みと重ねる

    def test_every_dat_is_in_exactly_one_kind_pak(self):
        labels = page.pak_labels()
        self.assertEqual({p for p in page.KINDS if p not in labels}, set())
        names = [f[:-4] for f in os.listdir(page.lineup.SRC) if f.endswith(".dat") and f != page.DONOR_DAT]
        self.assertTrue(names)
        for name in names:
            unreleased = any(build.belongs(p, name) for p in build.UNRELEASED)  # 配らない pak の物は一覧に出さないが、pak には入る（#1702）
            paks = [p for p in (build.KINDS if unreleased else page.KINDS) if p != "ami.pak" and build.belongs(p, name)]
            self.assertEqual(len(paks), 1, f"{name}: {paks}")

    def test_pak_without_a_label_fails(self):
        readme = os.path.join(self.src, "readme.txt")
        with open(readme, "w", encoding="utf8") as f:
            f.write("  ami_scenery.pak  景観：盛土\n")
        with self.assertRaisesRegex(ValueError, "ami_rail.pak: release/readme.txt"):
            page.build(self.out, self.src, self.tab("ja", JA), self.tab("en", EN), readme)

    def test_objects_that_reach_no_pak_fail(self):
        self.put("ami_unknown", RAIL.replace("ami_rail_t", "ami_unknown"))
        self.fails("ami_unknown: dat にあるが、一覧に出ない")

    def test_bad_pictures_and_kinds_fail(self):
        for old, new, want in (("s.0.1", "s.0.0", "全部透明"), ("s.0.1", "s.9.0", "シートの外"), ("s.0.1", "none.0.0", "none.png"),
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
