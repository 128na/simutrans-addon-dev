"""検証マップの 1 升の図（#1600）。pakset に固有の名前は持たない。名前と数は呼ぶ側（checkmap.py）が dat と表から決めて渡す。

図（Figure）は、升の原点からの相対の座標（x 東・y 南）で書いた命令の列と、敷けたかを読む所の列。命令を流すのは checkmap_lay.nut。
坂の値は set_slope の値（1 段: 東 12・西 28・北 36・南 4、2 段: その 2 倍。値は高い側）。
"""

EAST1, WEST1, NORTH1, SOUTH1 = 12, 28, 36, 4
EAST2, WEST2, NORTH2, SOUTH2 = 24, 56, 72, 8
ALL_UP = "slope.all_up_slope"


class Figure:
    def __init__(self):
        self.cmds, self.checks, self.w, self.h = [], [], 0, 0

    def _grow(self, x, y):
        self.w, self.h = max(self.w, x + 1), max(self.h, y + 1)

    def slope(self, x, y, v):
        self._grow(x, y)
        self.cmds.append(("S", x, y, v))

    def line(self, op, a, b, name):
        """直線を 1 タイルずつ敷く命令（op は W か O）"""
        self._grow(*a)
        self._grow(*b)
        self.cmds.append((op, a[0], a[1], b[0], b[1], name))

    def pier(self, a, b, name):
        """橋脚の way を敷いて、地面にあるかを読む"""
        self.line("W", a, b, name)
        for x, y in tiles(a, b):
            self.check("pier", x, y, name)

    def cmd(self, op, x, y, *rest):
        self._grow(x, y)
        self.cmds.append((op, x, y, *rest))

    def check(self, kind, x, y, *rest):
        self._grow(x, y)
        c = (kind, x, y, *rest)
        if c not in self.checks:
            self.checks.append(c)

    def size(self, w, h):
        self.w, self.h = max(self.w, w), max(self.h, h)


def tiles(a, b):
    """直線 a → b のタイルの列（両端を含む）"""
    (x, y), (x2, y2) = a, b
    out = [(x, y)]
    while (x, y) != (x2, y2):
        x += (x2 > x) - (x2 < x)
        y += (y2 > y) - (y2 < y)
        out.append((x, y))
    return out


# ---- W7: 外の輪（直角の曲がり・坂 1 段と 2 段・末端）の中に 8 角形と十字（斜め 4 向き・T 字 4 向き・十字）
W7_SLOPES = [(1, 0, EAST1), (2, 0, WEST1), (4, 0, EAST2), (5, 0, WEST2), (0, 1, SOUTH1), (0, 2, NORTH1), (0, 4, SOUTH2), (0, 5, NORTH2)]
W7_SEGS = [((0, 0), (6, 0)), ((0, 0), (0, 6)), ((0, 6), (2, 6)), ((4, 6), (6, 6)), ((6, 0), (6, 2)), ((6, 4), (6, 6)),
           ((2, 1), (4, 1)), ((5, 2), (5, 4)), ((2, 5), (4, 5)), ((1, 2), (1, 4)),
           ((2, 1), (2, 2)), ((2, 2), (1, 2)), ((4, 1), (4, 2)), ((4, 2), (5, 2)), ((5, 4), (4, 4)), ((4, 4), (4, 5)), ((1, 4), (2, 4)), ((2, 4), (2, 5)),
           ((3, 1), (3, 5)), ((1, 3), (5, 3))]  # 十字は最後に敷く（曲がりに枝を足すと、つながらず 2 本目の way になる）
