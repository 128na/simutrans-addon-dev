"""6 車線のトンネルの広い坑口（#1102）の真ん中の列（dat の m のキー）の中に置く、中央分離帯と柱。render.py が tunnel_sheet の broad の middle に渡す。

分離帯は路面表示 lane6_m の物（sheetlib の marking.py。半幅 MARKING_W6_CURB、コンクリの縁 MARKING_MEDIAN_CURB_W）を口の中へ延ばし、
先に角柱を 1 本立てる（2026-12-22、ユーザーの決定。薄い壁・丸柱 2 本と比べて選んだ）。
柱は奥の絵に描き、道に沿った線（RAISE）より奥の側の画素だけを手前の絵にも描く。奥の側の車線の車両は柱に隠れ、手前の側の車線の車両は
柱の手前に見える。線は、ゲームの写真で測った車両の範囲の間に置いた（pak128 のトラックと 2 階建てバス。奥の側の車線の車両は -1.60 以下、
手前の側は -1.06 以上。2026-12-23、左側通行）。

座標は口に沿った (s, v)（s は高い側が正でタイルの辺が ±TILE/2、v は横）。手前のマスの絵は s + v > 0 の側に後から重なる（口が手前を向く
n・w）ので、分離帯・柱・影をどれも s + v <= 0 に収める。はみ出すと、マスの境で縦に切れる。
"""
from sheetlib import core
from sheetlib import marking as M
from sheetlib import sheetlib as S

END = -1.7       # 分離帯の先（s）
OUTSIDE = 0.4    # 口の辺より外へ延ばす量（辺で止めると、端の側面が隣の表示との境に暗い点線で出る）
SHADOW_RUN = 1.69  # 影の先が s + v の向きに進む量（物の高さに対する倍率）
SHADOW_GAP = 0.1   # 影の先を s + v = 0 の手前で止める余り
PILLAR = (-4.6, -3.0, 0.8)  # 柱（角柱 1 本。s の始め, s の終わり, 半幅）

RAISE = -1.33   # 柱を手前の絵にも描く境の線（床の高さで測った v）。これより奥の側の画素だけ


def build(d, snow, isle, snow_mat):
    """d は高い側の向き。返すのは (柱, RAISE)（tunnel_sheet の broad の middle）。isle は (縁石, 夏の芝, 雪の芝) の材質を作る関数（render.py の MARKING_ISLE）、snow_mat は雪の材質を作る関数"""
    a = (d.x, d.y)
    curb, inset = M.MARKING_W6_CURB, M.MARKING_MEDIAN_CURB_W
    start = -core.TILE / 2 - OUTSIDE
    strip = lambda b, end: [(start, -b), (end, -b), (end, b), (start, b)]
    M._prism("median_curb", a, strip(curb, END), isle[0](), (0.0, 0.10))
    M._prism("median_grass", a, strip(curb - inset, END - inset), (snow_mat if snow else isle[1])(), (0.0, 0.11), ends=False)
    wall = core.material(*S._M_WALL)
    s0, s1, b = PILLAR
    pillar = M._prism("median_pillar", a, [(s0, -b), (s1, -b), (s1, b), (s0, b)], wall, (0.0, S.TUNNEL_BORE[1]))
    pillar.visible_shadow = False
    # 影は低い写しに落とさせる。柱の高さのままだと影が手前のマスの側へ伸びて、マスの境で縦に切れる。写しは柱の面と重ならないよう少し縮める
    h = (-SHADOW_GAP - (s1 + b)) / SHADOW_RUN
    c, k, w = (s0 + s1) / 2, (s1 - s0) / 2 * 0.97, b * 0.97
    M._prism("median_pillar_shadow", a, [(c - k, -w), (c + k, -w), (c + k, w), (c - k, w)], wall, (0.0, h))
    return pillar, RAISE
