"""icons.py が、建てるメニューに出さない旧の建物（catalog.MENU_HIDDEN_BUILDINGS）のアイコン・カーソルを書き落とさないこと（#1971）。Blender なし。"""
import glob
import os
import sys
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
import ami_dat  # noqa: E402
import catalog  # noqa: E402
import icon_info  # noqa: E402

# 落とす前の dat を作る関数（ami_dat.main が _without_tool を通す物）
GENERATORS = {**{n: ami_dat.ground_vehicle_dat_text for n in catalog.GROUND_VEHICLES},
              **{n: ami_dat.airport_terminal_dat_text for n in catalog.AIRPORT_TERMINALS if n in catalog.MENU_HIDDEN_BUILDINGS}}


def icon_of(text):
    return next(line.split("=", 1)[1] for line in text.splitlines() if line.startswith("icon="))


class HiddenIconTest(unittest.TestCase):
    def test_restored_icon_is_the_dropped_one(self):
        self.assertEqual(set(GENERATORS), set(catalog.MENU_HIDDEN_BUILDINGS))
        for name in catalog.MENU_HIDDEN_BUILDINGS:
            with self.subTest(name=name):
                d = icon_info.read_dat(os.path.join(AMI, "src", name + ".dat"))
                self.assertNotIn("icon", d)
                self.assertEqual(icon_info.restore_hidden_icon(d)["icon"], icon_of(GENERATORS[name](name)))

    def test_every_cursor_has_an_icon_to_draw(self):
        # icons.py は icon の無い物を丸ごと飛ばすので、cursor だけの dat があると、描き直しでその絵が空になる
        for path in sorted(glob.glob(os.path.join(AMI, "src", "*.dat"))):
            d = icon_info.restore_hidden_icon(icon_info.read_dat(path))
            if d.get("cursor", "-") != "-":
                with self.subTest(dat=os.path.basename(path)):
                    self.assertNotEqual(d.get("icon", "-"), "-")


if __name__ == "__main__":
    unittest.main()
