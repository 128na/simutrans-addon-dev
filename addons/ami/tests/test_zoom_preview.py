"""tools/zoom_preview.py（ゲームでの見え方の下見。#1218）の検査。本体の決まりは display/simgraph16.cc。"""
import os
import sys
import tempfile
import unittest
from fractions import Fraction

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import zoom_preview as z  # noqa: E402


def sprite(x0, width, color=(80, 80, 80, 255), size=16):
    a = np.zeros((size, size, 4), np.uint8)
    a[0:4, x0:x0 + width] = color
    return a


def screen(rgba, den=1, night=0, offset=(0, 0)):
    """1 タイルの絵の、左上の画素の画面の色（565 の成分）。"""
    part, _ = z.rezoom(z.encode(rgba), den, offset)
    color, weight = z.screen_colors(part, night)
    return tuple(int(v) for v in color[0, 0]), int(weight[0, 0])


class EncodeTest(unittest.TestCase):
    def test_opaque_is_truncated_to_five_bits(self):
        self.assertEqual(screen(sprite(0, 2, (0x87, 0x8F, 0x97, 255))), ((0x80 >> 3, 0x88 >> 2, 0x90 >> 3), 32))

    def test_clear_color_and_low_alpha_are_transparent(self):
        for color in ((231, 255, 255, 255), (50, 50, 50, 7)):
            self.assertTrue((z.encode(sprite(0, 2, color)) == z.NONE).all())

    def test_semi_transparent_is_rgb343(self):
        (r, g, b), w = screen(sprite(0, 2, (255, 255, 255, 128)))
        self.assertEqual((r, g, b), (224 >> 3, 240 >> 2, 224 >> 3))
        self.assertEqual(w, 30 - (255 - 128) // 8 + 1)


class NightTest(unittest.TestCase):
    def test_ordinary_color_darkens(self):
        (r, g, b), _ = screen(sprite(0, 2, (200, 200, 200, 255)), night=4)
        self.assertEqual((r, g, b), (int(200 * 0.75 ** 4) >> 3, int(200 * 0.75 ** 4) >> 2, int(200 * 0.83 ** 4) >> 3))

    def test_window_color_turns_warm(self):
        (r, g, b), _ = screen(sprite(0, 2, (0x4D, 0x4D, 0x4D, 255)), night=4)
        self.assertEqual((r, g, b), (0xD3 >> 3, 0xC3 >> 2, 0x80 >> 3))
        (r, g, b), _ = screen(sprite(0, 2, (0x4D, 0x4D, 0x4D, 255)), night=0)
        self.assertEqual((r, g, b), (0x4D >> 3, 0x4D >> 2, 0x4D >> 3))


class SpecialColorTest(unittest.TestCase):
    def test_purple_is_shown_as_the_engine_color(self):
        # シートに塗るのは FF017F、ゲームが見せるのは昼も夜も E100E1
        for night in (0, 2, 4):
            self.assertEqual(screen(sprite(0, 2, (0xFF, 0x01, 0x7F, 255)), night=night)[0], (0xE1 >> 3, 0, 0xE1 >> 3))

    def test_semi_transparent_light_keeps_the_light_color(self):
        color, weight = screen(sprite(0, 2, (0x4D, 0x4D, 0x4D, 128)), night=4)
        self.assertEqual(color, (0xD3 >> 3, 0xC3 >> 2, 0x80 >> 3))
        self.assertEqual(weight, 30 - (255 - 128) // 8 + 1)

    def test_player_color_darkens_and_light_mixes_at_night(self):
        (r, g, b), _ = screen(sprite(0, 2, (0xB0, 0xD2, 0xFF, 255)), night=4)
        self.assertEqual((r, g, b), (int(0xB0 * 0.75 ** 4) >> 3, int(0xD2 * 0.75 ** 4) >> 2, int(0xFF * 0.83 ** 4) >> 3))
        (r, _, _), _ = screen(sprite(0, 2, (0x4D, 0x4D, 0x4D, 255)), night=2)
        self.assertEqual(r, ((0x4D * 2 + 0xD3 * 2) >> 2) >> 3)


def stripes(columns, size=16):
    """列の番号 → 灰色の明るさ。高さは 8 行。"""
    a = np.zeros((size, size, 4), np.uint8)
    for x, v in columns.items():
        a[0:8, x] = (v, v, v, 255)
    return a


class RezoomTest(unittest.TestCase):
    def cells(self, rgba, den, offset=(0, 0)):
        part, (left, top) = z.rezoom(z.encode(rgba), den, offset)
        return {(left + x, top + y): int(part[y, x]) & 31 for y, x in zip(*np.nonzero(part != z.NONE))}

    def test_width_rounds_up_to_a_multiple(self):
        self.assertEqual({x for x, _ in self.cells(sprite(0, 5), 2)}, {0, 1, 2})

    def test_odd_position_shifts_the_blocks_and_drops_the_right_column(self):
        img = stripes({1: 40, 2: 120, 3: 120, 4: 240})
        self.assertEqual(self.cells(img, 2)[0, 0], 40 >> 3)
        self.assertEqual(self.cells(img, 2)[1, 0], 120 >> 3)
        self.assertEqual({x for x, _ in self.cells(img, 2)}, {0, 1})

    def test_negative_position_uses_the_c_remainder(self):
        # dat の位置合わせで本体の中の位置が負になると、余りも負（区画は右へずれる）
        out = self.cells(stripes({1: 40, 2: 120, 3: 120, 4: 240}), 2, offset=(-64, 0))
        # 位置の割り算は 0 の側へ切る（bx=-63 の半分は -31、offset の半分 -32 を引くと 1）
        self.assertEqual(out, {(1, 0): 120 >> 3, (2, 0): 240 >> 3, (1, 1): 120 >> 3, (2, 1): 240 >> 3,
                               (1, 2): 120 >> 3, (2, 2): 240 >> 3, (1, 3): 120 >> 3, (2, 3): 240 >> 3})

    def test_odd_row_position_shifts_the_blocks_vertically(self):
        img = stripes({0: 40, 1: 40})
        img[0] = 0
        img[1, 0:2] = (240, 240, 240, 255)
        self.assertEqual(self.cells(img, 2)[0, 0], 240 >> 3)

    def test_block_average_ignores_transparent_pixels(self):
        img = stripes({0: 80, 2: 80, 3: 80})
        self.assertEqual(self.cells(img, 2)[0, 0], 80 >> 3)

    def test_special_color_takes_the_whole_block(self):
        img = sprite(0, 2)
        img[1, 1] = (0x57, 0x65, 0x6F, 255)
        self.assertEqual(screen(img, den=2)[0], (0x57 >> 3, 0x65 >> 2, 0x6F >> 3))

    def test_semi_transparent_takes_the_whole_block(self):
        img = sprite(0, 2)
        img[1, 1] = (255, 0, 0, 128)
        self.assertEqual(screen(img, den=2), ((224 >> 3, 0, 0), 30 - (255 - 128) // 8 + 1))

    def test_eighth_size(self):
        self.assertEqual(set(self.cells(stripes({x: 80 for x in range(16)}), 8)), {(0, 0), (1, 0)})

    def test_image_smaller_than_the_divisor_is_not_drawn(self):
        self.assertEqual(self.cells(sprite(0, 16), 8), {})   # 高さ 4 は 1/8 で 0
        self.assertEqual(self.cells(sprite(0, 1), 2), {})


class FractionZoomTest(unittest.TestCase):
    """3/4・5/8・3/8（本体の zoom_num・zoom_den）。区画は元の画素を繰り返して読むので、特別な色は広がる。"""

    def row(self, rgba, zoom, offset=(0, 0)):
        part, (left, _) = z.rezoom(z.encode(rgba), zoom, offset)
        return {left + x: int(part[0, x]) for x in np.nonzero(part[0] != z.NONE)[0]}

    def test_three_quarters_samples_like_the_engine(self):
        # 出力 x が読む元の列は (x*4+0..3)/3 → x=0: 0,0,0,1  x=1: 1,1,2,2  x=2: 2,3,3,3
        img = np.zeros((16, 16, 4), np.uint8)
        for x, v in enumerate((40, 120, 200, 240)):
            img[0:4, x] = (v, v, v, 255)
        out = self.row(img, Fraction(3, 4))
        self.assertEqual({x: v & 31 for x, v in out.items()},
                         {0: (5 * 3 + 15) // 4, 1: (15 * 2 + 25 * 2) // 4, 2: (25 + 30 * 3) // 4})

    def test_width_is_rounded_up_to_a_multiple_then_scaled(self):
        img = sprite(0, 8)
        self.assertEqual(len(self.row(img, Fraction(3, 4))), 6)   # 8 → 6
        self.assertEqual(len(self.row(img, Fraction(5, 8))), 5)   # 8 → 5

    def test_special_color_takes_every_block_that_reads_it(self):
        img = np.zeros((16, 16, 4), np.uint8)
        img[0:8, 0:8] = (80, 80, 80, 255)
        img[0:8, 3] = (0x57, 0x65, 0x6F, 255)
        for zoom, expected in ((Fraction(3, 4), [2]), (Fraction(5, 8), [1, 2])):
            out = self.row(img, zoom)
            self.assertEqual([x for x, v in out.items() if v >> 40 != z.OPAQUE], expected)

    def test_negative_remainder_truncates_toward_zero(self):
        # 本体の中の位置が -1 のとき余りは -3。(x*4+0..3 + 3)/3 は 0 の側へ切る
        img = np.zeros((16, 16, 4), np.uint8)
        for x, v in enumerate((40, 120, 200, 240)):
            img[0:4, x] = (v, v, v, 255)
        out = self.row(img, Fraction(3, 4), offset=(-1, 0))
        self.assertEqual(out[0] & 31, (15 * 3 + 25) // 4)   # 読む列は 1,1,1,2

    def test_three_eighths_blocks(self):
        img = np.zeros((16, 16, 4), np.uint8)
        for x in range(8):
            img[0:8, x] = (40 + 24 * x,) * 3 + (255,)
        out = self.row(img, Fraction(3, 8))
        self.assertEqual({x: v & 31 for x, v in out.items()}, {0: 7, 1: 15, 2: 23})

    def test_position_and_vertical_blocks(self):
        # 範囲の左上 (9, 6)、位置合わせ (-7, -13)。本体の中の位置は (2, -7)、余りは (2, -1)
        img = np.zeros((32, 32, 4), np.uint8)
        for y in range(8):
            img[6 + y, 9:13] = (40 + 24 * y,) * 3 + (255,)
        part, (left, top) = z.rezoom(z.encode(img), Fraction(3, 4), (-7, -13))
        self.assertEqual((left, top), (6, 4))
        self.assertEqual([int(part[y, 1]) & 31 for y in range(part.shape[0])], [6, 10, 14, 18, 22, 26])

    def test_view_places_tiles_and_layers(self):
        red, blue, green = (sprite(0, 2, c, 256) for c in ((200, 0, 0, 255), (0, 0, 200, 255), (0, 200, 0, 255)))
        for raw in (False, True):
            shown = (lambda r, g, b: (r, g, b)) if raw else (lambda r, g, b: (r & 0xF8, g & 0xFC, b & 0xF8))
            tiles = [(0, 0, red, None), (1, 0, blue, None)]
            out = z.view(tiles, Fraction(3, 4), under=[(green, (8, 16))], raw=raw)
            self.assertEqual(tuple(out[0, 0]), shown(200, 0, 0))
            self.assertEqual(tuple(out[24, 48]), shown(0, 0, 200))
            self.assertEqual(tuple(out[12, 6]), shown(0, 200, 0))
            # 左上へ出る絵があると、その分だけ原点がずれる
            out = z.view(tiles, Fraction(3, 4), over=[(green, (-16, -8))], raw=raw)
            self.assertEqual(tuple(out[0, 0]), shown(0, 200, 0))
            self.assertEqual(tuple(out[6, 12]), shown(200, 0, 0))

    def test_grid_crops_at_the_zoom_and_enlarges_by_an_integer(self):
        a = np.zeros((32, 32, 4), np.uint8)
        a[0:8, 0:17] = (200, 0, 0, 255)
        out = z.grid([(0, 0, a, None)], zooms=(Fraction(3, 4),), scale=4, offset=(0, 0))
        # 範囲 20×8 → 15×6、拡大は 4 ÷ 3/4 に近い 5 倍
        self.assertEqual(out.size, (3 * (75 + 8), 16 + 30 + 8))
        for column in (0, 83):   # source と day
            self.assertEqual(out.getpixel((column + 12 * 5, 16))[0], 200)
            self.assertNotEqual(out.getpixel((column + 13 * 5, 16))[0], 200)
        out = z.grid([(0, 0, sprite(0, 8), None)], zooms=(1, Fraction(5, 8)), scale=3, offset=(0, 0))
        self.assertEqual(out.height, 16 + (8 * 3 + 8) + (5 * 5 + 8))

    def test_grid_and_cli_accept_fractions(self):
        with tempfile.TemporaryDirectory() as d:
            sheet = os.path.join(d, "s.png")
            Image.fromarray(sprite(0, 8)).save(sheet)
            out = os.path.join(d, "o.png")
            z.main([sheet, "--size", "16", "--offset=0,0", "--zooms=1,3/4,5/8", "--scale", "1", "-o", out])
            with Image.open(out) as img:
                self.assertGreater(img.height, 16)
        self.assertEqual(z.parse_zoom("4"), Fraction(1, 4))
        for bad in ("2/1", "1/3", "0/4", "7/8", "0", "0/0", "a"):
            with self.assertRaises(SystemExit):
                z.parse_zoom(bad)


class BlendTest(unittest.TestCase):
    def test_fast_path_and_general_path(self):
        dest = np.array([[10, 20, 10], [10, 20, 10], [10, 20, 10]])
        color = np.array([[28, 60, 28]] * 3)
        out = z.blend(dest, color, np.array([32, 16, 5]))
        self.assertEqual(out[0].tolist(), [28, 60, 28])
        self.assertEqual(out[1].tolist(), [2 * (28 >> 2) + 2 * (10 >> 2), 2 * (60 >> 2) + 2 * (20 >> 2), 2 * (28 >> 2) + 2 * (10 >> 2)])
        self.assertEqual(out[2].tolist(), [10 + ((18 * 5) >> 5), 20 + ((40 * 5) >> 5), 10 + ((18 * 5) >> 5)])


class ViewTest(unittest.TestCase):
    def test_tiles_are_placed_like_the_game(self):
        # 128px のタイルでは、x は右下へ (64, 32)、y は左下へ (-64, 32)
        red, blue = sprite(0, 2, (200, 0, 0, 255), 256), sprite(0, 2, (0, 0, 200, 255), 256)
        out = z.view([(0, 0, red, None), (1, 0, blue, None)], 1)
        self.assertEqual(tuple(out[0, 0]), (200 & 0xF8, 0, 0))
        self.assertEqual(tuple(out[32, 64]), (0, 0, 200 & 0xF8))

    def test_y_tiles_go_down_left(self):
        green, red = sprite(0, 2, (0, 200, 0, 255), 256), sprite(0, 2, (200, 0, 0, 255), 256)
        out = z.view([(0, 0, red, None), (0, 1, green, None)], 1)
        self.assertEqual(tuple(out[32, 0]), (0, 200 & 0xFC, 0))
        self.assertEqual(tuple(out[0, 64]), (200 & 0xF8, 0, 0))

    def test_grid_keeps_the_right_edge_at_small_zoom(self):
        a = np.zeros((32, 32, 4), np.uint8)
        a[0:8, 0:17] = (200, 0, 0, 255)
        out = z.grid([(0, 0, a, None)], zooms=(8,), scale=1, offset=(0, 0))
        self.assertEqual(out.getpixel((24 + 8 + 16, 16)), (200, 0, 0))   # 3 区画目（列は source・day・night）

    def test_under_and_over_layers_keep_their_own_offset(self):
        # 本体は offset (-64,-32)。下の絵は右へ 8・下へ 16、上の絵は左へ 8・上へ 16 ずれる。上の絵のずれの分だけ画面の原点が動く
        red = sprite(0, 2, (200, 0, 0, 255), 256)
        blue = sprite(0, 2, (0, 0, 200, 255), 256)
        green = sprite(0, 2, (0, 200, 0, 255), 256)
        for den in (1, 2):
            out = z.view([(0, 0, red, None)], den, offset=(-64, -32), under=[(blue, (-56, -16))], over=[(green, (-72, -48))])
            px, py = 8 // den, 16 // den   # 足した余白 = 本体の絵の原点
            self.assertEqual(tuple(out[py, px]), (200 & 0xF8, 0, 0))
            self.assertEqual(tuple(out[0, 0]), (0, 200 & 0xFC, 0))
            self.assertEqual(tuple(out[py + py, px + px]), (0, 0, 200 & 0xF8))
        raw = z.view([(0, 0, red, None)], 1, offset=(-64, -32), under=[(blue, (-56, -16))], over=[(green, (-72, -48))], raw=True)
        self.assertEqual((tuple(raw[0, 0]), tuple(raw[32, 16])), ((0, 200, 0), (0, 0, 200)))

    def test_a_layer_sticking_out_to_the_lower_right_is_not_cut(self):
        red = sprite(0, 2, (200, 0, 0, 255), 256)
        corner = np.zeros((256, 256, 4), np.uint8)
        corner[254:256, 254:256] = (0, 0, 200, 255)
        out = z.view([(0, 0, red, None)], 1, under=[(corner, (64, 64))])
        self.assertEqual(tuple(out[254 + 64, 254 + 64]), (0, 0, 200 & 0xF8))
        image = z.grid([(0, 0, red, None)], zooms=(1,), scale=1, under=[(corner, (64, 64))])
        self.assertIn((0, 0, 200 & 0xF8), {c for _, c in image.getcolors(1 << 16)})

    def test_under_is_below_and_over_is_above(self):
        red, blue, green = (sprite(0, 2, c, 256) for c in ((200, 0, 0, 255), (0, 0, 200, 255), (0, 200, 0, 255)))
        under = z.view([(0, 0, red, None)], 1, under=[(blue, (0, 0))])
        over = z.view([(0, 0, red, None)], 1, under=[(blue, (0, 0))], over=[(green, (0, 0))])
        self.assertEqual(tuple(under[0, 0]), (200 & 0xF8, 0, 0))
        self.assertEqual(tuple(over[0, 0]), (0, 200 & 0xFC, 0))

    def test_grid_keeps_a_layer_that_sticks_out_to_the_upper_left(self):
        red, green = sprite(0, 2, (200, 0, 0, 255), 32), sprite(0, 2, (0, 200, 0, 255), 32)
        out = z.grid([(0, 0, red, None)], zooms=(1,), scale=1, over=[(green, (-16, -8))])
        column = out.width // 3
        self.assertEqual(out.getpixel((column, 16)), (0, 200 & 0xFC, 0))   # 2 列目（day）の左上が上の絵

    def test_layer_spec_is_split_from_the_right(self):
        with tempfile.TemporaryDirectory() as d:
            sheet = os.path.join(d, "a@b.png")
            cells = np.hstack([sprite(0, 8, (10, 10, 10, 255)), sprite(0, 8, (90, 90, 90, 255))])
            Image.fromarray(cells).save(sheet)
            cell, offset = z.parse_layer(sheet + "@0,1@-64,-32", 16)
            self.assertEqual((cell.shape, int(cell[0, 0, 0]), offset), ((16, 16, 4), 90, (-64, -32)))
            with self.assertRaises(SystemExit):
                z.parse_layer(sheet, 16)

    def test_main_writes_image(self):
        with tempfile.TemporaryDirectory() as d:
            sheet = os.path.join(d, "s.png")
            Image.fromarray(np.tile(sprite(0, 8), (2, 2, 1))).save(sheet)
            out = os.path.join(d, "o.png")
            z.main([sheet, "--size", "16", "--offset=0,0", "--back", "0,1", "--front", "1,0", "--repeat", "2x2",
                    "--before", sheet, "--under", sheet + "@0,0@0,0", "--over", sheet + "@1,1@0,-4", "-o", out])
            with Image.open(out) as img:
                self.assertGreater(img.width, 0)


if __name__ == "__main__":
    unittest.main()
