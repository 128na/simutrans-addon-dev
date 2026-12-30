"""駅の物（停留所・駅・車庫・拡張の building の dat）の waytype が、名前の頭の決まりと合うか（#1116・#1126。Blender は使わない）。

waytype を取り違えると、置けるメニューが変わる（#1116: 路面電車のホームが在来線の駅のメニューに並んだ）。
期待は実装（ami_dat）から導かず、ここの表で書く。物を足して名前の頭が表に無ければ落ちる（表に足して waytype を決める）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import glob
import os
import unittest

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
STATION_TYPES = ("stop", "depot", "extension")
# 名前の頭 -> waytype。路面電車のホーム・車庫は tram_track（pak128 の路面軌道のメニューに並ぶ）
WAYTYPE_BY_HEAD = {
    "ami_air_": "air",
    "ami_airport_": "air",
    "ami_control_tower": "air",
    "ami_canal_": "water",
    "ami_ground_": "air",
    "ami_guideway_": "monorail_track",
    "ami_hangar_": "air",
    "ami_heliport": "air",
    "ami_runway_": "air",
    "ami_maglev_": "maglev_track",
    "ami_monorail_": "monorail_track",
    "ami_narrow_": "narrowgauge_track",
    "ami_rail_": "track",
    "ami_road_": "road",
    "ami_ropeway_": "monorail_track",
    "ami_stop_": "road",
    "ami_tollgate_": "road",
    "ami_tram_": "tram_track",
}
# 名前の頭の決まりから外れる物。新交通の駅の橋は道路の升のバス停、階段は歩道（船の way）の升の停留所（#1766）
WAYTYPE_BY_NAME = {
    "ami_guideway_footbridge": "road",
    "ami_guideway_footbridge_stairs_right": "water",
    "ami_guideway_footbridge_stairs_left": "water",
}


def station_objects(path):
    """dat の中の駅の物の (name, waytype)。物は行頭の「-」で区切る"""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    fields = {}
    for line in lines + ["-"]:
        if line.startswith("-"):
            if fields.get("obj", "").lower() == "building" and fields.get("type", "").lower() in STATION_TYPES:
                yield fields.get("name", ""), fields.get("waytype", "")
            fields = {}
        elif "=" in line:
            key, value = line.split("=", 1)
            fields[key.strip().lower()] = value.strip()


class StationWaytypeTest(unittest.TestCase):
    def test_waytype_follows_name(self):
        used = {}
        for folder in ("src", "src256"):
            for path in sorted(glob.glob(os.path.join(ADDON, folder, "*.dat"))):
                for name, waytype in station_objects(path):
                    with self.subTest(folder=folder, name=name):
                        heads = [h for h in WAYTYPE_BY_HEAD if name.startswith(h)]
                        self.assertEqual(len(heads), 1, "名前の頭が WAYTYPE_BY_HEAD に無い")
                        self.assertEqual(waytype, WAYTYPE_BY_NAME.get(name, WAYTYPE_BY_HEAD[heads[0]]))
                        used.setdefault(folder, set()).add(heads[0])
        # dat を読めていないと上の確かめが何も見ずに通るので、各フォルダで見つかることと、表の全部の行に当たる物があることも見る
        # （空港の物は src256/ に無いので、全部の行は src/ と合わせて見る）
        for folder in ("src", "src256"):
            with self.subTest(folder=folder):
                self.assertTrue(used.get(folder))
        with self.subTest("表の行"):
            self.assertEqual(set().union(*used.values()), set(WAYTYPE_BY_HEAD))


if __name__ == "__main__":
    unittest.main()
