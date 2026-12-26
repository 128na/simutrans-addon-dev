"""ラウンドアバウトの路面表示の芝（輪の外の四隅と中央の島）を、ゲームの地面の草・雪と同じ色と粒にする後処理（#1443）。MIT License。

無地で描くと、粒のある地面の上に板を置いたように見えた。材質のまだらでは画素の細かさの粒が出ない（描くときの縮小でならされる）ので、描いた後に画素で入れる。
色と粒は、ゲームの等倍・昼の画面で測った pak128 の温帯の草と雪の、色ごとの平均・標準偏差・色どうしの相関・隣の画素との相関に合わせる（画像は写さない）。
値は画面と同じ 8 段きざみに丸めて書くので、ゲームで色がずれない。粒の表は road_grain.py と同じく升の並びでつながる 1 枚。

塗る画素は、位置（輪の中心からの距離）と色で決める。縁石との境の混ざった画素は描いたまま残し、升の外の端の暗い画素（板の側面）は芝で塗る。
"""
import functools

import numpy as np

import road_grain

KEY = (231, 255, 255)   # 透過
CELL = 256              # シートのセルの一辺（pak128）
HALF_W, HALF_H = 64, 32  # 升のひし形の半分（画素）
CENTER = (128, 128)     # セルの中の升の中心 (x, y)
R_HALF = 5 * 2 ** 0.5   # 升の対角線の半分（道具の長さ。升の一辺は 10）
SNOW_ROWS = 4           # 雪の絵の行のずらし

# 角のセル (行, 列) → 輪の中心の、升の中心からのずれ（画素）。島のセルは輪の中心そのもの
CORNERS = {(2, 5): (-128, 0), (2, 6): (0, -64), (2, 7): (128, 0), (2, 8): (0, 64)}
ISLE = (0, 9)
SEED = 1443
CLIP = 2.2              # 濃淡を切る所（標準偏差の倍数）

# 地面の測った値（flat_1024_left_3.sve の温暖と降雪の台地の地面。昼の等倍の画面 250 × 100 画素。2026-12-26）: 平均、標準偏差（雪は 8 段への丸めで増える分を引いた）、
# 3 つの独立な粒の混ぜ方（行が R・G・B。色どうしの相関を再現する）、粒のぼかし（画素。隣の画素との相関は、雪が 0.27 で地面と同じ、草は 0.2 強で地面の 0.15 より少し高い）
GROUND = {
    "summer": dict(mean=(80.5, 147.2, 53.3), std=(18.0, 13.2, 7.0), mix=((1, 0, 0), (0.10, 0.995, 0), (0.39, 0.493, 0.778)), blur=0.36),
    "snow": dict(mean=(227.7, 227.7, 240.8), std=(4.2, 4.2, 4.9), mix=((1, 0, 0), (1, 0, 0), (0.72, 0.694, 0)), blur=0.44),
}
NEAR = 26               # 芝とみる色: 無地で描いた芝の色（セルの中央値）との差がこれ以下


@functools.lru_cache(maxsize=None)
def turf_map(season, scale=1):
    """芝の色の表（64 × 128 画素の輪 × scale。8 段きざみ）"""
    g = GROUND[season]
    rng = np.random.default_rng(SEED)
    fields = np.stack([road_grain._unit(road_grain._smooth(road_grain._lattice(rng, scale), g["blur"] * scale, g["blur"] * scale)) for _ in range(3)], -1)
    noise = np.clip(fields @ np.array(g["mix"], float).T, -CLIP, CLIP)
    return np.clip(np.floor((np.array(g["mean"]) + np.array(g["std"]) * noise) / 8 + 0.5) * 8, 0, 248).astype(np.uint8)


def _radius(shift, scale):
    """セルの画素ごとの、輪の中心からの距離（道具の長さ）"""
    y, x = (np.mgrid[:CELL * scale, :CELL * scale] + 0.5) / scale
    return R_HALF * np.hypot((x - CENTER[0] - shift[0]) / HALF_W, (y - CENTER[1] - shift[1]) / HALF_H)


def turf_mask(cell, shift, r_in, r_out, scale=1):
    """セルの絵の芝の画素。r_in〜r_out は芝の範囲（輪の中心からの距離）"""
    r = _radius(shift, scale)
    px = 0.23 / scale                              # 縦の 1 画素は 0.22、横は 0.11
    sure = (r > r_in + 1.5 * px) & (r < r_out - 1.5 * px)
    v = cell.astype(np.int32)
    drawn = (v != KEY).any(-1)
    rim = drawn & ~np.roll(drawn, -1, axis=0)      # 升の下の辺の画素。板の側面の陰で暗いので、縁石の角の際まで塗る
    sure |= rim & (r > r_in) & (r < r_out)
    flat = np.median(v[sure & drawn], axis=0)
    near = np.abs(v - flat).max(-1) <= NEAR
    return drawn & (sure | (near & (r > r_in - 1.5 * px) & (r < r_out + 1.5 * px)))


def apply(rgb, corner_r, isle_r, scale=1):
    """シート（高さ, 幅, 3 の uint8）の芝を塗り替えた写しを返す。corner_r は四隅の芝の始まり、isle_r は島の芝の半径（輪の中心からの距離）"""
    out = rgb.copy()
    n = CELL * scale
    jobs = [(rc, shift, corner_r, np.inf) for rc, shift in CORNERS.items()] + [(ISLE, (0, 0), -np.inf, isle_r)]
    for season, down in (("summer", 0), ("snow", SNOW_ROWS)):
        table = turf_map(season, scale)
        tiled = np.tile(table, (n // table.shape[0], n // table.shape[1], 1))
        for (row, col), shift, r_in, r_out in jobs:
            cell = out[(row + down) * n:(row + down + 1) * n, col * n:(col + 1) * n]
            m = turf_mask(cell, shift, r_in, r_out, scale)
            cell[m] = tiled[m]
    return out
