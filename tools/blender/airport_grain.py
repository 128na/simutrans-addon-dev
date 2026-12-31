"""空港の舗装に、1 画素の細かい濃淡を入れる後処理（#1375）。MIT License。

sheetlib/airport.py が、1 升の色を画素に写した後（影を塗った後）に掛ける。road_grain.py との違い:
- 明るさの振れは、ゲームの色（8 段きざみ）で隣の段まで。2 段以上飛ぶ粒は、2 倍に拡大すると砂利や白いごみに見えた。
- 1 画素の粒を主にする（2〜3 画素つながった粒も、ごみに見える）。
- どの段に替えるかは、いちばん暗い夜（本体の色の変換）に赤が緑より明るくならない段から選ぶ（NIGHT_NOTE）。

何の面か（kind）と、帯・タイヤの跡の濃さ（dark）は、描く側が渡す。画素の色だけでは、路肩とエプロンの目地、滑走路の継ぎ目と帯を見分けられない。
替える先は元の段（路肩の雪は地の色）と表の順位だけで決まり、替えた色は元の条件に当たらないので、もう 1 度掛けても変わらない。
"""
import functools

import numpy as np

import road_grain

NONE, ASPHALT, CONCRETE, SHOULDER, SNOW = 0, 1, 2, 3, 4

SEED = 11
SHARP = 0.5        # 表の白いノイズから、周りの平均を引く割合。大きいほど粒が 1 画素ずつに離れる
SOFT_MIX = 0.35    # 少し横長の粒を混ぜる割合

# アスファルトは段 9（明るい所）と 8（帯・タイヤの跡）の 2 段だけを混ぜる。(夏, 雪) の順
LIGHT_TO_DARK = (0.32, 0.17)   # 明るい所で、段 8 にする割合
DARK_TO_LIGHT = (0.24, 0.13)   # 帯・跡で、段 9 にする割合
# コンクリート（段 21）は、1 段明るい画素と 1 段暗い画素。路肩（段 18）は 1 段暗い画素だけ
CONCRETE_UP, CONCRETE_DOWN = (0.080, 0.040), (0.035, 0.018)
SHOULDER_DOWN = (0.060, 0.030)
SHADOW_DOWN = (0.060, 0.030)     # 影の中のコンクリート（段 15）を段 14 にする割合
# 路肩の雪（地の色 SNOW_BASE）は、地面の雪にある色を薄く混ぜる: (割合, 地の色に足す値)（#2039）
SNOW_BASE = (224, 224, 240)
SNOW_FLECKS = ((0.10, (0, 0, -8)), (0.20, (8, 8, 0)), (0.20, (8, 8, 8)))

# NIGHT_NOTE: 段 9・8・22 は、いちばん暗い夜に緑が赤より明るい（airport.py の GREY_STEPS と同じ条件）。段 20・17 は緑が 1 段（4）下がって赤と並ぶ。
# コンクリートと路肩には、隣の段だけで条件に合う暗い段が無いので、少ない割合だけ使う（面の平均では緑が赤より明るいまま。test_airport_grain.py）。
# 影の中の段 14 は、いちばん暗い夜に赤と緑が同じ値（32）になる。段 10・19 は赤が 1 段（8）上がるので使わない。


@functools.lru_cache(maxsize=None)
def rank_map(scale=1):
    """0〜1 の順位の表（64 × 128 の輪 × scale）。升の並び（画面で右下へ 64,32）でつながる。粒の濃さの偏りは、並べた升で模様に見えるのでならす"""
    rng = np.random.default_rng(SEED)
    smooth, unit = road_grain._smooth, road_grain._unit
    white, soft = (road_grain._lattice(rng, scale) for _ in range(2))
    f = unit(white - SHARP * smooth(white, 0.7 * scale, 0.9 * scale)) + SOFT_MIX * unit(smooth(soft, 0.45 * scale, 0.95 * scale))
    f = f - smooth(f, 2.5 * scale, 5 * scale)
    f = f / np.sqrt(smooth(f ** 2, 4 * scale, 8 * scale))
    half = f[:32 * scale]   # 表は同じ物が 2 つ（ずらして）並ぶので、半分で順位を付けて写す（計算の誤差で継ぎ目がずれない）
    rank = (np.argsort(np.argsort(half, axis=None, kind="stable"), kind="stable").reshape(half.shape) + 0.5) / half.size
    return np.concatenate([rank, np.roll(rank, 64 * scale, axis=1)], axis=0)


def _ranks(shape, origin, scale):
    table = rank_map(scale)
    rows, cols = (np.arange(shape[0]) - origin) % table.shape[0], np.arange(shape[1]) % table.shape[1]
    return table[rows[:, None], cols[None, :]]


def apply(rgb, kind, dark, snow, origin, scale=1):
    """1 升の色 rgb（高さ, 幅, 3）に粒を入れた写しを返す。kind は画素ごとの面、dark は帯・跡の濃さ（0〜1。縁は間の値で、段の割合が少しずつ替わる）、
    origin は表の頭を合わせる行（ゲームの画面で、道と建物が同じ行になる所）"""
    u = _ranks(rgb.shape[:2], origin, scale)
    step = np.floor(rgb[..., 1] / 8).astype(int)
    s = 1 if snow else 0
    new = step.copy()

    lit = (kind == ASPHALT) & np.isin(step, (8, 9))
    share = LIGHT_TO_DARK[s] + (1 - DARK_TO_LIGHT[s] - LIGHT_TO_DARK[s]) * dark
    new[lit] = np.where(u < share, 8, 9)[lit]
    new[(kind == ASPHALT) & (step == 6) & (u < LIGHT_TO_DARK[s])] = 5     # 影の中

    new[(kind == CONCRETE) & (step == 21) & (u > 1 - CONCRETE_UP[s])] = 22
    new[(kind == CONCRETE) & (step == 21) & (u < CONCRETE_DOWN[s])] = 20
    new[(kind == CONCRETE) & (step == 15) & (u < SHADOW_DOWN[s])] = 14  # 影の中
    new[(kind == SHOULDER) & (step == 18) & (u < SHOULDER_DOWN[s])] = 17
    out = rgb + (new - step)[..., None] * 8
    flat, low = (kind == SNOW) & np.all(np.floor(rgb / 8) * 8 == SNOW_BASE, axis=-1), 0.0
    for share, add in SNOW_FLECKS:
        out[flat & (u >= low) & (u < low + share)] += add
        low += share
    return out
