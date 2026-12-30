"""icons.py が、建てるメニューに出さない旧の建物（catalog.MENU_HIDDEN_BUILDINGS）のアイコン・カーソルを書き落とさないこと（#1971）。Blender なし。"""
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  icons.py と sheetlib も読む。下の patch.dict が外すと読み直せないので、先に読む

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")
import ami_dat  # noqa: E402
import catalog  # noqa: E402
import icon_info  # noqa: E402

# 落とす前の dat を作る関数（ami_dat.main が _without_tool を通す物）
GENERATORS = {**{n: ami_dat.ground_vehicle_dat_text for n in catalog.GROUND_VEHICLES},
              **{n: ami_dat.airport_terminal_dat_text for n in catalog.AIRPORT_TERMINALS if n in catalog.MENU_HIDDEN_BUILDINGS}}


def load_icons():
    """bpy を差し替えて blender/icons.py を読む（ICONS_CONFIG の無い AMI の形）。読んだ後は sys.modules・sys.path・環境変数を戻す"""
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n in ("icons", "sheetlib") or n.startswith("sheetlib.")}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", list(sys.path)), \
                mock.patch.dict(os.environ):
            os.environ.pop("ICONS_CONFIG", None)
            import icons
        return icons
    finally:
        for n in [n for n in sys.modules if n in ("icons", "sheetlib") or n.startswith("sheetlib.")]:
            del sys.modules[n]
        sys.modules.update(saved)


def icon_of(text):
    return next(line.split("=", 1)[1] for line in text.splitlines() if line.startswith("icon="))


class HiddenIconTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dats = load_icons().read_dats()  # icons.py が描く物を決めるのに使う読み方そのもの

    def test_restored_icon_is_the_dropped_one(self):
        self.assertEqual(set(GENERATORS), set(catalog.MENU_HIDDEN_BUILDINGS))
        for name in catalog.MENU_HIDDEN_BUILDINGS:
            with self.subTest(name=name):
                self.assertNotIn("icon", icon_info.read_dat(os.path.join(AMI, "src", name + ".dat")))
                self.assertEqual(self.dats[name].get("icon"), icon_of(GENERATORS[name](name)))

    def test_every_cursor_has_an_icon_to_draw(self):
        # icons.py は icon の無い物を丸ごと飛ばすので、cursor だけの物があると、描き直しでその絵が空になる
        for name, d in self.dats.items():
            if "cursor" in d:
                with self.subTest(name=name):
                    self.assertIn("icon", d)


if __name__ == "__main__":
    unittest.main()
