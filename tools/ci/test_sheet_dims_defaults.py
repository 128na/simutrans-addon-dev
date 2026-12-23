"""寸法の既定値・持ち分の行数の式・キーへの追従を、bpy を差し替えて sheetlib と AMI の render.py を読んで確かめる。

定数は import で決まるので、設定ごとに別の Python のプロセスで読む。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
UNIT_M = 2.64

PROBE = r"""
import json, os, sys
from unittest import mock
root = sys.argv[1]
os.chdir(os.path.join(root, "addons", "ami"))
sys.path[:0] = [os.path.join(root, "tools", "blender"), os.path.join(root, "addons", "ami", "blender")]
for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils", "numpy"):
    sys.modules[m] = mock.MagicMock()
import sheet_dims
seen = {}
real = sheet_dims.dim
sheet_dims.dim = lambda k, d: (seen.setdefault(k, d), real(k, d))[1]
sys.argv = ["blender"]
import render
from sheetlib import catenary_parts, crossing, slab_parts, sheetlib, wall_parts
sheet_dims.check()
print("@@" + json.dumps({
    "defaults": seen,
    "WALL_RISE": sheetlib.WALL_RISE, "TUNNEL_RISE": sheetlib.TUNNEL_RISE, "CAT_RISE": catenary_parts.CAT_RISE,
    "ELEV_BODY_LOWER": wall_parts.ELEV_BODY_LOWER,
    "SIGN_Z": crossing.SIGN_Z, "LAMP_Z": crossing.LAMP_Z, "CENTER_ERASE_HALF": crossing.CENTER_ERASE_HALF,
    "CENTER_ERASE_REF": crossing.CENTER_ERASE_REF, "FASTENER_Z1": slab_parts.FASTENER_Z1,
    "ROAD_PIER": [render.ROAD_PIER_ACROSS, render.ROAD_BRIDGE_PIER[0]],
    "BOXES": [*render.BRIDGE_PIER[:2], render.ROAD_BRIDGE_PIER[1]],
    "BRIDGES": {kind: [[*prof["pier_box"][:2], "bridge_dress" in prof] for prof in
                       (table[render._p(x.bridge)] for x in ways)]
                for kind, table, ways in (("rail", render.R.TRACK_PROFILES, render.catalog.ALL_TRACKS),
                                          ("road", render.R.ROAD_PROFILES, render.catalog.ROADS))},
    "BRIDGE_PILLAR": [table[render._p(x.bridge)]["mat_skin"][render.R._M_PIER[0]] is render.bridge_parts.PILLAR
                      for table, ways in ((render.R.TRACK_PROFILES, render.catalog.ALL_TRACKS),
                                          (render.R.ROAD_PROFILES, render.catalog.ROADS)) for x in ways],
    "ROAD_BRIDGE_BASE": [render.R.ROAD_PROFILES[render._p(x.bridge)]["base_mat"][0] for x in render.catalog.ROADS],
    "GIRDER_DEPTH": render.bridge_parts.Girder().depth, "ELEV_DEPTH": wall_parts.BASE_H + wall_parts.ELEV_BODY_D,
    "WIRE_GAP": 2 * render.R.H - catenary_parts.CAT_WIRE_Z - catenary_parts.CAT_WIRE_H,
    "PIER_END_INSET": wall_parts.PIER_END_INSET,
    "EMBED_TOP": render.EMBED_TOP,"BALLAST_TOP_Z": render._BALLAST_SECTION[2][1],
}))
"""

# 壁・高架・橋・橋脚・トンネル・運河・モノレール・車庫のキーの既定値（描く道具の単位）。変えるときは絵が変わる
DEFAULTS = {
    "bridge.box_across": 3.84, "bridge.box_along": 1.6, "bridge.road_box_along": 1.6,
    "bridge.pier_across": 3.2, "bridge.pier_along": 1.6,
    "canal.coping_t": 0.03, "canal.coping_w": 0.35, "canal.wall_bottom": -0.7, "canal.water_half": None, "canal.water_z": -0.45,
    "depot.canal.door_h": 3.317017, "depot.canal.door_w": 7.0, "depot.maglev.door_h": 3.317017, "depot.maglev.door_w": 3.4,
    "depot.monorail.door_h": 3.317017, "depot.monorail.door_w": 3.4, "depot.narrow.door_h": 3.317017,
    "depot.narrow.door_w": 3.0, "depot.outset": 0.1, "depot.rail.door_h": 3.317017, "depot.rail.door_w": 3.4,
    "depot.road.door_h": 3.317017, "depot.road.door_w": 4.6, "depot.tram.door_h": 3.317017, "depot.tram.door_w": 3.2,
    "depot.wall_t": 0.3,
    "elevated.base_h": 0.35, "elevated.body_d": 0.25, "elevated.body_diag_inset": 0.3, "elevated.body_inset": 0.45,
    "expressway.wall_h": 1.1, "expressway.wall_u": 4.55, "expressway.wall_w": 0.4,
    "ledge.h": 0.22, "ledge.u": 4.35, "ledge.w": 0.6,
    "monorail.arm_d": 0.6, "monorail.beam_top": 0.7, "monorail.beam_w": 0.85, "monorail.elev_beam_d": 1.6,
    "monorail.post": 0.7, "monorail.post_u": 4.65, "monorail.susp_beam_bottom": 2.8, "monorail.susp_beam_top": 4.1,
    "pier.across": None, "pier.along": 1.6, "pier.road_across": 9.1,
    "pier.cap_across": None, "pier.cap_d": 0.454545, "pier.cap_end_d": None, "pier.end_inset": None,
    "pier_gate.beam_embed": 0.2, "pier_gate.beam_show": 0.15, "pier_gate.post": 1.0,
    "tunnel.bore_h": 3.482483, "tunnel.bore_half": 3.4, "tunnel.expressway_bore_half": 4.45,
    "tunnel.hood_h": 4.082483, "tunnel.hood_half": 5.0,
    "wall.h": 1.2, "wall.u": 2.15, "wall.w": 0.22,
}


def probe(values=None):
    """values（キー → m）を設定にして読んだ結果。None は設定なし"""
    with tempfile.TemporaryDirectory() as d:
        env = {k: v for k, v in os.environ.items() if not k.startswith("SHEET_")}
        if values is not None:
            env["SHEET_DIMS"] = os.path.join(d, "dims.json")
            with open(env["SHEET_DIMS"], "w", encoding="utf-8") as f:
                json.dump(values, f)
        p = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], env=env, capture_output=True)
    if p.returncode:
        raise AssertionError(p.stderr.decode("utf-8", "replace"))
    line = next(x for x in p.stdout.decode("utf-8").splitlines() if x.startswith("@@"))
    return json.loads(line[2:])


class SheetDimsDefaultsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = probe()

    def test_default_values(self):
        got = {k: v if v is None else round(v, 6) for k, v in self.base["defaults"].items() if k in DEFAULTS}
        self.assertEqual(got, DEFAULTS)

    def test_defaults_pass_the_sign_check(self):
        # 既定値をそのまま設定に書いても読めること（0・負の既定値のキーは ZERO_OK_KEYS・SIGNED_KEYS に要る）
        values = {k: v * UNIT_M for k, v in self.base["defaults"].items() if v is not None}
        self.assertGreater(len(values), 100)
        probe(values)

    def test_sign_allowlists_name_real_keys(self):
        sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
        import sheet_dims
        self.assertLessEqual(sheet_dims.ZERO_OK_KEYS | sheet_dims.SIGNED_KEYS, set(self.base["defaults"]))
        for key in ("rail.foot", "road.curb_w", "crossing.gate_in"):
            probe({key: 0})

    def test_pier_end_inset_zero_is_not_unset(self):
        self.assertIsNone(self.base["PIER_END_INSET"])
        self.assertEqual(probe({"pier.end_inset": 0})["PIER_END_INSET"], 0.0)

    def test_default_ami_ballast_top(self):
        self.assertAlmostEqual(self.base["EMBED_TOP"], 0.178)
        self.assertAlmostEqual(self.base["BALLAST_TOP_Z"], 0.177)

    def test_low_rail_foot_keeps_fastener_height_positive(self):
        self.assertAlmostEqual(probe({"rail.foot": 0.0})["FASTENER_Z1"], 0.151)

    def test_default_rows_and_followers(self):
        b = self.base
        self.assertEqual((b["WALL_RISE"], b["TUNNEL_RISE"], b["CAT_RISE"], b["ELEV_BODY_LOWER"]), (11, 36, 47, 7))
        self.assertEqual((b["SIGN_Z"], b["LAMP_Z"], b["CENTER_ERASE_HALF"], b["CENTER_ERASE_REF"], b["FASTENER_Z1"]),
                         (2.75, 2.15, 0.3, [0.35, 0.55], 0.2))

    def test_rows_grow_only_with_height(self):
        higher = probe({"wall.h": 2.0 * UNIT_M, "tunnel.hood_h": 5.0 * UNIT_M, "catenary.pole_top": 6.0 * UNIT_M})
        for key in ("WALL_RISE", "TUNNEL_RISE", "CAT_RISE"):
            self.assertGreater(higher[key], self.base[key], key)
        lower = probe({"wall.h": 1.0 * UNIT_M, "tunnel.hood_h": 3.0 * UNIT_M})
        self.assertEqual((lower["WALL_RISE"], lower["TUNNEL_RISE"]), (self.base["WALL_RISE"], self.base["TUNNEL_RISE"]))

    def test_followers(self):
        m = probe({"crossing.post_h": 4.0 * UNIT_M, "road.line_w": 0.25 * UNIT_M, "rail.foot": 0.16 * UNIT_M})
        self.assertAlmostEqual(m["SIGN_Z"], 3.75)
        self.assertAlmostEqual(m["LAMP_Z"], 3.15)
        self.assertAlmostEqual(m["CENTER_ERASE_HALF"], 0.35)
        self.assertAlmostEqual(m["CENTER_ERASE_REF"][0], 0.40)
        self.assertAlmostEqual(m["CENTER_ERASE_REF"][1], 0.60)
        self.assertAlmostEqual(m["FASTENER_Z1"], 0.17)

    def test_explicit_crossing_keys(self):
        m = probe({"crossing.post_h": 4.0 * UNIT_M, "road.line_w": 0.25 * UNIT_M, "crossing.sign_z": 3.0 * UNIT_M, "crossing.lamp_z": 2.0 * UNIT_M, "crossing.center_erase_half": 0.4 * UNIT_M})
        self.assertAlmostEqual(m["SIGN_Z"], 3.0)
        self.assertAlmostEqual(m["LAMP_Z"], 2.0)
        self.assertAlmostEqual(m["CENTER_ERASE_HALF"], 0.4)
        self.assertAlmostEqual(m["CENTER_ERASE_REF"][0], 0.45)
        self.assertAlmostEqual(m["CENTER_ERASE_REF"][1], 0.65)

    def test_road_pier_across_reaches_bridge_pier(self):
        for got in probe({"pier.road_across": 3.0 * UNIT_M})["ROAD_PIER"]:
            self.assertAlmostEqual(got, 3.0)

    def test_bridge_box_keys(self):
        m = probe({"bridge.box_across": 3.0 * UNIT_M, "bridge.box_along": 2.0 * UNIT_M, "bridge.road_box_along": 1.0 * UNIT_M})
        for got, want in zip(m["BOXES"], (3.0, 2.0, 1.0)):
            self.assertAlmostEqual(got, want)

    def check_bridges(self, got, rail, road, dressed):
        """AMI の橋の描き分けの、柱の (横切る長さ, 沿う長さ) と、鋼の桁（bridge_dress）の有無"""
        for kind, count, want in (("rail", 9, rail), ("road", 4, road)):
            self.assertEqual([[round(a, 6), round(b, 6), d] for a, b, d in got["BRIDGES"][kind]], [[*want, dressed]] * count, kind)

    def test_default_bridges_have_girders_and_fixed_piers(self):
        self.check_bridges(self.base, (3.84, 1.2), (9.1, 1.6), True)

    def test_dressed_bridge_materials(self):
        self.assertEqual(self.base["BRIDGE_PILLAR"], [True] * 13)
        self.assertEqual(self.base["ROAD_BRIDGE_BASE"], ["base"] * 4)  # 青（girder）だと、端の坂の床の縁まで青くなる

    def test_girder_depth_clears_the_wire_and_follows_the_elevated_deck(self):
        b = self.base
        self.assertAlmostEqual(b["GIRDER_DEPTH"], 0.60)
        self.assertAlmostEqual(b["WIRE_GAP"], 0.992483, places=5)  # 2 段の橋の床から、下を通るトロリ線の上端まで
        self.assertLess(b["GIRDER_DEPTH"], b["WIRE_GAP"])
        m = probe({"elevated.base_h": 0.4 * UNIT_M, "elevated.body_d": 0.3 * UNIT_M})
        self.assertAlmostEqual(m["GIRDER_DEPTH"], 0.7)
        self.assertAlmostEqual(m["GIRDER_DEPTH"], m["ELEV_DEPTH"])

    def test_common_pier_keys_do_not_move_dressed_bridges(self):
        # 鋼の桁の橋の柱は固定（bridge_parts の RAIL_PIER・ROAD_PIER）。高架の橋脚や側壁の寸法、POC の橋の柱のキーには従わない
        m = probe({k: v * UNIT_M for k, v in {"pier.along": 1.4, "pier.across": 3.0, "expressway.wall_u": 4.4,
                                             "bridge.pier_along": 1.3, "bridge.pier_across": 2.9}.items()})
        self.check_bridges(m, (3.84, 1.2), (9.1, 1.6), True)

    def test_each_bridge_key_turns_girders_off(self):
        # 書いたキーの柱だけが動き、残りは前の箱の柱の既定（線路 3.84 × 1.6、道路 9.1 × 1.6）
        for key, rail, road in (("bridge.box_across", (3.0, 1.6), (9.1, 1.6)), ("bridge.box_along", (3.84, 3.0), (9.1, 1.6)),
                                ("bridge.road_box_along", (3.84, 1.6), (9.1, 3.0)), ("bridge.road_girder_d", (3.84, 1.6), (9.1, 1.6)),
                                ("pier.road_across", (3.84, 1.6), (3.0, 1.6))):
            with self.subTest(key):
                self.check_bridges(probe({key: 3.0 * UNIT_M}), rail, road, False)

    def test_ballast_height_moves_ami_ballast_top(self):
        m = probe({"rail.ballast_h": 0.25 * UNIT_M})
        self.assertAlmostEqual(m["EMBED_TOP"], 0.25)
        self.assertAlmostEqual(m["BALLAST_TOP_Z"], 0.249)


if __name__ == "__main__":
    unittest.main()
