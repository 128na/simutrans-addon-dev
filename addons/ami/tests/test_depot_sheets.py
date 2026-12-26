"""車庫（#1231）の形とシートの確かめ。Blender は使わず、形は bpy を差し替えて組み、シートは描き終えた src/ を読む。

期待は決まりで書く: 口の手前に出る部品は口の高さより下に垂れない。会社の色はどの種類もどの向きにも出る。
口の中の半透明の灯りは、口が手前を向く向き 0・1 の奥の絵だけで、色は 1 つ。運河とモノレールは入れない。アイコンに半透明は無い。
道の出ない手前の辺では、行き止まりの way の絵が車庫の下に見えない（重ねて見る。#1281）。
手前の角の庭に、まわりの影から浮いた明るい小片が無い（続いた広い日なたはよい。256 は、シートを描いた手元だけで見る。#1292）。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
SRC256 = SRC + "256"
TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
CHECKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "checks")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")
KINDS = ("rail", "road", "tram", "narrow", "monorail", "maglev", "canal")
NO_LIGHT = ("canal", "monorail")  # 水が砂に見える・桁だけ光る
PLAYER1 = (0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF)
GLOW = 0x4D4D4D
N = 128 * 2
WAYS = {"rail": "ami_rail_ballast", "road": "ami_road_general", "tram": "ami_tram", "narrow": "ami_narrow_ballast",
        "monorail": "ami_monorail_straddle", "maglev": "ami_maglev_guideway_single", "canal": "ami_canal_scenic"}
MOUTHS = "senw"  # 向き 0〜3 で道の出る辺
ICON_COL = 4  # tools/blender/sheet_rows.py の DEPOT_ICON_CELL・DEPOT_CURSOR_CELL の列


def sheet(kind):
    return np.array(Image.open(os.path.join(SRC, f"ami_{kind}_depot.png")).convert("RGBA"))


def cell(a, row, col):
    return a[row * N:(row + 1) * N, col * N:(col + 1) * N]


def rgb24(a):
    return (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]


def on_tile(value, sheets, k=1):
    """dat の絵の値（名前.行.列[,x,y]）の、升の 128k×128k に入る不透明な画素。セルの座標に offset を足すと升の座標。k は pak の大きさの倍率"""
    n = 128 * k
    row_col, _, offset = value.replace("> ", "").strip().partition(",")
    name, row, col = row_col.rsplit(".", 2)
    if name not in sheets:
        a = np.array(Image.open(os.path.join(SRC if k == 1 else SRC256, name + ".png")).convert("RGBA"))
        sheets[name] = (a[..., 3] == 255) & (a[..., :3] != (231, 255, 255)).any(axis=2)
    dx, dy = (int(v) for v in offset.split(",")) if offset else (0, 0)
    ys, xs = np.nonzero(sheets[name][int(row) * N * k:(int(row) + 1) * N * k, int(col) * N * k:(int(col) + 1) * N * k])
    ys, xs = ys + dy, xs + dx
    keep = (ys >= 0) & (ys < n) & (xs >= 0) & (xs < n)
    out = np.zeros((n, n), bool)
    out[ys[keep], xs[keep]] = True
    return out


def keys_of(name, k=1):
    with open(os.path.join(SRC if k == 1 else SRC256, name + ".dat"), encoding="utf-8") as f:
        return dict(line.strip().split("=", 1) for line in f if "=" in line and not line.startswith("#"))


def ground_bottom(x, k=1):
    """平らな地面の、列 x の一番下の行（一番上の行は 192k - これ）"""
    return 96 * k + x // 2 if x < 64 * k else 128 * k - 1 - (x - 64 * k) // 2


def yard_pixels(a, season, layout, k):
    """奥の絵で塗られていて手前の絵に隠れない、升の下半分の画素（庭）の (x, y, 明るさ)。x・y は升の座標（車庫の dat の offset は -64,-96）。
    k は pak の大きさの倍率（128 は 1、256 は 2）で、座標もセルも k 倍"""
    n = N * k
    back, front = (a[row * n:(row + 1) * n, layout * n:(layout + 1) * n] for row in (season * 2, season * 2 + 1))
    clear = (231, 255, 255)
    yard = (back[..., 3] == 255) & (back[..., :3] != clear).any(axis=2) & ((front[..., 3] == 0) | (front[..., :3] == clear).all(axis=2))
    ys, xs = np.nonzero(yard)
    x, y = xs - 64 * k, ys - 96 * k
    keep = (x >= 0) & (x < 128 * k) & (y >= 64 * k) & (y < 128 * k)
    return x[keep], y[keep], back[ys[keep], xs[keep], :3].mean(axis=1)


def yard_shade(a, season, k):
    """建物の影の中の庭の明るさ。右下の辺に沿う庭が必ず影になる向き 0・2 で測る（向き 1・3 は壁が辺まで寄り、影の庭がほとんど見えない）。
    庭の見えない車庫（運河）は None"""
    found = []
    for layout in (0, 2):
        x, y, v = yard_pixels(a, season, layout, k)
        side = (x >= 74 * k) & (x < 120 * k) & (y > 119 * k - (x - 64 * k) // 2)
        if side.any():
            found.append(np.median(v[side]))
    return min(found, default=None)


def corner_patch(a, season, layout, k=1):
    """手前の角 (64, 127) から続く、影の中より明るい庭の画素の数（間が 4px × k 以内なら続きと見る。sheetlib/depot_model.py の _shade_front_corner と同じ見方）"""
    shade = yard_shade(a, season, k)
    if shade is None:
        return 0
    x, y, v = yard_pixels(a, season, layout, k)
    x, y = x[v > shade + 12], y[v > shade + 12]
    todo = list(np.nonzero((abs(x - 64 * k + 0.5) < 3 * k) & (y >= 124 * k))[0])
    left = np.ones(len(x), bool)
    left[todo] = False
    for i in todo:   # 見つけた画素を後ろに足しながら回る
        near = np.nonzero(left & (abs(x - x[i]) <= 4 * k) & (abs(y - y[i]) <= 4 * k))[0]
        left[near] = False
        todo.extend(near)
    return len(todo)


def translucent(a):
    return (a[..., 3] > 0) & (a[..., 3] < 255)


def mouth_parts():
    """bpy を差し替えて depot_kinds を読み、7 種の形を組んで、ex_y で押し出す断面（shell も中で使う）を (種類, 半幅, 高さ, 断面, y0) で返す。
    読んだ後は sys.modules と sys.path を戻す"""
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n.split(".")[0] == "sheetlib"}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import depot, depot_kinds, depot_model

            parts = []
            for kind in KINDS:
                shape = depot.DEPOT_SHAPES[kind]
                m = mock.MagicMock(dw=shape.door_w / 2, dh=shape.door_h, snow=False)

                def record(pts, y0, y1, kind=kind, m=m):
                    parts.append((kind, m.dw, m.dh, list(pts), y0))

                with mock.patch.object(depot_model, "ex_y", record), mock.patch.object(depot_kinds, "ex_y", record):
                    getattr(depot_kinds, kind)(m)
        return depot_model.FRONT, parts
    finally:
        sys.modules.update(saved)


def bottom(pts, x):
    """断面（多角形の (x, z) の並び）の、x の位置の下の端の高さ。掛からなければ None"""
    zs = [z0 + (z1 - z0) * (x - x0) / (x1 - x0)
          for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]) if x0 != x1 and min(x0, x1) <= x <= max(x0, x1)]
    return min(zs, default=None)


class DepotSheetTest(unittest.TestCase):
    def test_nothing_hangs_over_the_mouth(self):
        """口の壁の面より手前に出る押し出しの部品（破風の板など）は、口の幅の中で口の高さより下に垂れない（出入りする車両に掛かる）"""
        front, parts = mouth_parts()
        seen = set()
        for kind, dw, dh, pts, y0 in parts:
            if y0 >= -front:
                continue
            for i in range(-9, 10):
                z = bottom(pts, dw * i / 10)
                if z is None:
                    continue
                seen.add(kind)
                with self.subTest(kind=kind, x=round(dw * i / 10, 2)):
                    self.assertGreaterEqual(z, dh - 1e-6)
        self.assertLessEqual({"tram", "narrow", "canal"}, seen)  # 破風の板を持つ 3 種を見落としていないこと

    def test_company_colour_on_every_side(self):
        """夏・雪の 4 向きの全部で、奥と手前のシートの会社の色の画素数の合計が下限を超える（場所は見ない）"""
        for kind in KINDS:
            a = sheet(kind)
            for season in (0, 1):
                for layout in range(4):
                    with self.subTest(kind=kind, season=season, layout=layout):
                        n = sum(int((np.isin(rgb24(c), PLAYER1) & (c[..., 3] == 255)).sum())
                                for c in (cell(a, season * 2 + layer, layout) for layer in (0, 1)))
                        # リニアの口が手前の向きは、側壁が下を隠すので、屋根の縁の分（直す前は 188 画素だった）が要る
                        self.assertGreater(n, 300 if kind == "maglev" and layout < 2 else 200)

    def test_mouth_light(self):
        """半透明は、口が手前の向きの奥の絵だけ。色は灯りの 1 色。運河とモノレールには無い"""
        for kind in KINDS:
            a = sheet(kind)
            for season in (0, 1):
                for layer in (0, 1):
                    for layout in range(4):
                        with self.subTest(kind=kind, season=season, layer=layer, layout=layout):
                            c = cell(a, season * 2 + layer, layout)
                            t = translucent(c)
                            if kind in NO_LIGHT or layer == 1 or layout >= 2:
                                self.assertEqual(int(t.sum()), 0)
                            else:
                                self.assertGreater(int(t.sum()), 0)
                                self.assertEqual(set(rgb24(c)[t].tolist()), {GLOW})

    def test_way_does_not_show_under_closed_edges(self):
        """道の出ない手前の辺（左下 = 南、右下 = 東）で、行き止まりの way・奥の絵・手前の絵を重ねると、地面の下の 2 行に way が残らない。
        道の出る辺では、地面の一番下の行の 1 列おきの画素を車庫が塗らない（道の縁を隠さない）"""
        sheets = {}
        for kind, way in WAYS.items():
            w, d = keys_of(way), keys_of(f"ami_{kind}_depot")
            for season in (0, 1):
                for layout, mouth in enumerate(MOUTHS):
                    road = on_tile(w[f"image[{mouth}][{season}]"], sheets)
                    depot = np.logical_or(*(on_tile(d[f"{key}[{layout}][0][0][0][0][{season}]"], sheets) for key in ("backimage", "frontimage")))
                    for edge, columns in (("s", range(64)), ("e", range(64, 128))):
                        with self.subTest(kind=kind, season=season, layout=layout, edge=edge):
                            if edge == mouth:
                                outer = [x for x in columns if x % 2 == (edge == "e")]
                                self.assertEqual([x for x in outer if depot[ground_bottom(x), x]], [])
                            else:
                                # way が描かれない組でも見落とさないように、1 列おきの画素は way に関係なく塗られていることを見る
                                self.assertEqual([x for x in columns if x % 2 == (edge == "e") and not depot[ground_bottom(x), x]], [])
                                self.assertEqual([(x, y) for x in columns
                                                  for y in range(max(ground_bottom(x) - 1, 192 - ground_bottom(x)), ground_bottom(x) + 1)
                                                  if road[y, x] and not depot[y, x]], [])

    def test_way_does_not_show_under_closed_edges_256(self):
        """256 も、道の出ない手前の辺では地面の下の 4 行に way が残らない（#1436）。256 の車庫と way のシートを描いた手元だけで見る"""
        sheets, seen = {}, 0
        for kind, way in WAYS.items():
            if not all(os.path.exists(os.path.join(SRC256, f"{n}.png")) for n in (way, f"ami_{kind}_depot")):
                continue
            w, d = keys_of(way, 2), keys_of(f"ami_{kind}_depot", 2)
            for season in (0, 1):
                for layout, mouth in enumerate(MOUTHS):
                    road = on_tile(w[f"image[{mouth}][{season}]"], sheets, 2)
                    depot = np.logical_or(*(on_tile(d[f"{key}[{layout}][0][0][0][0][{season}]"], sheets, 2) for key in ("backimage", "frontimage")))
                    for edge, columns in (("s", range(128)), ("e", range(128, 256))):
                        if edge == mouth:
                            continue
                        with self.subTest(kind=kind, season=season, layout=layout, edge=edge):
                            # way に関係なく、地面の一番下の行は全部塗られている
                            self.assertEqual([x for x in columns if not depot[ground_bottom(x, 2), x]], [])
                            self.assertEqual([(x, y) for x in columns
                                              for y in range(max(ground_bottom(x, 2) - 3, 384 - ground_bottom(x, 2)), ground_bottom(x, 2) + 1)
                                              if road[y, x] and not depot[y, x]], [])
                            seen += 1
        if not seen:
            self.skipTest("256 の車庫と way のシートが無い")

    def test_no_bright_patch_at_the_front_corner(self):
        """手前の角の庭の日なたは、無いか、100 画素（256 は 400）を超えて続くかのどちらか（小片は等倍でも浮いて見える。#1292）。
        広く続く日なたがある向きは決まっていて、そこは塗りつぶさない"""
        wide = {"road": (3,), "tram": (1, 3), "monorail": (1, 3), "maglev": (1, 3), "narrow": (1, 2, 3)}
        for k, src in ((1, SRC), (2, SRC256)):
            for kind in KINDS:
                path = os.path.join(src, f"ami_{kind}_depot.png")
                if k == 2 and not os.path.exists(path):
                    continue   # 256 の車庫のシートはコミットしない
                a = np.array(Image.open(path).convert("RGBA"))
                for season in (0, 1):
                    for layout in range(4):
                        with self.subTest(size=128 * k, kind=kind, season=season, layout=layout):
                            n = corner_patch(a, season, layout, k)
                            if layout in wide.get(kind, ()):
                                self.assertGreater(n, 100 * k * k, f"広い日なたが消えた（{n} 画素）")
                            else:
                                self.assertEqual(n, 0, f"角の明るい小片 {n} 画素")

    def test_icon_is_opaque(self):
        for kind in KINDS:
            a = sheet(kind)
            for row in (0, 1):
                with self.subTest(kind=kind, row=row):
                    self.assertEqual(int(translucent(cell(a, row, ICON_COL)).sum()), 0)


if __name__ == "__main__":
    unittest.main()
