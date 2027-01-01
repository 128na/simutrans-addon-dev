"""#2216 の見本: 区画の建物の dat（type=cur の 1x1。季節の絵 5 枚 = 夏・秋・冬・春・雪）を書き、makeobj で work/2216/beach_plot.pak にする"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import ami_dat  # noqa: E402

PLOTS = os.path.join(HERE, "plots")
ROW = (0, 1, 1, 1, 2)  # 季節の番号 → シートの行（0 夏の人あり・1 片付けた後・2 雪）
for name in ("ami_beach_plot_a", "ami_beach_plot_b", "ami_beach_plot_c"):
    lines = ["obj=building", f"name={name}", "copyright=AMI (CC BY 4.0)", "type=cur", "intro_year=1930", "intro_month=1",
             "retire_year=2999", "retire_month=1", "dims=1,1,4", "chance=0", "noconstruction=1", "needs_ground=1",
             "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", "cost=1000"]
    for layout in range(4):
        for season, row in enumerate(ROW):
            lines.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{row}.{layout},{ami_dat.DEPOT_OFFSET}")
    with open(os.path.join(PLOTS, name + ".dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
subprocess.run(["makeobj", "pak256", os.path.join(HERE, "beach_plot.pak"), "./"], cwd=PLOTS, check=True)