W7_JOINTS = {(3, 1), (5, 3), (3, 5), (1, 3), (3, 3)}  # T 字と十字
# W7 の上で駅を建てる所（分岐でないタイル。直線・斜め・坂・端）
W7_STOPS = [(1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (0, 1), (0, 2), (0, 4), (0, 5), (2, 6), (4, 6), (6, 2), (6, 4),
            (2, 1), (2, 2), (1, 2), (4, 1), (4, 2), (5, 2), (5, 4), (4, 4), (4, 5), (1, 4), (2, 4), (2, 5)]


def w7(fig, way, check, slopes=True, pier=None, obj=None):
    """way（と橋脚・way-object）を W7 に敷く。check は ("way", wt, elev) か ("obj",)"""
    if slopes:
        for s in W7_SLOPES:
            fig.slope(*s)
    for a, b in W7_SEGS:
        fig.line("W", a, b, way)
        if pier:
            fig.pier(a, b, pier)
    if obj:
        for a, b in W7_SEGS:
            fig.line("O", a, b, obj)
    name = obj or way
    for a, b in W7_SEGS:
        for x, y in tiles(a, b):
            fig.check(check[0], x, y, name, *check[1:])


def switch_parts(fig, way, check, wt, pier=None):
    """図の下に 3×3 の格子を 2 つ（T 字 4 向き・十字）。分岐の絵を固定の値 1・2 で選ぶ"""
    y0 = fig.h + 1
    for k, x0 in enumerate((0, 4)):
        grid3(fig, x0, y0, way, pier)
        for dx, dy in ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)):
            fig.cmd("PIN", x0 + dx, y0 + dy, wt, k + 1, pier is not None)
        for dy in range(3):
            for dx in range(3):
                fig.check(check[0], x0 + dx, y0 + dy, way, *check[1:])


def _lay(fig, a, b, way, pier):
    fig.line("W", a, b, way)
    if pier:
        fig.pier(a, b, pier)


def grid3(fig, x0, y0, way, pier=None):
    """3×3 の格子。曲がりに枝を足すとつながらず 2 本目の way になるので、外周の直線を先に、中の 2 本を後に敷く（T 字は直線に枝を足す形になる）"""
    for i in (0, 2):
        _lay(fig, (x0, y0 + i), (x0 + 2, y0 + i), way, pier)
    for i in (0, 2):
        _lay(fig, (x0 + i, y0), (x0 + i, y0 + 2), way, pier)
    _lay(fig, (x0, y0 + 1), (x0 + 2, y0 + 1), way, pier)
    _lay(fig, (x0 + 1, y0), (x0 + 1, y0 + 2), way, pier)


def close_parts(fig, way, check, pier=None):
    """図の下に、閉じた斜め（1 タイルに 2 本の way）を 2 つ"""
    y0 = fig.h + 1
    for x0, corners in ((0, [[(1, 0), (0, 0), (0, 1)], [(2, 1), (2, 2), (1, 2)]]), (4, [[(1, 0), (2, 0), (2, 1)], [(0, 1), (0, 2), (1, 2)]])):
        at = lambda p: (x0 + p[0], y0 + p[1])
        _lay(fig, at((1, 0)), at((1, 2)), way, pier)
        _lay(fig, at((0, 1)), at((2, 1)), way, pier)
        for path in corners:
            for a, b in zip(path, path[1:]):
                _lay(fig, at(a), at(b), way, pier)
        laid = tiles(at((1, 0)), at((1, 2))) + tiles(at((0, 1)), at((2, 1))) + [at(p) for path in corners for p in path]
        for x, y in laid:
            fig.check(check[0], x, y, way, *check[1:])


def closed_diagonal(carrier, obj):
    """斜めの絵だけを持つ way-object（分け合うタイル用）: 2 本の階段が 2 タイルを分け合う形を 2 つ（左右）"""
    fig = Figure()
    lines = ([(0, 1), (1, 1), (1, 2), (2, 2), (2, 3)], [(1, 0), (1, 1), (2, 1), (2, 2), (3, 2)])
    for x0, mirror in ((0, False), (5, True)):
        for path in lines:
            pts = [(x0 + (3 - x if mirror else x), y) for x, y in path]
            for a, b in zip(pts, pts[1:]):
                fig.line("W", a, b, carrier)
            for a, b in zip(pts, pts[1:]):
                fig.line("O", a, b, obj)
            for p in pts:
                fig.check("obj", *p, obj)
    return fig


def _step(p, q):
    """p から q へ 1 タイル進んだ所"""
    return (p[0] + (q[0] > p[0]) - (q[0] < p[0]), p[1] + (q[1] > p[1]) - (q[1] < p[1]))


