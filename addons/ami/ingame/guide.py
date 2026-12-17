"""配布の zip に入れる、置き方の画像（release/guide/*.png。#544）の手順の表と、注記の描き込み。

撮り直しは ingame/guide.sh（アドオンのディレクトリで。敷く・撮る・描き込むを 1 本で流す）。このファイルは guide.sh が呼ぶ:
    python -X utf8 ingame/guide.py nut <出力.nut>              敷く Squirrel を書き、撮る場所（SPOTS）を標準出力に出す
    python -X utf8 ingame/guide.py draw <撮った画像のフォルダ>  release/guide/ に 1 物 1 枚の画像を書く
手順は docs/objects/marking.md・roadside.md と、同じ並びの見本（marking6_sample.nut・marking_sample.nut・marking6t_sample.nut・marking_curve_sample.nut・
scenic_sample.nut・expwy_marking_sample.nut・expwy_marking_elev_sample.nut・stayed.nut）に合わせてある。敷き方を変えたら、ここの表も直す。矢印は way を引く区間（丸が始点）で、build_way の straight=true（本体の
flags では Ctrl を押した操作に当たる）で敷く。ひし形は 1 マスだけ敷くタイル。
題・説明・凡例の文が画像の幅（Guide の size）からはみ出すと、どちらの呼び方も止まる。凡例は道具ごとに 1 行。

画面の画素の位置は、次の値で決めている。SCREEN_DX・SCREEN_DY は、撮った画面を見て目で合わせた値（式から出したものではない）で、
画面の大きさ（guide.sh の -screensize 1600x900）と等倍（ZOOM=3）のときだけ合う。本体や画面の大きさを変えたら、撮った画像で
矢印・ひし形がタイルに載っているかを見て直す。
"""
import os
import re
import sys

SCREEN_DX, SCREEN_DY = 32, 94   # gui.jump したタイルの中心の、画面の中央からのずれ（目で合わせた値）
TILE_X, TILE_Y = 64, 32         # 隣のタイルの画面上のずれ（pak128 の等倍）
LEVEL = 16                      # 地面 1 段の画面上の高さ（pak128 の等倍）

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(HERE)
SRC = os.path.join(ADDON, "src")
TEXTS = os.path.join(ADDON, "release", "text", "ja_ami.tab")
OUT = os.path.join(ADDON, "release", "guide")
sys.path.append(os.path.join(ADDON, "..", "..", "tools", "blender"))
from sheet_rows import STAYED_BASES  # noqa: E402  斜張橋の飾りのタイルごとの土台の段。描く側・dat を書く側と同じ定義（#438）

LATER = "（途中の × は後の手順で消える）"  # 手順の途中で「ここには置かない」の × が写る所に足す（#740）
RED, BLUE, YELLOW, PINK, ORANGE, WHITE = (255, 80, 80), (60, 170, 255), (255, 220, 0), (255, 120, 255), (255, 150, 0), (255, 255, 255)
GREEN = (60, 220, 110)


def seg(x0, y0, x1, y1):
    return (x0, y0, x1, y1)


def one(x, y):
    return (x, y, x, y)


class Tool:
    """way 1 つと、それを引く区間。mark はアイコンの（左上の字, 右下の札）"""

    def __init__(self, color, name, drags, mark=None, heights=None):
        self.color, self.name, self.drags, self.mark, self.heights = color, name, drags, mark, heights or {}


def lay(tools):
    """tools を敷く Squirrel の行（OX・OY は区画の原点）"""
    return ["foreach (s in [%s]) way(\"%s\", OX, OY, s);" % (",".join("[%d,%d,%d,%d]" % d for d in t.drags), t.name) for t in tools]


class Panel:
    """state は敷いておく手順（行の並び）、tools は印を描く物、notes は (x, y, 高さ, 字) の札"""

    def __init__(self, title, text, state, tools=(), notes=(), arrows=True):
        self.title, self.text, self.state, self.tools, self.notes, self.arrows = title, text, state, list(tools), list(notes), arrows


class Guide:
    def __init__(self, key, title, jump, view, size, panels):
        self.key, self.title, self.jump, self.view, self.size, self.panels = key, title, jump, view, size, panels


def steps(guide_steps, done_text=""):
    """[(見出し, 説明, [Tool …]) …] から、手順を積み重ねたパネルと「完成」を作る"""
    panels, state = [], []
    for i, (title, text, tools) in enumerate(guide_steps):
        state = state + lay(tools)
        panels.append(Panel("手順 %d　%s" % (i, title), text, state, tools, arrows=i > 0))
    panels.append(Panel("完成", done_text, state))
    return panels


# ---- 6 車線の交差点（中心 3×3 が (8..10, 8..10)） ----
def junction6():
    road = Tool(WHITE, "ami_road_general", [seg(4, y, 14, y) for y in (8, 9, 10)] + [seg(x, 4, x, 14) for x in (8, 9, 10)])
    lanes = [
        Tool(RED, "ami_mark_lane6_a", [seg(4, 10, 5, 10), seg(13, 10, 14, 10), seg(10, 4, 10, 5), seg(10, 13, 10, 14)], ("甲", "6")),
        Tool(BLUE, "ami_mark_lane6_b", [seg(4, 8, 5, 8), seg(13, 8, 14, 8), seg(8, 4, 8, 5), seg(8, 13, 8, 14)], ("乙", "6")),
        Tool(YELLOW, "ami_mark_lane6_m", [seg(4, 9, 5, 9), seg(13, 9, 14, 9), seg(9, 4, 9, 5), seg(9, 13, 9, 14)], ("央", "6"))]
    corners = (((10, 6), (10, 8), (12, 8)), ((12, 10), (10, 10), (10, 12)), ((8, 12), (8, 10), (6, 10)), ((6, 8), (8, 8), (8, 6)))
    ells = Tool(PINK, "ami_mark_junction4_in", [s for a, b, c in corners for s in (seg(*a, *b), seg(*b, *c))], ("入", "4"))
    links = Tool(YELLOW, "ami_mark_junction6_m",
                 [seg(7, 8, 7, 10), seg(11, 8, 11, 10), seg(8, 7, 10, 7), seg(8, 11, 10, 11),
                  seg(6, 9, 7, 9), seg(12, 9, 11, 9), seg(9, 6, 9, 7), seg(9, 12, 9, 11)], ("中", "6"))
    relay = [
        Tool(RED, "ami_mark_junction6_in",
             [one(*p) for p in ((6, 8), (7, 8), (12, 10), (11, 10), (10, 6), (10, 7), (8, 12), (8, 11))], ("入", "6")),
        Tool(BLUE, "ami_mark_junction6_out",
             [one(*p) for p in ((6, 10), (7, 10), (12, 8), (11, 8), (8, 6), (8, 7), (10, 12), (10, 11))], ("出", "6"))]
    center = Tool(ORANGE, "ami_mark_junction6_c", [seg(9, 8, 9, 10), seg(8, 9, 10, 9)], ("心", "6"))
    return Guide("junction6", "6 車線の交差点", (9, 9), (9, 9), (960, 528), steps([
        ("道路を敷く", "一般道路を東西 3 本・南北 3 本、真ん中で交差させる", [road]),
        ("直線の白線", "交差点の 2 マス手前まで引く。南・東の列が甲、北・西の列が乙", lanes),
        ("L 字を 4 本", "外の端 → 中心の角 → 左折先の端へ、2 回ずつ引く" + LATER, [ells]),
        ("横につなぐ", "腕の 1 マス目の 3 列を横に引き、中央の列は 2 マス目へも引く", [links]),
        ("1 マスずつ敷き直す", "印のマスを 1 マスずつ敷く（Ctrl を押しながら、同じマスを 2 回クリック）", relay),
        ("中心", "中心を十字に 2 本引いて完成", [center])]))


