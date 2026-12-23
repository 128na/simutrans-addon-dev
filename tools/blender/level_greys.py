"""灰色の面の段を 3 色そろえて、ゲームの 16 ビットの色で緑・赤紫のまだらが出ないようにする後処理（#1218）。MIT License。

level_steps は pak256.LongScale の tools/greys.py（https://github.com/128-bit-net/pak256 、コミット 58c3b54a）の level_steps を写した物。
違いは、本体の特殊色（夜に光る灯りなど）の画素を変えないことだけ。

描画に組み込むときは、アドオンの render.py で、掛けるシートを後処理の一覧に足す（AMI は addons/ami/blender/render.py の LEVEL_GREYS）。
下見は、掛けた写しを作って zoom_preview.py の --before と比べる:
    python -X utf8 tools/blender/level_greys.py <シート.png> -o <写し.png>
掛けて良くなる絵の見分けは docs/reference/pak-image-color.md。
"""
import argparse
import os

import numpy as np

CLEAR = (231, 255, 255)
# 本体が夜に光らせる、R = G = B の特殊色。灰色をそろえた結果がちょうどこの色になると、桁が光る
GLOWING_GREYS = (0x4D, 0x6B, 0x9B, 0xB3, 0xC9, 0xDF)
# 灰色に見える特殊色（R・G・B の差が 24 以下）。元の絵でこの色の画素は、灯りとして置いた物なので変えない
KEPT_SPECIALS = ((0x57, 0x65, 0x6F),) + tuple((g, g, g) for g in GLOWING_GREYS)


def level_steps(rgb, clear=CLEAR, tidy=False):
    """灰色の画素の色味を、本体の 8 段きざみの色でそろえた写しを返す。rgb は (高さ, 幅, 3) の uint8 の配列。
    本体は R・G・B を別々に 8 段へ切り捨てるので、灰色の濃淡の境で 1 色だけ段がずれる。明るさの段は緑で決め、
    赤と青は、緑との差を 8 段に丸めて足す。濃淡の境に散る 1 画素の点は、周りの段にそろえる。
    tidy は、周りの段にそろえた点の、段の中の端数（ゲームの画面では見えない）も、元の値に近い側の端にする。"""
    v = rgb.astype(np.int32)
    kept = (v == clear).all(axis=2)
    for special in KEPT_SPECIALS:
        kept |= (v == special).all(axis=2)
    grey = (v.max(axis=2) - v.min(axis=2) <= 24) & ~kept
    level = v[..., 1] >> 3
    h, w = level.shape
    for _ in range(2):  # 1 段だけ違う 1 画素の点を周りにそろえる。線の上の画素（向かい合う隣が同じ段）は残す
        pad = np.pad(np.where(grey, level, -9), 1, constant_values=-9)
        ring = np.stack([pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] for dy, dx in
                         ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))])
        same = ring == level
        line = (same[:4] & same[4:]).any(axis=0)
        for step in (-1, 1):
            around = (ring == level + step).sum(axis=0)
            level = np.where(grey & ~line & (same.sum(axis=0) <= 2) & (around >= 5), level + step, level)
    low = v[..., 1] & 7
    if tidy:
        low = np.where(level < v[..., 1] >> 3, 7, np.where(level > v[..., 1] >> 3, 0, low))
    level = level * 8
    out = v.copy()
    for ch in (0, 2):
        out[..., ch] = np.clip(level + ((v[..., ch] - v[..., 1] + 4) // 8) * 8, 0, 248) + low
    out[..., 1] = level + low
    glow = np.isin(out[..., 1], GLOWING_GREYS) & (out[..., 0] == out[..., 1]) & (out[..., 1] == out[..., 2])
    out[..., 2] = np.where(glow, out[..., 2] - 1, out[..., 2])  # 8 段の中の 1 だけずらす（見える色は同じ）
    return np.where(grey[..., None], out, v).astype(np.uint8)


def main(argv=None):
    from PIL import Image  # Blender の Python には無いので、CLI の中で読む

    ap = argparse.ArgumentParser(description="灰色の段をそろえた写しを作る")
    ap.add_argument("sheet")
    ap.add_argument("-o", "--out", required=True)
    args = ap.parse_args(argv)
    img = Image.open(args.sheet)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA")
    a = np.array(img)
    a[..., :3] = level_steps(a[..., :3])
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    Image.fromarray(a).save(args.out)


if __name__ == "__main__":
    main()
