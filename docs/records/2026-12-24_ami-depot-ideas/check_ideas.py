"""案のシートの確かめ（#1219）。python3 check_ideas.py <シートの置き場> [案 ...]。Pillow と numpy だけ。

1. 塗った画素が、箱 1 段の六角形の中か。奥の絵の上端が y32 より下か（addons/ami/checks/check_depot.py と同じ決まり）
2. 入口: 今の車庫の手前の絵（入口が手前の向き）で空いている口の画素を、案の手前の絵が塗っていないか
3. 色: 意図しない特別な色が無いか。半透明の画素は、口の灯り（#4D4D4D。奥の絵）だけか
4. 会社の色・夜に灯る画素の数（向きごと）
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.join(HERE, "..", "..", "..", "addons", "ami")
sys.path[:0] = [os.path.join(AMI, "checks"), os.path.join(AMI, "blender")]
import check_depot  # noqa: E402

CLEAR = np.array([231, 255, 255])
PLAYER1 = [0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF]
OTHER = [0x7B5803, 0x8E6F04, 0xA18605, 0xB49D07, 0xC6B408, 0xD9CB0A, 0xECE20B, 0xFFF90D, 0x7F9BF1, 0xFFFF53, 0xFF211D, 0x01DD01, 0x6B6B6B,
         0x9B9B9B, 0xB3B3B3, 0xC9C9C9, 0xDFDFDF, 0xE3E3FF, 0xC1B1D1, 0xFF017F, 0x0101FF]
LIT = [0x57656F, 0x4D4D4D]
HEXAGON = np.zeros((128, 128), bool)
for _y in range(128):
    _a, _b = check_depot.span(_y, 0)
    HEXAGON[_y, _a:_b] = True


def cell(im, r, c):
    return im[r * 256:r * 256 + 256, c * 256:c * 256 + 256]


def opening(kind):
    """今の車庫の、向き 0・1 の手前の絵の口（下の道と奥の絵が見える画素）: 列ごとに、塗った画素に上を挟まれた透明な画素"""
    im = np.asarray(Image.open(os.path.join(AMI, "src", f"ami_{kind}_depot.png")).convert("RGB")).astype(int)
    out = []
    for lay in (0, 1):
        on = (cell(im, 1, lay) != CLEAR).any(axis=2)[96:224, 64:192]
        out.append(HEXAGON & ~on & (np.cumsum(on, axis=0) > 0))
    return out


def main(folder, names):
    bad = 0
    for name in names:
        im = np.asarray(Image.open(os.path.join(folder, name + ".png")).convert("RGBA")).astype(int)
        key = im[..., 0] * 65536 + im[..., 1] * 256 + im[..., 2]
        on = (im[..., :3] != CLEAR).any(axis=2)
        full = np.zeros((256, 256), bool)
        full[96:224, 64:192] = HEXAGON          # offset -64,-96
        out = [int((cell(on, r, c) & ~full).sum()) for r in range(4) for c in range(4)]
        tops = [int(np.nonzero(cell(on, r, c).any(axis=1))[0][0]) - 96 for r in (0, 2) for c in range(4)]
        shut, size = 0, 0
        for lay, hole in enumerate(opening(name.split("_")[0])):
            for r in (1, 3):
                shut += int((cell(on, r, lay)[96:224, 64:192] & hole).sum())
                size += int(hole.sum())
        stray = int((np.isin(key, OTHER) & on).sum())
        half = (im[..., 3] < 255) & on
        rows = np.arange(im.shape[0]) // 256
        odd = int((half & ((key != 0x4D4D4D) | (rows % 2 == 1)[:, None])).sum())
        pc = [int((np.isin(cell(key, r, c), PLAYER1)).sum()) for r in (1,) for c in range(4)]
        lit = [int((np.isin(cell(key, 0, c), LIT) | False).sum() + np.isin(cell(key, 1, c), LIT).sum()) for c in range(4)]
        ok = not (any(out) or min(tops) < 32 or stray or odd)
        bad += not ok
        print(f"{'ok ' if ok else 'NG '}{name}: 六角形の外 {sum(out)}・奥の絵の上端 y{min(tops)}・口を塞ぐ画素 {shut}/{size}"
              f"・意図しない特別な色 {stray}・意図しない半透明 {odd}・会社の色（手前の絵、夏、向き 0〜3）{pc}・夜に灯る画素 {lit}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    args = sys.argv[2:] or sorted(f[:-4] for f in os.listdir(sys.argv[1]) if f.endswith(".png"))
    main(sys.argv[1], args)