# ---- 6 車線の直線（西の区画は東西の道 y=9..11、東の区画は南北の道 x=11..13） ----
def straight6():
    road = Tool(WHITE, "ami_road_general", [seg(3, y, 7, y) for y in (9, 10, 11)] + [seg(x, 3, x, 7) for x in (11, 12, 13)])
    lanes = [
        Tool(RED, "ami_mark_lane6_a", [seg(3, 11, 7, 11), seg(13, 3, 13, 7)], ("甲", "6")),
        Tool(BLUE, "ami_mark_lane6_b", [seg(3, 9, 7, 9), seg(11, 3, 11, 7)], ("乙", "6")),
        Tool(YELLOW, "ami_mark_lane6_m", [seg(3, 10, 7, 10), seg(12, 3, 12, 7)], ("央", "6"))]
    return Guide("straight6", "6 車線の直線", (8, 7), (8, 7), (1280, 448), steps([
        ("道路を敷く", "一般道路を 3 本並べる（左が東西の道、右が南北の道）", [road]),
        ("白線を 3 列に引く", "東西の道は南の列が甲・北の列が乙。南北の道は東の列が甲・西の列が乙。真ん中が央", lanes)]))


# ---- 4 車線の直線と交差点（中心の 4 マスが (8..9, 8..9)） ----
def lane4():
    road = Tool(WHITE, "ami_road_general", [seg(4, y, 13, y) for y in (8, 9)] + [seg(x, 4, x, 13) for x in (8, 9)])
    lanes = Tool(YELLOW, "ami_mark_lane4",
                 [s for y in (8, 9) for s in (seg(4, y, 5, y), seg(12, y, 13, y))] +
                 [s for x in (8, 9) for s in (seg(x, 4, x, 5), seg(x, 12, x, 13))], ("線", "4"))
    corners = (((9, 6), (9, 8), (11, 8)), ((11, 9), (9, 9), (9, 11)), ((8, 11), (8, 9), (6, 9)), ((6, 8), (8, 8), (8, 6)))
    ells = Tool(PINK, "ami_mark_junction4_in", [s for a, b, c in corners for s in (seg(*a, *b), seg(*b, *c))], ("入", "4"))
    links = Tool(PINK, "ami_mark_junction4_in", [seg(8, 7, 9, 7), seg(10, 8, 10, 9), seg(8, 10, 9, 10), seg(7, 8, 7, 9)], ("入", "4"))
    outs = [(8, 6), (8, 7), (10, 8), (11, 8), (9, 10), (9, 11), (6, 9), (7, 9)]
    centers = [(8, 8), (9, 8), (8, 9), (9, 9)]
    relay = Tool(BLUE, "ami_mark_junction4_out", [one(*p) for p in outs], ("出", "4"))
    mid = Tool(ORANGE, "ami_mark_junction4_c", [one(*p) for p in centers], ("印", "4"))
    scramble = Tool(BLUE, "ami_mark_junction4_out", [one(*p) for p in centers], ("出", "4"))
    panels = steps([
        ("道路を敷く", "一般道路を 2 本ずつ並べて交差させる", [road]),
        ("直線の白線", "2 列とも同じ物を、交差点の 2 マス手前まで引く（直線だけなら、ここまで）", [lanes]),
        ("L 字を 4 本", "外の端 → 中心の角 → 左折先の端へ、2 回ずつ引く" + LATER, [ells]),
        ("横につなぐ", "腕の 1 マス目の 2 列を横に引く", [links]),
        ("出る側を敷き直す", "印のマスを 1 マスずつ敷く（Ctrl を押しながら、同じマスを 2 回クリック）", [relay]),
        ("中心", "中心の 4 マスを 1 マスずつ敷いて完成", [mid])])
    before_center = panels[4].state
    panels.append(Panel("別の形　スクランブル", "手順 5 の代わりに、中心の 4 マスを「出口」で 1 マスずつ敷く",
                        before_center + lay([scramble]), [scramble]))
    return Guide("lane4", "4 車線の直線と交差点", (9, 9), (8.5, 8.5), (960, 528), panels)


# ---- 高速道路の分岐・合流（東行き。本線は y=8、ランプの列は y=7。平行 1 マス） ----
def expwy(merge):
    key, title = ("expwy_merge", "高速道路の合流") if merge else ("expwy_diverge", "高速道路の分岐")
    main, ramp = ("ami_mark_merge_main", "ami_mark_merge_ramp") if merge else ("ami_mark_diverge_main", "ami_mark_diverge_ramp")
    mm, rm = (("合", None), ("流", None)) if merge else (("分", None), ("岐", None))
    f0, length = 6, 2
    split = f0 if merge else f0 + length
    linked = range(f0, f0 + length) if merge else range(f0 + 1, f0 + length + 1)
    ramp_run = seg(split, 7, split - 4, 7) if merge else seg(split, 7, split + 4, 7)
    road = Tool(WHITE, "ami_road_expressway", [seg(f0 - 3, 8, f0 + length + 4, 8), seg(f0 - 3, 9, f0 + length + 4, 9),
                                               seg(split, 8, split, 7), ramp_run])
    a = Tool(RED, main, [seg(f0, 8, f0 + length, 8)], mm)
    b = Tool(BLUE, ramp, [seg(f0, 7, f0 + length, 7)], rm)
    link = Tool(BLUE, ramp, [seg(f, 8, f, 7) for f in linked], rm)
    relay = Tool(RED, main, [one(f, 8) for f in linked], mm)
    where = "手前（西）" if merge else "先（東）"
    parts = ("分かれ目", "平行", "テーパー") if merge else ("テーパー", "平行", "分かれ目")
    notes = [(f0 + i, 5.5, 0, t) for i, t in enumerate(parts)] + [(f0 - 1, 11, 0, "進む向き ↘")]
    panels = steps([
        ("道路を敷く", "図は東行き（左側通行）。本線 2 本と、分かれ目から左へ出て%sへ続くランプ" % where, [road]),
        ("本線の列", "%sまで、本線の列に引く（3 マス）" % ("分かれ目からテーパー" if merge else "テーパーから分かれ目") + LATER, [a]),
        ("ランプの列", "同じ 3 マスを、ランプの列に引く（道路の無いマスにも引く）" + LATER, [b]),
        ("横につなぐ", "%sの 2 マスを、本線の列とランプの列の間で 1 マスずつ横に引く" % ("分かれ目と平行部分" if merge else "平行部分と分かれ目"), [link]),
        ("本線を敷き直す", "印のマスを 1 マスずつ敷く（Ctrl を押しながら、同じマスを 2 回クリック）", [relay])],
        "図は東行き（左側通行）。ほかの向きは、進む向きの左にランプが来るように回して読む")
    panels[0].notes = notes
    return Guide(key, title, (7, 8), (7.5, 8), (1088, 528), panels)


