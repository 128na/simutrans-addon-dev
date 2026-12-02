"""チューブ式リニアのカバー（way-object ami_maglev_tube_cover）のシートを、ガラスの半透明つきで合成する（#443）。

手本は iss の marine（refs の iss/src/way/maglev/marine*.png。作りを読むだけ。画像・dat は使わない）: ガラスはアルファ 51（約 20%）の淡い空色で、
縦のグラデーションと光の筋があり、輪（縁の白〜銀）は不透明。AMI のシートは RGB だけ（透過はカラーキー #E7FFFF）なので、このカバーのシートだけ、
次の 3 枚の RGB のシートを重ねて RGBA の 1 枚にする（render.py の tube_cover_sheet が描く）:
    ガラス   ガラスの殻だけ（描画の明るさを、グラデーションと光の筋の元にする）
    輪       辺（腕の端）の輪
    輪（斜め無し）  T字・十字用: 斜めの枝の輪を除いた物

重ね方:
  - 通常のセルは、ガラスと輪（不透明）を重ねる。
  - T字・十字のセル（行 3 と手前の絵の行。列 5〜9）は、ガラスの殻が腕ごとに重なるので、描画の明るさを使わず縦のグラデーションだけで塗る
    （重なっても継ぎ目が出ない一体の殻になる）。輪は斜めの枝を除いた物で、T字の枝の端の輪は、直線のセルの輪の片側を写す。
  - 画面で縦向きの斜め（sw・ne とそのカーブのセル）は、ガラスが薄く見えないよう、アルファと光の筋を強める。
色は pak のアルファの決まり（docs/reference/pak-image-color.md の 5 章。RGB343）に合わせ、赤・青を 32、緑を 16 の倍数にそろえる。
透明な画素の色は #E7FFFF（アルファ 0）にする（RGB だけを読む検査の道具が、今までと同じに空のセルを見分けられるように）。
"""
import numpy as np
import sheet_rows
import sheetlib as R

GLASS_ALPHA = 51           # iss のガラス（約 20%）
GLASS_ALPHA_BOOST = 76     # 縦向きの斜めのセル
HIGHLIGHT_ALPHA = 96       # 光の筋
HIGHLIGHT_ALPHA_BOOST = 120
GLASS_TOP, GLASS_BOTTOM = (172, 217, 238), (108, 187, 224)   # iss の縦のグラデーションの端の色（上が明るい）
HIGHLIGHT_RGB = (245, 250, 255)
HIGHLIGHT_FROM = 0.80      # 描画の明るさ（正規化）がこれを超える所を光の筋にする
VERTICAL_DIAG_COLS = (0, 2, 5, 7)  # 画面で縦向きの斜め（sw・ne）とそのカーブのセル（行 2）の列
JUNCTION_COLS = range(5, 10)       # 行 3 の T字（nse・new・nsw・sew）と十字（nsew）
# T字の枝の端の輪を写す直線のセル: 列 → (直線のセルの列, 左半分か)。nse は東（ew の右）、new は北（ns の右）、nsw は西（ew の左）、sew は南（ns の左）
BRANCH_ENDS = {5: (3, False), 6: (2, False), 7: (3, True), 8: (2, True)}


