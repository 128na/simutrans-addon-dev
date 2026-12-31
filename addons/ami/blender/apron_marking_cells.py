"""駐機場の地面の表示（#2007）のシートの並び。描く側（apron_marking.py）と dat を書く側（ami_dat.py）が読む（Blender を使わない）。"""

RIBIS = ("-", "n", "s", "e", "w", "ns", "ew", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew")
BENDS = ("ne", "nw", "se", "sw")
COLS = 10                                    # シートの列数（0 行 0・1 列のアイコンとカーソルは icons.py が書く）


def _layout(keys):
    """絵の名前の並び → (行, 列)。0 行は 2 列目から、次の行は 0 列目から"""
    return {k: divmod(i + 2, COLS) for i, k in enumerate(keys)}


# 通路の絵: 直線は向きが違っても同じ絵を指す（ns = n・s・-、ew = e・w）。d_ は斜め
LANE_PICTURES = ("ns", "ew", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew", "d_ne", "d_nw", "d_se", "d_sw")
LANE_CELLS = _layout(LANE_PICTURES)
LANE_PICTURE_OF = {r: {"-": "ns", "n": "ns", "s": "ns", "e": "ew", "w": "ew"}.get(r, r) for r in RIBIS}
CROSS_CELLS = _layout(("ns", "ew", "empty"))
SPOT_CELL = (0, 2)
