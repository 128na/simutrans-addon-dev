"""駅の試し（#1320）の試しの pak を作る。本番の dat ではない。

station_set_scene.py などが描いた work/1320/game/ の 3 枚のシート（対応表は同じフォルダの cells.md）から dat を書き、makeobj で 1 つの pak にする。
使い方（addons/ami で）: python -X utf8 blender/study/game_pak.py  →  work/1320/game/ami_study.pak
"""
import pathlib
import subprocess

GAME = pathlib.Path(__file__).resolve().parents[2] / "work" / "1320" / "game"
OFF = "-64,-96"


def head(name, kind, dims, sheet, level):
    return [
        "obj=building", f"name={name}", "copyright=AMI study", f"type={kind}", "waytype=track", "intro_year=1900", "intro_month=1",
        "retire_year=2999", "retire_month=1", f"level={level}", "enables_pax=1", "enables_post=1", "noinfo=1", "noconstruction=1",
        f"dims={dims}", "needs_ground=1", f"icon=> {sheet}.0.1", f"cursor={sheet}.0.1,{OFF}",
    ]


def keys(layout, season, sheet, back=None, front=None):
    out = []
    for kind, cell in (("backimage", back), ("frontimage", front)):
        if cell:
            out.append(f"{kind}[{layout}][0][0][0][0][{season}]={sheet}.{cell[0]}.{cell[1]},{OFF}")
    return out


def main():
    canopy = head("ami_study_canopy", "stop", "1,1,16", "uwaya", 1)
    bridge = head("ami_study_footbridge", "stop", "1,1,16", "kosen", 2)
    for season in (0, 1):
        for lay in range(16):
            cell = (season, lay)
            canopy += keys(lay, season, "uwaya", **({"front": cell} if lay >= 8 else {"back": cell}))
            bridge += keys(lay, season, "kosen", back=(season * 2, lay), front=(season * 2 + 1, lay))
    house = head("ami_study_station", "extension", "1,1,4", "ekisha", 2)
    for season in (0, 1):
        for lay in range(4):
            house += keys(lay, season, "ekisha", back=(season, lay))
    (GAME / "ami_study.dat").write_text("\n-\n".join("\n".join(o) for o in (canopy, bridge, house)) + "\n", encoding="utf-8")
    subprocess.run(["makeobj", "pak256", "ami_study.pak", "ami_study.dat"], cwd=GAME, check=True, timeout=300)


if __name__ == "__main__":
    main()
