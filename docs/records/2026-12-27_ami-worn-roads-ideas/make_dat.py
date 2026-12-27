"""試しの dat を書く（#1533。本番の名前・値ではない）。sheets/*.png を引く trial.dat をこのフォルダに書く。

    python3 make_dat.py && makeobj pak256 <出力.pak> trial.dat
草は way-object（奥の絵だけ）、傷みは路面軌道の道具の way（夏と雪）。アイコンは仮（南北の直線のセル）。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FLAT = {"ns": "0.2", "ew": "0.3", "s": "0.5", "w": "0.6", "n": "0.7", "e": "0.8", "-": "0.9", "sw": "2.5", "nw": "2.6", "ne": "2.7", "se": "2.8",
        "nse": "3.5", "new": "3.6", "nsw": "3.7", "sew": "3.8", "nsew": "3.9"}
UP = {"12": 0, "9": 1, "3": 2, "6": 3}
DIAG = {"sw": 0, "nw": 1, "ne": 2, "se": 3}
AT = ",-64,-32"


def head(obj, name, waytype, extra):
    return [f"obj={obj}", f"name=trial_{name}", "copyright=AMI (CC BY 4.0)", "intro_year=1900", "intro_month=1", "retire_year=2999", "retire_month=1",
            f"waytype={waytype}", *extra, f"icon=> sheets/{name}.0.2", f"cursor=sheets/{name}.0.2,-64,-40"]


def wayobj(name, waytype):
    out = head("way-object", name, waytype, [f"own_waytype={waytype}", "cost=500", "maintenance=0", "topspeed=1000"])
    out += [f"backimage[{k}]=sheets/{name}.{c}{AT}" for k, c in FLAT.items()]
    out += [f"backimageup{n}[{k}]=sheets/{name}.1.{c + b}{AT}" for n, b in (("", 0), ("2", 5)) for k, c in UP.items()]
    if waytype == "road":
        out += [f"backdiagonal[{k}]=sheets/{name}.2.{c}{AT}" for k, c in DIAG.items()]
    return out


def way(name):
    out = head("way", name, "tram_track", ["cost=1000", "maintenance=0", "topspeed=1", "system_type=0"])
    for s in (0, 1):
        row = lambda c, s=s: f"{int(c.split('.')[0]) + 4 * s}.{c.split('.')[1]}"
        out += [f"image[{k}][{s}]=sheets/{name}.{row(c)}{AT}" for k, c in FLAT.items()]
        out += [f"imageup{n}[{k}][{s}]=sheets/{name}.{1 + 4 * s}.{c + b}{AT}" for n, b in (("", 0), ("2", 5)) for k, c in UP.items()]
        out += [f"diagonal[{k}][{s}]=sheets/{name}.{2 + 4 * s}.{c}{AT}" for k, c in DIAG.items()]
    return out


if __name__ == "__main__":
    parts = [wayobj(f"{p}_{v}", w) for p, w in (("side", "water"), ("road", "road")) for v in ("many", "few", "many_back", "many_front")]
    parts += [way(f"worn_{v}") for v in ("light", "heavy")]
    with open(os.path.join(HERE, "trial.dat"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n---\n".join("\n".join(p) for p in parts) + "\n")
