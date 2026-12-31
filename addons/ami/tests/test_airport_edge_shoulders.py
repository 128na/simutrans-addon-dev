"""斜めの誘導路の路肩の道（#1865。ami_taxiway_shoulder_diag_* など 18 本）の、つながる向きごとの役目と dat と絵を見る（Blender は使わない）。

役目の期待は、docs/objects/airport.md の「斜めの路肩の道」の表から直に書く。絵は src/ の PNG を dat のキーで並べ、誘導路との間に地面が見えないことを見る。
"""
import functools
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "blender")]
import ami_dat  # noqa: E402
import catalog  # noqa: E402
from test_airport_marks import A  # noqa: E402

CELL = 256
KEY = (231, 255, 255)
TAXI = "ami_taxiway_large"
BIT = {"n": 1, "e": 2, "s": 4, "w": 8}
OPPOSITE = {"nw": "se", "se": "nw", "ne": "sw", "sw": "ne"}


def mask(text):
    return sum(BIT[c] for c in text)


def roles(kind, side):
    return {r: [p[0] for p in parts] for r, parts in A._edge_role_table(kind, side).items()}


@functools.lru_cache(maxsize=None)
def dat(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf8") as f:
        return dict(line.rstrip("\n").split("=", 1) for line in f if "=" in line and not line.startswith("#"))


@functools.lru_cache(maxsize=None)
def picture(name):
    with Image.open(os.path.join(SRC, name + ".png")) as im:
        return np.array(im.convert("RGB"))


def cell(name, key):
    """dat のキーが指すセルの RGB。絵の無いキーは None"""
    m = re.match(r"(\w+)\.(\d+)\.(\d+)", dat(name).get(key, "-"))
    if not m:
        return None
    r, c = int(m[2]) * CELL, int(m[3]) * CELL
    return picture(m[1])[r:r + CELL, c:c + CELL]


def compose(items, size=1024):
    """[(x, y, 道, キー)] を、奥の絵を全部、手前の絵を全部の順に重ねた絵と、描いた所"""
    out, on = np.zeros((size, size, 3), np.uint8), np.zeros((size, size), bool)
    for part in ("", "front"):
        for x, y, name, key in sorted(items, key=lambda t: (t[0] + t[1], t[0])):
            c = cell(name, part + key)
            if c is None:
                continue
            ys, xs = np.nonzero((c != KEY).any(2))
            yy, xx = ys + size // 2 - 128 + (x + y) * 32, xs + size // 2 - 128 + (x - y) * 64
            ok = (yy >= 0) & (yy < size) & (xx >= 0) & (xx < size)
            out[yy[ok], xx[ok]], on[yy[ok], xx[ok]] = c[ys[ok], xs[ok]], True
    return out, on


class RoleTest(unittest.TestCase):
    def test_names(self):
        self.assertEqual(catalog.AIRPORT_EDGE_SHOULDERS, {
            "ami_taxiway_shoulder_diag_nw": ("diag", "nw"), "ami_taxiway_shoulder_diag_ne": ("diag", "ne"),
            "ami_taxiway_shoulder_diag_se": ("diag", "se"), "ami_taxiway_shoulder_diag_sw": ("diag", "sw"),
            "ami_taxiway_shoulder_acute_back": ("acute", "back"), "ami_taxiway_shoulder_acute_front": ("acute", "front"),
            "ami_runway_shoulder_acute_back": ("rw_acute", "back"), "ami_runway_shoulder_acute_front": ("rw_acute", "front"),
            "ami_runway_shoulder_obtuse_back": ("rw_obtuse", "back"), "ami_runway_shoulder_obtuse_front": ("rw_obtuse", "front"),
            "ami_taxiway_shoulder_short_back": ("short_acute", "back"), "ami_taxiway_shoulder_short_front": ("short_acute", "front"),
            "ami_runway_shoulder_short_back": ("rw_short_acute", "back"), "ami_runway_shoulder_short_front": ("rw_short_acute", "front"),
            "ami_taxiway_shoulder_acute_bare_back": ("bare_acute", "back"), "ami_taxiway_shoulder_acute_bare_front": ("bare_acute", "front"),
            "ami_taxiway_shoulder_end_nw": ("end", "nw"), "ami_taxiway_shoulder_end_ne": ("end", "ne"),
            "ami_taxiway_shoulder_end_se": ("end", "se"), "ami_taxiway_shoulder_end_sw": ("end", "sw")})

    def test_diagonal_sides(self):
        for side, far in OPPOSITE.items():
            with self.subTest(side=side):
                want = {mask(side): ["mid"], mask(far): [], mask("ns"): ["convex"], mask("ew"): ["convex"]}
                want.update({mask(c): ["mid"] for c in side})
                want.update({mask(c): ["obtuse"] for c in far})
                self.assertEqual(roles("diag", side), want)

    def test_diagonal_end_draws_toward_the_partner_tile_only(self):
        # 端の部品は、外の向き 1 つと、そこへ内の向きを足したつながり方だけに絵がある。内の向き 1 つ（相手の升）は絵なし
        for side, far in OPPOSITE.items():
            with self.subTest(side=side):
                drawn = {k for k, v in roles("end", side).items() if v}
                self.assertEqual(drawn, {mask(c) for c in side} | {mask(c + i) for c in side for i in far})

    def test_diagonal_end_stops_at_the_pavement_corner(self):
        # つながる相手が曲がる向きなら、角で止める絵（end_w・end_n）。向き 1 つは伸びる絵（end）
        corner = {"nw": {"ns": "end_w", "sw": "end_w", "ne": "end_n", "ew": "end_n"},
                  "ne": {"ns": "end_w", "es": "end_w", "nw": "end_n", "ew": "end_n"},
                  "se": {"ns": "end_w", "ne": "end_w", "sw": "end_n", "ew": "end_n"},
                  "sw": {"ns": "end_w", "nw": "end_w", "es": "end_n", "ew": "end_n"}}
        for side, want in corner.items():
            with self.subTest(side=side):
                got = roles("end", side)
                self.assertEqual({mask(c): got[mask(c)] for c in want}, {mask(c): [k] for c, k in want.items()})

    def test_one_tile_ends_use_every_single_direction(self):
        for kind in ("acute", "rw_acute", "rw_obtuse", "short_acute", "rw_short_acute", "bare_acute"):
            for side in ("back", "front"):
                with self.subTest(kind=kind, side=side):
                    self.assertEqual(roles(kind, side), {mask(c): [kind] for c in "nesw"})


class DatTest(unittest.TestCase):
    def test_values(self):
        speed = {"diag": 11, "acute": 9, "rw_acute": 9, "rw_obtuse": 9, "short_acute": 9, "rw_short_acute": 9, "end": 9, "bare_acute": 9}   # 直線の路肩 10 より、斜めは速く、端の 1 升は遅い（敷く順の決まり）
        for name, (kind, _) in catalog.AIRPORT_EDGE_SHOULDERS.items():
            with self.subTest(name=name):
                d = dat(name)
                self.assertEqual((d["obj"], d["waytype"], d["system_type"], d["topspeed"]), ("way", "air", "0", str(speed[kind])))
                self.assertEqual({k for k in d if k.startswith("image[")}, {f"image[{k}][{s}]" for k in (
                    "-", "n", "s", "e", "w", "ns", "ew", "nw", "ne", "sw", "se", "nse", "new", "nsw", "sew", "nsew") for s in (0, 1)})


class PictureTest(unittest.TestCase):
    # 斜めの誘導路の 2 升（つながる向き, x, y）、次の組へのずれ、側 → 内の升
    LINES = [((("se", 0, 0), ("nw", 1, 0)), (1, -1), {"nw": (0, -1), "se": (1, 1)}),
             ((("ne", 0, 0), ("sw", 1, 0)), (1, 1), {"ne": (1, -1), "sw": (0, 1)})]

    def test_no_ground_between_the_taxiway_and_the_shoulders(self):
        for season in (0, 1):
            for pair, (dx, dy), sides in self.LINES:
                items = []
                for k in range(-3, 4):
                    items += [(x + k * dx, y + k * dy, TAXI, f"diagonal[{r}][{season}]") for r, x, y in pair]
                    items += [(x + k * dx, y + k * dy, f"ami_taxiway_shoulder_diag_{s}", f"image[{s}][{season}]") for s, (x, y) in sides.items()]
                on = compose(items)[1]
                on = on if dy < 0 else on.T                      # 画面で横に延びる向きにそろえる
                mid = on[:, 512 - 64:512 + 64]
                widths = set()
                for col in mid.T:
                    ys = np.nonzero(col)[0]
                    widths.add(len(ys))
                    with self.subTest(sides=tuple(sides), season=season):
                        self.assertEqual(len(ys), ys.max() - ys.min() + 1)   # 穴が無い
                # 舗装 26.4m と両側 8.8m = 44m。1 升 26.4m は、斜めに測って画面の縦 45.3px・横 90.5px
                want = 44 / 26.4 * (64 if dy < 0 else 128) / 2 ** 0.5
                self.assertTrue(all(abs(w - want) <= 3 for w in widths), (widths, want))

    def test_one_tile_end_pictures_are_not_empty(self):
        ends = [n for n, (kind, _) in catalog.AIRPORT_EDGE_SHOULDERS.items() if kind not in ("diag", "end")]
        self.assertEqual(len(ends), 12)
        for name in ends:
            for key in "nesw":
                for season in (0, 1):
                    with self.subTest(name=name, key=key, season=season):
                        cells = (cell(name, f"{part}image[{key}][{season}]") for part in ("", "front"))
                        self.assertTrue(any(c is not None and (c != KEY).any() for c in cells))

    def test_bare_acute_has_no_tongue(self):
        """舌の無い版（#2023）は、元の鋭い角の端より絵が小さい"""
        def drawn(name, key):
            return sum(int((c != KEY).any(2).sum()) for c in (cell(name, f"{part}image[{key}][0]") for part in ("", "front")) if c is not None)
        for side in ("back", "front"):
            sizes = [(drawn(f"ami_taxiway_shoulder_acute_bare_{side}", k), drawn(f"ami_taxiway_shoulder_acute_{side}", k)) for k in "nesw"]
            with self.subTest(side=side, sizes=sizes):
                self.assertTrue(all(b <= a for b, a in sizes))
                self.assertTrue(any(b < a for b, a in sizes))

    def test_taxiway_alone_has_no_shoulder_grey(self):
        a, on = compose([(k + x, y - k, TAXI, f"diagonal[{r}][0]") for k in range(-3, 4) for r, x, y in self.LINES[0][0]])
        grey = on & (a.max(2) >= 112) & (np.ptp(a.astype(int), 2) < 25)
        self.assertEqual(int(grey.sum()), 0)

    def test_runway_obtuse_corner_is_cut_along_the_edge_line(self):
        """滑走路の縁の内側へ diag の端の升が塗る路肩を、滑走路の路肩の端の手前の絵が舗装と縁の線に戻す（#1865）"""
        def grey(a):     # 路肩の地の色と粒（白線の縁の混ざった灰色は数えない）
            return (a == (150, 148, 146)).all(2) | (a == (142, 140, 138)).all(2)
        name = "ami_runway_shoulder_obtuse_front"
        for key, side, end in (("w", "sw", "s"), ("n", "ne", "e")):
            for season in (0, 1):
                with self.subTest(key=key, season=season):
                    before = compose([(1, 1, f"ami_taxiway_shoulder_diag_{side}", f"image[{end}][{season}]")])[0]
                    after, on = compose([(0, 0, name, f"frontimage[{key}][{season}]")])
                    self.assertTrue((on & grey(before)).any())           # 塗り替える所に路肩がある
                    # 夏は路肩の色を描かない。雪は路肩の角まで塗り直す（直しが戻ると、ここと下限で落ちる）
                    self.assertEqual(bool((on & grey(after)).any()), bool(season))
                    self.assertGreater(int(on.sum()), 150 if season else 0)
                    self.assertTrue((after[on].min(1) >= 200).any())     # 縁の線が続く
                    # 飛行機より後に描かれるので、広げない。雪だけは、手前の絵が角まで路肩の灰色を描いて、白線の近くまで食い込む雪を塗り直すので、
                    # 灰色を許し、その分だけ広い（#2087）
                    self.assertLess(int(on.sum()), 220 if season else 100)


class FrontOverhangTest(unittest.TestCase):
    """手前の絵は飛行機より後に描かれるので、先に描かれる隣の升に掛かると、そこを通る飛行機の翼に舗装の筋が出る（#1865）。
    その画素を升ごとに数え、分かっている残りだけであることを見る。後に描かれる升に掛かる分は、その升の飛行機が上に描かれるので数えない"""

    # (物, キー) → {先に描かれる升: 画素}。どれも持ち分を上へ 2 行広げた余り（AIRPORT_RISE）で、わざと見せる絵ではない
    NORTH = {(0, -1): 13}       # 後から描かれる地面に掛かる 1〜2px。消すと、路肩の無い誘導路の角に地面の点線が出る（_clear_north）
    KNOWN = {
        (TAXI, "frontdiagonal[ne]"): NORTH, (TAXI, "frontimage[nse1]"): NORTH, (TAXI, "frontimage[new1]"): NORTH,
        (TAXI + "_apron", "frontdiagonal[nw]"): {(0, -1): 2, (-1, 0): 4, (-1, 1): 27},
        # 路肩の帯（鈍い角・鋭い角）の上の縁の余り。まだ削っていない
        ("ami_taxiway_shoulder_diag_ne", "frontimage[w]"): {(-1, 1): 60},
        ("ami_taxiway_shoulder_diag_sw", "frontimage[n]"): {(0, -1): 60},
        # 斜めの端（#1928）は斜めの帯の上の縁と同じ余り
        **{("ami_taxiway_shoulder_end_nw", f"frontimage[{k}]"): {(-1, 1): 60} for k in ("ew", "w", "n", "ne")},
        **{(f"ami_{way}_front", key): tiles for way in ("taxiway_shoulder_acute", "runway_shoulder_acute", "taxiway_shoulder_acute_bare") for key, tiles in (
            ("frontimage[w]", {(0, -1): 4}), ("frontimage[n]", {(-1, 0): 4, (-1, 1): 101}))},
    }

    def test_only_the_known_pixels_cover_tiles_drawn_before(self):
        got, seen = {}, 0
        for name in (TAXI, TAXI + "_apron", "ami_runway_large", *catalog.AIRPORT_EDGE_SHOULDERS):
            for key in dat(name):
                c = cell(name, key) if key.startswith("front") else None
                if c is None:
                    continue
                seen += 1
                ys, xs = np.nonzero((c != KEY).any(2))
                a, b = (xs + 0.5 - 128) / 64, (ys + 0.5 - A.ROAD_CY) / 32 + 1
                u, v = np.floor((b + a) / 2).astype(int), np.floor((b - a) / 2).astype(int)
                before = (u + v < 0) | ((u + v == 0) & (u < 0))
                tiles = {}
                for tile in zip(u[before].tolist(), v[before].tolist()):
                    tiles[tile] = tiles.get(tile, 0) + 1
                if tiles:
                    got[name, key] = tiles
        self.assertGreater(seen, 60)
        self.assertEqual(got, {(name, f"{key}[{s}]"): tiles for (name, key), tiles in self.KNOWN.items() for s in (0, 1)})

    def test_no_ground_shows_where_the_front_picture_was_cut(self):
        """滑走路から直に斜めに出る口（西へ出て北へ曲がる）。升ごとに地面・奥の絵の順に敷き、削った所に地面が出ないことを見る"""
        ground = A._ground_mask(None) > 0
        ways = {(0, y): ("ami_runway_large", "image[ns]") for y in range(-3, 4)}
        ways[0, 0] = ("ami_runway_large", "image[nsw1]" if A._switch_ends("nsw1")[1] == "s" else "image[nsw2]")
        for k in range(3):
            ways[-1 - k, -k] = (TAXI, "diagonal[ne]")
            ways[-1 - k, -1 - k] = (TAXI, "diagonal[sw]")
        for season in (0, 1):
            bare = np.zeros((1024, 1024), bool)      # 地面が見えているか。升 (0, 0) のセルの左上を (384, 384) に置く
            for part in ("", "front"):
                for x, y in sorted(((x, y) for x in range(-4, 3) for y in range(-4, 3)), key=lambda t: (t[0] + t[1], t[0])):
                    at = 384 + (x + y) * 32, 384 + (x - y) * 64
                    if min(at) < 0 or max(at) > 1024 - CELL:
                        continue
                    here = bare[at[0]:at[0] + CELL, at[1]:at[1] + CELL]
                    if not part:
                        here[ground] = True
                    c = cell(ways[x, y][0], f"{part}{ways[x, y][1]}[{season}]") if (x, y) in ways else None
                    if c is not None:
                        here[(c != KEY).any(2)] = False
            for k in (0, 1):      # 斜めの升 ne (-1 - k, -k) の、北の升と三角の境のまわり
                r, q = 384 + (-1 - 2 * k) * 32 + A.ROAD_CY, 384 - 64 + 192
                with self.subTest(season=season, k=k):
                    self.assertFalse(bare[r - 7:r + 1, q:q + 12].any())


class RunwaySwitchPictureTest(unittest.TestCase):
    """大型の滑走路の分岐の絵のセルは、夏も雪も、T 字のセルと輪郭が同じで、線が違う（#1865）"""

    def test_same_outline_as_the_t_junction(self):
        for season in (0, 1):
            for key in ("nse", "new", "nsw", "sew"):
                tee = cell("ami_runway_large", f"image[{key}][{season}]")
                for n in (1, 2):
                    with self.subTest(key=key, n=n, season=season):
                        got = cell("ami_runway_large", f"image[{key}{n}][{season}]")
                        np.testing.assert_array_equal((got != KEY).any(2), (tee != KEY).any(2))
                        self.assertTrue((got != tee).any())


class JogBandTest(unittest.TestCase):
    """nw の向きの帯（diag_se の帯を借りる。#2030）は、舗装が帯の下にあるので、暗い縁と灰色が下（誘導路の側）、雪が上（外の側）"""

    def rows(self, season):
        c = cell("ami_taxiway_shoulder_jog_back_nw", f"frontimage[ns][{season}]")
        on = (c != KEY).any(2)
        ys = np.nonzero(on.sum(1))[0]
        return [c[y][on[y]].astype(float).mean(0) for y in ys]

    def test_dark_edge_faces_the_taxiway(self):
        rows = self.rows(0)
        self.assertLess(rows[-1].sum(), rows[len(rows) // 2].sum())
        self.assertGreaterEqual(rows[0].sum(), rows[len(rows) // 2].sum() - 3)

    def test_snow_is_outside(self):
        rows = self.rows(1)
        self.assertGreater(rows[0].sum(), rows[-1].sum() + 150)


class JogCutTest(unittest.TestCase):
    """縦向きの帯（sw・ne。#2060）は、両端がまっすぐの舗装の縁の傾き（2 画素で 1 段）で切れ、雪の絵の切り口は路肩の灰色で、白が出ない"""

    def test_ends_follow_the_pavement_edges(self):
        for d in ("sw", "ne"):
            for season in (0, 1):
                c = cell(f"ami_taxiway_shoulder_jog_back_{d}", f"frontimage[ew][{season}]")
                on = (c != KEY).any(2)
                xs = np.nonzero(on.sum(0) > 8)[0]
                if d == "ne":      # 舗装の側（折れ目）を右にそろえる
                    xs = xs[::-1]
                ys = [np.nonzero(on[:, x])[0] for x in xs[2:-2]]
                top, bottom = [y[0] for y in ys], [y[-1] for y in ys]
                with self.subTest(d=d, season=season):
                    self.assertAlmostEqual(top[-1] - top[0], len(ys) / 2, delta=2)
                    self.assertAlmostEqual(bottom[0] - bottom[-1], len(ys) / 2, delta=2)
                    if season:
                        for x, y in zip(xs[2:-2], ys):
                            self.assertLess(c[y[0] + 1, x].astype(int).sum(), 600)
                            self.assertLess(c[y[-1] - 1, x].astype(int).sum(), 600)

    def test_snow_ends_of_the_horizontal_bands(self):
        """横向きの帯の雪（se・nw。#2071）は、舗装の側へ 1 行ごとに左右 2 画素ずつ広がる台形で、両端の切り口に雪の白が出ない"""
        for name, d in (("front_se", "se"), ("back_nw", "nw")):
            c = cell(f"ami_taxiway_shoulder_jog_{name}", "frontimage[ew][1]")
            on = (c != KEY).any(2)
            rows = [y for y in np.nonzero(on.any(1))[0] if on[y].sum() > 100][1:-1]
            if d == "se":      # 舗装の側（長い辺）を先にそろえる
                rows = rows[::-1]
            ends = [np.nonzero(on[y])[0][[0, -1]] for y in rows]
            with self.subTest(d=d):
                self.assertGreater(len(rows), 10)
                for i, (left, right) in enumerate(ends):
                    self.assertAlmostEqual(left - ends[0][0], 2 * i, delta=1)
                    self.assertAlmostEqual(ends[0][1] - right, 2 * i, delta=1)
                # 舗装の側の 5 行だけを見る（その外は、まっすぐの路肩の雪へ続く）
                for y, (left, right) in list(zip(rows, ends))[:5]:
                    self.assertLess(c[y, left:left + 3].astype(int).sum(1).max(), 600)
                    self.assertLess(c[y, right - 2:right + 1].astype(int).sum(1).max(), 600)

    def test_snow_offsets_of_the_horizontal_bands(self):
        """絵は 2 つの升の間の舗装の升を基準に描くので、そこまでの画面の差を、升ごとにずらす"""
        self.assertEqual(ami_dat.TW_JOG_BAND_SNOW, {"se": ((64, -32), (-64, -32)), "nw": ((-64, 32), (64, 32))})

    def test_both_tiles_draw_the_band_at_the_same_place(self):
        """南北の升は、東西の升の画面の真下（sw）か真上（ne）の 64 画素先。ずらす量がちょうど打ち消す"""
        for d, step in (("sw", 64), ("ne", -64)):
            ns, ew = ami_dat.TW_JOG_BAND[d]
            with self.subTest(d=d):
                self.assertEqual((ns[0], ns[1], ns[2] + step), ew)
        for d, step in (("se", -128), ("nw", 128)):     # 横向きの帯の雪（#2071）: 南北の升は、東西の升の真左（se）か真右（nw）の 128 画素先
            ns, ew = ami_dat.TW_JOG_BAND_SNOW[d]
            with self.subTest(d=d):
                self.assertEqual((ns[0] + step, ns[1]), ew)


class ShortSnowTest(unittest.TestCase):
    """直線が 1 升の鋭い角の端（short_*）の雪の絵は、その直線の舗装に接する辺（つながる向きの反対）に沿って路肩の灰色が残り、雪が舗装に直に触れない（#2071）"""

    def test_no_snow_along_the_pavement(self):
        for kind in ("taxiway", "runway"):
            for side in ("back", "front"):
                for key in "nesw":
                    c = cell(f"ami_{kind}_shoulder_short_{side}", f"image[{key}][1]")
                    day = cell(f"ami_{kind}_shoulder_short_{side}", f"image[{key}][0]")
                    y, x = np.mgrid[0:256, 0:256] + 0.5
                    a, b = (x - 128) / 64, (y - 128) / 32
                    u, v = (b + a + 1) / 2, (b - a + 1) / 2
                    gap = {"n": 1 - v, "e": u, "s": v, "w": 1 - u}[key]
                    near = (gap > 0) & (gap < 0.05) & (c != KEY).any(2)
                    with self.subTest(kind=kind, side=side, key=key):
                        self.assertGreater(near.sum(), 30)
                        # 雪の絵であること: 夏は暗く雪で明るい画素（路肩の外寄りの雪）がまとまってある
                        self.assertGreater(((c != KEY).any(2) & (c.astype(int).sum(2) > 600) & (day.astype(int).sum(2) < 600)).sum(), 100)
                        self.assertEqual((near & (c.astype(int).sum(2) > 600) & (day.astype(int).sum(2) < 600)).sum(), 0)     # 夏も明るい画素は滑走路の縁の白線


if __name__ == "__main__":
    unittest.main()
