"""前の版で保存した地図を新しい版で開いた結果を確かめる（#1107。save_compare.sh が呼ぶ）。

    python -X utf8 ingame/save_compare.py <前の数> <後の数> <敷いた物> <前の pak の中身> <新の pak の中身> <開き直したログ>
        [--compat <新の版の compat.tab>] [--removed <checks/released_names.tsv>]

--compat を渡すと、開き直すときに読ませた読み替え（1 組は古い名前・新しい名前の 2 行）を、前の数と pak の中身にも当てる。
--removed を渡すと、一覧の「替わる物」が「無し」の名前（作り替えで消える物。#1856 の本堂など）は、無くなっても失敗にせず名前を出す。
一部だけ減るのは失敗のまま。

数は count_lib.sh の count_objects の出力（"<種類>:<名前>=<数>;" の並び。種類は本体の obj_t の番号。
車両は種類が "vehicle"、送電線の電線は名前の所が "powerline@x,y,z"）。
敷いた物は beta_check.sh の「obj 名前 waytype」の行、pak の中身は `makeobj list` の出力、ログは -debug 3 の simu.log。
全部通れば 0、どれかが外れたら理由を出して 1。
"""
import collections
import re
import sys

LIST_ROW = re.compile(r"^(\S+)\s+(.+?)\s+\d+\s+\d+\s*$")


def parse(text):
    counts = collections.Counter()
    for item in text.replace("\r", "").replace("\n", "").split(";"):
        if "=" in item:
            key, value = item.rsplit("=", 1)
            counts[key] += int(value)
    return counts


def read_compat(text):
    """compat.tab（1 組は 2 行。古い名前、新しい名前）→ {古い名前: 新しい名前}"""
    rows = [row for row in text.replace("\r", "").split("\n") if row and not row.startswith("#")]
    return dict(zip(rows[0::2], rows[1::2]))


def read_removed(text):
    """released_names.tsv → 「替わる物」が「無し」の {(obj, 名前)}"""
    rows = (line.split("\t") for line in text.splitlines() if not line.startswith("#"))
    return {(r[0], r[1]) for r in rows if len(r) > 5 and r[5] == "無し"}


def renamed(counts, compat):
    """数のキー「種類:名前」の名前を読み替えて足し直す"""
    out = collections.Counter()
    for key, n in counts.items():
        kind, sep, name = key.partition(":")
        out[kind + sep + compat.get(name, name)] += n
    return out


def compare(before, after, compat=(), removed=()):
    """物の名前ごとの数。(失敗か, 出力の行) を返す"""
    a, b = parse(before), parse(after)
    a = renamed(a, dict(compat))
    gone = {name for _, name in removed}
    ami = sum(n for k, n in a.items() if ":ami_" in k)
    lines = [f"種類 {len(a)} → {len(b)}、個数 {sum(a.values())} → {sum(b.values())}（前の AMI の物 {ami} 個）"]
    if not ami:
        return True, lines + ["前に AMI の物が無い（敷けていないか、数え方が壊れている）"]
    differ = False
    for key in sorted(set(a) | set(b)):
        if a[key] != b[key]:
            kind, _, name = key.partition(":")
            if name in gone and not b[key]:
                lines.append(f"作り替えで消える物: {name}（種類 {kind}、{a[key]} → 0）")
                continue
            differ = True
            what = "無くなった" if not b[key] else "減った" if b[key] < a[key] else "増えた"
            lines.append(f"{what}: {name}（種類 {kind}、{a[key]} → {b[key]}）")
    return differ, lines


def pak_objects(text):
    """`makeobj list` の出力（何本分つないでもよい）→ {(obj, 名前)}"""
    objects = set()
    for line in text.splitlines():
        m = LIST_ROW.match(line)
        if m:
            objects.add((m.group(1), m.group(2)))
    return objects


