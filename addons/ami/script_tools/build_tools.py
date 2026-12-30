"""AMI のスクリプトツール（景観を 1 クリックで置く。#803）の tool.nut と description.tab を作る。

使い方（アドオンのディレクトリで）:
    python -X utf8 script_tools/build_tools.py [--out <フォルダ>] [--trim <腕の外の端を削るマス数>] [--all]

lib.nut（共通部）と scenes/<景観>.nut（景観ごと）を合わせて、<out>/<名前>/tool.nut と description.tab を書く（既定の out は work/script_tools/）。窓を開くだけの ami_open_windows（windows.nut。#1851）も同じ所に書く。
配る zip には release.py が <out> を pak128/tool/ として入れる。--trim は 4 車線・6 車線の腕の外の直線を削るマス数（既定 3。
0 だと、手本の見本（ingame/*_sample.nut）と同じ長さになるので、verify.py の突き合わせはこれで行う）。
配るのは ami_place_auto（道路に合わせて置く）と SHIPPED の物だけ。景観ごとの単体のツール（TOOLS の残り。#918 で配布から外した）は、ami_place_auto が同じ物を置けるので配らない。
--all を付けると、単体のツールも作る（verify.py・verify_auto.py が、自動設置の結果と突き合わせる基準に使う）。
大型の誘導路と滑走路の路肩を敷く ami_place_taxiway_shoulder（#1899・#1925。shoulder.nut だけで動き、lib.nut を使わない）も作る。
元の絵・dat は変えない。個人の絶対パスは入れない。
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auto_rules import RULES  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(HERE)

# name: フォルダ名（読み込みダイアログの一覧の順）、title/tip: 表示、scene: scenes/<scene>.nut、opts: 景観への定数（Squirrel の値）、
# click: クリックするタイル（景観の座標）、bbox(T): 景観が通る範囲（xmin, xmax, ymin, ymax。景観の座標。T は腕の外を削るマス数）、
# rot: キーで回して置くか（回すと範囲が変わるので、カーソルの枠は回しても収まる正方形にする）
TOOLS = [
    dict(name="ami_place_roundabout", scene="ra", opts={}, click=(6, 6), bbox=lambda T: (1, 11, 1, 11),
         title="AMI ラウンドアバウトの路面表示",
         tip="クリックしたタイルを中心に、3x3 の輪と、4 方向の腕の付け根の路面表示を置く。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_x2", scene="x2", opts={}, click=(5, 5), bbox=lambda T: (0, 10, 0, 10),
         title="AMI 2車線の十字",
         tip="クリックしたタイルを中心に、2 車線どうしの十字を置く。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_x4", scene="x4", opts=dict(scramble="false"), click=(8, 8), bbox=lambda T: (T, 17 - T, T, 17 - T), trim=True,
         title="AMI 4車線の十字",
         tip="クリックしたタイルが中心 2x2 の北西のタイル。4 車線どうしの十字を置く。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_x4s", scene="x4", opts=dict(scramble="true"), click=(8, 8), bbox=lambda T: (T, 17 - T, T, 17 - T), trim=True,
         title="AMI 4車線の十字（スクランブル）",
         tip="クリックしたタイルが中心 2x2 の北西のタイル。中心がスクランブルの 4 車線の十字を置く。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_x42", scene="x42", opts={}, click=(8, 8), bbox=lambda T: (T, 17 - T, T, 17 - T), trim=True, rot=True,
         title="AMI 4車線x2車線の十字（Shift で向きを変える）",
         tip="クリックしたタイルが中心 2x2 の北西のタイル。4 車線が南北、2 車線が東西（Shift を押しながらで逆）。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_x6", scene="x6", opts={}, click=(9, 9), bbox=lambda T: (T, 18 - T, T, 18 - T), trim=True,
         title="AMI 6車線の十字",
         tip="クリックしたタイルが中心 3x3 の中央。6 車線どうしの十字を置く。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_t2", scene="t2", opts={}, click=(5, 5), bbox=lambda T: (0, 10, 0, 10), rot=True,
         title="AMI 2車線のT字路（枝の向き: なし=南 Shift=西 Ctrl=北 両方=東）",
         tip="クリックしたタイルが中心。枝の向きは、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_t42", scene="t42", opts={}, click=(8, 8), bbox=lambda T: (5, 9, 4, 12), rot=True,
         title="AMI 4車線の通りと2車線の枝のT字路（枝の向き: なし=南 Shift=西 Ctrl=北 両方=東）",
         tip="クリックしたタイルが枝の付け根（中心の北西）。枝の向きは、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_t24", scene="t24", opts={}, click=(8, 8), bbox=lambda T: (3, 14, 8, 13), rot=True,
         title="AMI 2車線の通りと4車線の枝のT字路（枝の向き: なし=南 Shift=西 Ctrl=北 両方=東）",
         tip="クリックしたタイルが枝の付け根（中心の北西）。枝の向きは、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_t44", scene="t44", opts={}, click=(8, 8), bbox=lambda T: (2, 9, 1 + T, 16 - T), trim=True, rot=True,
         title="AMI 4車線どうしのT字路（枝の向き: なし=南 Shift=西 Ctrl=北 両方=東）",
         tip="クリックしたタイルが枝の付け根（中心の北西）。枝の向きは、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_t66", scene="t6", opts=dict(kind='"66"'), click=(9, 9), bbox=lambda T: (T, 18 - T, 8, 18 - T), trim=True, rot=True,
         title="AMI 6車線どうしのT字路（枝の向き: なし=南 Shift=西 Ctrl=北 両方=東）",
         tip="クリックしたタイルが中心 3x3 の中央。枝の向きは、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_t64", scene="t6", opts=dict(kind='"64"'), click=(9, 9), bbox=lambda T: (T, 18 - T, 8, 18 - T), trim=True, rot=True,
         title="AMI 6車線の通りと4車線の枝のT字路（枝の向き: なし=南 Shift=西 Ctrl=北 両方=東）",
         tip="クリックしたタイルは、枝が南のとき、通り（6 車線）の真ん中の列と枝（4 車線）の東の列が重なるタイル（枝の向きを変えると、そのタイルのまわりに回る）。枝の向きは、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_t46", scene="t6", opts=dict(kind='"46"'), click=(9, 9), bbox=lambda T: (T, 18 - T, 8, 18 - T), trim=True, rot=True,
         title="AMI 4車線の通りと6車線の枝のT字路（枝の向き: なし=南 Shift=西 Ctrl=北 両方=東）",
         tip="クリックしたタイルは、枝が南のとき、通り（4 車線）の南の列と枝（6 車線）の真ん中の列が重なるタイル（枝の向きを変えると、そのタイルのまわりに回る）。枝の向きは、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
]


TOOLS += [
    dict(name="ami_place_diverge", scene="dm", opts=dict(merge="false"), click=(0, 0), bbox=lambda T: (-1, 6, -1, 6), rot=True,
         title="AMI 高速道路の分岐の路面表示（向き: なし=東 Shift=西 Ctrl=南 両方=北）",
         tip="クリックしたタイルが、本線の列の、分かれの手前の端（分岐の始まり）。本線の列と、ランプ側の隣の 1 マスの路面表示を置く。進む向きは、キーなしで東、Shift で西、Ctrl で南、Shift+Ctrl で北。ランプは進む向きの左。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_merge", scene="dm", opts=dict(merge="true"), click=(0, 0), bbox=lambda T: (-1, 6, -1, 6), rot=True,
         title="AMI 高速道路の合流の路面表示（向き: なし=東 Shift=西 Ctrl=南 両方=北）",
         tip="クリックしたタイルが、本線の列の、ランプが分かれる所（合流の始まり）。本線の列と、ランプ側の隣の 1 マスの路面表示を置く。進む向きは、キーなしで東、Shift で西、Ctrl で南、Shift+Ctrl で北。ランプは進む向きの左。道路は敷かない（路面表示だけ）。平らな空き地が要る"),
    dict(name="ami_place_stayed", scene="stayed", opts=dict(direct="true"), click=(3, 0), bbox=lambda T: (0, 6, -3, 3), rot=True,
         title="AMI 斜張橋（高架の両脇に付ける。Shift で道路用、Ctrl で外す）",
         tip="高架の線路か道路をクリックすると（v1.22 から複線以上に対応）、並んだ本線（複線・道路の複数の列）の両脇に斜張橋の飾りを置く（クリックしたマスを真ん中に 7 マス。置く間だけ地形を上げて平らに戻す）。キーなしで線路用、Shift で道路用、Ctrl で外す。何も無い平らな地面をクリックすると、高架の本線を 7 マス（橋脚は敷かない）敷いてから飾る（キーなしで線路の東西、Shift で道路、Ctrl で南北）"),
]


# 配る単体のツール（#918）。交差点・T 字路・ラウンドアバウト・高速道路の分岐と合流は、自動設置（ami_place_auto）が同じ物を置けるので配らない。
# 斜張橋は交差点でも道路の上に置く物でもなく、何も無い地面に高架ごと置くので、単体のまま配る
SHIPPED = ("ami_place_stayed",)


def shipped_tools(all_tools=False):
    return TOOLS if all_tools else [t for t in TOOLS if t["name"] in SHIPPED]


# 道路に合わせて景観を選ぶツール（#819）。景観の名前 → 景観の部分と定数は TOOLS の同じ名前（ami_place_<名前>）のもの
AUTO = dict(name="ami_place_auto", ids=["ra", "x2", "x4", "x4s", "x42", "x6", "t2", "t42", "t24", "t44", "t66", "t64", "t46", "x46", "x26", "t26", "t62", "x4bp", "x4bps", "x46bp", "x6bp", "diverge", "merge", "diverge_lane", "merge_lane"],
            title="AMI 景観を道路に合わせて置く（Shift で 4 車線の十字の中心をスクランブルに・分岐と合流は 1 車線用に）",
            tip="既にある道路の上をクリックすると、つながる道路の幅と腕の向きを読み、交差点・T 字路・ラウンドアバウト・高速道路の分岐と合流のうち合う景観の路面表示を置く。4 車線・6 車線の十字の角に左折バイパスの階段の道路があれば、バイパスの路面表示も置く。"
                "道路は敷かない・足さない・敷き直さない。判別できない形・絵が無い組・腕が短いときは、何も置かずに理由（座標つき）を返す。Shift で 4 車線の十字の中心がスクランブルになる。高速道路の分岐・合流を Shift を押してクリックすると、枝が 1 車線の道路のときの表示を置く（地上だけ）")


# 交差点の信号機を置くツール（#1171）。景観（路面表示）とは別の道具で、交差点の判定（junction.nut）だけを共有する
SIGNAL = dict(name="ami_place_signal", title="AMI 交差点の信号機を置く（Shift で外す）",
              tip="既にある道路の交差点・T 字路の近くをクリックすると、道路の幅と通行の向きに合う信号機の組を置く。2 車線どうしは中心の 1 マス。4・6 車線は出口の柱と、交差点の中の柱なし（左側通行だけ）。"
                  "Shift を押してクリックすると、その交差点の信号機を外す。置けないときは、何も置かずに理由を返す")


def signal_text(trim):
    lib = open(os.path.join(HERE, "lib.nut"), encoding="utf-8").read().replace("ami_T <- 3;", f"ami_T <- {trim};")
    head = f"// {SIGNAL['title']}（AMI。#1171）。{SIGNAL['tip']}\n// 生成物（script_tools/build_tools.py）。直すときは script_tools/ の lib.nut・junction.nut・signal.nut を直す\n"
    body = [open(os.path.join(HERE, n), encoding="utf-8").read() for n in ("junction.nut", "signal.nut")]
    return head + lib + "ami_opt <- {direct = true};\n" + "".join(body)


# 大型の誘導路と滑走路の路肩を敷くツール（#1899・#1925）。景観の共通部（lib.nut）は使わない
SHOULDER = dict(name="ami_place_taxiway_shoulder", title="AMI 空港の路肩を敷く（Ctrl で外す）",
                tip="大型の誘導路か滑走路をクリックすると、つながる誘導路と、滑走路の両脇に路肩を敷く。長い誘導路は 1 回で約 150 マスまで。続きは、知らせの座標か、敷き終わりの近くの誘導路をもう一度クリックする。Ctrl を押してクリックすると外す")


def shoulder_text():
    head = f"// {SHOULDER['title']}（AMI。#1899）。{SHOULDER['tip']}\n// 生成物（script_tools/build_tools.py）。直すときは script_tools/shoulder.nut を直す\n"
    with open(os.path.join(HERE, "shoulder.nut"), encoding="utf-8") as f:
        return head + f.read()


def auto_text(trim):
    lib = open(os.path.join(HERE, "lib.nut"), encoding="utf-8").read().replace("ami_T <- 3;", f"ami_T <- {trim};")
    by_name = {t["name"][len("ami_place_"):]: t for t in TOOLS}
    by_name["ra"] = by_name["roundabout"]
    by_name["x46"] = dict(scene="x46", opts={})   # 4 車線 × 6 車線の十字（2x3・3x2）。単独のツールは無く、ami_place_auto だけが置く
    by_name["x4bp"] = dict(scene="x4bp", opts=dict(scramble="false"))   # 4 車線の十字＋左折バイパス（#851。#918）。単独のツールは無く、ami_place_auto だけが置く
    by_name["x4bps"] = dict(scene="x4bp", opts=dict(scramble="true"))
    for _n in ("x46bp", "x6bp"):   # 6 車線の十字＋左折バイパス（#1090）。単独のツールは無く、ami_place_auto だけが置く
        by_name[_n] = dict(scene=_n, opts={})
    for _n in ("x26", "t26", "t62"):   # 2 車線 × 6 車線の十字と T 字路（1x3・3x1。#823）。単独のツールは無く、ami_place_auto だけが置く
        by_name[_n] = dict(scene=_n, opts={})
    for _n, _m in (("diverge_lane", "false"), ("merge_lane", "true")):   # 枝が 1 車線の道路の分岐・合流（#1093。Shift）。単独のツールは無い
        by_name[_n] = dict(scene="dm", opts=dict(merge=_m, lane="true"))
    out = [f"// {AUTO['title']}（AMI。#819）。{AUTO['tip']}\n// 生成物（script_tools/build_tools.py）。直すときは script_tools/ の lib.nut・auto.nut・auto_rules.py・scenes/*.nut を直す\n", lib, "ami_opt <- {};\n"]
    done = set()
    for i in AUTO["ids"]:
        sc = by_name[i]["scene"]
        if sc in done:
            continue
        done.add(sc)
        src = open(os.path.join(HERE, "scenes", sc + ".nut"), encoding="utf-8").read()
        assert "function ami_scene(" in src
        out.append(src.replace("function ami_scene(", f"function ami_scene_{sc}(", 1))
    out.append(open(os.path.join(HERE, "junction.nut"), encoding="utf-8").read())
    auto = open(os.path.join(HERE, "auto.nut"), encoding="utf-8").read()
    out.append(auto)
    scn = ", ".join(f"{i} = [ami_scene_{by_name[i]['scene']}, {{{', '.join(f'{k} = {v}' for k, v in by_name[i]['opts'].items())}}}]" for i in AUTO["ids"])
    out.append(f"ami_scn <- {{{scn}}};\n")
    rules = ", ".join(f'"{k}" : ["{v[0]}", {v[1]}, {v[2]}, {v[3]}]' for k, v in RULES.items())
    out.append(f"ami_rules <- {{{rules}}};\n")
    return "".join(out)


# 絞り込める窓（架線など・停留所・標識）を開くツール（#1851）。何も置かず、地図も押さない
WINDOWS = dict(name="ami_open_windows", title="AMI 架線・停留所・標識の窓を開く（名前で絞り込める）",
               tip="選ぶと、架線など・停留所と駅の建物・標識と信号の 3 つの窓が開く。地図は押さない。重なった下の窓は、上の窓の題の帯をドラッグしてずらすと出る")


def windows_desc():
    return f"title={WINDOWS['title']}\ntooltip={WINDOWS['tip']}\ntype=one_click\ncursor_area=1,1\ncursor_offset=0,0\n"


def windows_text():
    head = f"// {WINDOWS['title']}（AMI。#1851）。{WINDOWS['tip']}\n// 生成物（script_tools/build_tools.py）。直すときは script_tools/windows.nut を直す\n"
    with open(os.path.join(HERE, "windows.nut"), encoding="utf-8") as f:
        return head + f.read()


def area_of(t, trim):
    """カーソルの枠（面積 area と、クリックしたタイルの枠の中の位置 offset）"""
    x0, x1, y0, y1 = t["bbox"](trim)
    cx, cy = t["click"]
    if t.get("rot"):
        r = max(abs(x0 - cx), abs(x1 - cx), abs(y0 - cy), abs(y1 - cy))
        return (2 * r + 1, 2 * r + 1), (r, r)
    return (x1 - x0 + 1, y1 - y0 + 1), (cx - x0, cy - y0)


def tool_text(t, trim):
    lib = open(os.path.join(HERE, "lib.nut"), encoding="utf-8").read().replace("ami_T <- 3;", f"ami_T <- {trim};")
    scene = open(os.path.join(HERE, "scenes", t["scene"] + ".nut"), encoding="utf-8").read()
    opts = ", ".join(f"{k} = {v}" for k, v in t["opts"].items())
    head = f"// {t['title']}（AMI。#803）。{t['tip']}\n// 生成物（script_tools/build_tools.py）。直すときは script_tools/ の lib.nut と scenes/{t['scene']}.nut を直す\n"
    return head + lib + f"ami_opt <- {{{opts}}};\n" + scene


def desc_text(t, trim):
    (ax, ay), (ox, oy) = area_of(t, trim)
    return (f"title={t['title']}\ntooltip={t['tip']}\ntype=one_click\ncursor_area={ax},{ay}\ncursor_offset={ox},{oy}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ADDON, "work", "script_tools"))
    ap.add_argument("--trim", type=int, default=3)
    ap.add_argument("--all", action="store_true", help="配らない単体のツールも作る（verify.py の基準用）")
    args = ap.parse_args()
    if os.path.isdir(args.out):
        if any(not n.startswith(("ami_place_", "ami_open_")) for n in os.listdir(args.out)):
            sys.exit(f"[script_tools] {args.out} に、このツールが作ったもの以外が入っているので消さない")
        shutil.rmtree(args.out)
    tools = shipped_tools(args.all)
    for t in tools:
        d = os.path.join(args.out, t["name"])
        os.makedirs(d)
        trim = args.trim if t.get("trim") else 0
        with open(os.path.join(d, "tool.nut"), "w", encoding="utf-8", newline="\n") as f:
            f.write(tool_text(t, trim))
        with open(os.path.join(d, "description.tab"), "w", encoding="utf-8", newline="\n") as f:
            f.write(desc_text(t, trim))
    d = os.path.join(args.out, AUTO["name"])
    os.makedirs(d)
    with open(os.path.join(d, "tool.nut"), "w", encoding="utf-8", newline="\n") as f:
        f.write(auto_text(args.trim))
    with open(os.path.join(d, "description.tab"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"title={AUTO['title']}\ntooltip={AUTO['tip']}\ntype=one_click\ncursor_area=1,1\ncursor_offset=0,0\n")
    d = os.path.join(args.out, SIGNAL["name"])
    os.makedirs(d)
    with open(os.path.join(d, "tool.nut"), "w", encoding="utf-8", newline="\n") as f:
        f.write(signal_text(args.trim))
    with open(os.path.join(d, "description.tab"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"title={SIGNAL['title']}\ntooltip={SIGNAL['tip']}\ntype=one_click\ncursor_area=1,1\ncursor_offset=0,0\n")
    d = os.path.join(args.out, WINDOWS["name"])
    os.makedirs(d)
    with open(os.path.join(d, "tool.nut"), "w", encoding="utf-8", newline="\n") as f:
        f.write(windows_text())
    with open(os.path.join(d, "description.tab"), "w", encoding="utf-8", newline="\n") as f:
        f.write(windows_desc())
    d = os.path.join(args.out, SHOULDER["name"])
    os.makedirs(d)
    with open(os.path.join(d, "tool.nut"), "w", encoding="utf-8", newline="\n") as f:
        f.write(shoulder_text())
    with open(os.path.join(d, "description.tab"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"title={SHOULDER['title']}\ntooltip={SHOULDER['tip']}\ntype=one_click\ncursor_area=1,1\ncursor_offset=0,0\n")
    print(f"[script_tools] {len(tools) + 4} 個を {args.out} に書いた（trim={args.trim}）")


if __name__ == "__main__":
    sys.exit(main())