# ---- 斜張橋の飾り（東西の線路。本線 y=4、奥の列 y=3、手前の列 y=5。x=4..10 が 0〜6 番） ----
def cable_stayed():
    base = list(STAYED_BASES)
    slopes = [0, 28, 24, 0, 56, 12, 0]
    mean = [1, 0.5, 1, 2, 1, 0.5, 1]  # タイルの中心の高さ（段）
    rows = (3, 5)
    host = [Tool(WHITE, "ami_rail_ballast_elev_single", [seg(1, 4, 13, 4)]), Tool(WHITE, "ami_pier_rail", [seg(1, 4, 13, 4)])]
    state0 = lay(host)
    up, slope, flat = [], [], []
    for y in rows:
        for i in range(7):
            at = "OX + %d, OY + %d" % (4 + i, y)
            if slopes[i] == 0:
                up += ["set(coord3d(%s, %d), slope.all_up_slope);" % (at, k) for k in range(base[i])]
                flat += ["set(coord3d(%s, %d), slope.all_down_slope);" % (at, k) for k in range(base[i], 0, -1)]
            else:
                slope.append("set(coord3d(%s, 0), %d);" % (at, slopes[i]))
                flat.append("set(coord3d(%s, 0), 0);" % at)
    back = Tool(BLUE, "ami_stayed_rail_back", [seg(4, 3, 10, 3)], ("線", "後"), {(4, 3): base[0], (10, 3): base[-1]})
    front = Tool(RED, "ami_stayed_rail_front", [seg(4, 5, 10, 5)], ("線", "前"), {(4, 5): base[0], (10, 5): base[-1]})
    build = ["way_z(\"%s\", OX, OY, [4,%d,10,%d], %d);" % (t.name, y, y, base[0]) for t, y in ((back, 3), (front, 5))]
    up_notes = [(4 + i, y, base[i], "%d段" % base[i]) for y in rows for i in range(7) if base[i]]
    slope_text = {1: "西1", 2: "東2", 4: "西2", 5: "東1"}
    slope_notes = [(4 + i, y, mean[i], t) for y in rows for i, t in slope_text.items()]
    num_notes = [(4 + i, 6, 0, str(i)) for i in range(7)]
    s1, s2 = state0 + up, state0 + up + slope
    panels = [
        Panel("手順 0　本線を敷く", "高架の線路と橋脚。両脇の列を空けておく。下の数字は、西の端からの番号", state0, notes=num_notes),
        Panel("手順 1　地面を上げる", "両脇の列とも、0 番を 1 段、3 番を 2 段、6 番を 1 段上げる", s1, notes=up_notes + num_notes),
        Panel("手順 2　坂にする", "札は「高い側と段の数」。西1 は西が高い 1 段の坂、東2 は東が高い 2 段の坂", s2, notes=slope_notes + num_notes),
        Panel("手順 3　0 番から 6 番まで引く", "北（南北の線は西）の列は「後」、南（南北は東）の列は「前」を、1 列ずつ引く", s2, [back, front], notes=num_notes),
        Panel("手順 4　地面を平らに戻して完成", "橋の形は残る", s2 + build + flat),
        Panel("引いた直後（手順 4 の前）", "地面を戻す前は、このように見える", s2 + build)]
    panels[4], panels[5] = panels[5], panels[4]
    panels[4].title, panels[5].title = "手順 3 を引いた直後", "手順 4　地面を平らに戻して完成"
    panels[5].text = "道路用（左上「道」）も同じ手順。南北は番号と坂の 西→北・東→南 と読む"
    return Guide("cable_stayed", "斜張橋の飾り", (7, 4), (7, 4), (1088, 640), panels)


# ---- 2 車線の十字（中心 (5,11)）と T 字路（中心 (11,5)。枝が南。#716） ----
def junction2():
    road = Tool(WHITE, "ami_road_general", [seg(2, 11, 8, 11), seg(5, 8, 5, 14), seg(8, 5, 14, 5), seg(11, 5, 11, 8)])
    cross = Tool(YELLOW, "ami_mark_junction2", [seg(4, 11, 6, 11), seg(5, 10, 5, 12)], ("交", None))
    tee = Tool(PINK, "ami_mark_junction2_t", [seg(10, 5, 12, 5), seg(11, 5, 11, 6)], ("丁", None))
    ts = Tool(BLUE, "ami_mark_junction2_ts", [one(12, 5)], ("直", None))
    tb = Tool(ORANGE, "ami_mark_junction2_tb", [one(11, 6)], ("枝", None))
    return Guide("junction2", "2 車線の交差点と T 字路", (8, 8), (8, 8), (1280, 528), steps([
        ("道路を敷く", "一般道路で、左に十字、右に T 字路（図は枝が南）を作る", [road]),
        ("中心から 1 マス先まで", "十字は「交」を 2 本。T 字路は「丁」を通りに 1 本、中心から枝へ 1 本", [cross, tee]),
        ("T 字路の腕を敷き直す", "右折先の無い通りの腕は「直」、枝の腕は「枝」を 1 マスずつ（十字はこのまま）", [ts, tb])],
        "通りの腕は、中心へ向かって枝が右手なら「丁」のまま、左手なら「直」"))


# ---- 4 車線（南北）× 2 車線（東西）の交差点（中心の 2 マスが (8..9, 8)。#716） ----
def junction42():
    road = Tool(WHITE, "ami_road_general", [seg(5, 8, 12, 8), seg(8, 4, 8, 12), seg(9, 4, 9, 12)])
    lanes = Tool(YELLOW, "ami_mark_lane4", [s for x in (8, 9) for s in (seg(x, 4, x, 5), seg(x, 11, x, 12))], ("線", "4"))
    through = Tool(PINK, "ami_mark_junction4_in", [seg(x, 6, x, 10) for x in (8, 9)], ("入", "4"))
    links = Tool(PINK, "ami_mark_junction4_in", [seg(8, 7, 9, 7), seg(8, 9, 9, 9)], ("入", "4"))
    two = Tool(ORANGE, "ami_mark_junction2", [seg(7, 8, 8, 8), seg(10, 8, 9, 8)], ("交", None))
    relay = Tool(BLUE, "ami_mark_junction4_out", [one(*p) for p in ((8, 6), (8, 7), (9, 9), (9, 10))], ("出", "4"))
    return Guide("junction4x2", "4 車線と 2 車線の交差点", (9, 8), (8.5, 8), (960, 528), steps([
        ("道路を敷く", "一般道路を、4 車線の道は 2 本並べ、2 車線の道は 1 本で交差させる", [road]),
        ("直線の白線", "4 車線の 2 列に、交差点の 2 マス手前まで引く", [lanes]),
        ("4 車線を通して引く", "2 列とも、腕の外の端から反対の腕の外の端まで引く（途中の × は後の手順で消える）", [through]),
        ("横につなぐ", "4 車線の腕の 1 マス目の 2 列を横に引く", [links]),
        ("2 車線の腕", "2 車線の腕の外の端から、中心へ引く", [two]),
        ("出る側を敷き直す", "印のマスを 1 マスずつ敷く（Ctrl を押しながら、同じマスを 2 回クリック）", [relay])],
        "図は 4 車線が南北。東西のときは、進む向きの左右をそのまま回して読む"))


