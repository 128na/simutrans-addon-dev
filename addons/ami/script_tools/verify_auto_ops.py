"""ami_place_auto の速さを、形ごとのスクリプトの命令の数で検査する（#1084）。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_ops.py

手本の形（十字・T 字路・ラウンドアバウト・左折バイパス〔4 車線どうし、6 車線の 6x4・6x6（#1090）〕・高速道路の分岐と合流の地上・高架）を何も無い所へ道路だけ敷き、クリックする `work` の前後で、
本体のスクリプトの `get_ops_total()`（その VM が実行した命令の総数）の差を取る。命令の数は、機械の速さによらず同じ値になる。
本体は、ゲームの 1 回の進みに 10000 命令までしか流さない（`script/script.cc` の `intern_call_function`。OTRP v64 の本体で確認）ので、
命令の数 ÷ 10000 が、使う人のゲームで 1 回のクリックの処理にかかる進みの回数になる。上限（LIMITS）を超える形があれば失敗にする。
上限は、測った値（2026-12-22。#1084 の直しの後）の約 1.5 倍を 1000 で切り上げた値。形の数が増える・探索を重くする変更を、倍近い増えで止める。
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402
import verify_auto as va  # noqa: E402
import verify_auto_bp as bp  # noqa: E402
import verify_auto_dm as dm  # noqa: E402

ADDON = v.ADDON
LIMITS = {   # 形の名前 → 命令の数の上限（測った値の 1.5 倍を 1000 で切り上げ。測った値は 18204・46464・37334・68584・18068・20324・54785・35383・34166・40107・38853）
    "x2": 28000,
    "x4": 70000,
    "t44": 57000,
    "x6": 103000,
    "ra": 28000,
    "t24": 31000,
    "bp": 83000,
    # 6 車線の十字の左折バイパス（left_turn_diag6_sample.nut の区画。#1090 で測った値は 70225・87170・71174・88064・64518・79622・96190）
    "bp6_H1": 106000,
    "bp6_H2": 131000,
    "bp6_V1": 107000,
    "bp6_V2": 133000,
    "bp6_M": 97000,
    "bp6_W1": 120000,
    "bp6_W2": 145000,
    "dm_DE": 54000,
    "dm_DE_高架": 52000,
    "dm_ME": 61000,
    "dm_ME_高架": 59000,
}
DM_ORG = (300, 300)
BP6_ORG = (330, 150)   # left_turn_diag6_sample.nut の区画（H1〜W2）を敷く原点


def lay_foot(foot, n, base):
    c = foot[n]
    click = tuple(c["click"])
    tiles = [tuple(t) for t in c["tiles"]]
    if c["rot"]:
        tiles = va.rotate(tiles, click, c["rot"])
    return va.run_lines(tiles, base[0] - click[0], base[1] - click[1]) + "\nreturn 0;"


def dm_lay(org):
    s = open(os.path.join(ADDON, "ingame", "expwy_main_sample.nut"), encoding="utf-8").read()
    s = re.sub(r"local ORIGINS = \[\[.*?\]\];", f"local ORIGINS = [[{org[0]}, {org[1]}]];", s, count=1)
    skip = 'if (n.find("ami_mark_") == 0) return;'
    s = re.sub(r"(function way\(tag, n, p0, p1(?:, h = 0)?\) \{)", lambda m: m.group(1) + "\n  " + skip, s, count=1)
    return v.strip(s)


def main():
    foot = json.load(open(va.FOOT, encoding="utf-8")) if os.path.isfile(va.FOOT) else None
    if foot is None:
        os.makedirs(os.path.dirname(va.FOOT), exist_ok=True)
        foot = va.measure([])
        json.dump(foot, open(va.FOOT, "w", encoding="utf-8"), ensure_ascii=False)
    out = os.environ.get("TOOL_DIR")   # 組み上げ済みのツールの置き場（旧版との比べ用。無ければ今のソースから組む）
    if not out:
        out = os.path.join(ADDON, "work", "script_tools_ops")
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    try:
        shapes = []   # (名前, クリックの (x, y, z))
        for i, n in enumerate(["x2", "x4", "t44", "x6", "ra", "t24"]):
            if n not in foot:
                print(f"[verify-auto-ops] {n}: 手本の占有が無い（work/auto_footprints.json を消して測り直す）")
                ok = False
                continue
            b = (100 + 40 * i, 150)
            v.mcp(lay_foot(foot, n, b))
            shapes.append((n, (b[0] + (1 if n == "ra" else 0), b[1], 0)))
        v.mcp(bp.roads_only("left_turn_diag_sample.nut", (300, 100)))
        shapes.append(("bp", (308, 108, 0)))
        v.mcp(bp.roads_only(bp.SAMPLE6, BP6_ORG))
        for n, (dx, dy) in bp.PLOTS6.items():
            shapes.append((f"bp6_{n}", (BP6_ORG[0] + dx + 8, BP6_ORG[1] + dy + 8, 0)))
        v.mcp(dm_lay(DM_ORG))
        for n in ("DE", "ME"):
            cx, cy = dm.LAYS[n]
            shapes.append((f"dm_{n}", (DM_ORG[0] + cx, DM_ORG[1] + cy, 0)))
            shapes.append((f"dm_{n}_高架", (DM_ORG[0] + cx, DM_ORG[1] + 45 + cy, 2)))
        print("[verify-auto-ops] 形 | 命令の数 | 本体の 1 回の進み（10000 命令）で何回分 | 上限")
        for name, (x, y, z) in shapes:
            code = tool + (f"\nlocal a = get_ops_total();\nlocal r = work(player_x(0), coord3d({x}, {y}, {z}), 0);\n"
                           f"return (get_ops_total() - a) + \" \" + (r == null ? \"ok\" : r);")
            n_ops, _, head = v.mcp(code).partition(" ")
            n_ops = int(n_ops)
            lim = LIMITS.get(name)
            good = head == "ok" and (lim is None or n_ops <= lim)
            print(f"[verify-auto-ops] {name} | {n_ops} | {n_ops / 10000:.1f} | {lim if lim else '-'} {'' if good else '← 失敗（' + head[:60] + '）'}")
            ok = ok and good
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