def group(names, ways, carriers, piers, wt, elev, slopes):
    """奥・中・手前の版（names。back → center → front の順で 2 か 3 個）を同心の輪に組む。
    ways は way の組なら True、way-object の組なら False（carriers[名前] の way に載せる）。piers は {名前: 橋脚の way}"""
    n = len(names)
    size = 10 if n == 3 else 8
    xl, xr, yl, yr = (3, 6, 4, 6) if n == 3 else (2, 5, 3, 5)
    horiz, vert = [], []
    for k in range(n):
        a, b = k, size - 1 - k
        outer, inner = names[k], names[n - 1 - k]  # 北・西の辺は外が奥の版、南・東の辺は外が手前の版
        horiz += [((a, k + 1), (a + 1, k + 1), outer), ((a + 1, k + 1), (a + 1, k), outer), ((a + 1, k), (b - 1, k), outer),
                  ((b - 1, k), (b - 1, k + 1), outer), ((b - 1, k + 1), (b, k + 1), outer), ((a, b), (xl, b), inner), ((xr, b), (b, b), inner)]
        vert += [((a, k + 1), (a, b), outer), ((b, k + 1), (b, yl), inner), ((b, yr), (b, b), inner)]
    fig = Figure()
    if slopes:
        for i in range(n):
            fig.slope(yl if n == 3 else 3, i, EAST1)
            fig.slope(yl + 1 if n == 3 else 4, i, WEST1)
            fig.slope(i, yl if n == 3 else 3, SOUTH2)
            fig.slope(i, yl + 1 if n == 3 else 4, NORTH2)
    # way は東西の辺（縦の区間）を先に、南北の辺で角を上書きする。way-object は逆（docs/reference/way-addon.md の複線の直角のカーブの版）
    lay = (vert + horiz) if ways else (horiz + vert)
    for a, b, name in lay if ways else []:
        fig.line("W", a, b, name)
        if piers.get(name):
            fig.pier(a, b, piers[name])
    if not ways:
        for a, b, name in vert + horiz:
            fig.line("W", a, b, carriers[name])
        for a, b, name in lay:
            fig.line("O", a, b, name)
    fix = []
    if ways:
        # 版の違う 2 辺が接する角は手前の版（names の最後）で敷き直す。奥の版だと基盤の板が角からはみ出す所がある（#1600 の見比べ）
        sides = {}
        for a, b, name in lay:
            for p, q in ((a, b), (b, a)):
                sides.setdefault(p, {}).setdefault(name, []).append(_step(p, q))
        for p, by in sides.items():
            if len(by) > 1 and names[-1] in by:
                fix.append((by[names[-1]][0], p, names[-1]))
        for q, p, name in fix:
            fig.line("W", q, p, name)
            if piers.get(name):
                fig.pier(q, p, piers[name])
    owner = {}
    for a, b, name in lay + fix:
        for p in tiles(a, b):
            if ways:
                owner[p] = name  # way は重なる角が後に敷いた版になる
            else:
                owner.setdefault(p, name)  # way-object は先に敷いた版が残る（後の版は置き換わらない）
    for (x, y), name in owner.items():
        fig.check("way" if ways else "obj", x, y, name, *((wt, elev) if ways else ()))
    fig.size(size, size)
    return fig


def bridge(name, pillar, double, max_length=0):
    """東西 2 本と南北 2 本（片端が坂の上から始まる）。double なら高さ 2 の橋を 1 本足す"""
    n = max(2, pillar)
    if max_length:  # 長さの上限が短い橋（温泉街の橋。#1594）は、上限の長さで架ける
        n = min(n, max_length - 1)
    fig = Figure()
    fig.slope(1, 0, WEST1)
    fig.cmd("B", 1, 0, n + 2, 0, name)
    fig.slope(n + 2, 2, EAST1)
    fig.cmd("B", 1, 2, n + 2, 2, name)
    x0 = n + 5
    fig.slope(x0, 1, NORTH1)
    fig.cmd("B", x0, 1, x0, n + 2, name)
    fig.slope(x0 + 2, n + 2, SOUTH1)
    fig.cmd("B", x0 + 2, 1, x0 + 2, n + 2, name)
    ends = [(1, 0), (n + 2, 0), (1, 2), (n + 2, 2), (x0, 1), (x0, n + 2), (x0 + 2, 1), (x0 + 2, n + 2)]
    if double:
        fig.slope(1, 4, WEST2)
        fig.slope(n + 2, 4, EAST2)
        fig.cmd("B", 1, 4, n + 2, 4, name)
        ends += [(1, 4), (n + 2, 4)]
    for p in ends:
        fig.check("bridge", *p, name)
    fig.size(x0 + 3, n + 4)
    return fig