# ---- 4 車線の T 字路（#687）。閉じた側の中心のマスは、片側の腕からだけつなぐ（直線で通すと × のまま） ----
T_HELP = "図は枝が西。ほかの向きは、そのまま回して読む（左側通行）"
T_FIX = "印のマスを 1 マスずつ敷く（Ctrl を押しながら、同じマスを 2 回クリック）"


def junction42t():
    """通りが 4 車線（南北）、枝が 2 車線（西）"""
    road = Tool(WHITE, "ami_road_general", [seg(5, 8, 8, 8), seg(8, 4, 8, 12), seg(9, 4, 9, 12)])
    lanes = Tool(YELLOW, "ami_mark_lane4", [s for x in (8, 9) for s in (seg(x, 4, x, 5), seg(x, 11, x, 12))], ("線", "4"))
    through = Tool(PINK, "ami_mark_junction4_in", [seg(8, 6, 8, 10), seg(9, 6, 9, 8), seg(9, 10, 9, 9)], ("入", "4"))
    links = Tool(PINK, "ami_mark_junction4_in", [seg(8, 7, 9, 7), seg(8, 9, 9, 9)], ("入", "4"))
    two = Tool(ORANGE, "ami_mark_junction2", [seg(7, 8, 8, 8)], ("交", None))
    relay = Tool(BLUE, "ami_mark_junction4_out", [one(8, 6), one(8, 7)], ("出", "4"))
    closed = Tool(ORANGE, "ami_mark_junction4_c", [one(9, 8)], ("印", "4"))
    int_ = Tool(RED, "ami_mark_junction4_in_t", [one(9, 7)], ("右", "4"))
    ots = Tool(YELLOW, "ami_mark_junction4_out_ts", [one(9, 9)], ("直", "4"))
    ts = Tool(BLUE, "ami_mark_junction2_ts", [one(8, 9)], ("直", None))
    tb = Tool(PINK, "ami_mark_junction2_tb", [one(7, 8)], ("枝", None))
    back = Tool(WHITE, "ami_mark_lane4", [one(8, 10), one(9, 10)], ("線", "4"))
    return Guide("junction4x2t", "4 車線の通りと 2 車線の枝の T 字路", (8, 8), (8, 8), (1200, 528), steps([
        ("道路を敷く", "一般道路を、通りは 2 本並べ、枝は 1 本で T 字にする", [road]),
        ("直線の白線", "通りの 2 列に、交差点の 2 マス手前まで引く", [lanes]),
        ("通りを引く", "枝の側の列は通し、反対の列は北と南に分けて引く（途中の × は後で消える）", [through]),
        ("横につなぐ・枝", "腕の 1 マス目を横に引き、枝は外の端から中心へ引く", [links, two]),
        ("閉じた側と出る側", T_FIX, [relay, closed]),
        ("通りの腕", T_FIX, [int_, ots, ts]),
        ("枝の腕と外の端", T_FIX, [tb, back])], T_HELP))


def junction2t4():
    """通りが 2 車線（東西）、枝が 4 車線（南）"""
    road = Tool(WHITE, "ami_road_general", [seg(3, 8, 14, 8), seg(8, 8, 8, 13), seg(9, 8, 9, 13)])
    lanes = Tool(YELLOW, "ami_mark_lane4", [seg(x, 11, x, 13) for x in (8, 9)], ("線", "4"))
    two = Tool(ORANGE, "ami_mark_junction2", [seg(7, 8, 8, 8), seg(10, 8, 9, 8)], ("交", None))
    branch = Tool(PINK, "ami_mark_junction4_in", [seg(8, 10, 8, 8), seg(9, 10, 9, 8), seg(8, 9, 9, 9)], ("入", "4"))
    relay = Tool(BLUE, "ami_mark_junction4_out", [one(9, 9), one(9, 10)], ("出", "4"))
    mid_a = Tool(ORANGE, "ami_mark_junction2", [one(8, 8)], ("交", None))
    mid_b = Tool(RED, "ami_mark_junction2_t", [one(9, 8), one(7, 8)], ("丁", None))
    ts = Tool(BLUE, "ami_mark_junction2_ts", [one(10, 8)], ("直", None))
    tb = Tool(PINK, "ami_mark_junction2_tb", [one(8, 9)], ("枝", None))
    return Guide("junction2x4t", "2 車線の通りと 4 車線の枝の T 字路", (9, 9), (8.5, 9), (1200, 528), steps([
        ("道路を敷く", "一般道路を、通りは 1 本、枝は 2 本並べて T 字にする", [road]),
        ("直線の白線", "枝の 2 列に、交差点の 2 マス手前まで引く", [lanes]),
        ("通りの 2 車線", "通りの腕の外の端から中心へ引く", [two]),
        ("枝の 4 車線", "枝の 2 列を外の端から中心まで引き、1 マス目を横につなぐ", [branch]),
        ("出る側と中心", T_FIX, [relay, mid_a, mid_b]),
        ("腕を敷き直す", T_FIX, [ts, tb])], "図は枝が南。ほかの向きは、そのまま回して読む（左側通行）"))


def junction4t():
    """4 車線どうし。枝が西"""
    road = Tool(WHITE, "ami_road_general", [seg(2, y, 8, y) for y in (8, 9)] + [seg(x, 1, x, 16) for x in (8, 9)])
    lanes = Tool(YELLOW, "ami_mark_lane4", [seg(2, y, 5, y) for y in (8, 9)] +
                 [s for x in (8, 9) for s in (seg(x, 1, x, 5), seg(x, 12, x, 16))], ("線", "4"))
    through = Tool(PINK, "ami_mark_junction4_in", [s for x in (8, 9) for s in (seg(x, 6, x, 8), seg(x, 11, x, 9))] +
                   [seg(6, y, 8, y) for y in (8, 9)], ("入", "4"))
    links = Tool(PINK, "ami_mark_junction4_in", [seg(8, 7, 9, 7), seg(8, 10, 9, 10), seg(7, 8, 7, 9)], ("入", "4"))
    relay = Tool(BLUE, "ami_mark_junction4_out", [one(*p) for p in ((8, 6), (8, 7), (7, 9), (6, 9))], ("出", "4"))
    closed_a = Tool(ORANGE, "ami_mark_junction4_c", [one(9, 8)], ("印", "4"))
    closed_b = Tool(RED, "ami_mark_junction4_e", [one(9, 9)], ("閉", "4"))
    int_ = Tool(RED, "ami_mark_junction4_in_t", [one(9, 7)], ("右", "4"))
    ots = Tool(YELLOW, "ami_mark_junction4_out_ts", [one(9, 10)], ("直", "4"))
    ts = Tool(BLUE, "ami_mark_junction2_ts", [one(8, 10)], ("直", None))
    tb = Tool(PINK, "ami_mark_junction2_tb", [one(7, 8)], ("枝", None))
    back = Tool(WHITE, "ami_mark_lane4", [one(8, 11), one(9, 11)], ("線", "4"))
    return Guide("junction4x4t", "4 車線どうしの T 字路", (8, 9), (7.5, 8.5), (1200, 640), steps([
        ("道路を敷く", "一般道路を 2 本ずつ並べて T 字にする", [road]),
        ("直線の白線", "3 本の腕の 2 列に、交差点の 2 マス手前まで引く", [lanes]),
        ("通りと枝を引く", "通りは北と南に分け、中心を直線で通さない（途中の × は後で消える）", [through]),
        ("横につなぐ", "腕の 1 マス目の 2 列を横に引く", [links]),
        ("出る側と閉じた側", T_FIX, [relay, closed_a, closed_b]),
        ("通りの腕", T_FIX, [int_, ots, ts]),
        ("枝の腕と外の端", T_FIX, [tb, back])], T_HELP))


