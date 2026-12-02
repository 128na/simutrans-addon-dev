"""usage: compose2_443.py <glass.png> <rings_all.png> <rings_nodiag.png> <out.png> : 試作 A（ガラス + 辺の輪）を 1 枚の RGBA にする。
- 輪（不透明）: 通常のセルは rings_all、T字・十字のセルは rings_nodiag（斜めの枝の輪を除く）+ T字の枝の端の輪は直線のセルから写す
- ガラス（アルファ 51〜）: 直線などは描画の明るさをグラデーションと光の筋に、T字・十字は縦のグラデーションだけ（殻が重なっても継ぎ目が出ない）"""
import sys
import numpy as np
from PIL import Image

C = 256
gp, rp, r2p, out = sys.argv[1:5]
load = lambda p: np.array(Image.open(p).convert("RGB")).astype(np.int32)
g, r1, r2 = load(gp), load(rp), load(r2p)
key = lambda x: (x[..., 0] == 231) & (x[..., 1] == 255) & (x[..., 2] == 255)
H, W = g.shape[:2]
res = np.zeros((H, W, 4), np.uint8)
C0, C1, WHITE = np.array([108, 187, 224]), np.array([172, 217, 238]), np.array([245, 250, 255])


def q(col):  # RGB343 にそろえる
    col = col.copy()
    col[..., 0] = np.clip((col[..., 0] // 32) * 32 + 16, 0, 255)
    col[..., 1] = np.clip((col[..., 1] // 16) * 16 + 8, 0, 255)
    col[..., 2] = np.clip((col[..., 2] // 32) * 32 + 16, 0, 255)
    return col


lum_all = g[..., 0] * 0.299 + g[..., 1] * 0.587 + g[..., 2] * 0.114
gm_all = ~key(g)
lo, hi = np.percentile(lum_all[gm_all], 5), np.percentile(lum_all[gm_all], 95)
nr, nc = H // C, W // C
for r in range(nr):
    for c in range(nc):
        sl = (slice(r * C, (r + 1) * C), slice(c * C, (c + 1) * C))
        junction = (r in (3, 7)) and 5 <= c <= 9
        gm = gm_all[sl]
        if gm.any():
            if junction:
                ys = np.where(gm.any(axis=1))[0]
                t = np.clip((np.arange(C)[:, None] - ys.min()) / max(ys.max() - ys.min(), 1), 0, 1) * np.ones((1, C))
                L = 1.0 - 0.8 * t  # 上が明るく下が暗い
                hl = np.zeros_like(L, bool)
            else:
                L = np.clip((lum_all[sl] - lo) / max(hi - lo, 1e-6), 0, 1)
                hl = L > 0.8
            col = C0[None, None, :] + (C1 - C0)[None, None, :] * L[..., None]
            col = np.where(hl[..., None], WHITE[None, None, :] * 0.6 + col * 0.4, col)
            col = q(col)
            a = np.where(hl, 96, 51).astype(np.uint8)
            blk = res[sl]
            blk[gm, :3] = col[gm].astype(np.uint8)
            blk[gm, 3] = a[gm]
        # 輪
        rings = (r2 if junction else r1)[sl].copy()
        rm = ~key(rings)
        if junction:
            base = r - 3  # 0（奥の絵の行）か 4（手前の絵の行）→ 直線のセルの行
            src = {5: (3, False), 6: (2, False), 7: (3, True), 8: (2, True)}.get(c)  # (直線のセルの列, 左半分か)
            if src is not None:
                sc, left = src
                s2 = (slice((0 if r == 3 else 4) * C, (0 if r == 3 else 4) * C + C), slice(sc * C, (sc + 1) * C))
                extra = ~key(r2[s2])
                half = np.zeros((C, C), bool)
                if left:
                    half[:, : C // 2] = True
                else:
                    half[:, C // 2:] = True
                extra &= half
                rings[extra] = r2[s2][extra]
                rm = rm | extra
        blk = res[sl]
        blk[rm, :3] = rings[rm].astype(np.uint8)
        blk[rm, 3] = 255
Image.fromarray(res, "RGBA").save(out)
print(out, int((res[..., 3] == 51).sum()), int((res[..., 3] == 255).sum()))
