"""見本の dat と pak（ami1858_heliport.pak）と、草地に並べた 3 倍のプレビューを、このスクリプトのあるフォルダに作る: python -X utf8 <このフォルダ>/pack.py"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(AMI, "blender"), os.path.join(AMI, "..", "..", "tools", "blender")]
import ami_dat  # noqa: E402
import sheet_settings  # noqa: E402
import turf_grain  # noqa: E402

PLANS = {"a": "地上のヘリポート", "b1": "病院の屋上風（緑の床に黄）", "c": "島や山の小さな発着場"}
names = []
for plan, words in PLANS.items():
    name = f"ami1858_heliport_{plan}"
    cells = [("backimage", layout, 0, 0, s, (s, 0)) for s in (0, 1) for layout in range(16)]
    text = ami_dat._building_dat(f"# AMI の案の見本（#1858。配らない）: {words}", name, 1900, "stop", "air", dict(cost=30000, maintenance=900, level=1),
                                 "1,1,16", (0, 1), (1, 1), cells, enables=("enables_pax=1", "enables_post=1"), offset=ami_dat.OFFSET, cursor_offset="-64,-40")
    with open(os.path.join(HERE, name + ".dat"), "w", encoding="utf8", newline="\n") as f:
        f.write(text)
    names.append(name)
r = subprocess.run(["makeobj", sheet_settings.PAKSET, "ami1858_heliport.pak", *(n + ".dat" for n in names)], cwd=HERE, capture_output=True, text=True, encoding="utf8", errors="replace")
print(r.stdout, r.stderr)
if r.returncode or "warning" in (r.stdout + r.stderr).lower() or "error" in (r.stdout + r.stderr).lower():
    sys.exit(1)

W, H, K = 156, 124, 3
rows = []
for s, season in enumerate(("summer", "snow")):
    t = turf_grain.turf_map(season)
    back = np.tile(t, (3, 6, 1))[:H, :W * 4].copy()
    for i, n in enumerate(names):
        im = np.array(Image.open(os.path.join(HERE, n + ".png")).convert("RGB"))[s * 256 + 46:s * 256 + 46 + H, 128 - W // 2:128 + W // 2]
        on = (im != turf_grain.KEY).any(-1)
        back[:, i * W:(i + 1) * W][on] = im[on] & 0xF8                      # ゲームの 8 段きざみ
    rows.append(back)
out = Image.fromarray(np.concatenate(rows))
out.resize((out.width * K, out.height * K), Image.NEAREST).save(os.path.join(HERE, "preview_x3.png"))
