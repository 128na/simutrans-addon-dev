"""アイコンの札の字が icon_font.bdf に無いとき、描く前に止まる確かめ（#896）。Blender なし。"""
import os
import sys
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
import icon_info  # noqa: E402

DAT = dict(name="ami_rail_ballast_old", obj="way", icon="x.0.0", topspeed="160")


class IconGlyphTest(unittest.TestCase):
    def test_known_glyphs_pass(self):
        icon_info.stop_on_missing_glyphs([DAT])  # 160 は数字の並び、旧 は bdf にある

    def test_dat_without_icon_is_skipped(self):
        icon_info.stop_on_missing_glyphs([{"name": "ami_crossing", "obj": "crossing"}])

    def test_missing_glyph_stops_and_names_it(self):
        saved = icon_info.glyphs().pop("旧")
        try:
            with self.assertRaises(SystemExit) as cm:
                icon_info.stop_on_missing_glyphs([DAT])
            msg = str(cm.exception)
            self.assertIn("ami_rail_ballast_old", msg)
            self.assertIn("旧", msg)
            self.assertIn("icon_font.bdf", msg)
        finally:
            icon_info.glyphs()["旧"] = saved

    def test_missing_glyphs_lists_each_once(self):
        saved = icon_info.glyphs().pop("旧")
        try:
            info = icon_info.describe(DAT)
            parts = icon_info.icon_parts(info)
            self.assertEqual(icon_info.missing_glyphs(parts, icon_info.plate_label(info)), ["旧"])
        finally:
            icon_info.glyphs()["旧"] = saved


if __name__ == "__main__":
    unittest.main()
