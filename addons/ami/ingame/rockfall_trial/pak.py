import re, shutil, subprocess, sys, os
ami, S = sys.argv[1:]
d = f"{S}/2085_trialpak"
os.makedirs(d, exist_ok=True)
for n in ("trial_rk_arc", "trial_rk_ell"):
    shutil.copy(f"{S}/2085_sheets/{n}.png", d)
shutil.copy(f"{ami}/src/ami_wall_road_rockfall_back.png", d)
shutil.copy(f"{ami}/src/ami_wall_road_rockfall_front.png", d)
read = lambda n: open(f"{ami}/src/{n}.dat", encoding="utf-8").read()
icons = [l for l in read("ami_wall_road_rockfall_back").splitlines() if l.startswith(("icon=", "cursor="))]
out = []
# 案 A: 曲がり用の新しい way-object（直線は両側、曲がりは外側の弧・L 字）
for shape in ("arc", "ell"):
    t = read(f"ami_wall_road_guardrail_single_{shape}").replace(f"name=ami_wall_road_guardrail_single_{shape}", f"name=trial_rk_single_{shape}")
    t = re.sub(r"(?m)^(icon|cursor)=.*$", lambda m: next(l for l in icons if l.startswith(m[1] + "=")), t)
    t = t.replace(f"=ami_wall_road_guardrail_single_{shape}.", f"=trial_rk_{shape}.")
    out.append(t)
# 案 B: 今の奥・手前の版の曲がりのセルを弧に描き替える
for side in ("back", "front"):
    t = read(f"ami_wall_road_rockfall_{side}").replace(f"name=ami_wall_road_rockfall_{side}", f"name=trial_rk_b_{side}")
    t, n = re.subn(r"(?m)^((?:back|front)image\[(?:sw|nw|ne|se)\])=ami_wall_road_rockfall_%s\." % side, r"\1=trial_rk_arc.", t)
    assert n == 8, n
    rows = dict(sw=5, nw=6, ne=7, se=8)
    t = re.sub(r"(?m)^(back|front)image\[(sw|nw|ne|se)\]=trial_rk_arc\.\d+\.\d+", lambda m: f"{m[1]}image[{m[2]}]=trial_rk_arc.{2 if m[1]=='back' else 6}.{rows[m[2]]}", t)
    out.append(t)
for i, t in enumerate(out):
    open(f"{d}/t{i}.dat", "w", encoding="utf-8", newline="").write(t)
r = subprocess.run(["makeobj", "pak256", "../2085_trial.pak"] + [f"t{i}.dat" for i in range(len(out))], cwd=d, capture_output=True)
print(r.returncode, (r.stdout + r.stderr).decode(errors="replace")[-1500:])