def _quant(col):
    """RGB343 にそろえる（赤・青は 32、緑は 16 の倍数の中ほど）"""
    col = np.asarray(col, np.float32).copy()
    col[..., 0] = np.clip((col[..., 0] // 32) * 32 + 16, 0, 255)
    col[..., 1] = np.clip((col[..., 1] // 16) * 16 + 8, 0, 255)
    col[..., 2] = np.clip((col[..., 2] // 32) * 32 + 16, 0, 255)
    return col


def _is_key(a):
    return (a[..., 0] == R.TRANSPARENT[0]) & (a[..., 1] == R.TRANSPARENT[1]) & (a[..., 2] == R.TRANSPARENT[2])


SPECK_PX = 24  # 斜めのセルで、これ（128 の画素数。256 は 4 倍）より小さい輪の切れ端は消す


def _drop_specks(mask, min_px):
    """8 近傍でつながった画素の塊のうち、min_px より小さい物を False にした mask を返す（輪の切れ端。斜めのタイルの頂点で半分の輪の端の面が小さく残る）"""
    mask = mask.copy()
    seen = np.zeros_like(mask)
    h, w = mask.shape
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        comp, stack = [], [(y0, x0)]
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and mask[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        stack.append((yy, xx))
        if len(comp) < min_px:
            for y, x in comp:
                mask[y, x] = False
    return mask


def compose(glass, rings, rings_nodiag):
    """3 枚の RGB（透過は #E7FFFF）のシートの配列から、RGBA のシートの配列を作る"""
    g, r1, r2 = (np.asarray(x[..., :3], np.int32) for x in (glass, rings, rings_nodiag))
    c = R.CELL
    h, w = g.shape[:2]
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = R.TRANSPARENT
    gm_all = ~_is_key(g)
    lum = g[..., 0] * 0.299 + g[..., 1] * 0.587 + g[..., 2] * 0.114
    lo, hi = np.percentile(lum[gm_all], 5), np.percentile(lum[gm_all], 95)
    front = sheet_rows.WALL_FRONT_ROW
    top, bottom, white = (np.array(x, np.float32) for x in (GLASS_TOP, GLASS_BOTTOM, HIGHLIGHT_RGB))
    for r in range(h // c):
        for col in range(w // c):
            sl = (slice(r * c, (r + 1) * c), slice(col * c, (col + 1) * c))
            base_row = r % (2 * front) if front else r  # 夏の奥の行 0〜3・手前の行 4〜7（雪の行は無い）
            junction = base_row in (3, 3 + front) and col in JUNCTION_COLS
            boost = base_row in (2, 2 + front) and col in VERTICAL_DIAG_COLS
            blk = out[sl]
            gm = gm_all[sl]
            if gm.any():
                if junction:
                    ys = np.where(gm.any(axis=1))[0]
                    t = np.clip((np.arange(c)[:, None] - ys.min()) / max(ys.max() - ys.min(), 1), 0, 1) * np.ones((1, c))
                    light = 1.0 - 0.8 * t  # 上が明るく下が暗い縦のグラデーション
                    hl = np.zeros((c, c), bool)
                else:
                    light = np.clip((lum[sl] - lo) / max(hi - lo, 1e-6), 0, 1)
                    hl = light > (HIGHLIGHT_FROM - (0.1 if boost else 0.0))
                colr = bottom[None, None, :] + (top - bottom)[None, None, :] * light[..., None]
                colr = np.where(hl[..., None], white[None, None, :] * 0.6 + colr * 0.4, colr)
                colr = _quant(colr)
                alpha = np.where(hl, HIGHLIGHT_ALPHA_BOOST if boost else HIGHLIGHT_ALPHA, GLASS_ALPHA_BOOST if boost else GLASS_ALPHA)
                blk[gm, :3] = colr[gm].astype(np.uint8)
                blk[gm, 3] = alpha[gm].astype(np.uint8)
            ring = (r2 if junction else r1)[sl].copy()
            rm = ~_is_key(ring)
            if junction and col in BRANCH_ENDS:
                src_col, left = BRANCH_ENDS[col]
                src_row = 0 if base_row == 3 else front
                s2 = (slice(src_row * c, (src_row + 1) * c), slice(src_col * c, (src_col + 1) * c))
                half = np.zeros((c, c), bool)
                half[:, :c // 2] = left
                half[:, c // 2:] = not left
                extra = ~_is_key(r2[s2]) & half
                ring[extra] = r2[s2][extra]
                rm |= extra
            if base_row in (2, 2 + front):  # 斜め・カーブのセル（行 2）
                rm = _drop_specks(rm, SPECK_PX * (c // 256) ** 2)
            blk[rm, :3] = ring[rm].astype(np.uint8)
            blk[rm, 3] = 255
    return out


def compose_files(glass_png, rings_png, rings_nodiag_png, out_png):
    """3 枚の PNG から、RGBA の PNG を書く"""
    arrs = [R.load_rgba8(p) for p in (glass_png, rings_png, rings_nodiag_png)]
    R.save_rgba(out_png, compose(*arrs))
