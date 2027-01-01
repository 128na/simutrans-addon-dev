"""細い用水路の暗渠（#1802）を足しても、水の way と道・線路の踏切が今の絵のままかを、dat の値で確かめる。

本体の dataobj/crossing_logic.cc の compare_crossing・get_crossing の写し（本体 c0e87f65a）で、道・線路の速さと水の速さの全部の組を、
暗渠と運河の踏切の写しを足す前後で比べる。本体は時代で使える踏切を絞る（is_available）ので、登場年・引退年の区切りごとの年で比べる。
pak128 の水路の踏切は値をここに持つ（refs は CI に無い）。"""
import functools
import glob
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "blender"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "blender"))
sys.path.insert(0, os.path.join(HERE, "checks"))
import catalog  # noqa: E402
from crossing_select import PAK128_WATER, compare, select  # noqa: E402

# (名前, waytype[0], speed[0], speed[1], 登場年, 引退年, 絵)
PAK128 = [c[:6] + (c[0],) for c in PAK128_WATER]
CANAL_SPEED = 60  # 運河の踏切の水の側の速さ
FOOT_SPEED = 2  # 歩道・石段の路地の道の速さの上限。ここまでは、生活道路の跳ね橋の代わりに専用の石の橋が出る（#2126）
LANE_SPEED = 30  # 土の道・里道の踏切の道の速さの上限（#2136）
SPEEDS = list(range(0, 601)) + [65535]
WATERS = [s for s in list(range(0, 201)) + [65535] if s != catalog.DITCH_SPEED]  # ちょうど同じ速さは防げない（docs/objects/ditch.md）


def water_crossings():
    out = list(PAK128)
    for path in glob.glob(os.path.join(HERE, "src", "ami_crossing_*.dat")):
        with open(path, encoding="utf-8") as f:
            d = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line and not line.startswith("#"))
        if d.get("waytype[1]") == "water":
            out.append((d["name"], d["waytype[0]"], int(d["speed[0]"]), int(d["speed[1]"]), int(d["intro_year"]),
                        int(d.get("retire_year", 2999)), d["openimage[ns][0]"].split(".")[0]))
    return out


def years(crossings):
    """使える踏切が変わる区切りの年（いちばん早い年の前を含む）"""
    edges = {c[4] for c in crossings} | {c[5] for c in crossings if c[5] < 2999}
    return sorted(edges | {min(edges) - 1})


def chosen(sorted_crossings, speed, water):
    """(絵, 道の側の上限, 水の側の上限)。踏切が無ければ None"""
    c = select(sorted_crossings, speed, water)
    if c is None:
        return None
    # 速い水の way の水の側の上限は 62 まで上がる（docs/objects/ditch.md の残る制限）
    cap = min(water, c[3])
    return (c[6], min(speed, c[2]), CANAL_SPEED if water > catalog.DITCH_SPEED and cap > CANAL_SPEED else cap)


def changed(crossings):
    """足す前と絵か上限が変わる (年, waytype, 水の速さ, 道の速さ) の並び"""
    added = set(catalog.DITCH_CROSSINGS) | set(catalog.CANAL_CROSSING_COPIES) | set(catalog.FOOT_CANAL_CROSSINGS)
    out = []
    for waytype in ("road", "track"):
        ordered = sorted((c for c in crossings if c[1] == waytype), key=functools.cmp_to_key(compare))
        seen = set()
        for year in years(crossings):
            after = [c for c in ordered if c[4] <= year < c[5]]
            before = [c for c in after if c[0] not in added]
            key = tuple(c[0] for c in after)
            if not before or key in seen:  # 足す前に踏切が無い年は、比べる物が無い
                continue
            seen.add(key)
            for water in WATERS:
                for speed in SPEEDS:
                    now = chosen(after, speed, water)
                    if now and now[0] in catalog.FOOT_CANAL_CROSSINGS and speed <= FOOT_SPEED:  # 意図した絵の替わり（#2126）
                        now = ("ami_crossing_canal_road_local",) + now[1:]
                    if now and now[0] in catalog.LANE_CANAL_CROSSINGS and speed <= LANE_SPEED:  # 意図した絵の替わり（#2136）
                        now = ("ami_crossing_canal_road_local",) + now[1:]
                    if chosen(before, speed, water) != now:
                        out.append((year, waytype, water, speed))
    return out