def _raise(fig, x0, y0, x1, y1):
    for _ in range(2):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                fig.slope(x, y, ALL_UP)


def tunnel(name, parallel):
    """2 段の台の四方に坑口。parallel（l・m・r の絵がある）なら 3 本並べた台と 1 本の台。中の way を読む所は inner"""
    fig = Figure()
    x0 = 6 if parallel else 0
    if parallel:
        _raise(fig, 1, 1, 3, 3)
        for i in (1, 2, 3):
            fig.slope(0, i, EAST2)
            fig.slope(4, i, WEST2)
            fig.slope(i, 0, SOUTH2)
            fig.slope(i, 4, NORTH2)
        fig.cmd("T", 0, 2, name, 0)  # 東西に貫通させる（中が見える）
        rest = [(0, 1), (0, 3), (4, 1), (4, 3)] + [(i, 0) for i in (1, 2, 3)] + [(i, 4) for i in (1, 2, 3)]
        for p in rest:
            fig.cmd("T", *p, name, 2)  # 2 = Ctrl（坑口だけ）
        for p in [(0, 2), (4, 2)] + rest:
            fig.check("tunnel", *p, name)
    _raise(fig, x0 + 1, 1, x0 + 1, 1)
    fig.slope(x0, 1, EAST2)
    fig.slope(x0 + 2, 1, WEST2)
    fig.slope(x0 + 1, 0, SOUTH2)
    fig.slope(x0 + 1, 2, NORTH2)
    for p in ((x0, 1), (x0 + 1, 0), (x0 + 1, 2)):
        fig.cmd("T", *p, name, 0)
    for p in ((x0, 1), (x0 + 2, 1), (x0 + 1, 0), (x0 + 1, 2)):
        fig.check("tunnel", *p, name)
    fig.size(x0 + 3, 5 if parallel else 3)
    fig.inner = (2, 2) if parallel else (x0 + 1, 1)
    return fig


def tunnel_inside(tunnel_name, way, wt, power):
    """地下の way: 東西のトンネルを 1 本掘り、中（坑口の隣）の way を読む"""
    fig = Figure()
    _raise(fig, 1, 1, 1, 1)
    fig.slope(0, 1, EAST2)
    fig.slope(2, 1, WEST2)
    fig.cmd("T", 0, 1, tunnel_name, 0)
    if power:
        fig.check("upower", 1, 1, way)
    else:
        fig.check("uway", 1, 1, way, wt)
    fig.size(3, 3)
    fig.inner = (1, 1)
    return fig


def crossing(name, way0, way1):
    fig = Figure()
    fig.line("W", (0, 1), (2, 1), way0)
    fig.line("W", (1, 0), (1, 2), way1)
    fig.line("W", (5, 0), (5, 2), way0)
    fig.line("W", (4, 1), (6, 1), way1)
    for p in ((1, 1), (5, 1)):
        fig.check("cross", *p, name, way0, way1)
    return fig


def _cross3(fig, way):
    fig.line("W", (1, 0), (1, 2), way)
    fig.line("W", (0, 1), (2, 1), way)


ARM_ENDS = [(1, 0), (2, 1), (1, 2), (0, 1)]


def depot(name, carrier):
    """十字の 4 つの腕の先（末端）に建てると、4 向きが一度に出る"""
    fig = Figure()
    _cross3(fig, carrier)
    for p in ARM_ENDS:
        fig.cmd("DP", *p, name)
        fig.check("depot", *p, name)
    return fig


def stop(name, carrier, layouts, ends_only):
    """停留所。layouts は dims の 3 番目。ends_only は行き止まりの端にだけ建つ物"""
    fig = Figure()
    if ends_only or layouts == 4:
        _cross3(fig, carrier)
        spots = ARM_ENDS
    elif layouts <= 2:
        _cross3(fig, carrier)
        spots = [(1, 0), (0, 1)]
    elif layouts <= 8:
        fig.line("W", (1, 0), (5, 0), carrier)
        fig.line("W", (0, 1), (0, 5), carrier)
        spots = [(x, 0) for x in (1, 2, 3, 5)] + [(0, y) for y in (1, 2, 3, 5)]
    elif layouts <= 16:
        for y in (0, 1):
            fig.line("W", (0, y), (4, y), carrier)
        for x in (0, 1):
            fig.line("W", (x, 3), (x, 7), carrier)
        spots = [(x, y) for y in (0, 1) for x in (0, 1, 2, 4)] + [(x, y) for x in (0, 1) for y in (3, 4, 5, 7)]
    else:  # 48・80・112（斜め・坂に建つ物）。W7 の分岐でない所
        if layouts > 48:
            for s in W7_SLOPES:
                fig.slope(*s)
        for a, b in W7_SEGS:
            fig.line("W", a, b, carrier)
        spots = [p for p in W7_STOPS if layouts > 48 or p not in {(s[0], s[1]) for s in W7_SLOPES}]
    for p in spots:
        fig.cmd("ST", *p, name, -1)
        fig.check("building", *p, name)
    return fig


