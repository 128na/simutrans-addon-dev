"""AMI の名前の導き方（blender/catalog.py）と、dat の名前の一意性・値（blender/ami_dat.py）を守る（#628）。Blender は使わない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
名前の期待値は f 文字列で組み直さず、そのままの文字で書く（組み直すと、導き方を間違えても落ちない）。
dat は src/ に書かず、ami_dat.write_all() の出力を受け取って読む。
"""
import collections
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))  # ingame/catalog.py ではなく、こちらの catalog を読む
import ami_dat  # noqa: E402
import landmark_names  # noqa: E402
import catalog  # noqa: E402

VARIANTS = ("single", "back", "center", "front")
# 壁の単独の名前（基盤の版を描くと一緒に書かれ、render.py の描く対象ではない）
WALL_SINGLES = {"ami_wall_rail_single", "ami_wall_rail_back", "ami_wall_rail_center", "ami_wall_rail_front",
                "ami_wall_rail_old_single", "ami_wall_rail_old_back", "ami_wall_rail_old_center", "ami_wall_rail_old_front"}
OBJS = {"way", "way-object", "bridge", "tunnel", "crossing", "building", "roadsign", "vehicle", "ground_obj"}
WAYTYPES = {"road", "track", "tram_track", "monorail_track", "maglev_track", "narrowgauge_track", "water", "air", "power"}
# obj ごとに、無いと値の検査が素通りするキー（building・roadsign は cost だけ。roadsign の cost は cr 単位）
REQUIRED = {
    "way": ("waytype", "cost", "maintenance", "topspeed", "system_type", "intro_year"),
    "way-object": ("waytype", "own_waytype", "cost", "maintenance", "topspeed", "intro_year"),
    "bridge": ("waytype", "cost", "maintenance", "topspeed", "intro_year"),
    "tunnel": ("waytype", "cost", "maintenance", "topspeed", "intro_year", "way"),
    "crossing": ("waytype[0]", "waytype[1]", "speed[0]", "speed[1]", "intro_year"),
    "building": ("type", "cost", "intro_year"),
    "roadsign": ("waytype", "cost", "intro_year"),
    "vehicle": ("waytype", "cost", "speed", "intro_year"),
    "ground_obj": ("climates", "cost", "distributionweight"),
}


class AntislipDatTest(unittest.TestCase):
    def test_only_two_level_slopes_have_pictures(self):
        """滑り止め舗装（#2105）: 絵は 2 段の坂の 4 向き（夏と雪）だけで、ほかは - を書く（省くと欄が詰まって 1 段の坂にも出る）。
        速さは、本物の路面軌道を後から敷くと置き換わるように低くする"""
        lines = dict(l.split("=", 1) for l in ami_dat.antislip_dat_text(catalog.ANTISLIP).splitlines() if "=" in l)
        pictured = {k for k, v in lines.items() if "image" in k or "diagonal" in k if v != "-"}
        self.assertEqual(pictured, {f"imageup2[{d}][{s}]" for d in (3, 6, 9, 12) for s in (0, 1)})
        self.assertEqual(len([k for k in lines if k.startswith("imageup[")]), 8)
        self.assertLess(int(lines["topspeed"]), ami_dat.VALUES[catalog.TRAM]["speed"])
        for d, col in ((12, 5), (9, 6), (3, 7), (6, 8)):              # 夏は 1 行目、雪は ROAD_WEAR_SNOW_ROWS 行下
            for season in (0, 1):
                want = f"{catalog.ANTISLIP}.{1 + season * catalog.ROAD_WEAR_SNOW_ROWS}.{col},-64,-32"
                self.assertEqual(lines[f"imageup2[{d}][{season}]"], want)


class RoadWearDatTest(unittest.TestCase):
    def test_values_and_snow_rows(self):
        """傷んだ路面と路肩の草（#1517）: 維持費 0、草だけは半分の値段、雪の絵は ROAD_WEAR_SNOW_ROWS 行下"""
        for name, wear in catalog.ROAD_WEARS.items():
            lines = dict(l.split("=", 1) for l in ami_dat.road_wear_dat_text(name).splitlines() if "=" in l)
            self.assertEqual("1000" if wear.wear else "500", lines["cost"], name)
            self.assertEqual("0", lines["maintenance"], name)
            key, idx, row, col = ami_dat.IMAGES[0]
            for season in (0, 1):
                want = f"{name}.{row + season * catalog.ROAD_WEAR_SNOW_ROWS}.{col},"
                self.assertTrue(lines[f"{key}{idx}[{season}]"].startswith(want), name)


