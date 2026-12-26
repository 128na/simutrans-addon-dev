"""試しの dat と pak を作る（#1528）。python3 make_pak.py <sheets の置き場> [コマ数 8] [1 コマの ms 200]

動かない絵は backimage に 1 枚だけ、湯気は frontimage に phase（コマ）を並べる。本体は、奥の絵が動かない建物では手前の絵の範囲だけを
描き直す（obj/gebaeude.cc の sync_step の background_animated）。makeobj の大きさは AMI の本番と同じ pak256（256px のセル）。
"""
import os
import subprocess
import sys

from steam import CELL  # noqa: F401  シートのセルの大きさ（256）

NAMES = ("ashiyu_a", "ashiyu_b", "yagura_a", "yagura_b", "yukemuri_a", "yukemuri_b")


def dat(name, frames, ms):
    out = [f"# 見本（#1528）: {name}。本番の物ではない", "obj=building", f"name=try_{name}", "copyright=AMI (CC BY 4.0)", "type=cur",
           "intro_year=1900", "intro_month=1", "retire_year=2999", "retire_month=1", "dims=1,1,4", "passengers=0", "chance=0",
           "noconstruction=1", "needs_ground=1", "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", "cost=1000", f"animation_time={ms}"]
    for lay in range(4):
        for season in (0, 1):
            out.append(f"backimage[{lay}][0][0][0][0][{season}]={name}.{season}.{lay},-64,-96")
            out += [f"frontimage[{lay}][0][0][0][{n}][{season}]={name}_steam{frames}.{season * 4 + lay}.{n},-64,-96" for n in range(frames)]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    where, frames, ms = sys.argv[1], int((sys.argv + [8])[2] if len(sys.argv) > 2 else 8), int(sys.argv[3] if len(sys.argv) > 3 else 200)
    for n in NAMES:
        with open(os.path.join(where, f"try_{n}.dat"), "w", encoding="utf8", newline="\n") as f:
            f.write(dat(n, frames, ms))
    subprocess.run(["makeobj", "pak256", f"try{frames}.pak", *(f"try_{n}.dat" for n in NAMES)], cwd=where, check=True)
    print(f"try{frames}.pak", os.path.getsize(os.path.join(where, f"try{frames}.pak")), "バイト")
