"""work/2279/sample/（fes.py が描く）の dat を書き、work/2279/fes.pak を作る（makeobj の大きさは pak256 = シートの 1 マス 256px）"""
import os
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(AMI, "blender"), os.path.join(AMI, "..", "..", "tools", "blender")]
import ami_dat as D  # noqa: E402
WORK = os.path.join(AMI, "work", "2279")
OUT = os.path.join(WORK, "sample")


def building(name):
    out = D._head(f"# AMI: {name}（CC BY 4.0）。祭りの見本（#2279）", "building", name, 1900, before=["type=cur"],
                  after=["dims=1,1,4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                         "climates=desert,tropic,mediterran,temperate,tundra,rocky,arctic", "cost=100"])
    for q in range(4):
        for s in (0, 1):
            out += [f"{key}[{q}][0][0][0][0][{s}]={name}.{row + s}.{q},{D.DEPOT_OFFSET}" for key, row in (("backimage", 0), ("frontimage", 2))]
    return "\n".join(out) + "\n"


dats = {f"zz_fes_{n}": building(f"zz_fes_{n}") for n in ("stall_grill_a", "stall_grill_b", "stall_goldfish", "stall_candy", "yagura_a", "yagura_b")}
for k in "ab":
    for v in ("", "_back", "_front"):
        n = f"zz_fes_lantern_{k}{v}"
        dats[n] = D.sidewalk_wall_dat_text(n, n, kind="提灯の列の見本（#2279）")
    dats[f"zz_fes_nobori_{k}"] = D.sign_torii_dat_text(f"zz_fes_nobori_{k}", "wood", False)
for n, t in dats.items():
    with open(os.path.join(OUT, n + ".dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write(t)
pak = os.path.join(WORK, "fes.pak")
if os.path.exists(pak):
    os.remove(pak)
p = subprocess.run(["makeobj", "pak256", pak] + [n + ".dat" for n in dats], cwd=OUT, capture_output=True)
text = (p.stdout + p.stderr).decode("utf-8", "replace")
print("\n".join(x for x in text.splitlines() if "ERROR" in x.upper() or "WARN" in x.upper()) or f"ok {len(dats)} 個 {pak}")
sys.exit(p.returncode)
