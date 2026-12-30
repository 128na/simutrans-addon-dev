"""懸垂式モノレールの柱の way-object（ami_monorail_suspended_pillar・ami_monorail_suspended_power_pillar。#1831）のシート。

地上の懸垂式は、坂と丘の手前のマスで、後ろの地面の絵が奥の柱と梁（坂では桁の上面も）を塗りつぶす。way-object は後から描かれるので、
重ねて描き直せば戻る。絵は描かずに、way のシートから作る（平らなマスで way の絵と画素まで同じになる）:
- 柱と梁は、center の奥の絵のうち front の奥の絵（桁だけ）と違う画素。桁の端の残りの小さな点は落とす
- 坂の行と平らな直線（南北・東西）は、center の奥の絵をそのまま使う（桁の上面も戻る。丘の頂上の平らなマスで桁が切れるため）。平らな直線は、桁の端も手前の隣に重なる分を抜く（隣がカーブだと欠片が出る）
- どの行も、手前の隣のタイルの桁が隠す柱の画素は抜く（way-object は全部の way の後に描かれるので、抜かないと柱の足が隣の桁に載る）
- 給電＋柱は、柱のシートの上に給電の way-object のシートを重ねる
雪の絵は無い（way-object に季節の絵が無い）。手前の絵は、給電＋柱の給電の分だけ。
"""
import numpy as np

KEY = (231, 255, 255)  # シートの透過の色
COLS, BACK_ROWS, SLOPE_ROW = 15, 4, 1
MIN_PIXELS = 120  # これより小さいかたまりは桁の端の残り（pak128 の画素数。大きさの 2 乗で増やす）
# (行, 列) → そのセルの way がつながる向き。手前の隣（画面の下側）は南（左下）と東（右下）だけ。
# 坂の行は、南か東が高い坂では隣の桁が 1 段（2 段の坂は 2 段）上にある
CELL_RIBI = {(0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 8): "e",
             (1, 0): "s", (1, 1): "e", (1, 2): "s", (1, 3): "e", (1, 5): "s", (1, 6): "e", (1, 7): "s", (1, 8): "e",
             (2, 0): "s", (2, 2): "e", (2, 3): "se",
             (3, 5): "nse", (3, 6): "new", (3, 7): "nsw", (3, 8): "sew", (3, 9): "nsew"}
CELL_RIBI.update({(_r, 10 + _c): _n for _r in (2, 3) for _c, _n in enumerate(("nse", "new", "nsw", "sew", "nsew"))})
END_CELLS = {5: 2, 6: 3, 7: 2, 8: 3}  # 行き止まりの列 → 同じ向きの直線の列
UP_STEPS = {(1, 2): 1, (1, 3): 1, (1, 7): 2, (1, 8): 2}  # 手前の隣が高い坂: (行, 列) → 段数


def _opaque(sheet):
    return np.any(sheet[..., :3] != KEY, axis=-1)


def _drop_small(mask, limit):
    """mask のうち、8 近傍でつながる画素が limit 未満のかたまりを消した物"""
    out = mask.copy()
    left = set(zip(*(int_.tolist() for int_ in np.nonzero(mask))))
    while left:
        comp = [left.pop()]
        for y, x in comp:  # comp は回しながら伸ばす
            for n in ((y + j, x + i) for j in (-1, 0, 1) for i in (-1, 0, 1)):
                if n in left:
                    left.remove(n)
                    comp.append(n)
        if len(comp) < limit:
            for y, x in comp:
                out[y, x] = False
    return out


def _shifted(mask, ox, oy):
    """mask を右へ ox、下へ oy ずらした物（はみ出しは捨てる）"""
    h, w = mask.shape
    out = np.zeros_like(mask)
    out[max(oy, 0):h + min(oy, 0), max(ox, 0):w + min(ox, 0)] = mask[max(-oy, 0):h + min(-oy, 0), max(-ox, 0):w + min(-ox, 0)]
    return out


def pillar(center, front):
    """柱の way-object のシート（RGBA）。center は center の way のシート、front は front の way のシート（奥の絵は桁だけ）"""
    cell = center.shape[1] // COLS
    scale = cell // 256
    dx, dy, step = cell // 4, cell // 8, cell // 16  # 隣のタイルの絵のずれと、坂の 1 段の高さ
    out = center[:2 * BACK_ROWS * cell].copy()  # way-object のシートの行の並び（奥の絵 4 行・手前の絵 4 行）
    out[..., :3] = KEY
    flat_beam = front[0:cell]
    for row in range(BACK_ROWS):
        for col in range(COLS):
            if row == 0 and col < 2:  # アイコンとカーソルのセル（blender/icons.py が書く）
                continue
            box = np.s_[row * cell:(row + 1) * cell, col * cell:(col + 1) * cell]
            src, beam = center[box], front[box]
            if not _opaque(src).any():
                continue
            post = _opaque(src) & np.any(src[..., :3] != beam[..., :3], axis=-1)
            post = _drop_small(post, MIN_PIXELS * scale * scale)
            hidden = np.zeros_like(post)
            for d, ox, along in (("s", -dx, 2), ("e", dx, 3)):
                if d in CELL_RIBI.get((row, col), ""):
                    # 手前の隣は平らな直線の桁とみなす（front の 0 行の ns・ew のセル）
                    near = _opaque(flat_beam[:, along * cell:(along + 1) * cell])
                    hidden |= _shifted(near, ox, dy - step * UP_STEPS.get((row, col), 0))
            if row == SLOPE_ROW:
                keep = _opaque(src) & ~(post & hidden)
            elif (row, col) in ((0, 2), (0, 3)):
                keep = _opaque(src) & ~hidden  # 桁の端も手前の隣の上に描かない（隣がカーブだと欠片が出る）
            else:
                keep = post & ~hidden
            out[box][keep] = src[keep]
    # way-object を線の途中でやめたマスは行き止まりの絵（列 5〜8 = s・w・n・e）になる。下はまっすぐ続く way なので、直線の柱を入れる
    for end, straight in END_CELLS.items():
        out[0:cell, end * cell:(end + 1) * cell] = out[0:cell, straight * cell:(straight + 1) * cell]
    return out


def add_power(pillar_sheet, power):
    """給電＋柱: 柱のシートに、給電の way-object のシートを重ねる（アイコンとカーソルのセルは柱の側のまま）"""
    cell = pillar_sheet.shape[1] // COLS
    out = np.where(_opaque(power)[..., None], power, pillar_sheet)
    out[:cell, :2 * cell] = pillar_sheet[:cell, :2 * cell]
    return out