# ---- 6 車線の T 字路（#687）。枝が南。敷き方は ingame/marking6t_sample.nut と同じ座標（通りの外の端だけ短くする） ----
T6_HELP = "図は枝が南。ほかの向きは、そのまま回して読む（左側通行）"


def lanes6(through_x, branch_y=()):
    """6 車線の直線の白線 3 本（甲・乙・央）。through_x は通り（東西）の x の区間、branch_y は枝（南北）の y の区間"""
    out = []
    for color, name, mark, y, x in ((RED, "ami_mark_lane6_a", "甲", 10, 10), (BLUE, "ami_mark_lane6_b", "乙", 8, 8),
                                    (YELLOW, "ami_mark_lane6_m", "央", 9, 9)):
        out.append(Tool(color, name, [seg(a, y, b, y) for a, b in through_x] + [seg(x, a, x, b) for a, b in branch_y], (mark, "6")))
    return out


def ells6(corners, across):
    return Tool(PINK, "ami_mark_junction4_in", [s for a, b, c in corners for s in (seg(*a, *b), seg(*b, *c))] + across, ("入", "4"))


def placed(color, name, mark, *points):
    return Tool(color, name, [one(*p) for p in points], mark)


def junction6t():
    """6 車線どうし"""
    road = Tool(WHITE, "ami_road_general", [seg(4, y, 14, y) for y in (8, 9, 10)] + [seg(x, 8, x, 14) for x in (8, 9, 10)])
    lanes = lanes6([(4, 5), (13, 14)], [(13, 14)])
    ells = ells6((((12, 10), (10, 10), (10, 12)), ((8, 12), (8, 10), (6, 10))), [seg(6, 8, 8, 8), seg(12, 8, 10, 8)])
    links = Tool(YELLOW, "ami_mark_junction6_m",
                 [seg(7, 8, 7, 10), seg(11, 8, 11, 10), seg(8, 11, 10, 11),
                  seg(6, 9, 7, 9), seg(12, 9, 11, 9), seg(9, 12, 9, 11)], ("中", "6"))
    relay = [placed(RED, "ami_mark_junction6_in", ("入", "6"), (6, 8), (7, 8), (12, 10), (11, 10), (8, 12), (8, 11)),
             placed(BLUE, "ami_mark_junction6_out", ("出", "6"), (6, 10), (7, 10), (12, 8), (11, 8), (10, 12), (10, 11))]
    center = Tool(ORANGE, "ami_mark_junction6_c", [seg(9, 8, 9, 10), seg(8, 9, 10, 9)], ("心", "6"))
    closed = [placed(ORANGE, "ami_mark_junction4_c", ("印", "4"), (8, 8)),
              placed(RED, "ami_mark_junction4_e", ("閉", "4"), (10, 8)),
              placed(BLUE, "ami_mark_junction6_e", ("閉", "6"), (9, 8), (9, 9))]
    arms = [placed(RED, "ami_mark_junction6_in_t", ("右", "6"), (7, 8)),
            placed(YELLOW, "ami_mark_lane6_m", ("央", "6"), (11, 9), (12, 9)),
            placed(PINK, "ami_mark_junction6_in_tb", ("枝", "6"), (8, 11)),
            placed(ORANGE, "ami_mark_junction6_m_tb", ("岐", "6"), (9, 11))]
    return Guide("junction6x6t", "6 車線どうしの T 字路", (9, 11), (9, 11), (1200, 640), steps([
        ("道路を敷く", "一般道路を 3 本ずつ並べて T 字にする", [road]),
        ("直線の白線", "3 本の腕に、交差点の 2 マス手前まで引く", lanes),
        ("L 字と通りの北の列", "矢印の順に引く（途中の × は後の手順で消える）", [ells]),
        ("横につなぐ", "腕の 1 マス目の 3 列を横に引き、中央の列は 2 マス目へも引く", [links]),
        ("入る側と出る側", T_FIX, relay),
        ("中心", "中心を十字に 2 本引く", [center]),
        ("閉じた側", T_FIX, closed),
        ("腕を敷き直す", T_FIX, arms)], T6_HELP))


def junction6x4t():
    """通りが 6 車線、枝が 4 車線"""
    road = Tool(WHITE, "ami_road_general", [seg(4, y, 13, y) for y in (8, 9, 10)] + [seg(x, 8, x, 14) for x in (8, 9)])
    lanes = lanes6([(4, 5), (12, 13)])
    four = Tool(GREEN, "ami_mark_lane4", [seg(x, 13, x, 14) for x in (8, 9)], ("線", "4"))
    ells = ells6((((11, 10), (9, 10), (9, 12)), ((8, 12), (8, 10), (6, 10))), [seg(6, 8, 8, 8), seg(11, 8, 9, 8), seg(8, 11, 9, 11)])
    links = Tool(YELLOW, "ami_mark_junction6_m", [seg(7, 8, 7, 10), seg(10, 8, 10, 10), seg(6, 9, 7, 9), seg(11, 9, 10, 9)], ("中", "6"))
    center = Tool(ORANGE, "ami_mark_junction6_c", [seg(8, 9, 9, 9)], ("心", "6"))
    relay = [placed(RED, "ami_mark_junction6_in", ("入", "6"), (6, 8), (7, 8), (11, 10), (10, 10)),
             placed(BLUE, "ami_mark_junction6_out", ("出", "6"), (6, 10), (7, 10), (11, 8), (10, 8)),
             placed(GREEN, "ami_mark_junction4_out", ("出", "4"), (9, 11), (9, 12))]
    closed = [placed(ORANGE, "ami_mark_junction4_c", ("印", "4"), (8, 8)),
              placed(RED, "ami_mark_junction4_e", ("閉", "4"), (9, 8))]
    arms = [placed(RED, "ami_mark_junction6_in_t", ("右", "6"), (7, 8)),
            placed(YELLOW, "ami_mark_lane6_m", ("央", "6"), (10, 9), (11, 9)),
            placed(PINK, "ami_mark_junction2_tb", ("枝", None), (8, 11))]
    return Guide("junction6x4t", "6 車線の通りと 4 車線の枝の T 字路", (9, 11), (8.5, 11), (1200, 640), steps([
        ("道路を敷く", "一般道路を、通りは 3 本、枝は 2 本並べて T 字にする", [road]),
        ("直線の白線", "3 本の腕に、交差点の 2 マス手前まで引く", lanes + [four]),
        ("L 字と横の線", "矢印の順に引く（途中の × は後の手順で消える）", [ells]),
        ("通りを横につなぐ", "通りの腕の 1 マス目の 3 列を横に引き、中央の列は 2 マス目へも引く", [links]),
        ("中心", "中心を横に 1 本引く", [center]),
        ("入る側と出る側", T_FIX, relay),
        ("閉じた側", T_FIX, closed),
        ("腕を敷き直す", T_FIX, arms)], T6_HELP))


