"""道路の路面に、骨材の細かい濃淡を画素の単位で入れる後処理（#1350）。MIT License。

ゲームは色を 8 段きざみに落とすので、材質のまだらで粒を作ると、縁の混ざった画素だけ 1 色ずれて青や赤紫に寄る（#1217 で消した青み）。
ここでは、描いたシートの路面の画素（R・G・B のそろった暗い灰）の明るさに濃淡の表を足してから、3 色を同じ段に丸める。色みは出ず、画面の平均の明るさは
描いた明るさにおおむね合う（段の上下の端で切るので、端に近い明るさはずれる）。

濃淡の表は、升の並び（画面で右下へ 64,32 ずれる）で必ずつながる 1 枚で、どのシートも同じセルの座標で引く。道路と、上に重ねる路面表示の板は、
下地の明るさが同じなら画素まで同じ絵になり、境が出ない。低い周波数（大きなしみ）は抜いてあるので、升を並べても同じ形の繰り返しが見えない。
"""
import functools

import numpy as np

# 路面とみる画素: 3 色の差がこれ以下で、明るさ（緑）がこの範囲。白線の縁（56 以上）と、コンクリートの陰（64 以上）は触らない
NEAR_GREY = 7
ROAD_LEVELS = (20, 55)

SEED = 5
SIZES = ((0, 0, 0.7), (0.45, 0.95, 1.0))   # 粒の (縦の大きさ, 横の大きさ, 重み)（pak128 の画素）。1 画素の粒と、少し横長の粒
AMP = 9.0                   # 濃淡の標準偏差（明るさ 0〜255 の値）
CLIP = (24, 48)             # 使う段。16 は縮小と夜で黒くつぶれ、56 は夜の変換で紫に寄る

# 色の舗装（路面表示の赤・青・緑）とみる画素: 3 色の差がこれ以上で、いちばん明るい色がこれ以下（白線の縁は触らない）
COLOR_CHROMA = 24
COLOR_MAX = 190
COLOR_AMP = 0.10            # 濃淡の標準偏差（明るさの割合）


def _lattice(rng, scale):
    """升の並びで周期になる白色ノイズ（64 × 128 の輪。(32, 64) ずらしても同じ）"""
    w = rng.standard_normal((32 * scale, 128 * scale))
    return np.concatenate([w, np.roll(w, 64 * scale, axis=1)], axis=0)


def _smooth(f, sy, sx):
    """輪の上のガウスのぼかし（sy・sx は画素）"""
    h, w = f.shape
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
    return np.fft.ifft2(np.fft.fft2(f) * np.exp(-2 * np.pi ** 2 * ((sy * ky) ** 2 + (sx * kx) ** 2))).real


def _unit(f):
    return (f - f.mean()) / f.std()


@functools.lru_cache(maxsize=None)
def grain_map(scale=1):
    """濃淡の表（平均 0・標準偏差 1）。遠近で地面の粒は画面で横に長く見えるので、横を縦の倍ほどにする"""
    rng = np.random.default_rng(SEED)
    total = 0
    for sy, sx, weight in SIZES:
        f = _lattice(rng, scale)
        f = _smooth(f, sy * scale, sx * scale) if sy or sx else f
        f = f - _smooth(f, 4 * scale, 8 * scale)   # 大きなしみは抜く（並べた升で繰り返しに見える）
        total = total + weight * _unit(f)
    return _unit(total)


def road_mask(rgb):
    v = rgb.astype(np.int32)
    g = v[..., 1]
    return (v.max(-1) - v.min(-1) <= NEAR_GREY) & (g >= ROAD_LEVELS[0]) & (g <= ROAD_LEVELS[1])


def _tiled(shape, scale):
    table = grain_map(scale)
    h, w = shape
    return np.tile(table, (h // table.shape[0] + 1, w // table.shape[1] + 1))[:h, :w]


def apply(rgb, scale=1):
    """シート（高さ, 幅, 3 の uint8）の路面に濃淡を入れた写しを返す"""
    m = road_mask(rgb)
    tone = rgb[..., 1] + AMP * _tiled(rgb.shape[:2], scale)
    level = np.clip(np.floor(tone / 8 + 0.5) * 8, *CLIP).astype(np.uint8)
    out = rgb.copy()
    out[m] = level[m][:, None]
    return out


def apply_color(rgb, scale=1):
    """色の舗装のシートの色の画素に、道路と同じ濃淡の表を、色の比を保って入れた写しを返す"""
    v = rgb.astype(np.int32)
    m = (v.max(-1) - v.min(-1) >= COLOR_CHROMA) & (v.max(-1) <= COLOR_MAX)
    lit = rgb * (1 + COLOR_AMP * _tiled(rgb.shape[:2], scale))[..., None]
    out = rgb.copy()
    out[m] = np.clip(np.round(lit), 0, 255).astype(np.uint8)[m]
    return out
