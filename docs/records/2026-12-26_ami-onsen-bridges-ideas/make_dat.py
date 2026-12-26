"""案のシートから、ゲームに置いて見るための試しの dat を書く（#1525）。本番の dat ではない（アイコン・カーソルは無い）。

    python3 -X utf8 make_dat.py <dat と png を置くフォルダ>     の後、そのフォルダで  makeobj pak256 try.pak ./
名前: try_onsen_a〜d（歩道の属性 water の高架）・try_onsen_a〜d_road（道路の属性）・try_susp_a〜c（歩道の橋）・try_susp_a_deck と try_susp_a_cable（高架 + way-object）
"""
import sys
from pathlib import Path

OFF = "-64,-32"
HEAD = "copyright=AMI (CC BY 4.0)\nintro_year=1900\nintro_month=1\nretire_year=2999\nretire_month=1\n"


def way(name, sheet, wt, speed, cost, upkeep):
    out = [f"obj=way\nname={name}\n{HEAD}waytype={wt}\ncost={cost}\nmaintenance={upkeep}\ntopspeed={speed}\nsystem_type=1"]
    for season in (0, 1):
        for i, front in enumerate(("", "front")):
            for ribi in ("ns", "n", "s", "-", "ew", "e", "w"):
                out.append(f"{front}image[{ribi}][{season}]={sheet}.{2 * season + i}.{1 if ribi in ('ew', 'e', 'w') else 0},{OFF}")
    return "\n".join(out)


def bridge(name, sheet, cost, upkeep, shallow):
    out = [f"obj=bridge\nname={name}\n{HEAD}waytype=water\ncost={cost}\nmaintenance={upkeep}\ntopspeed=1\npillar_distance=0\nmax_length=6"]
    # 岸の向き（シートの列は 南・東・北・西）と、橋の伸びる向きの鍵
    keys = [("image[ns]", 0), ("image[ew]", 1)]
    for pre, base in (("start2", 2), ("start", 6 if shallow else 2)):      # 1 段の坂の端は案 a だけ描いた
        keys += [(f"{pre}[n]", base), (f"{pre}[w]", base + 1), (f"{pre}[s]", base + 2), (f"{pre}[e]", base + 3)]
    for season in (0, 1):
        for i, side in enumerate(("back", "front")):
            out += [f"{side}{k}[{season}]={sheet}.{2 * season + i}.{c},{OFF}" for k, c in keys]
    return "\n".join(out)


def wayobj(name, sheet, cost, upkeep):
    out = [f"obj=way-object\nname={name}\n{HEAD}waytype=water\nown_waytype=water\ncost={cost}\nmaintenance={upkeep}\ntopspeed=1000"]
    cols = {"ns": 2, "ew": 3, "n": 4, "w": 5, "s": 6, "e": 7}      # 端は、つながる向きの反対が岸
    for ribi, c in cols.items():
        out += [f"backimage[{ribi}]={sheet}.0.{c},{OFF}", f"frontimage[{ribi}]={sheet}.1.{c},{OFF}"]
    return "\n".join(out)


def main():
    folder = Path(sys.argv[1])
    objs = []
    for k in "abcd":
        cost, up = (6000, 80) if k in "ac" else (3500, 60)
        objs += [way(f"try_onsen_{k}", f"onsen_{k}", "water", 1, cost, up), way(f"try_onsen_{k}_road", f"onsen_{k}", "road", 40, cost, up)]
    objs += [bridge(f"try_susp_{k}", f"susp_{k}", c, u, k == "a") for k, c, u in (("a", 5000, 60), ("b", 7000, 70), ("c", 6500, 80))]
    if (folder / "susp_a_way.png").exists():
        objs += [way("try_susp_a_deck", "susp_a_way", "water", 1, 2500, 40), wayobj("try_susp_a_cable", "susp_a_way", 2500, 20)]
    (folder / "try.dat").write_text("\n---\n".join(objs) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