def junction4x6t():
    """通りが 4 車線、枝が 6 車線"""
    road = Tool(WHITE, "ami_road_general", [seg(4, y, 14, y) for y in (8, 9)] + [seg(x, 8, x, 14) for x in (8, 9, 10)])
    four = Tool(GREEN, "ami_mark_lane4", [seg(a, y, b, y) for y in (8, 9) for a, b in ((4, 5), (13, 14))], ("線", "4"))
    lanes = lanes6([], [(12, 14)])
    ells = ells6((((12, 9), (10, 9), (10, 11)), ((8, 11), (8, 9), (6, 9))), [seg(6, 8, 8, 8), seg(12, 8, 10, 8), seg(7, 8, 7, 9), seg(11, 8, 11, 9)])
    links = Tool(YELLOW, "ami_mark_junction6_m", [seg(8, 10, 10, 10), seg(9, 11, 9, 10)], ("中", "6"))
    center = Tool(ORANGE, "ami_mark_junction6_c", [seg(9, 8, 9, 9)], ("心", "6"))
    relay = [placed(RED, "ami_mark_junction6_in", ("入", "6"), (8, 11), (8, 10)),
             placed(BLUE, "ami_mark_junction6_out", ("出", "6"), (10, 11), (10, 10)),
             placed(GREEN, "ami_mark_junction4_out", ("出", "4"), (6, 9), (7, 9), (11, 8), (12, 8))]
    closed = [placed(ORANGE, "ami_mark_junction4_c", ("印", "4"), (8, 8)),
              placed(RED, "ami_mark_junction4_e", ("閉", "4"), (10, 8)),
              placed(BLUE, "ami_mark_junction6_e", ("閉", "6"), (9, 8))]
    arms = [placed(RED, "ami_mark_junction4_in_t", ("右", "4"), (7, 8)),
            placed(YELLOW, "ami_mark_junction4_out_ts", ("直", "4"), (11, 8)),
            placed(BLUE, "ami_mark_junction2_ts", ("直", None), (11, 9)),
            placed(GREEN, "ami_mark_lane4", ("線", "4"), (12, 8), (12, 9)),
            placed(PINK, "ami_mark_junction6_in_tb", ("枝", "6"), (8, 10)),
            placed(ORANGE, "ami_mark_junction6_m_tb", ("岐", "6"), (9, 10))]
    return Guide("junction4x6t", "4 車線の通りと 6 車線の枝の T 字路", (9, 11), (9, 11), (1200, 640), steps([
        ("道路を敷く", "一般道路を、通りは 2 本、枝は 3 本並べて T 字にする", [road]),
        ("直線の白線", "3 本の腕に、交差点の 2 マス手前まで引く", [four] + lanes),
        ("L 字と横の線", "矢印の順に引く（途中の × は後の手順で消える）", [ells]),
        ("枝を横につなぐ", "枝の腕の 1 マス目の 3 列を横に引き、中央の列は 2 マス目へも引く", [links]),
        ("中心", "中心を縦に 1 本引く", [center]),
        ("入る側と出る側", T_FIX, relay),
        ("閉じた側", T_FIX, closed),
        ("腕を敷き直す", T_FIX, arms)], T6_HELP))


# ---- ラウンドアバウト（中心 (8,8)。北の辺は腕なし。#716・#794） ----
def roundabout():
    ring = [seg(7, 7, 9, 7), seg(9, 7, 9, 9), seg(9, 9, 7, 9), seg(7, 9, 7, 7)]
    road = Tool(WHITE, "ami_road_general", ring + [seg(9, 8, 12, 8), seg(7, 8, 4, 8), seg(8, 9, 8, 12)])
    mark = Tool(YELLOW, "ami_mark_roundabout", [seg(7, 9, 7, 7), seg(7, 7, 9, 7), seg(7, 8, 6, 8)], ("環", None))
    mark_b = Tool(BLUE, "ami_mark_roundabout_b", [seg(9, 7, 9, 9), seg(9, 9, 7, 9), seg(9, 8, 10, 8), seg(8, 9, 8, 10)], ("乙", None))
    center = Tool(PINK, "ami_mark_roundabout", [one(8, 8)], ("環", None))
    return Guide("roundabout", "ラウンドアバウト", (8, 8), (8, 8), (1088, 528), steps([
        ("道路を敷く", "中心を空けた 3×3 の輪と、腕（0〜4 本。図は 3 本）。中心には道路を敷かない", [road]),
        ("輪と腕の根元（西・北）", "西と北の辺は 1 物目の「環」を引く。西の腕へは辺の中央から 1 マスだけ引く", [mark]),
        ("輪と腕の根元（東・南）", "東と南の辺は 2 物目の「乙」を引く。東・南の腕へは辺の中央から 1 マスだけ引く（腕の無い辺は直線になり、閉じた絵が出る）", [mark_b]),
        ("中心の島", "中心のマスに「環」を 1 マス敷く", [center])]))


# ---- 6 車線の曲がり（輪の外周 (4..12)。#716。ingame/marking_curve_sample.nut の L6 と同じ名前の並び） ----
def curve6():
    def ring(a, b):
        return [seg(a, a, b, a), seg(b, a, b, b), seg(b, b, a, b), seg(a, b, a, a)]
    outer, mid, inner = ring(4, 12), ring(5, 11), ring(6, 10)
    road = Tool(WHITE, "ami_road_general", outer + mid + inner)
    a = Tool(RED, "ami_mark_lane6_a", [outer[1], outer[2], inner[0], inner[3]], ("甲", "6"))
    b = Tool(BLUE, "ami_mark_lane6_b", [outer[0], outer[3], inner[1], inner[2]], ("乙", "6"))
    m = Tool(YELLOW, "ami_mark_lane6_m", mid, ("央", "6"))
    fix_a = Tool(RED, "ami_mark_lane6_a", [one(*p) for p in ((12, 4), (12, 12), (6, 10), (6, 6))], ("甲", "6"))
    fix_b = Tool(BLUE, "ami_mark_lane6_b", [one(*p) for p in ((4, 12), (4, 4), (10, 6), (10, 10))], ("乙", "6"))
    return Guide("curve6", "6 車線の曲がり", (8, 8), (8, 8), (1280, 640), steps([
        ("道路を敷く", "一般道路を 3 本の輪にする（図は 4 つの角をまとめて示す）", [road]),
        ("辺ごとに引く", "東西の道は南の列が甲・北が乙。南北の道は東が甲・西が乙。真ん中の列は央", [a, b, m]),
        ("角を敷き直す", "外の列の角は北東・南東が甲、南西・北西が乙。内の列の角は逆。1 マスずつ敷く", [fix_a, fix_b])]))


