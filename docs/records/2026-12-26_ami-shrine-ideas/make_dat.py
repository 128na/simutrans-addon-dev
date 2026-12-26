"""試しの dat を書く（#1529）: python3 make_dat.py <出力の置き場>。名所の建物（type=cur）、4 向き × 夏・雪、足元の光は手前の絵。
pak にするとき、シートのセルは 256px なので makeobj には pak256 を渡す（pak128 だと絵が切れる）"""
import os
import sys

VALUES = {"shrine_a": (60000, 12), "shrine_b": (80000, 12), "shrine_b2": (80000, 12), "chozu_a": (15000, 0), "chozu_b": (20000, 0)}

for name, (cost, pax) in VALUES.items():
    lines = ["# 試しの dat（#1529 の案。本番の物ではない）", "obj=building", f"name=ami_try_{name}", "copyright=AMI (CC BY 4.0)", "type=cur", "intro_year=1900", "intro_month=1", "retire_year=2999",
             "retire_month=1", "dims=1,1,4", f"passengers={pax}", "chance=0", "noconstruction=1", "needs_ground=1",
             "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", f"cost={cost}", "maintenance=0"]
    for lay in range(4):
        for snow in (0, 1):
            lines += [f"backimage[{lay}][0][0][0][0][{snow}]={name}.{snow}.{lay},-64,-96", f"frontimage[{lay}][0][0][0][0][{snow}]={name}.{2 + snow}.{lay},-64,-96"]
    with open(os.path.join(sys.argv[1], name + ".dat"), "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