class CatalogNameTest(unittest.TestCase):
    def test_track_and_road_names(self):
        t = catalog.Track("rail_ballast")
        self.assertEqual((t.way, t.base("back"), t.elev("front"), t.bridge, t.tunnel),
                         ("ami_rail_ballast", "ami_rail_ballast_base_back", "ami_rail_ballast_elev_front",
                          "ami_rail_ballast_bridge", "ami_rail_ballast_tunnel"))
        r = catalog.Road("road_trunk")
        self.assertEqual((r.way, r.base("center"), r.elev("single"), r.bridge, r.tunnel),
                         ("ami_road_trunk", "ami_road_trunk_base_center", "ami_road_trunk_elev_single",
                          "ami_road_trunk_bridge", "ami_road_trunk_tunnel"))
        self.assertEqual(catalog.profile("ami_rail_slab"), "rail_slab")

    def test_old_tracks(self):
        # 木まくらぎの旧描画位置の版は #1957 で足した
        self.assertEqual({t.way for t in catalog.OLD_TRACKS},
                         {"ami_rail_ballast_old", "ami_rail_concrete_old", "ami_rail_ladder_old", "ami_rail_slab_old", "ami_rail_wood_old"})
        self.assertEqual(catalog.WALL_TRACK_OLD.way, "ami_rail_ballast_old")

    def test_is_old(self):
        for name in ("ami_rail_ballast_old", "ami_rail_ballast_old_base_single", "ami_rail_slab_old_tunnel", "ami_rail_wood_old_base_front",
                     "ami_wall_rail_old_back", "ami_wall_rail_old_twin_catenary", "ami_pier_rail_old", "ami_pier_rail_old_gate",
                     "ami_tunnel_box_rail_old", "ami_tunnel_shield_rail_old_catenary"):
            self.assertTrue(catalog.is_old(name), name)
        for name in ("ami_rail_ballast", "ami_rail_ballast_base_single", "ami_wall_rail_back", "ami_wall_rail_twin",
                     "ami_pier_rail", "ami_pier_rail_gate", "ami_road_general",
                     "ami_tunnel_box_rail", "ami_tunnel_shield_road"):
            self.assertFalse(catalog.is_old(name), name)

    def test_catenary_track(self):
        # 架線・電化のアイコンの下に見せる軌道（#549）。斜めの twin には重ねない
        want = {
            "ami_wall_rail_single_catenary": "ami_rail_ballast",
            "ami_wall_rail_back_catenary": "ami_rail_ballast",
            "ami_wall_rail_old_front_catenary": "ami_rail_ballast_old",
            "ami_wall_rail_twin_catenary": None,
            "ami_wall_rail_old_twin_catenary": None,
            "ami_wall_rail_back": None,
            "ami_tram_catenary": "ami_tram",
            "ami_monorail_power": "ami_monorail_straddle",
            "ami_monorail_suspended_power": "ami_monorail_suspended_center",
            "ami_monorail_suspended_pillar": "ami_monorail_suspended_center",
            "ami_monorail_suspended_power_pillar": "ami_monorail_suspended_center",
            "ami_maglev_guide": "ami_maglev_beam",
            "ami_maglev_tube_cover": None,
            "ami_tunnel_box_rail_old_catenary": "ami_rail_ballast_old",
            "ami_tunnel_shield_rail_catenary": "ami_rail_ballast",
            "ami_tunnel_box_rail": None,
        }
        self.assertEqual({n: catalog.catenary_track(n) for n in want}, want)

    def test_wall_pier_and_other_names(self):
        self.assertEqual((catalog.wall_rail("back"), catalog.wall_rail("front", True)),
                         ("ami_wall_rail_back", "ami_wall_rail_old_front"))
        self.assertEqual((catalog.pier_rail(), catalog.pier_rail(gate=True), catalog.pier_rail(old=True), catalog.pier_rail(True, True)),
                         ("ami_pier_rail", "ami_pier_rail_gate", "ami_pier_rail_old", "ami_pier_rail_old_gate"))
        self.assertEqual(catalog.MONORAIL_ELEVS,
                         ("ami_monorail_straddle_elev_front", "ami_monorail_straddle_elev_center", "ami_monorail_straddle_elev_back"))
        self.assertEqual((catalog.monorail_suspended("back"), catalog.monorail_suspended("back", True)),
                         ("ami_monorail_suspended_back", "ami_monorail_suspended_elev_back"))
        self.assertEqual((catalog.sidewalk("brick"), catalog.sidewalk_wall("front")), ("ami_sidewalk_brick", "ami_wall_sidewalk_front"))

    def test_elevated_piers(self):
        # 高架属性の橋脚（#661）: 名前、真下の地上の橋脚との対応、dat の waytype・system_type
        self.assertEqual((catalog.pier_rail(elev=True), catalog.pier_rail(old=True, elev=True), catalog.PIER_ROAD_ELEV),
                         ("ami_pier_rail_elev", "ami_pier_rail_old_elev", "ami_pier_road_elev"))
        self.assertEqual(catalog.ELEV_PIERS, {"ami_pier_rail_elev": "ami_pier_rail", "ami_pier_rail_old_elev": "ami_pier_rail_old",
                                              "ami_pier_road_elev": "ami_pier_road"})
        self.assertTrue(catalog.is_old("ami_pier_rail_old_elev"))
        self.assertFalse(catalog.is_old("ami_pier_rail_elev"))
        for elev, ground in catalog.ELEV_PIERS.items():
            self.assertIn(elev, ami_dat.PIERS)
            up, down = ami_dat.pier_dat_text(elev, elev), ami_dat.pier_dat_text(ground, ground)
            self.assertIn("waytype=track", up, elev)
            self.assertIn("system_type=1", up, elev)
            self.assertIn("waytype=tram_track", down, ground)
            self.assertIn("system_type=0", down, ground)

    def test_system_type(self):
        self.assertEqual(catalog.system_type("ami_rail_ballast"), 0)
        self.assertEqual(catalog.system_type("ami_rail_ballast_elev_single"), 1)
        self.assertEqual(catalog.system_type("ami_rail_ffu"), 64)
        self.assertEqual(catalog.system_type("ami_road_general_under"), 64)

    def test_tunnel_ways(self):
        self.assertEqual(catalog.MAGLEV_TUNNELS, {"ami_maglev_guideway_tunnel": "ami_maglev_guideway_center",
                                                  "ami_maglev_beam_tunnel": "ami_maglev_beam",
                                                  "ami_maglev_tube_tunnel": "ami_maglev_tube_center"})
        self.assertEqual(catalog.UNDERGROUND_WAYS, {"ami_rail_ffu": "ami_rail_ffu_tunnel",
                                                    "ami_road_general_under": "ami_road_general_under_tunnel",
                                                    "ami_road_expressway_under": "ami_road_expressway_under_tunnel"})

    def test_crossings(self):
        self.assertEqual(len(catalog.CROSSINGS), 16)  # 踏切を作る線路 4 種 × 道路 4 種（木まくらぎは作らない）
        self.assertIn("ami_crossing_rail_ballast_road_general", catalog.CROSSINGS)
        self.assertEqual(len(catalog.CANAL_CROSSINGS), 7)  # 線路 4 種と道路 3 種（幹線道路は作らない）
        self.assertIn("ami_crossing_rail_slab_canal", catalog.CANAL_CROSSINGS)
        self.assertNotIn("ami_crossing_road_trunk_canal", catalog.CANAL_CROSSINGS)
        self.assertEqual(len(catalog.NARROW_ROAD_CROSSINGS), 14)  # 狭軌 2 種 × 道路 4 種・細い田舎道 2 種・歩道（#663・#1348・#1373）
        self.assertEqual(len(catalog.NARROW_RAIL_CROSSINGS), 8)  # 狭軌 2 種 × 線路 4 種
        self.assertIn("ami_crossing_narrow_wood_road_local", catalog.NARROW_ROAD_CROSSINGS)
        self.assertIn("ami_crossing_narrow_ballast_rail_slab", catalog.NARROW_RAIL_CROSSINGS)
        self.assertEqual(len(catalog.STREET_CROSSINGS), 8)  # 線路 4 種 × 舗装・土の 2 種（#1348）
        self.assertEqual(len(catalog.SIDEWALK_CROSSINGS), 4)  # 線路 4 種 × 歩道（#1373）
        self.assertIn("ami_crossing_rail_ballast_road_sidewalk", catalog.SIDEWALK_CROSSINGS)
        self.assertEqual(catalog.canal_crossing_sheet(catalog.RAIL_SLAB), "ami_crossing_canal_rail")
        self.assertEqual(catalog.canal_crossing_sheet(catalog.ROAD_LOCAL), "ami_crossing_canal_road_local")

    def test_built_ways_have_no_duplicates(self):
        # ami_dat.BUILT は dict なので、並びの重複はここで見ないと消える
        dup = [n for n, c in collections.Counter(catalog.BUILT_WAYS).items() if c > 1]
        self.assertEqual(dup, [])
        for name, flags in (("NO_CLOSE_WAYS", catalog.NO_CLOSE_WAYS), ("ELEVATED_WAYS", catalog.ELEVATED_WAYS),
                            ("FRONT_WAYS", catalog.FRONT_WAYS), ("DIAG_CURVE_WAYS", catalog.DIAG_CURVE_WAYS)):
            self.assertEqual(sorted(set(flags) - set(catalog.BUILT_WAYS)), [], f"{name} に BUILT_WAYS に無い名前がある")

    def test_scaled_targets(self):
        src = os.path.join(AMI, "src")
        pngs = {os.path.splitext(f)[0] for f in os.listdir(src) if f.startswith("ami_") and f.endswith(".png")}
        self.assertEqual(list(catalog.PICTURED_TARGETS), sorted(pngs - WALL_SINGLES))
        self.assertEqual(set(catalog.WALL_SINGLES), WALL_SINGLES)
        self.assertEqual(set(catalog.CROSSING_SHEETS),
                         {"ami_crossing_road_local", "ami_crossing_road_general", "ami_crossing_road_trunk",
                          "ami_crossing_road_expressway",
                          "ami_crossing_canal_road_local", "ami_crossing_canal_road_general",
                          "ami_crossing_canal_road_expressway", "ami_crossing_canal_rail",
                          "ami_crossing_narrow_road_local", "ami_crossing_narrow_road_general", "ami_crossing_narrow_road_trunk",
                          "ami_crossing_narrow_road_expressway", "ami_crossing_narrow_rail", "ami_crossing_road_narrow_paved",
                          "ami_crossing_road_narrow_dirt", "ami_crossing_narrow_road_narrow_paved", "ami_crossing_narrow_road_narrow_dirt",
                          "ami_crossing_road_sidewalk", "ami_crossing_narrow_road_sidewalk",
                          "ami_crossing_road_sidewalk_canal", "ami_crossing_road_stone_steps_canal",  # #2126
                          "ami_crossing_road_narrow_paved_canal", "ami_crossing_road_narrow_dirt_canal",  # #2136
                          # 狭軌 × 水路（#1952）
                          "ami_crossing_canal_narrow_rail", "ami_crossing_narrow_wood_ditch", "ami_crossing_narrow_ballast_ditch",
                          # 暗渠の踏切（#1802）
                          *(f"ami_crossing_{key}_ditch" for key in (
                              "rail_ballast", "rail_concrete", "rail_ladder", "rail_slab", "road_local", "road_general",
                              "road_trunk", "road_expressway", "road_narrow_paved", "road_narrow_dirt", "road_sidewalk"))})


def parse_dat(text):
    """dat の 1 つの物 → (キー → 値, 2 回以上出たキー)"""
    pairs = [line.split("=", 1) for line in text.splitlines() if line and not line.startswith("#")]
    dup = [k for k, c in collections.Counter(k for k, _ in pairs).items() if c > 1]
    return dict(pairs), dup


def generate():
    """ami_dat.write_all() の出力を受け取る → ([(ファイル名, dat の中身)], [提供用の物の中身])"""
    puts = []
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(ami_dat, "SRC", tmp), \
            mock.patch.object(ami_dat, "put", lambda name, text: puts.append((name, text))), \
            contextlib.redirect_stdout(io.StringIO()):
        ami_dat.write_all()
        with open(os.path.join(tmp, ami_dat.EX_DONORS_DAT), encoding="utf8") as f:
            donors = f.read().split("---\n")
    return puts, donors


class AirportWayTest(unittest.TestCase):
    """空港の way の種類と寄せる側（#959）。側は dat に出ないので、dat の比べでは取り違えに気付けない"""

    def test_kind_and_side(self):
        self.assertEqual(catalog.AIRPORT_WAYS, {
            "ami_taxiway_large": ("taxiway", None),
            "ami_taxiway_large_apron": ("taxiway_apron", None),
            "ami_taxiway_large_apron_side": ("taxiway_apron_side", None),
            "ami_taxiway_shoulder_back": ("shoulder", "back"),
            "ami_taxiway_shoulder_front": ("shoulder", "front"),
            "ami_taxiway_shoulder_outer_back": ("outer", "back"),
            "ami_taxiway_shoulder_outer_front": ("outer", "front"),
            "ami_taxiway_shoulder_sides": ("sides", None),
            "ami_taxiway_shoulder_sides_mouth": ("sides_mouth", None),
            "ami_apron": ("apron", None),
            "ami_apron_line": ("apron_line", None),
            "ami_runway_large": ("runway", None),
            "ami_runway_shoulder_ew_n": ("rw_shoulder", ("ew", "back")),
            "ami_runway_shoulder_ew_s": ("rw_shoulder", ("ew", "front")),
            "ami_runway_shoulder_ns_w": ("rw_shoulder", ("ns", "back")),
            "ami_runway_shoulder_ns_e": ("rw_shoulder", ("ns", "front")),
        })


class RunwayGapDatTest(unittest.TestCase):
    """滑走路の端の脇の 1 マスの dat（#1982）。脇の向きの絵と - が、元の路肩の曲がりのセルを指し、icon・cursor を持たない"""

    def test_cells(self):
        want = {"ew_n_w": ("n", "nw"), "ew_n_e": ("n", "ne"), "ew_s_w": ("s", "sw"), "ew_s_e": ("s", "se"),
                "ns_w_n": ("w", "nw"), "ns_w_s": ("w", "sw"), "ns_e_n": ("e", "ne"), "ns_e_s": ("e", "se")}
        names = {f"ami_runway_shoulder_{kind}_{k}": v for kind in ("gap", "turn") for k, v in want.items()}
        self.assertEqual(set(catalog.AIRPORT_RW_GAPS), set(names))
        for name, (side, bend) in names.items():
            base = "ami_runway_shoulder_" + name[:-2].split("_", 4)[4]
            # turn の dat は、脇の向きでなく端の向き（w・e・n・s）の絵を曲がりのセルに替える
            if "_turn_" in name:
                side = name[-1]
            dat, dup = parse_dat(ami_dat.airport_rw_gap_dat_text(name))
            src, _ = parse_dat(ami_dat.airport_dat_text(base, base))
            with self.subTest(name=name):
                self.assertEqual(dup, [])
                self.assertEqual(dat["name"], name)
                self.assertNotIn("icon", dat)
                self.assertNotIn("cursor", dat)
                for season in (0, 1):
                    for key in (side, "-"):
                        self.assertEqual(dat[f"image[{key}][{season}]"], src[f"image[{bend}][{season}]"])


