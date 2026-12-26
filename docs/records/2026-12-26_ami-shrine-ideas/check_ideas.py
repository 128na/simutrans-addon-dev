"""案のシートを確かめる（#1529）: python3 check_ideas.py <シートの置き場>。奥の絵の上端・本体が数える高さの段・特別な色・ゲームの色で横の隣と違う割合"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import zoom_preview as Z  # noqa: E402

for f in sorted(os.listdir(sys.argv[1])):
    a = np.array(Image.open(os.path.join(sys.argv[1], f)).convert("RGBA"))
    tops, used, semi = [], {}, 0
    game = [0, 0]
    for r in (0, 1):
        for c in range(4):
            q = a[r * 256:(r + 1) * 256, c * 256:(c + 1) * 256]
            on = q[..., 3] > 0
            ys, xs = np.nonzero(on)
            tops.append(int(ys.min()) - 96)                    # dat の -96 を足した、升の中の行
            assert xs.min() >= 64 and xs.max() < 192, f
            code = Z.encode(q)
            for k in code[(code >> 40) == Z.SPEC] & 0xFF:
                name = "%06X" % Z.SPECIAL[int(k)]
                used[name] = used.get(name, 0) + 1
            semi += int(((q[..., 3] > 0) & (q[..., 3] < 255)).sum())
            v = q[..., :3] >> 3
            both = on[:, 1:] & on[:, :-1]
            game[0] += int((both & (v[:, 1:] != v[:, :-1]).any(axis=2)).sum())
            game[1] += int(both.sum())
    glow = (a[512:, :, 3] > 0).sum()
    print(f"{f}: 奥の絵の上端 y{min(tops)}・高さ {max((64 - t) // 8 for t in tops)} 段（コードの式から。1 段 8px）・特別な色 {used}・奥の半透明 {semi}・光 {glow}px・ゲームの色で隣と違う {100 * game[0] / game[1]:.0f}%")