def check_paks(old, new, compat=(), removed=()):
    """前の pak にある物が新しい pak にも（読み替えた名前で）あるか。(失敗か, 出力の行)"""
    a, b = pak_objects(old), pak_objects(new)
    if not a or not b:
        return True, ["pak の中身の一覧が読めない（makeobj list の出力に物の行が無い）"]
    compat, removed = dict(compat), set(removed)
    missing = sorted((obj, name) for obj, name in a - b if (obj, compat.get(name, name)) not in b)
    lines = [f"新しい版の pak に無い: {obj} {name}" for obj, name in missing if (obj, name) not in removed]
    failed = bool(lines)
    lines += [f"作り替えで消える物（pak）: {obj} {name}" for obj, name in missing if (obj, name) in removed]
    return failed, lines


def check_items(items, before):
    """敷いた物（踏切と地面の置物を除く。名前が script から読めない）が全部数に入っているか。(失敗か, 出力の行)

    送電線（waytype が power の way）も名前が読めず、電線のある升を位置で数える。位置ごとの増減は compare が見て、
    名前の違いは check_paks と check_log（"Unknown powerline ... replaced by"）が見るので、ここは升の数が送電線の数以上かだけを見る。
    """
    counted = {k.partition(":")[2] for k in parse(before)}
    rows = [line.split() for line in items.splitlines() if line.strip()]
    if not rows:
        return True, ["敷いた物の一覧が空"]
    power = [r[1] for r in rows if r[0] == "way" and r[2:] == ["power"]]
    lines = [f"敷いたのに数に入っていない: {r[0]} {r[1]}" for r in rows
             if r[0] not in ("crossing", "ground_obj") and r[1] not in power and r[1] not in counted]
    wires = sum(1 for k in counted if k.startswith("powerline@"))
    if wires < len(power):
        lines.append(f"敷いたのに数に入っていない: 送電線 {len(power)} 本（{'・'.join(power)}）に対して、電線の升が {wires}")
    return bool(lines), lines


def expected_warning(line, compat, removed):
    """読み替えた way の置き換えと、作り替えで消える物の警告か"""
    m = re.search(r"Unknown \w+ '([^']+)' replaced by '([^']+)'", line)
    if m:
        return compat.get(m.group(1)) == m.group(2)
    m = re.search(r"description (\S+) for building .*not found \(will be removed\)", line)
    return bool(m) and m.group(1) in {name for obj, name in removed if obj == "building"}


def check_log(log, compat=(), removed=()):
    """開き直したログの AMI の物の警告・エラー。(失敗か, 出力の行)"""
    if "obj_reader_t::read_file" not in log:
        return True, ["開き直したログに pak の読み込みの行が無い"]
    bad = sorted({line.strip() for line in log.splitlines()
                  if re.search("warning|error", line, re.I) and "ami_" in line
                  and not expected_warning(line, dict(compat), removed)})
    return bool(bad), [f"読み込みの警告: {line}" for line in bad]


def main(argv):
    options = {}
    while len(argv) >= 2 and argv[-2] in ("--compat", "--removed"):
        options[argv[-2]] = argv[-1]
        argv = argv[:-2]
    if len(argv) != 6:
        sys.exit("使い方: save_compare.py <前の数> <後の数> <敷いた物> <前の pak の中身> <新の pak の中身> <ログ> [--compat <tab>] [--removed <tsv>]")
    texts = []
    for path in argv:
        with open(path, encoding="utf-8", errors="replace") as f:
            texts.append(f.read())
    before, after, items, old, new, log = texts
    compat, removed = {}, set()
    for flag, path in options.items():
        with open(path, encoding="utf-8") as f:
            if flag == "--compat":
                compat = read_compat(f.read())
            else:
                removed = read_removed(f.read())
    removed -= pak_objects(new)  # 同じ名前を後の版でまた使ったら、消える物として扱わない
    failed = False
    for bad, lines in (compare(before, after, compat, removed), check_paks(old, new, compat, removed),
                       check_items(items, before), check_log(log, compat, removed)):
        failed |= bad
        for line in lines:
            print(f"[save_compare] {line}")
    print(f"[save_compare] {'違いがある' if failed else 'ok（一致した）'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
