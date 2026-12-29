"""寺の本堂（#1716）と鐘楼（#1719）の足元に、歩道の白砂のマスを重ねる計算。Blender は使わない（tests/test_temple_sand.py が確かめる）。"""
import numpy as np


def compose(sheet, cell, size, layouts, row, scale, transparent):
    """sheet（シート全体の RGBA。書き換える）の行 row に、歩道の十字のマス cell を足元として敷く。

    列は向き × マス（地図の y・x の小さい順）。size は向き 0 の (横, 縦) で、奇数の向きでは入れ替わる。歩道のセルは -64,-32、建物は -64,-96（pak128。scale 倍）なので、64 × scale 行下げる。
    歩道は敷石の分（3px）高いので、手前のマスの砂が奥のマスの建物の下の端にかかる。向きごとに、奥のマスの建物が覆う所の砂は抜く。
    """
    px = cell.shape[0]
    down, half, quarter = 64 * scale, 64 * scale, 32 * scale
    sand = np.zeros_like(cell)
    sand[down:] = cell[:px - down]
    solid = (sand[..., 3] > 0) & (sand[..., :3] != transparent).any(-1)
    rows = slice(row * px, (row + 1) * px)
    for layout in range(layouts):
        wide, deep = size[::-1] if layout % 2 else size
        tiles = [(x, y) for y in range(deep) for x in range(wide)]
        cols = [slice((layout * len(tiles) + i) * px, (layout * len(tiles) + i + 1) * px) for i in range(len(tiles))]
        backs = [sheet[rows, c].copy() for c in cols]
        for i, (x, y) in enumerate(tiles):
            mask = solid.copy()
            for j, (u, v) in enumerate(tiles):
                if u + v >= x + y:
                    continue
                dx, dy = ((u - v) - (x - y)) * half, ((u + v) - (x + y)) * quarter      # 奥のマス j のセルが、マス i のセルの中で始まる位置
                a = np.zeros((px, px), bool)
                a[max(dy, 0):px + min(dy, 0), max(dx, 0):px + min(dx, 0)] = \
                    backs[j][max(-dy, 0):px - max(dy, 0), max(-dx, 0):px - max(dx, 0), 3] > 0
                mask &= ~a
            under = mask & (backs[i][..., 3] == 0)
            tile = sheet[rows, cols[i]]
            tile[under] = sand[under]