class OuterSoloDatTest(unittest.TestCase):
    """曲がりの外側の 1 升だけの端の dat（#2060）。- の絵が元の端の腕の向きのセルを指し、ほかの向きの絵と icon・cursor を持たない"""

    def test_cells(self):
        self.assertEqual(set(catalog.AIRPORT_OUTER_SOLOS),
                         {f"ami_taxiway_shoulder_outer_solo_{s}_{a}" for s in ("back", "front") for a in "nesw"})
        for name, (base, arm) in catalog.AIRPORT_OUTER_SOLOS.items():
            dat, dup = parse_dat(ami_dat.airport_outer_solo_dat_text(name))
            src, _ = parse_dat(ami_dat.airport_dat_text(base, base))
            front = base.endswith("_back")  # 奥の版だけ、はみ出しを frontimage で描く
            want = {f"image[-][{s}]": src[f"image[{arm}][{s}]"] for s in (0, 1)}
            if front:
                want.update({f"frontimage[-][{s}]": src[f"frontimage[{arm}][{s}]"] for s in (0, 1)})
            with self.subTest(name=name):
                self.assertEqual(dup, [])
                self.assertEqual(dat["name"], name)
                self.assertNotIn("icon", dat)
                self.assertNotIn("cursor", dat)
                self.assertEqual({k: v for k, v in dat.items() if "image[" in k}, want)


class CornerTipDatTest(unittest.TestCase):
    """角の先の dat（#2013）。元の路肩の image のまま、手前の絵に角の先を重ね、icon・cursor を持たない"""

    def check(self, name, base, dat):
        src, _ = parse_dat(ami_dat.airport_dat_text(base, base))
        self.assertEqual(dat["name"], name)
        self.assertNotIn("icon", dat)
        self.assertNotIn("cursor", dat)
        for key, value in src.items():
            if key.startswith("image["):
                self.assertEqual(dat[key], value)
                self.assertIn("front" + key, dat)

    def test_runway_tips(self):
        self.assertEqual(len(catalog.AIRPORT_RW_TIPS), 8)
        for name, (base, diag, key) in catalog.AIRPORT_RW_TIPS.items():
            dat, dup = parse_dat(ami_dat.airport_rw_tip_dat_text(name))
            tip, _ = parse_dat(ami_dat.airport_edge_shoulder_dat_text(diag))
            with self.subTest(name=name):
                self.assertEqual(dup, [])
                self.check(name, base, dat)
                value = dat["frontimage[-][0]"]
                if name.endswith("_ew_s_ne"):   # 奥と手前の 2 枚を重ねたセル
                    self.assertEqual(value, "ami_taxiway_shoulder_diag_ne.1.0,-64,-32")
                else:
                    self.assertIn(value, (tip.get(f"image[{key}][0]"), tip.get(f"frontimage[{key}][0]")))
                snow = dat["frontimage[-][1]"]
                if name.endswith("_ew_s_ne"):
                    self.assertEqual(snow, "ami_taxiway_shoulder_diag_ne.9.0,-64,-32")
                else:
                    self.assertIn(snow, (tip.get(f"image[{key}][1]"), tip.get(f"frontimage[{key}][1]")))

    def test_taxiway_jogs(self):
        """横へ 1 升だけずれる斜めの欠けを埋める道（#2023）。帯の指すセルは斜めの路肩の向き、ずらす量は、つながりが東西の升か南北の升かで変わる"""
        self.assertEqual(len(catalog.AIRPORT_TW_JOGS), 6)
        for name, (base, d) in catalog.AIRPORT_TW_JOGS.items():
            dat, dup = parse_dat(ami_dat.airport_tw_jog_dat_text(name))
            ns, ew = ami_dat.TW_JOG_BAND[d]
            with self.subTest(name=name):
                self.assertEqual(dup, [])
                self.check(name, base, dat)
                for at, (key, (band, dx, dy)) in enumerate((("ns", ns), ("ew", ew))):
                    for season in (0, 1):
                        value = dat[f"frontimage[{key}][{season}]"]
                        if season and d in ami_dat.TW_JOG_BAND_SNOW:   # 横向きの帯の雪は、端を切った専用セル（#2071）
                            dx, dy = ami_dat.TW_JOG_BAND_SNOW[d][at]
                            self.assertEqual(value, f"ami_taxiway_shoulder_diag_{d}.9.1,{-64 + dx},{-32 + dy}")
                            continue
                        self.assertTrue(value.endswith(f",{-64 + dx},{-32 + dy}"), (key, value))
                        self.assertIn(f"_diag_{'se' if band == 'strip' else d}.", value)
                        if d in ("sw", "ne"):  # 端を切った専用セル。夏は 1.1、雪は 9.1
                            self.assertIn(f"_diag_{d}.{1 + 8 * season}.1,", value)

    def test_taxiway_corners(self):
        cells = {"sw": ("1.8", "64,-32"), "nw": ("1.9", "-64,32"), "ne": ("1.2", "-192,-32"), "se": ("1.3", "-64,-96")}
        self.assertEqual(len(catalog.AIRPORT_TW_CORNERS), 8)
        for name, (base, d) in catalog.AIRPORT_TW_CORNERS.items():
            dat, dup = parse_dat(ami_dat.airport_tw_corner_dat_text(name))
            cell, off = cells[d]
            with self.subTest(name=name):
                self.assertEqual(dup, [])
                self.check(name, base, dat)
                self.assertEqual(dat["frontimage[w][0]"], f"ami_taxiway_large.{cell},{off}")
                row, col = cell.split(".")
                self.assertEqual(dat["frontimage[w][1]"], f"ami_taxiway_large.{int(row) + 4}.{col},{off}")


class RunwaySwitchDatTest(unittest.TestCase):
    """大型の滑走路の分岐の絵と斜めのキー（#1865）"""

    def test_keys(self):
        dat, dup = parse_dat(ami_dat.airport_dat_text("ami_runway_large", "ami_runway_large"))
        self.assertEqual(dup, [])
        for season in (0, 1):
            for key in ("sw", "nw", "ne", "se"):   # 斜めの絵は曲がりの絵と同じ（見た目を変えない）
                self.assertEqual(dat[f"diagonal[{key}][{season}]"], dat[f"image[{key}][{season}]"])
            switches = [dat[f"image[{key}{n}][{season}]"] for key in ("nse", "new", "nsw", "sew") for n in (1, 2)]
            others = {v for k, v in dat.items() if k.startswith("image[") and not re.match(r"image\[\w+[12]\]", k)}
            self.assertEqual(len(set(switches)), 8)
            self.assertFalse(set(switches) & others)
        # 十字の分岐の絵と、手前の絵は持たない
        self.assertEqual([k for k in dat if k.startswith(("image[nsew1", "image[nsew2", "front"))], [])


class ApronLineSwitchDatTest(unittest.TestCase):
    """誘導線付きのエプロンの斜めと分岐の絵（#2014）"""

    def test_keys(self):
        dat, dup = parse_dat(ami_dat.airport_dat_text("ami_apron_line", "ami_apron_line"))
        self.assertEqual(dup, [])
        cells = set()
        for season in (0, 1):
            extra = [dat[f"diagonal[{key}][{season}]"] for key in ("sw", "nw", "ne", "se")]
            extra += [dat[f"image[{key}{n}][{season}]"] for key in ("nse", "new", "nsw", "sew") for n in (1, 2)]
            others = {v for k, v in dat.items() if k.startswith("image[") and not re.match(r"image\[\w+[12]\]", k)}
            self.assertEqual(len(set(extra)), 12)
            self.assertFalse(set(extra) & others)
            cells.update(extra)
        self.assertEqual(len(cells), 24)   # 雪の絵は夏と別のセル
        self.assertEqual([k for k in dat if k.startswith("front")], [])   # 手前の絵は持たない


class SidewalkRoadTest(unittest.TestCase):
    """道路の属性の歩道（#1180）: waytype だけが道路で、値と絵は元の歩道と同じ。アイコンとカーソルは自分のシート"""

    def test_flower_strip_values(self):
        # #1463 のユーザーの決定: 建設費 10 cr・維持費なし・1900 年（速さは生け垣と同じ）
        dats = {name: parse_dat(text)[0] for name, text in generate()[0]}
        self.assertEqual(len(catalog.SIDEWALK_FLOWERS), 4)
        for name in catalog.SIDEWALK_FLOWERS:
            d = dats[name]
            self.assertEqual((d["cost"], d["maintenance"], d["intro_year"], d["topspeed"]), ("1000", "0", "1900", "1000"), name)

    def test_values_and_images(self):
        dats = {name: parse_dat(text)[0] for name, text in generate()[0]}
        self.assertEqual(len(catalog.SIDEWALK_ROADS), 6)
        for name, base in catalog.SIDEWALK_ROADS.items():
            road, walk = dats[name], dats[base]
            self.assertEqual((road["waytype"], road["topspeed"], road["system_type"]), ("road", "1", "0"), name)
            self.assertEqual((road["cost"], road["maintenance"]), (walk["cost"], walk["maintenance"]), name)
            images = {k: v for k, v in walk.items() if k.startswith("image")}
            self.assertTrue(images, base)
            self.assertEqual({k: v for k, v in road.items() if k.startswith("image")}, images, name)
            self.assertEqual(road["icon"], f"> {name}.0.0", name)
            self.assertTrue(road["cursor"].startswith(f"{name}.0.1,"), name)

    def test_stone_alley(self):
        """石段の路地（#2099）: 値は道路の版の歩道と同じ（速さだけ 2。#2126）、絵は自分のシート、手前の絵は無い"""
        dats = {name: parse_dat(text)[0] for name, text in generate()[0]}
        alley, walk = dats[catalog.STONE_ALLEY], dats[f"{catalog.SIDEWALK}{catalog.SIDEWALK_ROAD_SUFFIX}"]
        for key in ("waytype", "system_type", "cost", "maintenance", "intro_year"):
            self.assertEqual(alley[key], walk[key], key)
        self.assertEqual((walk["topspeed"], alley["topspeed"]), ("1", "2"))
        images = [v for k, v in alley.items() if k.startswith("image")]
        self.assertTrue(images)
        self.assertTrue(all(v.startswith(f"{catalog.STONE_ALLEY}.") for v in images))
        self.assertEqual([k for k in alley if k.startswith("front")], [])


