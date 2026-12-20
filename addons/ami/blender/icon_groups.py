"""icons.py の全部の描画を並べるときの、シートの組分け（#960。Blender を使わない。tools/ci/test_icon_groups.py が試す）"""


def split_sheets(items):
    """items は {物: (書くシート, アイコンの絵のシート・カーソルの絵のシートを含む全部)}。書くシートと、その物が読むシートのうち
    どれかの物が書くシートをつないで、つながった組に分ける → [(シートの組, 物の名前の組)]（大きい順）。
    どの組も、ほかの組が書くシートを読まない"""
    written = set().union(*(set(w) for w, _ in items.values())) if items else set()
    parent = {s: s for s in written}

    def find(s):
        while parent[s] != s:
            parent[s] = parent[parent[s]]
            s = parent[s]
        return s

    for w, need in items.values():
        linked = sorted(set(w) | (need & written))
        for s in linked[1:]:
            parent[find(s)] = find(linked[0])
    groups = {}
    for name, (w, _) in items.items():
        sheets, names = groups.setdefault(find(w[0]), (set(), set()))
        sheets.update(w)
        names.add(name)
    return sorted(groups.values(), key=lambda g: (-len(g[0]), min(g[0])))


def pack_groups(groups, count):
    """組を count 個までのまとまりにする（シートの数がなるべく等しくなるように、大きい組から空いているまとまりへ）"""
    bins = [(set(), set()) for _ in range(min(count, len(groups)))]
    for sheets, names in groups:
        b = min(bins, key=lambda x: len(x[0]))
        b[0].update(sheets)
        b[1].update(names)
    return bins
