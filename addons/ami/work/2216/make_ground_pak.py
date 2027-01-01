"""#2216 の見本: 砂の舗装と波打ち際の dat を書き、makeobj で work/2216/beach_ground.pak にする（配布物には入れない）"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import ami_dat  # noqa: E402

GROUND = os.path.join(HERE, "ground")
for name in ("ami_sidewalk_beach", "ami_sidewalk_beach_wave", "ami_sidewalk_beach_grey", "ami_sidewalk_beach_grey_wave", "ami_sidewalk_beach_ragged"):
    with open(os.path.join(GROUND, name + ".dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(ami_dat.sidewalk_dat_text(name, name))
subprocess.run(["makeobj", "pak256", os.path.join(HERE, "beach_ground.pak"), "./"], cwd=GROUND, check=True)
