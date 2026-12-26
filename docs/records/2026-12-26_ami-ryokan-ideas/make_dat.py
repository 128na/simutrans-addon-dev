"""試しの dat を書く（#1527）。python3 make_dat.py <シートの置き場>（シートと同じ所に ryokan_<案>.dat を書く）
名所の建物（type=cur・passengers=0・chance=0）。値段の案は記録の「名前・値段」の表。"""
import os
import sys

SIZES = {"a": ((1, 1), 600), "b": ((1, 1), 900), "c": ((2, 1), 800), "d": ((1, 1), 600)}      # (向き 0 の横, 縦)・1 マスの費用（cr）

for k, ((w, h), cost) in SIZES.items():
    n = w * h
    out = ["obj=building", f"name=ami_ryokan_{k}", "copyright=AMI (CC BY 4.0)", "type=cur", "intro_year=1900", "intro_month=1", "retire_year=2999",
           "retire_month=1", f"dims={w},{h},4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
           "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost * 100}"]
    for lay in range(4):
        sw, sh = (w, h) if lay % 2 == 0 else (h, w)
        for i, (y, x) in enumerate((y, x) for y in range(sh) for x in range(sw)):
            for s in (0, 1):
                out.append(f"backimage[{lay}][{y}][{x}][0][0][{s}]=ryokan_{k}.{s}.{lay * n + i},-64,-96")
                out.append(f"frontimage[{lay}][{y}][{x}][0][0][{s}]=ryokan_{k}.{2 + s}.{lay * n + i},-64,-96")
    open(os.path.join(sys.argv[1], f"ryokan_{k}.dat"), "w", encoding="utf8", newline="\n").write("\n".join(out) + "\n")
