"""坑口の屋根（上面）の草と雪を、ゲームの地面と同じ細かさの粒にする後処理（#1459）。MIT License。

材質のノイズは描くときの平均でならされ、2px の塊と少ない色数になって、隣の地面の上でぼやけて見えた。描いた後に、統計から合成した表で画素を
塗り替える（地形の絵は写さない）。表は road_grain.py・turf_grain.py と同じく升の並び（64,32 のずれ）でつながる 1 枚で、どのセルも同じ座標で引く。
広い坑口の継ぎ目と、奥の絵・手前の絵の重なりで絵が続く。値は画面と同じ 8 段きざみ。

草は、丘の上の地面（屋根と同じ高さで続く）に寄せた色と濃淡。雪の上面は、turf_grain の雪の地面（GROUND["snow"]）と同じ明るさと粒にする。
上面の雪と笠石の雪は同じ色で、色では見分けられないので、同じ形の夏のセル（2 行上）の草の範囲で上面を決め、その中の雪の線（SNOW_SHADE）と、
線と混ざった画素を色で除く。笠石の雪・口の縁・way の雪は塗らない。雪の上面は夏の行の緑から決めるので、草を塗る前の、描いたままのシートに 1 回だけ掛ける。
砂漠・岩の地面では、屋根の草は緑のまま（坑口の絵は夏と雪の 2 枚だけ）。
"""
import functools

import numpy as np

import road_grain
import turf_grain

CELL = 256              # シートのセルの一辺（pak128）
ROOF_BOTTOM = 131       # セルの中で、屋根の草の下の端（128）と、道路の広い坑口の中央分離帯の草（134〜）の間
GREEN = 32              # 草とみる緑の勝ち（G - max(R, B)）。草の中の最小が 32、笠石は 0 以下
PURE_BLUE = 72          # 笠石に接する 1 画素は、青がこれ以上なら笠石との混ざりとみて残す
MAX_BLUE = 90           # これより青い画素は、笠石の角の混ざった画素（草の黄みの粒は 74 まで）
SNOW_ROWS = 2           # 雪のセルは、夏のセルの何行下か（夏 2 行・雪 2 行のくり返し）
SNOW_EDGE = 24          # 夏のセルでこれ以上に緑が勝つ画素を上面とみる（笠石との混ざりが半分ほどの所）
SNOW_MIN = 203          # 描いた上面の雪の緑の最小（203〜212）。これより暗い画素は、雪の線か、線・躯体と混ざった画素
SNOW_BLUE = (11, 13)    # 描いた上面の雪の、青と緑の差（12〜13）。雪の線は 14 以上、コンクリートは 8 以下
CLIP = 2.4              # 濃淡を切る所（標準偏差の倍数）
SEED = 1459

# 草の表の統計。丘の上の地面（平均 85,122,63・標準偏差 14,20,17・横の相関 0.28。温暖の昼の等倍の画面。2026-12-26）へ寄せる。
# 色は平らな地面との間、濃淡は丘の約 9 割
MEAN = (83, 132, 58)
STD = (14.0, 18.0, 13.5)
CORR = (0.66, 0.68, 0.85)    # 色どうしの相関 (RG, RB, GB)
BLUR = (0.26, 0.40)          # 粒のぼかし (縦, 横)（pak128 の画素）


@functools.lru_cache(maxsize=None)
def turf_map(scale=1):
    """草の色の表（64 × 128 画素の輪 × scale。8 段きざみ）"""
    rng = np.random.default_rng(SEED)
    (rg, rb, gb), (sy, sx) = CORR, BLUR
    mix = np.linalg.cholesky(np.array([[1, rg, rb], [rg, 1, gb], [rb, gb, 1]]))

    def grain():
        f = road_grain._smooth(road_grain._lattice(rng, scale), sy * scale, sx * scale)
        return road_grain._unit(f - road_grain._smooth(f, 3 * scale, 6 * scale))   # 大きなしみは抜く（並べた升で繰り返しに見える）
    noise = np.clip(np.stack([grain() for _ in range(3)], -1) @ mix.T, -CLIP, CLIP)
    return np.clip(np.floor((np.array(MEAN, float) + np.array(STD) * noise) / 8 + 0.5) * 8, 0, 248).astype(np.uint8)


def _near(m):
    """m の画素と、その上下左右"""
    p = np.pad(m, 1)
    return m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def roof_mask(rgb, scale=1):
    """屋根の草の画素。アイコンのセル (0, 0)、カーソルの速度の札（青が赤より強い緑）、笠石との境の混ざった画素、坑口の中の中央分離帯の草は除く"""
    v = rgb.astype(np.int32)
    r, g, b = v[..., 0], v[..., 1], v[..., 2]
    over = g - np.maximum(r, b)
    grass = (over >= GREEN) & (r > b) & (b < MAX_BLUE)
    n = CELL * scale
    grass &= (np.arange(v.shape[0]) % n < ROOF_BOTTOM * scale)[:, None]
    grass[:n, :n] = False
    drawn = (v != turf_grain.KEY).any(-1)
    edge = _near(drawn & (over < GREEN)) & (b >= PURE_BLUE)
    return grass & ~edge


def snow_mask(rgb, scale=1):
    """雪の絵の、屋根の上面の雪の画素"""
    v = rgb.astype(np.int32)
    r, g, b = v[..., 0], v[..., 1], v[..., 2]
    n = CELL * scale
    row = np.arange(v.shape[0])
    top = (g - np.maximum(r, b) >= SNOW_EDGE) & (r > b) & (row % n < ROOF_BOTTOM * scale)[:, None]
    top[row // n % (2 * SNOW_ROWS) >= SNOW_ROWS] = False              # 夏の行だけから取る
    top[:n, :2 * n] = False                                          # アイコンとカーソル
    under = np.zeros_like(top)
    under[SNOW_ROWS * n:] = top[:-SNOW_ROWS * n]
    return under & (g >= SNOW_MIN) & (b - g >= SNOW_BLUE[0]) & (b - g <= SNOW_BLUE[1])


def _tiled(t, shape):
    """表を shape（高さ, 幅, ..）まで敷き詰める"""
    (h, w), (th, tw) = shape[:2], t.shape[:2]
    return np.tile(t, (-(-h // th), -(-w // tw), 1))[:h, :w]


def apply(rgb, scale=1):
    """シート（高さ, 幅, 3 の uint8）の屋根の草と雪の上面を塗り替えた写しを返す"""
    out = rgb.copy()
    m = roof_mask(rgb, scale)
    out[m] = _tiled(turf_map(scale), rgb.shape)[m]
    m = snow_mask(rgb, scale)
    out[m] = _tiled(turf_grain.turf_map("snow", scale), rgb.shape)[m]
    return out