def extension(name, carrier, stop_name, w, h):
    """付属の建物を 4 向き。行き止まりの停留所 2 つの間の way の、北側に向き 0・1、南側に向き 2・3"""
    fig = Figure()
    m = max(w, h)
    fig.line("W", (0, m), (w + h - 1, m), carrier)
    for x in (0, w + h - 1):
        fig.cmd("ST", x, m, stop_name, -1)
    # build_station の向きは ribi で渡す（南 4・東 2・北 1・西 8 が向き 0〜3）。東西の向きは幅と奥行きが入れ替わる
    for ribi, x, y in ((4, 0, m - h), (2, w, m - w), (1, 0, m + 1), (8, w, m + 1)):
        fig.cmd("ST", x, y, name, ribi)
        fig.check("building", x, y, name)
    fig.size(w + h, 2 * m + 1)
    return fig


def harbour(name):
    """1×1 の船の停留所を 4 向き。1 マスの海を掘り、周りの直線の海岸の坂に建てる"""
    fig = Figure()
    fig.cmd("SEA", 1, 1)
    for x, y in ((1, 0), (0, 1), (2, 1), (1, 2)):
        fig.cmd("ST", x, y, name, -1)
        fig.check("building", x, y, name)
    fig.size(3, 3)
    return fig


def landmark(name, w, h, layouts):
    """名所の建物の全部の向き。2 段に寄せて並べる（間は 1 タイル）"""
    fig = Figure()
    s = max(w, h)
    cols = max(1, (layouts + 1) // 2)
    for r in range(layouts):
        x, y = (r % cols) * (s + 1), (r // cols) * (s + 1)
        fig.cmd("HS", x, y, name, r)
        fig.check("building", x, y, name)
    fig.size(cols * (s + 1) - 1, (1 if layouts <= 1 else 2) * (s + 1) - 1)
    return fig


def sign_grid(name, carrier, wt):
    """信号機: 3×3 の格子の T 字 4 と十字"""
    fig = Figure()
    grid3(fig, 0, 0, carrier)
    for p in ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)):
        fig.cmd("SG", *p, name, wt)
        fig.check("sign", *p, name)
    return fig


def sign_cross(name, carrier, wt, turnable):
    """標識: 十字の 4 本の腕。向きを持つ物（turnable）は、2 本の腕に 2 回置いて向きを変える"""
    fig = Figure()
    fig.line("W", (2, 0), (2, 4), carrier)
    fig.line("W", (0, 2), (4, 2), carrier)
    spots = [(1, 2), (2, 1), (3, 2), (2, 3)]
    for p in spots + ([(3, 2), (2, 3)] if turnable else []):
        fig.cmd("SG", *p, name, wt)
    for p in spots:
        fig.check("sign", *p, name)
    return fig


def power(name):
    """送電線: 東西の列（末端・直線・坂 4）、南北の列、3×3 の塊（十字・T 字・曲がり）。隣と勝手につながるので離す"""
    fig = Figure()
    for s in ((5, 1, EAST1), (6, 1, WEST1), (7, 1, EAST2), (8, 1, WEST2)):
        fig.slope(*s)
    segs = [((2, 1), (10, 1)), ((1, 2), (1, 10))]
    segs += [((4, i), (6, i)) for i in (4, 5, 6)] + [((i, 4), (i, 6)) for i in (4, 5, 6)]
    for a, b in segs:
        fig.line("W", a, b, name)
    for a, b in segs:
        for x, y in tiles(a, b):
            fig.check("power", x, y, name)
    return fig