class SignGateTest(unittest.TestCase):
    """楼門の標識（#1822）: 歩道用の 4 辺。辺ごとの 4 枚で、道の版の門と鳥居は無い（期待値はそのままの文字で書く）"""

    def test_values_and_images(self):
        dats = {name: parse_dat(text)[0] for name, text in generate()[0]}
        self.assertEqual(catalog.GATE_SIDES, "nswe")   # image[0..3] の辺（本体の calc_image の順）。シートの列もこの順（temple_gate.py）
        self.assertEqual(set(catalog.SIGN_GATES), {"ami_sign_gate_romon"})
        self.assertEqual([n for n in dats if n.startswith(("ami_sidewalk_gate_", "ami_sidewalk_torii_"))], [])
        for name in catalog.SIGN_GATES:
            d = dats[name]
            self.assertEqual((d["obj"], d["waytype"], d["cost"], d["no_foreground"], d["single_way"], d["offset_left"]), ("roadsign", "water", "200", "1", "1", "0"), name)
            self.assertEqual({k: v for k, v in d.items() if k.startswith("image")},
                             {f"image[{i}]": f"{name}.0.{2 + i},-64,-32" for i in range(4)}, name)


class TunnelWallPackTest(unittest.TestCase):
    """トンネルの内壁（#688）が、付属の pak に入り、カーブの形ごとの版が自分のカーブのセルを指すこと"""

    def test_pak(self):
        sys.path.insert(0, os.path.join(AMI, "pack"))
        import build
        self.assertTrue(build.belongs("ami_extra.pak", "ami_tunnel_box_road"))
        self.assertTrue(build.belongs("ami_rail_old.pak", "ami_tunnel_shield_rail_old"))

    def test_curve_cells(self):
        for name, cell in (("ami_tunnel_box_road", "2.0"), ("ami_tunnel_box_road_arc", "2.5"),
                           ("ami_tunnel_shield_road_ell", "2.5")):
            with open(os.path.join(AMI, "src", name + ".dat"), encoding="utf8") as f:
                self.assertIn(f"backimage[sw]={name}.{cell},", f.read(), name)


class DatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.puts, donor_texts = generate()
        cls.dats = {name: parse_dat(text)[0] for name, text in cls.puts}
        cls.objects = [parse_dat(text) for _, text in cls.puts] + [parse_dat(text) for text in donor_texts]
        cls.donors = [parse_dat(text)[0] for text in donor_texts]

    def num(self, name, key):
        return int(self.dats[name][key])

    def assert_costs(self, name, base, k):
        """name の費用・維持費が base の k 倍で、最高速度と登場年が同じ"""
        with self.subTest(name=name, base=base):
            self.assertEqual((self.num(name, "cost"), self.num(name, "maintenance")),
                             (self.num(base, "cost") * k, self.num(base, "maintenance") * k))
            self.assertEqual((self.num(name, "topspeed"), self.num(name, "intro_year")),
                             (self.num(base, "topspeed"), self.num(base, "intro_year")))

    def test_maglev_guide_curves_use_own_cells(self):
        """ガイドとチューブのカーブは、斜めのセルでなく自分のカーブのセルを指す（#1882）"""
        for name in ("ami_maglev_guide", "ami_maglev_tube_cover"):
            for key, row in (("backimage", 2), ("frontimage", 6)):   # 手前の絵は奥の 4 行下
                for k, col in (("sw", 5), ("nw", 6), ("ne", 7), ("se", 8)):
                    with self.subTest(name=name, key=key, dir=k):
                        self.assertEqual(self.dats[name][f"{key}[{k}]"].split(",")[0], f"{name}.{row}.{col}")

    def test_maglev_beam_curves_use_own_cells(self):
        """常電導の桁のカーブも自分のカーブのセルを指す（重ねるガイドと同じ所で折れる。#1882）。雪の絵は 4 行下"""
        for name in ("ami_maglev_beam", "ami_maglev_beam_elev_front", "ami_maglev_beam_elev_center", "ami_maglev_beam_elev_back"):
            for season, row in ((0, 2), (1, 6)):
                for k, col in (("sw", 5), ("nw", 6), ("ne", 7), ("se", 8)):
                    with self.subTest(name=name, season=season, dir=k):
                        self.assertEqual(self.dats[name][f"image[{k}][{season}]"].split(",")[0], f"{name}.{row}.{col}")

    def test_names_are_unique(self):
        # put() は同じ名前を黙って上書きするので、check.sh の dat の比べでは分からない
        dup = [n for n, c in collections.Counter(n for n, _ in self.puts).items() if c > 1]
        self.assertEqual(dup, [], "同じ名前の dat を 2 回書いている")
        # 温泉街の橋は、橋（<名前>.dat）と前の版の道（<名前>_way.dat）が同じ名前（#1594。別の obj なので、本体ではぶつからない）
        old = [f"{n}_way" for n in (*catalog.ONSEN_BRIDGES, *catalog.ONSEN_BRIDGE_ROADS)]
        names = [d["name"] for d, _ in self.objects if not (d["obj"] == "way" and f"{d['name']}_way" in old)]
        self.assertEqual([n for n, c in collections.Counter(names).items() if c > 1], [], "name= が重複している")
        for name, dat in self.dats.items():
            if name == catalog.BEACH_CORNER:  # 名前順の最後に置くため zz_ を付ける（ADR 0081）
                self.assertEqual(dat["name"], catalog.BEACH_CORNER_NAME)
                continue
            self.assertEqual(dat["name"], name.removesuffix("_way") if name in old else landmark_names.new_name(name))  # 名所の建物は群の語を付けた名前（#1823）
            self.assertTrue(name.startswith("ami_"), name)
        for dat in self.donors:
            self.assertTrue(dat["name"].endswith(ami_dat.DONOR_SUFFIX), dat["name"])
            self.assertIn(dat["name"][:-len(ami_dat.DONOR_SUFFIX)], self.dats)

    def test_keys_and_values(self):
        for dat, dup in self.objects:
            name = landmark_names.drawn_name(dat.get("name"))  # catalog の表は描く側の名前で引く（#1823）
            with self.subTest(name=dat.get("name")):
                self.assertEqual(dup, [], "同じキーが 2 回ある")
                self.assertIn(dat["obj"], OBJS)
                required = REQUIRED[dat["obj"]]
                if dat.get("type") in ("depot", "stop", "harbour"):  # 車庫・操車場・船の停留所は維持費も省かない（盛土の建物は持たない）
                    required += ("maintenance",)
                if name in catalog.AIRPORT_LARGE_BUILDINGS or name in (catalog.AIRPORT_STAND_BRIDGE, catalog.AIRPORT_STAND_DIAGONAL, *catalog.AIRPORT_STAND_SIDE_BRIDGES, *catalog.AIRPORT_TERMINALS, catalog.AIRPORT_HALL, *catalog.ROTARY_STOPS, *catalog.SHELTER_STOPS, catalog.AIRPORT_CURBSIDE_STOP, catalog.QUAY_CARGO_STOP, catalog.GUIDEWAY_FOOTBRIDGE, *catalog.GUIDEWAY_FOOTBRIDGE_STAIRS):  # 大型の駐機場と 3×3 の格納庫（#1046）、地方空港の建物（#1692）、ロータリーの停留所（#1181）、屋根つきの停留所（#1454）、荷役の岸壁（#1691）、新交通の駅の橋と階段（#1766）は、費用・維持費を書かず本体が level から決める
                    self.assertEqual([k for k in ("cost", "maintenance") if k in dat], [], "費用・維持費を書いている")
                    required = tuple(k for k in required if k not in ("cost", "maintenance"))
                if name == catalog.AIRPORT_LOUNGE_STOP or name in catalog.AIRPORT_SIDE_LOUNGES:  # 値段は拡張の版にそろえて書き、維持費は本体が level から決める（#1795）
                    self.assertNotIn("maintenance", dat)
                    required = tuple(k for k in required if k != "maintenance")
                self.assertEqual([k for k in required if k not in dat], [], "要るキーが無い")
                for key in ("waytype", "own_waytype", "waytype[0]", "waytype[1]"):
                    if key in dat:
                        self.assertIn(dat[key], WAYTYPES | ({"electrified_track"} if key == "own_waytype" else set()), key)
                if "system_type" in dat:
                    self.assertIn(dat["system_type"], ("0", "1", "64"))
                # 歩道の草花の帯（#1463。ユーザーの決定）と傷んだ路面・路肩の草（#1517）は維持費なし。岸壁の護岸の停留所の版も維持費なし（#1638。消波ブロックの停留所 #1650 も同じ。
                # 荷を扱わない飾りで何十マスも並べるので、掛けると岸を囲むだけで赤字の元になる）
                # 旅客の付く名所の建物（#1765）も維持費なし（旅客を付ける前と同じ）。田んぼ（#1761）と畑・茶畑（#1786）は何百マスも敷くので維持費なし。土蔵（#1788）と坂の宅地の車庫・階段（#2106）と農家の母屋（#1789。町家と同じく旅客 0）も維持費なし。縁日の屋台（#2283）も旅客 0 の飾りで維持費なし。水力発電所の建屋（#2298）も同じ
                upkeep = 0 if name in (*catalog.SIDEWALK_FLOWERS, *catalog.ROAD_WEARS, catalog.ANTISLIP, catalog.QUAY_STOP, catalog.QUAY_WALL_STOP, catalog.QUAY_LIGHT_STOP, catalog.QUAY_BOAT_STOP, *catalog.WAVE_STOPS, *catalog.QUAY_END_STOPS, *catalog.PADDY_BUILDINGS, *catalog.FIELD_BUILDINGS, *catalog.DOZO_BUILDINGS, *catalog.SLOPE_BUILDINGS, *catalog.FARMHOUSE_BUILDINGS, *catalog.FIRE_TOWER_BUILDINGS, *catalog.GARBAGE_BUILDINGS, *catalog.FIRE_POST_BUILDINGS, *catalog.STALL_BUILDINGS, *catalog.HYDRO_BUILDINGS, *(catalog.PREFIX + n for n in catalog.VISITOR_PASSENGERS)) else 1
                for key, low, high in (("cost", 0 if dat["obj"] == "ground_obj" else 1, 10 ** 7), ("maintenance", upkeep, 10 ** 5), ("topspeed", 1, 65535),
                                       ("speed[0]", 1, 65535), ("speed[1]", 1, 65535), ("intro_year", 1900, 2100)):
                    if key in dat:
                        self.assertTrue(low <= int(dat[key]) <= high, f"{key}={dat[key]}（{low}〜{high}）")

    def test_base_and_elevated_values(self):
        families = [(t.way, t.base, t.elev, VARIANTS) for t in catalog.ALL_TRACKS]
        families += [(r.way, r.base, r.elev, r.variants) for r in catalog.ROADS]
        for way, base, elev, variants in families:
            for v in variants:
                self.assert_costs(base(v), way, 1)
                self.assert_costs(elev(v), way, 2)
                for name, system_type in ((base(v), "0"), (elev(v), "1")):
                    with self.subTest(name=name):
                        self.assertEqual((self.dats[name]["waytype"], self.dats[name]["system_type"]),
                                         (self.dats[way]["waytype"], system_type))
        self.assert_costs("ami_sidewalk_elev", "ami_sidewalk", 2)
        for name in catalog.MONORAIL_ELEVS:
            self.assert_costs(name, catalog.MONORAIL, 2)
        for v in catalog.MONORAIL_SUSPENDED_VARIANTS:
            self.assert_costs(catalog.monorail_suspended(v, True), catalog.monorail_suspended(v), 2)
        for v in VARIANTS:
            self.assert_costs(f"ami_maglev_guideway_elev_{v}", f"ami_maglev_guideway_{v}", 2)
            self.assert_costs(f"ami_maglev_tube_elev_{v}", f"ami_maglev_tube_{v}", 2)
        for v in ("front", "center", "back"):
            self.assert_costs(f"ami_maglev_beam_elev_{v}", "ami_maglev_beam", 2)

    def test_road_pole_layers(self):
        # 道路の電柱（#662）: back は奥の絵だけ（車両より先に描く）、front は手前の絵だけ。直線・坂・斜めのキーを持つ
        for name, side, other in (("ami_road_pole_back", "back", "front"), ("ami_road_pole_front", "front", "back")):
            with self.subTest(name=name):
                keys = set(self.dats[name])
                for part in ("image[ns]", "imageup[3]", "imageup2[3]", "diagonal[sw]", "diagonal[se]"):
                    self.assertIn(side + part, keys)
                self.assertEqual([k for k in keys if k.startswith(other)], [])

    def test_rail_double_name_order(self):
        # 本体の自動の選択は、同じ速さなら名前の表の並びで先の物を選ぶ（#1103）。表の棚は名前の先頭 16 文字で決まり、棚の中は名前順なので、
        # 先頭 16 文字を在来線とそろえて名前順で後ろにし、在来線が先に選ばれるようにする
        base, double = catalog.RAIL_BALLAST.way, catalog.RAIL_DOUBLE
        self.assertEqual(double[:16], base[:16])
        self.assertLess(base, double)

    def test_rail_double(self):
        # 1 マス複線（#1103）: 線路 2 本ぶんの費用と維持費。速さと登場年は在来線と同じ。分岐の画像と提供用の物（__ex_donor）は無く、近い斜めの絵はある
        name = catalog.RAIL_DOUBLE
        d, base = self.dats[name], self.dats["ami_rail_ballast"]
        for key in ("topspeed", "waytype", "system_type", "intro_year"):
            self.assertEqual(d[key], base[key], key)
        for key in ("cost", "maintenance"):
            self.assertEqual(int(d[key]), 2 * int(base[key]), key)
        self.assertEqual(set(base) - set(d), {k for k in base if re.match(r"image\[[nsew]+[12]\]", k)})
        self.assertEqual(set(d) - set(base), set())
        self.assertIn("diagonal[close1][0]", d)
        self.assertNotIn(name, [x["name"][:-len(ami_dat.DONOR_SUFFIX)] for x in self.donors])

    def test_rail_ballast_yard(self):
        # 床が砕石の線路（#2128）: 値は在来線と同じで、絵のキーと指すセルは在来線の基盤の版（center）と同じ
        d, base = self.dats[catalog.RAIL_BALLAST_YARD], self.dats["ami_rail_ballast"]
        for key in ("topspeed", "waytype", "system_type", "intro_year", "cost", "maintenance"):
            self.assertEqual(d[key], base[key], key)

        def cells(name):
            return {k: v.replace(name, "X") for k, v in self.dats[name].items() if k.split("[")[0].rstrip("123") in
                    ("image", "imageup", "diagonal", "frontimage", "frontimageup", "frontdiagonal")}
        self.assertEqual(cells(catalog.RAIL_BALLAST_YARD), cells(catalog.RAIL_BALLAST.base("center")))

    def test_elevated_construction(self):
        # 造成中の高架（#2154）: 値は地上の造成中の way に高架の倍率。system_type=1 の高架で、分岐の絵は持たない
        for name, ground, waytype in ((catalog.ROAD_CONSTRUCTION_ELEV, catalog.ROAD_CONSTRUCTION, "road"),
                                      (catalog.RAIL_CONSTRUCTION_ELEV, catalog.RAIL_CONSTRUCTION, "track")):
            d, g = self.dats[name], self.dats[ground]
            self.assertEqual((d["waytype"], d["topspeed"], d["system_type"]), (waytype, "20", "1"))
            self.assertEqual((int(d["cost"]), int(d["maintenance"])), (int(g["cost"]) * 2, int(g["maintenance"]) * 2))
            self.assertFalse([k for k in d if re.match(r"image\[\w+[12]\]", k)])
            # 絵のキーと指すセルは、敷き替える完成した高架（single）の分岐の絵を除く物と同じ
            finished = catalog.ROAD_GENERAL.elev("single") if waytype == "road" else catalog.RAIL_CONCRETE.elev("single")

            def cells(n):
                return {k: v.replace(n, "X") for k, v in self.dats[n].items() if k.split("[")[0].rstrip("123") in
                        ("image", "imageup", "diagonal", "frontimage", "frontimageup", "frontdiagonal")
                        and not re.match(r"image\[\w+[12]\]", k)}
            self.assertEqual(cells(name), cells(finished))

    def test_rail_construction(self):
        # 造成中の線路（#2142）: 敷き替えるどの線路よりも遅く、絵のキーと指すセルは在来線と同じ
        d = self.dats[catalog.RAIL_CONSTRUCTION]
        self.assertEqual((d["waytype"], d["topspeed"], d["cost"], d["maintenance"], d["intro_year"]),
                         ("track", "20", "6000", "120", "1900"))

        def cells(name):
            return {k: v.replace(name, "X") for k, v in self.dats[name].items() if k.split("[")[0].rstrip("123") in
                    ("image", "imageup", "diagonal", "frontimage", "frontimageup", "frontdiagonal")}
        self.assertEqual(cells(catalog.RAIL_CONSTRUCTION), cells(catalog.RAIL_BALLAST.way))

    def test_expressway_lane_strips(self):
        # 見た目だけ 1 車線の高速道路（#802）: 値は元の高速道路と同じ。絵のキーは、分岐の絵と近い斜めのほかは元の高速道路と同じ（#1088）。
        # 分岐の追加画像の提供用の物（__ex_donor）も作らない
        base = catalog.ROAD_EXPRESSWAY.way
        self.assertEqual(sorted(catalog.LANE_ROADS), [base + "_lane_back", base + "_lane_front"])
        for name in catalog.LANE_ROADS:
            with self.subTest(name=name):
                for key in ("cost", "maintenance", "topspeed", "waytype", "intro_year"):
                    self.assertEqual(self.dats[name][key], self.dats[base][key])
                want = {"image[-]"} | {f"image[{d}]" for d in ("n", "s", "e", "w", "ns", "ew", "sw", "nw", "ne", "se", "nse", "new", "nsw", "sew", "nsew")} | {
                    f"diagonal[{d}]" for d in ("sw", "nw", "ne", "se")} | {f"{k}[{d}]" for k in ("imageup", "imageup2") for d in (12, 9, 3, 6)}
                for season in ("[0]", "[1]"):  # 夏と雪
                    self.assertEqual({k[:-3] for k in self.dats[name] if k.endswith(season)}, want, season)
                # カーブは専用のセル（夏は 2 行目、雪は 6 行目の 5〜8 列目）。中身は斜めのセルの写し（test_expressway_lane_curve_cells）
                for season, row in (("[0]", 2), ("[1]", 6)):
                    cells = [self.dats[name][f"image[{d}]{season}"].split(",")[0].split(".", 1)[1] for d in ("sw", "nw", "ne", "se")]
                    self.assertEqual(cells, [f"{row}.{c}" for c in range(5, 9)], season)
                self.assertNotIn(name, [d["name"][:-len(ami_dat.DONOR_SUFFIX)] for d in self.donors])
        self.assertNotIn(base + "_lane_front_base_single", self.dats)

    def test_expressway_lane_walls(self):
        self.assertEqual(sorted(catalog.LANE_WALLS), ["ami_wall_road_lane_back", "ami_wall_road_lane_front"])
        for name in catalog.LANE_WALLS:
            d = self.dats[name]
            self.assertEqual(d["obj"], "way-object")
            for key in ("cost", "maintenance", "topspeed"):
                self.assertEqual(d[key], self.dats["ami_wall_road_front"][key], key)

    def test_expressway_lane_wall_cells(self):
        # 直線は奥と手前の両方に壁があり、外の側の壁は通常の道路の壁と同じ絵。十字は空（#1089）
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow が無い")

        def cell(name, key):
            stem, row, col = self.dats[name][key].split(",")[0].rsplit("/", 1)[-1].split(".")[:3]
            sheet = Image.open(os.path.join(os.path.dirname(__file__), "..", "src", stem + ".png")).convert("RGBA")
            size = sheet.width // 10  # 壁のシートは 10 列
            x, y = int(col) * size, int(row) * size
            return sheet.crop((x, y, x + size, y + size))

        def drawn(im):
            return any(a and (r, g, b) != (231, 255, 255) for _, (r, g, b, a) in im.getcolors(1 << 16))

        for side, outer, inner in (("front", "frontimage", "backimage"), ("back", "backimage", "frontimage")):
            name = f"ami_wall_road_lane_{side}"
            for d in ("ns", "ew"):
                with self.subTest(name=name, d=d):
                    self.assertEqual(cell(name, f"{outer}[{d}]").tobytes(), cell(f"ami_wall_road_{side}", f"{outer}[{d}]").tobytes())
                    self.assertTrue(drawn(cell(name, f"{inner}[{d}]")))
            for key in ("backimage[nsew]", "frontimage[nsew]"):
                self.assertFalse(drawn(cell(name, key)), (name, key))

    def test_expressway_lane_curve_cells(self):
        # カーブのセル（2・6 行目の 5〜8 列目）は、斜めのセル（同じ行の 0〜3 列目）と同じ絵（#1088）。別の形に戻ると、縦の斜めと食い違う
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow が無い")
        for name in catalog.LANE_ROADS:
            sheet = Image.open(os.path.join(os.path.dirname(__file__), "..", "src", name + ".png")).convert("RGBA")
            size = sheet.width // 10  # この版のシートは 10 列（分岐の絵が無い）
            cell = lambda row, col: sheet.crop((col * size, row * size, (col + 1) * size, (row + 1) * size)).tobytes()
            for row in (2, 6):
                for col in range(4):
                    with self.subTest(name=name, row=row, col=col):
                        self.assertEqual(cell(row, col), cell(row, col + 5))

    def test_old_values_equal_new(self):
        for t in catalog.OLD_TRACKS:
            self.assert_costs(t.way, t.way[:-len("_old")], 1)

    def test_bridge_and_tunnel_values(self):
        # トンネルの中の way は名前から _tunnel を除いた物。超電導・チューブ式のリニアは側壁の無い center の版。
        # 費用の関係だけでは、値が同じ別の way（FFU とラダー軌道など）を指しても分からないので、名前も見る
        inner = {"ami_maglev_guideway_tunnel": "ami_maglev_guideway_center", "ami_maglev_tube_tunnel": "ami_maglev_tube_center",
                 catalog.GUIDEWAY_TUNNEL: catalog.GUIDEWAY_GROUND}
        # トラスの鉄橋（#1329）は、名前に形が入るので、下の way を名前から導けない
        under = {catalog.TRUSS_BRIDGE: catalog.RAIL_BALLAST.way, catalog.GUIDEWAY_BRIDGE: catalog.GUIDEWAY_GROUND}
        seen = collections.Counter()
        for name, dat in self.dats.items():
            if dat.get("waytype") == "power":  # 送電線の橋・坑口（#1523）の値は ADR 0055。tests/test_power_lines.py が見る
                continue
            if name == catalog.SUSPENSION_BRIDGE:  # 歩道用の水の橋は way の倍でなく、issue #1514 の値
                self.assertEqual((self.num(name, "cost"), self.num(name, "maintenance"), self.num(name, "max_length")), (4000, 80, 6))
                self.assertEqual(dat["waytype"], "water")
            elif name == catalog.SIDEWALK_STAIRS_BRIDGE:  # 歩道橋（階段）は高架の歩道の値（issue #1596）
                self.assertEqual((self.num(name, "cost"), self.num(name, "maintenance"), self.num(name, "max_length")), (2000, 40, 6))
                self.assertEqual(dat["waytype"], "water")
            elif name in (*catalog.ONSEN_BRIDGES, *catalog.ONSEN_BRIDGE_ROADS):  # 値と長さは tests/test_onsen_bridge_dat.py が見る
                pass
            elif dat["obj"] == "bridge":
                self.assert_costs(name, under.get(name, name[:-len("_bridge")]), 2)
            elif dat["obj"] == "tunnel":
                self.assertEqual(dat["way"], inner.get(name, name[:-len("_tunnel")]), name)
                self.assert_costs(name, dat["way"], 4)
            seen[dat["obj"]] += 1
        self.assertTrue(seen["bridge"] and seen["tunnel"])

    def test_construction_road_values_match_the_dirt_lane(self):
        # #2141: 本体は踏切と橋を速さで選ぶ。値は土の道と同じで、速さがそろう間は土の道の踏切と橋が出る
        road, dirt = self.dats[catalog.ROAD_CONSTRUCTION], self.dats["ami_road_narrow_dirt"]
        for key in ("waytype", "topspeed", "cost", "maintenance", "intro_year"):
            self.assertEqual(road[key], dirt[key], key)

    def test_crossing_grade_sheets_and_speeds(self):
        # #1348: 舗装の里道は 30 km/h、土の道は 20 km/h。細い田舎道の踏切は、その道のシートを指し、線路の速さは線路の列
        self.assertEqual({road.way: self.num(road.way, "topspeed") for road in catalog.STREET_ROADS},
                         {"ami_road_narrow_paved": 30, "ami_road_narrow_dirt": 20})
        narrow = {n: v for n, v in catalog.NARROW_ROAD_CROSSINGS.items() if v[1] in catalog.STREET_ROADS}
        for name, (track, road) in narrow.items():
            with self.subTest(name=name):
                self.assertEqual(self.dats[name]["openimage[ns][0]"].split(".")[0],
                                 f"ami_crossing_narrow_{road.way.removeprefix('ami_')}")
        for name, (track, road) in catalog.STREET_CROSSINGS.items():
            with self.subTest(name=name):
                dat = self.dats[name]
                sheet = dat["openimage[ns][0]"].split(".")[0]
                self.assertEqual(sheet, f"ami_crossing_{road.way.removeprefix('ami_')}")
                self.assertEqual((dat["waytype[1]"], self.num(name, "speed[1]")),
                                 ("track", self.num(track.way, "topspeed")))

    def test_crossing_values(self):
        # 速さは両方の way の最高速度（踏切で速度を落とさない）、登場年は遅い方
        pairs = [(name, road.way, track.way) for name, (track, road) in catalog.CROSSINGS.items()]
        pairs += [(name, way.way, "ami_canal") for name, way in catalog.CANAL_CROSSINGS.items()]
        # 歩道の踏切の道の側は、歩道（速さ 1）にも出るが速さは石段の路地の 2（#2126）
        pairs += [(name, catalog.STONE_ALLEY if road == catalog.SIDEWALK_CROSSING_ROAD else road.way, narrow)
                  for name, (narrow, road) in catalog.NARROW_ROAD_CROSSINGS.items()]
        pairs += [(name, "ami_canal", narrow) for name, (narrow, speed) in catalog.NARROW_CANAL_CROSSINGS.items() if speed is None]
        pairs += [(name, catalog.DITCH, narrow) for name, narrow in catalog.NARROW_DITCH_CROSSINGS.items()]
        pairs += [(name, catalog.SIDEWALK, narrow) for name, narrow in catalog.NARROW_SIDEWALK_CROSSINGS.items()]
        pairs += [(name, catalog.STONE_ALLEY, track.way) for name, (track, _road) in catalog.SIDEWALK_CROSSINGS.items()]
        pairs += [(name, catalog.STONE_ALLEY if alley else catalog.SIDEWALK_CROSSING_WAY, "ami_canal")
                  for name, alley in catalog.FOOT_CANAL_CROSSINGS.items()]
        pairs += [(name, track.way, narrow) for name, (narrow, track) in catalog.NARROW_RAIL_CROSSINGS.items()]
        pairs += [(name, road.way, track.way) for name, (track, road) in catalog.STREET_CROSSINGS.items()]
        # 舗装の里道（第 3 種）と土の道（第 4 種）は速さで分かれる（#1348）
        self.assertEqual(len({self.dats[road.way]["topspeed"] for road in catalog.STREET_ROADS}), 2)
        for name, way0, way1 in pairs:
            with self.subTest(name=name):
                dat, a, b = self.dats[name], self.dats[way0], self.dats[way1]
                self.assertEqual((dat["waytype[0]"], dat["speed[0]"]), (a["waytype"], a["topspeed"]))
                self.assertEqual((dat["waytype[1]"], dat["speed[1]"]), (b["waytype"], b["topspeed"]))
                self.assertEqual(self.num(name, "intro_year"), max(self.num(way0, "intro_year"), self.num(way1, "intro_year")))

    def test_not_distributed(self):
        # ami_canal（#680）は配らないので、put() が dat を書かない。定義は pak256 の tools/ami_way.py が呼ぶので残し、
        # 中身はこのクラスのほかのテストが見る（generate() は put を差し替えるので、配らない物も受け取る）
        undistributed = {"ami_canal"}
        self.assertEqual(set(catalog.NOT_DISTRIBUTED), undistributed)
        # 景観の運河と船の車庫は #1138 で戻した（ADR 0033）ので、dat を書き、描く対象にも入る
        canal = {"ami_canal_scenic", "ami_canal_depot"}
        # 水路の踏切 7 個は #1056 で戻した（ADR 0031）ので、dat を書き、配る
        self.assertEqual(set(catalog.CANAL_CROSSINGS) & set(catalog.NOT_DISTRIBUTED), set())
        self.assertEqual((canal | undistributed) - set(self.dats), set())
        # ami_canal の絵は、水路の踏切（#1056）の下地に写す配らない中間物として src/ に描くので、描く対象にも入る
        self.assertEqual((canal | undistributed) - set(catalog.PICTURED_TARGETS), set())
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(ami_dat, "SRC", tmp), \
                contextlib.redirect_stdout(io.StringIO()):
            ami_dat.write_all()
            written = {os.path.splitext(f)[0] for f in os.listdir(tmp)}
        self.assertEqual(undistributed & written, set())
        self.assertEqual((canal | set(catalog.CANAL_CROSSINGS)) - written, set())
        self.assertIn("ami_sidewalk", written)

    def test_depot_floor_way_resolves(self):
        # 車庫の床の抜き形の way は、配らない ami_canal（dat を書かない）でも引ける（#1138。render.py の _depot_floor_way）
        for d in catalog.DEPOTS:
            if d.name in catalog.NOT_DISTRIBUTED:
                continue
            with self.subTest(depot=d.name):
                keys = ami_dat.depot_floor_keys(d.kind, os.path.join(AMI, "src"))
                self.assertIn("image[s][0]", keys)
                self.assertIn("image[e][0]", keys)

    def test_names_pak256_calls(self):
        # 配らない運河の描く道具（#680）は AMI では流れないので、pak256 の tools/ami_way_blender.py が引く名前があることだけを見る
        # （Blender が要るので読み込まず、定義の行を探す）
        root = os.path.join(AMI, "..", "..")
        for path, names in (("addons/ami/blender/render.py", ("CANAL_LABEL =",)),
                            ("tools/blender/sheetlib/canal.py", ("def canal_sheet(", "def canal_build(")),
                            ("tools/blender/sheetlib/canal_crossing.py", ("def canal_crossing_sheet(", "CANAL_CROSSING_HINGE ="))):
            with open(os.path.join(root, path), encoding="utf8") as f:
                lines = f.read().splitlines()
            for name in names:
                with self.subTest(name=name):
                    self.assertTrue(any(line.startswith(name) for line in lines), name)
        # pak256 は R.canal_sheet・R.canal_crossing_sheet で引くので、sheetlib の再輸出の行も見る
        with open(os.path.join(root, "tools/blender/sheetlib/__init__.py"), encoding="utf8") as f:
            lines = f.read().splitlines()
        for name in ("from . import canal", "from . import canal_crossing",
                     'globals().update({_k: _v for _k, _v in vars(canal).items() if _k.lower().startswith("canal")})',
                     'globals().update({_k: _v for _k, _v in vars(canal_crossing).items() if _k.lower().startswith("canal_crossing")})'):
            with self.subTest(name=name):
                self.assertIn(name, lines)

    def test_canal_crossing_production_args(self):
        # 水路の踏切の精細化ラウンド 1 の組（#1067）を守る（Blender なし。ast で読む）。
        # 引数の既定は今までの絵のまま（pak256 の呼び出しが変わらない）、AMI は道路に 4 つ全部、線路に under_grid と girder_rgb だけを渡す
        # （線路の欄干とまくらぎは今のまま。ユーザーの決定）
        import ast
        root = os.path.join(AMI, "..", "..")
        with open(os.path.join(root, "tools/blender/sheetlib/canal_crossing.py"), encoding="utf8") as f:
            tree = ast.parse(f.read())
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "canal_crossing_sheet")
        names = [a.arg for a in fn.args.args]
        defaults = dict(zip(names[len(names) - len(fn.args.defaults):], fn.args.defaults))
        for name, want in (("under_grid", False), ("face_lines", False), ("railing_rgb", None), ("girder_rgb", None)):
            with self.subTest(default=name):
                self.assertIn(name, defaults)
                self.assertIsInstance(defaults[name], ast.Constant)
                self.assertIs(defaults[name].value, want)
        with open(os.path.join(AMI, "blender/render.py"), encoding="utf8") as f:
            tree = ast.parse(f.read())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "canal_crossing_sheet" and isinstance(n.func.value, ast.Name) and n.func.value.id == "R"]
        by_kind = {}
        for c in calls:
            kind = c.args[2].value if len(c.args) > 2 and isinstance(c.args[2], ast.Constant) else None
            by_kind[kind] = {k.arg for k in c.keywords}
        self.assertEqual(set(by_kind), {"road", "rail"})
        extra = {"under_grid", "face_lines", "railing_rgb", "girder_rgb"}
        self.assertEqual(by_kind["road"] & extra, extra)
        self.assertEqual(by_kind["rail"] & extra, {"under_grid", "girder_rgb"})

    def test_narrow_water_crossing_images(self):
        # 狭軌 × 水路（#1952）は waytype[0] が水路。dat の [ns] は水路が南北 = 狭軌が東西（シートの ew の列 2・3）。
        # 狭軌の列車が来ると「閉」になるので、閉の絵が下ろした桁（シートの開の列 0・2）、開の絵が上げた桁（列 1・3）
        sheet = catalog.CANAL_CROSSING_NARROW_RAIL_SHEET
        cols = {("ns", "openimage"): 3, ("ns", "closedimage"): 2, ("ew", "openimage"): 1, ("ew", "closedimage"): 0}
        for name, (narrow, _speed) in catalog.NARROW_CANAL_CROSSINGS.items():
            dat = self.dats[name]
            self.assertEqual((dat["waytype[0]"], dat["waytype[1]"]), ("water", "narrowgauge_track"), name)
            for (d, key), col in cols.items():
                with self.subTest(name=name, d=d, key=key):
                    self.assertEqual(dat[f"{key}[{d}][0]"].split(",")[0], f"{sheet}.0.{col}")
                    self.assertEqual(dat[f"front_{key}[{d}][1]"].split(",")[0], f"{sheet}.3.{col}")
        for name, narrow in catalog.NARROW_DITCH_CROSSINGS.items():
            dat = self.dats[name]
            with self.subTest(name=name):
                self.assertEqual(dat["openimage[ns][0]"].split(",")[0], f"{name}.0.3")
                self.assertEqual(dat["openimage[ew][0]"].split(",")[0], f"{name}.0.1")

    def test_narrow_sidewalk_water_crossing_images(self):
        # 歩道の上は跳ね橋にせず、道路の属性の歩道の踏切の絵を、道路の版と同じ指し方で使う（#1952）
        for name, narrow in catalog.NARROW_SIDEWALK_CROSSINGS.items():
            road = next(n for n, (w, r) in catalog.NARROW_ROAD_CROSSINGS.items() if w == narrow and r == catalog.SIDEWALK_CROSSING_ROAD)
            dat, other = self.dats[name], self.dats[road]
            images = lambda d: {k: v for k, v in d.items() if "image" in k}
            with self.subTest(name=name):
                self.assertEqual(images(dat), images(other))
                self.assertEqual((dat["waytype[0]"], dat["speed[0]"]), ("water", self.dats[catalog.SIDEWALK]["topspeed"]))

    def test_narrow_crossing_images(self):
        # 道路との踏切は狭軌用の道路のシート、線路との交差は waytype[0]（線路）の向きと逆の列（#663）
        for name, (_narrow, road) in catalog.NARROW_ROAD_CROSSINGS.items():
            with self.subTest(name=name):
                self.assertEqual(self.dats[name]["openimage[ns][0]"].split(".")[0], catalog.narrow_crossing_sheet(road))
        for name, (_track, road) in catalog.SIDEWALK_CROSSINGS.items():  # 歩道の踏切（#1373）
            with self.subTest(name=name):
                self.assertEqual(self.dats[name]["openimage[ns][0]"].split(".")[0], catalog.crossing_sheet(road))
        sheet = catalog.NARROW_CROSSING_RAIL_SHEET
        snow_rows = {catalog.RAIL_BALLAST: 1, catalog.RAIL_CONCRETE: 2, catalog.RAIL_LADDER: 3, catalog.RAIL_SLAB: 4}  # 雪は線路ごとの行（#1414）
        for name, (_narrow, track) in catalog.NARROW_RAIL_CROSSINGS.items():
            for season in (0, 1):
                row = snow_rows[track] if season else 0
                for d, col in (("ns", 1), ("ew", 0)):
                    for key in ("openimage", "closedimage"):
                        with self.subTest(name=name, key=key, d=d, season=season):
                            self.assertEqual(self.dats[name][f"{key}[{d}][{season}]"], f"{sheet}.{row}.{col},-64,-32")

    def test_traffic_light_images(self):
        # 信号機（#824）は絵 32 枚（image[g*8+k] = シートの行 g・列 k）。本体は 5 枚以上で信号にし、32 枚だと 4 組（青・黄 × 東西・南北）を使う。アイコン・カーソルは行 4 の列 0・1
        # 右側通行用（#890）も同じ並び
        for name in catalog.ROADSIGN_TRAFFIC_LIGHTS:
            d = self.dats[name]
            for i in range(32):
                with self.subTest(name=name, i=i):
                    self.assertEqual(d[f"image[{i}]"], f"{name}.{i // 8}.{i % 8},-64,-32")
            self.assertNotIn("image[32]", d)
            self.assertEqual((d["offset_left"], d["icon"], d["cursor"]), ("14", f"> {name}.4.0", f"{name}.4.1,-64,-32"))

    def test_multilane_light_images(self):
        # 4・6 車線向けの信号機（#1144）も 32 枚・同じ並び。空のセルの番号も行を省かない（枚数が減ると信号の組の数が変わる）
        self.assertEqual(sorted(catalog.ROADSIGN_MAST_LIGHTS), sorted(n for n in self.dats if re.fullmatch(r"ami_sign_traffic_light_(mast_\w+|stop)", n)))
        light = self.dats[catalog.ROADSIGN_TRAFFIC_LIGHT]
        for name in catalog.ROADSIGN_MAST_LIGHTS:
            with self.subTest(name=name):
                self.assertEqual({k: v.replace(name, catalog.ROADSIGN_TRAFFIC_LIGHT) for k, v in self.dats[name].items()}, light)

    def test_truss_bridge(self):
        # 下路トラスの鉄橋（#1329）: 橋脚は 4 マスおき、手前の主構は奥の 8 行下。中間の架線は壁の架線より 1 速く
        # （壁の架線を重ねても置き換わらない）、行き止まりの絵は直線と同じ
        bridge = self.dats[catalog.TRUSS_BRIDGE]
        self.assertEqual(bridge["pillar_distance"], "4")
        backs = [k for k in bridge if k.startswith(("backimage", "backramp", "backstart"))]
        self.assertTrue(backs)
        for key in backs:
            sheet, row, col = bridge[key].split(",")[0].split(".")
            self.assertEqual(bridge["front" + key[len("back"):]].split(",")[0], f"{sheet}.{int(row) + 8}.{col}", key)
        wire = self.dats[catalog.TRUSS_CATENARY]
        wall = self.dats["ami_wall_rail_single_catenary"]
        self.assertEqual(int(wire["topspeed"]), int(wall["topspeed"]) + 1)
        for layer in ("back", "front"):
            for end, straight in (("n", "ns"), ("s", "ns"), ("e", "ew"), ("w", "ew")):
                self.assertEqual(wire[f"{layer}image[{end}]"], wire[f"{layer}image[{straight}]"], f"{layer} {end}")

    def test_wayobj_speed_order(self):
        speed = lambda name: self.num(name, "topspeed")  # noqa: E731
        # 近い斜めの分け合うタイル用の twin は 1 速く、敷き直しても残る
        for twin, base in (("ami_wall_rail_twin", "ami_wall_rail_back"), ("ami_wall_rail_old_twin", "ami_wall_rail_old_back"),
                           ("ami_wall_rail_twin_catenary", "ami_wall_rail_back_catenary"),
                           ("ami_wall_rail_old_twin_catenary", "ami_wall_rail_old_back_catenary"),
                           ("ami_wall_road_twin", "ami_wall_road_back"), ("ami_wall_road_twin_divider", "ami_wall_road_front_divider"),
                           ("ami_wall_road_twin_planter", "ami_wall_road_front_planter"),
                           ("ami_wall_road_twin_divider_light", "ami_wall_road_front_divider_light"),
                           ("ami_wall_road_twin_planter_light", "ami_wall_road_front_planter_light")):
            with self.subTest(twin=twin):
                self.assertEqual(speed(twin), speed(base) + 1)
        # 商店街の門（#2200）はすずらん灯より速い: 灯の上に置くと置き換わり、後から灯を引いても門が残る
        self.assertLess(speed("ami_wall_road_suzuran_lamp"), speed("ami_wall_road_shotengai_gate"))
        self.assertLess(speed("ami_wall_road_shotengai_gate"), speed("ami_wall_road_front_divider"))
        # 壁の上に重ねると置き換わる順: 壁 < 分離帯つき、壁 < 架線つき。路面軌道の架線は壁より遅い（#376）
        self.assertLess(speed("ami_wall_road_twin"), speed("ami_wall_road_front_divider"))
        self.assertLess(speed("ami_wall_road_front_divider"), speed("ami_wall_road_front_planter"))  # 分離帯の上に植栽を重ねると置き換わる（#693）
        # 6 車線の分離帯の植栽（#1091）: 植栽つきの壁より速く、生け垣だけの上に木つきを重ねると置き換わる
        self.assertLess(speed("ami_wall_road_twin_planter"), speed("ami_wall_road_median_hedge"))
        self.assertLess(speed("ami_wall_road_median_hedge"), speed("ami_wall_road_median_planter"))
        # 街灯つき（#1143）: 街灯の無い元の物とその twin より速い（1 マスおきに置いた後で元の物を敷き直しても残る）。植栽は街灯つきの分離帯より速い
        order = ("ami_wall_road_twin_divider", "ami_wall_road_front_divider_light", "ami_wall_road_twin_divider_light", "ami_wall_road_front_planter",
                 "ami_wall_road_twin_planter", "ami_wall_road_median_hedge", "ami_wall_road_median_planter",
                 "ami_wall_road_median_hedge_light", "ami_wall_road_front_planter_light")
        for slow, fast in zip(order, order[1:]):
            with self.subTest(slow=slow, fast=fast):
                self.assertLess(speed(slow), speed(fast))
        # 街灯の twin は、斜めの ne・se に front の街灯つき、sw・nw に街灯の無い奥の壁の絵を引く（外れると斜めの灯が消える。#1143）
        for kind in ("divider", "planter"):
            d = self.dats[f"ami_wall_road_twin_{kind}_light"]
            for side, src in (("ne", f"ami_wall_road_front_{kind}_light"), ("se", f"ami_wall_road_front_{kind}_light"),
                              ("sw", "ami_wall_road_back"), ("nw", "ami_wall_road_back")):
                refs = [v for k, v in d.items() if k.startswith(("backdiagonal", "frontdiagonal")) and k.endswith(f"[{side}]") and v != "-"]
                with self.subTest(kind=kind, side=side):
                    self.assertTrue(refs)
                    self.assertTrue(all(v.split(".")[0].lstrip("> ") == src for v in refs), refs)
        for kind in ("divider", "planter"):
            for v in ("center", "back"):
                with self.subTest(kind=kind, v=v):
                    self.assertEqual(speed(f"ami_wall_road_{v}_{kind}_light"), speed(f"ami_wall_road_front_{kind}_light"))
        for name in ("ami_wall_road_median_hedge", "ami_wall_road_median_planter", "ami_wall_road_median_hedge_light"):  # 曲がりは斜めのセルで代用せず、自分のセル（円弧）
            with self.subTest(curve=name):
                self.assertEqual(self.dats[name]["backimage[sw]"], f"{name}.2.5,-64,-32")
        self.assertLess(speed("ami_wall_rail_twin"), speed("ami_wall_rail_back_catenary"))
        self.assertLess(speed("ami_tram_catenary"), speed("ami_wall_rail_back"))
        # 壁の無い線路の架線（#1499）: 壁だけより速く、架線つきの壁より遅い（引いても壁の架線が消えない）。柱なしは柱つきより速い
        order = ("ami_wall_rail_twin", "ami_wall_rail_pole_back_catenary", "ami_wall_rail_pole_twin_catenary",
                 "ami_wall_rail_wire_catenary", "ami_wall_rail_back_catenary")
        for slow, fast in zip(order, order[1:]):
            with self.subTest(slow=slow, fast=fast):
                self.assertLess(speed(slow), speed(fast))
        self.assertEqual(speed("ami_wall_rail_pole_front_catenary"), speed("ami_wall_rail_pole_back_catenary"))
        # 門型は片持ちと同じ速さ（互いの張り替えは Ctrl）
        for v in ("back", "center", "front"):
            self.assertEqual(speed(f"ami_wall_rail_gate_{v}_catenary"), speed("ami_wall_rail_pole_back_catenary"), v)
        self.assertEqual(speed("ami_wall_rail_gate_twin_catenary"), speed("ami_wall_rail_pole_twin_catenary"))
        # 木柱の片持ち（#1535）は、コンクリートの片持ちと名前・シート・説明のほかは同じ dat
        for v in ("back", "front", "twin"):
            wood, pole = self.dats[f"ami_wall_rail_woodpole_{v}_catenary"], self.dats[f"ami_wall_rail_pole_{v}_catenary"]
            self.assertEqual({k: x.replace("_woodpole_", "_pole_") for k, x in wood.items()}, pole, v)
            if v != "twin":  # 奥・手前は自分のシートを指す（コンクリートのシートを指しても、上の比べは通る）
                refs = [x for k, x in wood.items() if k.startswith(("backimage", "frontimage", "backdiagonal", "frontdiagonal")) and x != "-"]
                self.assertTrue(refs and all(x.split(".")[0].lstrip("> ") == f"ami_wall_rail_woodpole_{v}_catenary" for x in refs), v)
        # 本体の get_overhead_line（貨物の AI の電化など）は、名前の先頭 16 字の和 % 101 がいちばん小さい架線を選ぶ。木柱の版が先頭に来ない
        bag = lambda name: sum(name.encode()[:16]) % 101  # noqa: E731
        electrics = [n for n, d in self.dats.items() if d["obj"] == "way-object" and d.get("waytype") == "track" and d.get("own_waytype") == "electrified_track"]
        self.assertEqual(min(electrics, key=bag), "ami_wall_rail_back_catenary")
        # 分け合うタイル用は、西の線（nw・sw）が奥の版、東の線（ne・se）が手前の版のシートを借りる
        for form in ("pole", "woodpole", "gate"):
            twin = self.dats[f"ami_wall_rail_{form}_twin_catenary"]
            for side, src in (("nw", "back"), ("sw", "back"), ("ne", "front"), ("se", "front")):
                refs = [v for k, v in twin.items() if k.startswith(("backdiagonal", "frontdiagonal")) and k.endswith(f"[{side}]")]
                with self.subTest(form=form, side=side):
                    self.assertTrue(refs)
                    self.assertTrue(all(v.split(".")[0] == f"ami_wall_rail_{form}_{src}_catenary" for v in refs), refs)
        # 電化の way-object の topspeed は電化した編成の速さを縛るので、同じ網のどの way より速い（本体は tram_track を track にする）
        net = lambda waytype: "track" if waytype == "tram_track" else waytype  # noqa: E731
        fastest = collections.defaultdict(int)
        for name, dat in self.dats.items():
            if dat["obj"] == "way":
                fastest[net(dat["waytype"])] = max(fastest[net(dat["waytype"])], speed(name))
        electric = [n for n, d in self.dats.items() if d.get("own_waytype") == "electrified_track"]
        self.assertTrue(electric)
        for name in electric:
            with self.subTest(name=name):
                self.assertGreater(speed(name), fastest[net(self.dats[name]["waytype"])])