# ---- 高架の分岐・合流（東行き。本線は y=8、ランプの列は y=7。平行 1 マス。高さは地面から 2 段。#716） ----
def expwy_elev():
    H = 2
    f0, length = 6, 2

    def up(color, name, drags, mark=None):
        tiles = [(x, y) for d in drags for x, y in ((d[0], d[1]), (d[2], d[3]))]
        return Tool(color, name, drags, mark, {t: H for t in tiles})

    def lay_high(tools):
        return ["foreach (s in [%s]) way_z(\"%s\", OX, OY, s, %d);" % (",".join("[%d,%d,%d,%d]" % d for d in t.drags), t.name, H)
                for t in tools]

    def parts(merge):
        split = f0 if merge else f0 + length
        linked = range(f0, f0 + length) if merge else range(f0 + 1, f0 + length + 1)
        main, ramp = ("ami_mark_merge_main", "ami_mark_merge_ramp_elev") if merge else ("ami_mark_diverge_main", "ami_mark_diverge_ramp_elev")
        mm, rm = (("合", None), ("流", None)) if merge else (("分", None), ("岐", None))
        road = up(WHITE, "ami_road_expressway_elev_single",
                  [seg(f0 - 3, 8, f0 + length + 4, 8), seg(f0 - 3, 9, f0 + length + 4, 9), seg(split, 8, split, 7),
                   seg(split, 7, split - 4, 7) if merge else seg(split, 7, split + 4, 7)])
        pier = up(ORANGE, "ami_pier_road", [seg(f0 - 3, 8, f0 + length + 4, 8), seg(f0 - 3, 9, f0 + length + 4, 9)])
        floor = up(PINK, "ami_road_floor_elev", [seg(f0 + 1, 7, f0 + length, 7) if merge else seg(f0, 7, f0 + length - 1, 7)], ("床", None))
        a = up(RED, main, [seg(f0, 8, f0 + length, 8)], mm)
        b = up(BLUE, ramp, [seg(f0, 7, f0 + length, 7)], rm)
        link = up(BLUE, ramp, [seg(f, 8, f, 7) for f in linked], rm)
        relay = up(RED, main, [one(f, 8) for f in linked], mm)
        return road, pier, floor, a, b, link, relay

    road, pier, floor, a, b, link, relay = parts(False)
    todo = [("高架を敷く", "図は東行き。本線 2 本とランプは高架の高速道路、本線の下に橋脚", [road, pier], lay([road, pier])),
            ("床を敷く", "ランプの列の道路の無いマス（テーパーと平行）に、道路のメニューの「床」を引く（絵は無い）", [floor], lay([floor])),
            ("本線の列", "テーパーから分かれ目まで、本線の列に引く（3 マス）" + LATER, [a], lay_high([a])),
            ("ランプの列", "同じ 3 マスを、ランプの列に高架用（高架の印つき）の「岐」で引く（途中の × は後の手順で消える）", [b], lay_high([b])),
            ("横につなぐ", "平行部分と分かれ目の 2 マスを、本線の列とランプの列の間で 1 マスずつ引く", [link], lay_high([link])),
            ("本線を敷き直す", "印のマスを 1 マスずつ敷く（Ctrl を押しながら、同じマスを 2 回クリック）", [relay], lay_high([relay]))]
    panels, state = [], []
    for i, (title, text, tools, lines) in enumerate(todo):
        state = state + lines
        panels.append(Panel("手順 %d　%s" % (i, title), text, state, tools, arrows=i > 0))
    panels.append(Panel("完成", "側壁は表示に描いてある。前後の道路の壁は、隣に「透」の壁を置くと端が出ない", state))
    panels[0].notes = [(f0 + i, 5.5, H, t) for i, t in enumerate(("テーパー", "平行", "分かれ目"))] + [(f0 - 1, 11, H, "進む向き ↘")]
    road, pier, floor, a, b, link, relay = parts(True)
    merged = lay([road, pier, floor]) + lay_high([a, b, link, relay])
    panels.append(Panel("合流の完成", "合流は分かれ目が先。床は分かれ目の次の 2 マス、横つなぎは分かれ目と平行。道具は「合」と高架用の「流」", merged))
    return Guide("expwy_elevated", "高架の分岐と合流", (7, 7), (7, 7), (1280, 560), panels)  # 「床」の名前が長いので幅を広げる


def guides():
    return [junction6(), straight6(), curve6(), lane4(), junction2(), junction42(), junction42t(), junction2t4(), junction4t(), junction6t(), junction6x4t(), junction4x6t(), roundabout(), expwy(False), expwy(True), expwy_elev(),
            cable_stayed()]


