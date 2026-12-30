"""景観用の送電線（#1767）の dat の決まりを確かめる。

    python -X utf8 -m unittest discover -s tests
"""
import collections
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  下の patch.dict が後から読んだ numpy を消すと、読み直しで落ちる

_BLENDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")
sys.path.insert(0, _BLENDER)
import ami_dat  # noqa: E402
import catalog  # noqa: E402
import sheet_settings  # noqa: E402


def dat(text):
    return dict(line.split("=", 1) for line in text.replace("\r", "").split("\n") if "=" in line and not line.startswith("#"))


class PowerScenicDatTest(unittest.TestCase):
    def test_way_is_an_elevated_monorail_slower_than_any_real_one(self):
        for name in catalog.POWER_SCENIC:
            d = dat(ami_dat.power_scenic_dat_text(name))
            self.assertEqual((d["waytype"], d["system_type"], d["clip_below"], d["topspeed"]), ("monorail_track", "1", "0", "1"))

    def test_each_voltage_takes_the_values_of_the_real_line_of_that_voltage(self):
        real = {k: v for k, v in ami_dat.POWER_LINE_VALUES.items()}
        for name, key in catalog.POWER_SCENIC.items():
            d = dat(ami_dat.power_scenic_dat_text(name))
            want = real[key.removesuffix("high")]
            self.assertEqual((d["cost"], d["maintenance"], d["intro_year"]),
                             (str(want["cost"]), str(want["maintenance"]), str(want["intro_year"])), name)

    def test_ends_point_to_the_end_cells_and_offsets_sit_32px_below_the_ground_line(self):
        d = dat(ami_dat.power_scenic_dat_text(next(iter(catalog.POWER_SCENIC))))
        at = -64 * sheet_settings.SCALE
        for key, cell in (("image[n][0]", "1.0"), ("image[e][0]", "1.1"), ("image[s][0]", "1.2"), ("image[w][0]", "1.3")):
            self.assertEqual(d[key].split(".", 1)[1], f"{cell},{at},{at}", key)

    def test_the_high_version_keeps_the_wire_height_and_draws_the_ground_two_steps_down(self):
        fake = {name: mock.MagicMock() for name in ("sheetlib", "sheetlib.cells", "power_yard")}
        fake_k = mock.MagicMock()
        fake_k.H = 2.0
        spec_type = collections.namedtuple("S", "height arms panels base sag")
        fake_k.SPECS = {"275": spec_type(10.0, (6.0, 7.0, 8.0), 4, 2.0, 1.0)}
        fake["power"] = fake_k
        with mock.patch.dict(sys.modules, fake):
            sys.modules.pop("power_scenic", None)
            import power_scenic
            with mock.patch.object(power_scenic, "replace", lambda s, **kw: s._replace(**kw)):
                plain, z0 = power_scenic.lifted("275")
                self.assertEqual((plain.height, z0), (10.0, 0.0))
                high, z0 = power_scenic.lifted("275high")
                self.assertEqual(z0, -4.0)
                self.assertEqual((high.height, high.arms, high.panels), (14.0, (10.0, 11.0, 12.0), 6))

    def test_the_drawing_table_puts_wires_and_ends_where_the_dat_points(self):
        # 描く側は Blender（bpy）が要るので、描画の部品を差し替えて表だけを読む
        fake = {name: mock.MagicMock() for name in ("sheetlib", "sheetlib.cells", "power_yard")}
        with mock.patch.dict(sys.modules, fake):
            import power_scenic
            cells = power_scenic.CELLS
        self.assertEqual((cells[0, 0], cells[0, 1]), (("wires", "ns", None), ("wires", "ew", None)))
        self.assertEqual([cells[1, c][:2] for c in range(4)], [("end", side) for side in "nesw"])
        # 単独の曲がりは鉄塔つき、斜めの列の北東・北西は電線だけ（#1857）
        self.assertEqual([cells[1, c][:2] for c in (4, 5)], [("mast", "ne"), ("mast", "nw")])
        self.assertEqual([cells[0, c][:2] for c in (4, 5)], [("bend", "ne"), ("bend", "nw")])

    def test_straight_tiles_are_wires_and_every_other_diagonal_tile_has_a_tower(self):
        d = dat(ami_dat.power_scenic_dat_text(next(iter(catalog.POWER_SCENIC))))
        cell = lambda key: d[key].split(",")[0].split(".", 1)[1]
        self.assertEqual((cell("image[ns][0]"), cell("image[ew][0]")), ("0.0", "0.1"))
        for corner in ("se", "sw"):
            self.assertEqual(cell(f"diagonal[{corner}][0]"), cell(f"image[{corner}][0]"))
        # 斜めの列の北東・北西は電線だけ（#1857）。単独の曲がり（image）は鉄塔つきのまま
        self.assertEqual((cell("diagonal[ne][0]"), cell("diagonal[nw][0]")), ("0.4", "0.5"))
        self.assertEqual((cell("image[ne][0]"), cell("image[nw][0]")), ("1.4", "1.5"))

    def test_tower_sign_stands_on_one_of_the_two_images_of_a_straight_tile(self):
        for name in catalog.POWER_SCENIC_TOWERS:
            d = dat(ami_dat.power_scenic_tower_dat_text(name))
            self.assertEqual(d["waytype"], "monorail_track")
            self.assertEqual([d[f"image[{i}]"] == "-" for i in range(4)], [False, True, False, True])
            # image[0] は南北の線の鉄塔（シートの列 0）、image[2] は東西の線の鉄塔（列 1）
            self.assertEqual([d[f"image[{i}]"].split(",")[0].split(".", 1)[1] for i in (0, 2)], ["0.0", "0.1"])


    def test_lead_sign_draws_only_at_a_dead_end(self):
        for name in catalog.POWER_SCENIC_LEADS:
            d = dat(ami_dat.power_scenic_lead_dat_text(name))
            self.assertEqual((d["waytype"], d["offset_left"]), ("monorail_track", "0"))  # offset_left が無いと makeobj の既定 14 でずれる
            # image[] が空で frontimage[] だけ: 本体は frontimage を向きが 1 つの標識でしか使わないので、直線のマスには何も出ない
            self.assertEqual([d[f"image[{i}]"] for i in range(4)], ["-"] * 4)
            self.assertEqual([d[f"frontimage[{i}]"].split(",")[0].split(".", 1)[1] for i in range(4)], ["0.0", "0.1", "0.2", "0.3"])

    def test_lead_sheet_columns_follow_the_sign_image_order(self):
        # 列 = 本体の標識の image[0..3] の順 n・s・w・e（obj/roadsign.h の single_dir_index）。末端の way の並び（n・e・s・w）とは違う
        fake = {name: mock.MagicMock() for name in ("sheetlib", "sheetlib.cells", "power_yard")}
        with mock.patch.dict(sys.modules, fake):
            sys.modules.pop("power_scenic", None)
            import power_scenic
            with mock.patch.object(power_scenic, "lead_image", lambda key, side: side), mock.patch.object(power_scenic.K, "save_cells") as save:
                power_scenic.lead_sheet("x", "275")
        self.assertEqual(save.call_args.args[1], {(0, 0): "n", (0, 1): "s", (0, 2): "w", (0, 3): "e"})

    def test_the_lead_in_gantry_of_the_large_yard_matches_the_small_one(self):
        # 引き込みの標識は 1 種類で両方の変電設備に届く（#1938）。向き 0 の形で、手前の鉄構がマスの中心から同じ位置と高さにある
        names = ("bpy", "mathutils", "level_greys", "power", "power_portal", "sheetlib", "sheetlib.cells", "sheetlib.core", "sheetlib.depot",
                 "sheetlib.station_building", "sheetlib.station_building_large", "sheetlib.station_canopy", "turf_grain")
        fake = {name: mock.MagicMock() for name in names}
        fake["power"].CELL = 256
        fake["power"].CELLS = {}
        fake["power_portal"].Model = object
        fake["sheetlib.cells"].SPECIAL = collections.defaultdict(lambda: [(0, 0, 0)])
        with mock.patch.dict(sys.modules, fake):
            sys.modules.pop("power_yard", None)
            sys.modules.pop("power_scenic", None)
            import power_scenic
            import power_yard
            beam = (power_scenic.BEAM_X, power_scenic.BEAM_Y, power_scenic.BEAM_Z)
            gantries = []
            for build, centre in ((power_yard.small, (0, 0)), (power_yard.large, (-5, 5))):
                m = mock.MagicMock()
                build(m)
                gantries.append([(round(x - centre[0], 2), round(ya - centre[1], 2), round(yb - centre[1], 2), z, w)
                                 for x, ya, yb, z, w in (c.args for c in m.gantry.call_args_list)])
            sys.modules.pop("power_yard", None)
        small, large = gantries
        self.assertEqual(large[0], small[0])
        self.assertEqual({g[1:] for g in large}, {small[0][1:]})    # 奥の鉄構も柱・高さ・幅をそろえる
        # 引き込みの電線の行き先（BEAM_X/Y/Z）は、small を北隣のマスに向き 1（90 度回す: (x, y) → (-y, x)）で建てた時の手前の梁の中心
        x, ya, yb, z, _w = small[0]
        for got, want in zip(beam, (-(ya + yb) / 2, 10 + x, z)):
            self.assertAlmostEqual(got, want)


if __name__ == "__main__":
    unittest.main()