class DitchCrossingTest(unittest.TestCase):
    def test_dats(self):
        names = {c[0] for c in water_crossings()}
        self.assertEqual(set(catalog.DITCH_CROSSINGS) - names, set())
        self.assertEqual(set(catalog.CANAL_CROSSING_COPIES) - names, set())

    def test_ditch_picks_own_crossing(self):
        """用水路の速さの水では、道・線路ごとに自分の暗渠の絵が選ばれる"""
        crossings = water_crossings()
        for name in catalog.DITCH_CROSSINGS:
            own = next(c for c in crossings if c[0] == name)
            ordered = sorted((c for c in crossings if c[1] == own[1] and c[4] <= 2000 < c[5]), key=functools.cmp_to_key(compare))
            got = select(ordered, own[2], catalog.DITCH_SPEED)
            # 同じ速さの道は 1 つの暗渠に決まる（名前の順）ので、速さと水の側が自分と同じ暗渠であることを見る
            self.assertEqual((got[2], got[3], got[6].endswith("_ditch")), (own[2], own[3], True), name)

    def test_foot_canal_selection(self):
        """歩道・石段の路地（#2126）と土の道・里道（#2136）は道の速さで専用の橋を選ぶ。絵も自分のシート（跳ね橋の絵に戻ると落ちる）"""
        ordered = sorted((c for c in water_crossings() if c[1] == "road" and c[4] <= 2000 < c[5]), key=functools.cmp_to_key(compare))
        for speed, water, art in ((1, 30, "ami_crossing_road_sidewalk_canal"), (2, 30, "ami_crossing_road_stone_steps_canal"),
                                  (2, 20, "CrossingRoadWater"),
                                  (20, 30, "ami_crossing_road_narrow_dirt_canal"), (30, 30, "ami_crossing_road_narrow_paved_canal")):  # 後の 2 つは #2136
            with self.subTest(speed=speed, water=water):
                self.assertEqual(select(ordered, speed, water)[6], art)

    def test_narrow_water_selection(self):
        """狭軌 × 水路（#1952）は、水の速さごとに自分の絵と狭軌の速さの踏切が選ばれる（waytype[0] が水路）"""
        narrow = []
        for path in glob.glob(os.path.join(HERE, "src", "ami_crossing_narrow_*.dat")):
            with open(path, encoding="utf-8") as f:
                d = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line and not line.startswith("#"))
            if d["waytype[0]"] == "water":
                narrow.append((d["name"], "water", int(d["speed[0]"]), int(d["speed[1]"]), 1900, 2999))
        ordered = sorted(narrow, key=functools.cmp_to_key(compare))
        for water, suffix in ((1, "_water_sidewalk"), (20, "_canal"), (30, "_canal"), (60, "_canal"), (catalog.DITCH_SPEED, "_ditch"),
                              (62, "_canal_fast"), (200, "_canal_fast")):
            for speed, way in ((30, "wood"), (60, "ballast")):
                with self.subTest(water=water, narrow=speed):
                    self.assertEqual(select(ordered, water, speed)[0], f"ami_crossing_narrow_{way}{suffix}")

    def test_existing_crossings_unchanged(self):
        self.assertEqual(changed(water_crossings())[:5], [])

    def test_detects_missing_copies(self):
        """写しを抜くと変わる組が出る（検査が変化を拾えることの確かめ）"""
        self.assertTrue(changed([c for c in water_crossings() if c[0] not in catalog.CANAL_CROSSING_COPIES]))


if __name__ == "__main__":
    unittest.main()