class SignToriiDatTest(unittest.TestCase):
    """鳥居の標識（#1595）の dat。cost は cr 単位、image は列 2〜5、frontimage は行き止まりで絵が欠けないための列"""

    def test_keys(self):
        for name, road, cost in (("ami_sign_torii_red", False, "50"), ("ami_sign_torii_stone_road", True, "80"),
                                 ("ami_sign_torii_wood", False, "30")):
            material = name.split("_")[3]
            keys = dict(x.split("=", 1) for x in ami_dat.sign_torii_dat_text(name, material, road).splitlines() if "=" in x)
            self.assertEqual(keys["cost"], cost)
            self.assertEqual(keys["waytype"], "road" if road else "water")
            column = lambda key: int(keys[key].split(",")[0].rsplit(".", 1)[1])
            self.assertEqual([column(f"image[{i}]") for i in range(4)], [2, 3, 4, 5])
            self.assertEqual([column(f"frontimage[{i}]") for i in range(4)], [6, 2, 5, 7])


class DiagonalStandTest(unittest.TestCase):
    """斜めの駐機場（#1935）の列と、地図を回したときの絵の向き"""

    def test_columns(self):
        columns = [ami_dat.diagonal_stand_column(layout) for layout in range(48)]
        self.assertEqual(columns[:16], [8, 9] * 8)
        self.assertEqual(columns[16:], [0, 1, 0, 1, 0, 1, 0, 1, 2, 3, 2, 3, 2, 3, 2, 3, 4, 5, 4, 5, 4, 5, 4, 5, 6, 7, 6, 7, 6, 7, 6, 7])

    def test_lead_turns_with_the_map(self):
        def rotate(layout):  # 本体の obj/gebaeude.cc の rotate_layout（斜めの停留所の分岐）
            vertical = (layout & 0x30) == 0x10
            bits = 0x30 | (8 if vertical else 1)
            if (layout & 6) in (2, 4) and vertical:
                bits |= 6
            return layout ^ bits

        leads = ami_dat.sheet_rows.AIR_DIAGONAL_STAND_LEADS
        for layout in ami_dat.sheet_rows.AIR_DIAGONAL_STAND_LAYOUTS:
            with self.subTest(layout=layout):
                (x, y), (dx, dy), _ = leads[layout]
                (x2, y2), heading, _ = leads[rotate(layout)]
                self.assertEqual(heading, (-dy, dx))  # 画面の下 → 左 → 上 → 右
                self.assertEqual((x2, y2), (-2 * y, x // 2))  # 辺の中点も 90 度回る


if __name__ == "__main__":
    unittest.main()