def origins(all_guides):
    """パネルごとの区画の原点。温暖側に 32×24 マスおきに並べる"""
    n = 0
    for g in all_guides:
        for i, p in enumerate(g.panels):
            yield g, i, p, 20 + 32 * (n % 7), 20 + 24 * (n // 7)
            n += 1


def nut():
    lines = [
        "local pl = player_x(0);", "local report = \"\";",
        "function way_z(n, OX, OY, s, z) { local e = command_x.build_way(pl, coord3d(OX + s[0], OY + s[1], z), "
        "coord3d(OX + s[2], OY + s[3], z), way_desc_x(n), true); if (e != null) report += n + \" \" + (OX + s[0]) + \",\" + (OY + s[1]) + \" \" + e + \"; \"; }",
        "function way(n, OX, OY, s) { way_z(n, OX, OY, s, 0); }",
        "function set(c, s) { local e = command_x.set_slope(pl, c, s); if (e != null) report += \"slope \" + c.x + \",\" + c.y + \" \" + e + \"; \"; }"]
    # 同じ行の並びは関数にまとめる（コマンドラインの長さの上限を超えないように）
    funcs, calls, spots = {}, [], []
    for g, i, p, ox, oy in origins(guides()):
        for line in p.state:
            if line not in funcs:
                funcs[line] = "f%d" % len(funcs)
        calls.append("foreach (f in [%s]) f(%d, %d);" % (",".join(funcs[line] for line in p.state), ox, oy))
        spots.append("%s_%d:%d:%d" % (g.key, i, ox + g.jump[0], oy + g.jump[1]))
    lines += ["function %s(OX, OY) { %s }" % (name, line) for line, name in funcs.items()]
    lines += calls + ["gui.close_all_windows();", "return report == \"\" ? \"ok\" : \"check \" + report;"]
    return "\n".join(lines) + "\n", " ".join(spots)


def names():
    with open(TEXTS, encoding="utf-8") as f:
        rows = f.read().splitlines()
    return {k: v for k, v in zip(rows, rows[1:]) if k.startswith("ami_")}


def icon(name):
    """dat の icon= が指すシートの左上 32px"""
    from PIL import Image
    for dat in sorted(os.listdir(SRC)):
        if not dat.endswith(".dat"):
            continue
        with open(os.path.join(SRC, dat), encoding="utf-8") as f:
            text = f.read()
        for obj in re.split(r"^-+\s*$", text, flags=re.M):
            if not re.search(r"^name=%s\s*$" % name, obj, flags=re.M):
                continue
            m = re.search(r"^icon=>\s*(\S+?)\.(\d+)\.(\d+)", obj, flags=re.M)
            sheet = Image.open(os.path.join(SRC, m.group(1) + ".png")).convert("RGBA")
            x, y = int(m.group(3)) * 256, int(m.group(2)) * 256  # src/ のシートは 256px のセル
            im = sheet.crop((x, y, x + 32, y + 32))
            bg = Image.new("RGBA", im.size, (60, 60, 60, 255))
            clear = im.copy()
            clear.putdata([(0, 0, 0, 0) if q[:3] == (231, 255, 255) else q for q in im.get_flattened_data()])
            return Image.alpha_composite(bg, clear).convert("RGB").resize((64, 64), Image.NEAREST)
    raise ValueError("icon が無い: " + name)


def font(size, bold=False):
    from PIL import ImageFont
    return ImageFont.truetype("C:/Windows/Fonts/%s.ttc" % ("meiryob" if bold else "meiryo"), size)


def legend(tools):
    """凡例の行にする Tool。同じ道具（名前と札）は区間を別の Tool に書いても 1 行（#754）"""
    rows = {}
    for t in tools:
        if rows.setdefault((t.name, t.mark), t).color != t.color:
            raise ValueError("同じ道具の矢印の色が 2 つあると、凡例を 1 行にできない: " + t.name)
    return list(rows.values())


def head_height(g):
    return 124 + 72 * max(len(legend(p.tools)) for p in g.panels)


def panel_texts(g, p, head, ja):
    """パネルに書く題・説明・凡例・注の文。(x, y, 字, 大きさ, 太字, 色)"""
    out = [(16, 6, "%s — %s" % (g.title, p.title), 34, True, WHITE), (16, 52, p.text, 24, False, (220, 220, 220))]
    for k, t in enumerate(legend(p.tools)):
        label = ja[t.name].replace("（AMI）", "")
        if t.mark:
            label += "　アイコンの左上「%s」" % t.mark[0] + ("・右下「%s」" % t.mark[1] if t.mark[1] else "")
        out.append((128, 90 + 72 * k + 20, label, 24, False, WHITE))
    if p.tools and p.arrows:
        # 1 マスだけの敷設は、本体が Ctrl を押したときだけ敷く。OTRP v64 以降は、禁止する設定が既定で入っている（simtool.cc の single_tile_way）
        single = any(s[:2] == s[2:] for t in p.tools for s in t.drags)
        foot = ("※ Ctrl で敷く。OTRP が必要（v64 以降は「prohibit one tile way」を外す）" if single
                else "※ Ctrl を押しながら敷く（図の矢印のとおりの直線になる）")
        out.append((16, head - 34, foot, 22, True, (255, 220, 0)))
    return out


def check_texts(all_guides):
    """文が画像の幅からはみ出していたら、全部挙げて止める。右端は、実際に描く画素で見る（文の箱は全角の括弧の余白まで数える）"""
    from PIL import Image, ImageDraw
    ja = names()
    over = []
    for g in all_guides:
        width = g.size[0]
        for p in g.panels:
            for x, _, text, size, bold, _ in panel_texts(g, p, head_height(g), ja):
                im = Image.new("L", (width * 2, size * 3))
                ImageDraw.Draw(im).text((x, size), text, font=font(size, bold), fill=255)
                box = im.getbbox()
                if box and box[2] > width:
                    over.append("%s「%s」の「%s」（幅 %d）" % (g.key, p.title, text, width))
    if over:
        sys.exit("[guide] 文が画像の幅からはみ出している:\n" + "\n".join(over))


def draw_panel(g, p, shot, head, ja):
    from PIL import Image, ImageDraw
    im = Image.open(shot).convert("RGBA")
    cx, cy = im.width // 2 + SCREEN_DX, im.height // 2 + SCREEN_DY

    def px(x, y, h=0):
        dx, dy = x - g.jump[0], y - g.jump[1]
        return (cx + (dx - dy) * TILE_X, cy + (dx + dy) * TILE_Y - h * LEVEL)

    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for t in p.tools if p.arrows else ():
        c = t.color
        for x0, y0, x1, y1 in t.drags:
            a = px(x0, y0, t.heights.get((x0, y0), 0))
            b = px(x1, y1, t.heights.get((x1, y1), 0))
            if (x0, y0) == (x1, y1):
                x, y = a
                d.polygon([(x, y - 22), (x + 44, y), (x, y + 22), (x - 44, y)], outline=c + (255,), fill=c + (60,), width=3)
                continue
            d.line([a, b], fill=(0, 0, 0, 200), width=8)
            d.line([a, b], fill=c + (255,), width=4)
            n = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
            d.polygon([b, (b[0] - ux * 18 - uy * 9, b[1] - uy * 18 + ux * 9), (b[0] - ux * 18 + uy * 9, b[1] - uy * 18 - ux * 9)],
                      fill=c + (255,), outline=(0, 0, 0, 255))
            d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=c + (255,), outline=(0, 0, 0, 255))
    for x, y, h, text in p.notes:
        q = px(x, y, h)
        box = d.textbbox(q, text, font=font(20, True), anchor="mm")
        d.rectangle([box[0] - 4, box[1] - 2, box[2] + 4, box[3] + 2], fill=(0, 0, 0, 190))
        d.text(q, text, font=font(20, True), anchor="mm", fill=(255, 255, 255, 255))
    im = Image.alpha_composite(im, layer)
    w, h = g.size
    vx, vy = px(*g.view)
    vx, vy = int(vx), int(vy)
    panel = Image.new("RGB", (w, h + head), (30, 30, 30))
    panel.paste(im.crop((vx - w // 2, vy - h // 2, vx + w // 2, vy + h // 2)).convert("RGB"), (0, head))
    d = ImageDraw.Draw(panel)
    for k, t in enumerate(legend(p.tools)):
        y = 90 + 72 * k
        d.rectangle([16, y + 24, 40, y + 48], fill=t.color)
        panel.paste(icon(t.name), (52, y + 4))
    for x, y, text, size, bold, color in panel_texts(g, p, head, ja):
        d.text((x, y), text, font=font(size, bold), fill=color)
    return panel


def draw(shots):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    ja = names()
    for g in guides():
        head = head_height(g)
        panels = [draw_panel(g, p, os.path.join(shots, "%s_%d.png" % (g.key, i)), head, ja) for i, p in enumerate(g.panels)]
        # 2 列に並べて半分に縮める
        w, h = panels[0].width // 2, panels[0].height // 2
        rows = (len(panels) + 1) // 2
        sheet = Image.new("RGB", (w * 2 + 12, h * rows + 12 * (rows - 1)), (255, 255, 255))
        for i, p in enumerate(panels):
            sheet.paste(p.resize((w, h), Image.LANCZOS), ((i % 2) * (w + 12), (i // 2) * (h + 12)))
        path = os.path.join(OUT, g.key + ".png")
        # 256 色に減らすと、草の緑が色を占めて矢印やアイコンの色が灰色に化けるので、減らさない
        sheet.save(path, optimize=True)
        print("[guide] %s %dx%d %d B" % (os.path.relpath(path, ADDON), sheet.width, sheet.height, os.path.getsize(path)))


def main():
    check_texts(guides())  # nut でも調べる（guide.sh がゲームを起動する前に止まる）
    if sys.argv[1] == "nut":
        script, spots = nut()
        with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
            f.write(script)
        print(spots)
    else:
        draw(sys.argv[2])


if __name__ == "__main__":
    main()
