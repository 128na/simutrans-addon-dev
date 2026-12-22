"""前の版で保存した地図を新しい版で開いた結果を確かめる（#1107。save_compare.sh が呼ぶ）。

    python -X utf8 ingame/save_compare.py <前の数> <後の数> <敷いた物> <前の pak の中身> <新の pak の中身> <開き直したログ>

数は count_lib.sh の count_objects の出力（"<種類>:<名前>=<数>;" の並び。種類は本体の obj_t の番号）。
敷いた物は beta_check.sh の「obj 名前」の行、pak の中身は `makeobj list` の出力、ログは -debug 3 の simu.log。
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


def compare(before, after):
    """物の名前ごとの数。(失敗か, 出力の行) を返す"""
    a, b = parse(before), parse(after)
    ami = sum(n for k, n in a.items() if ":ami_" in k)
    lines = [f"種類 {len(a)} → {len(b)}、個数 {sum(a.values())} → {sum(b.values())}（前の AMI の物 {ami} 個）"]
    if not ami:
        return True, lines + ["前に AMI の物が無い（敷けていないか、数え方が壊れている）"]
    differ = False
    for key in sorted(set(a) | set(b)):
        if a[key] != b[key]:
            differ = True
            kind, _, name = key.partition(":")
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


def check_paks(old, new):
    """前の pak にある物が新しい pak にもあるか。(失敗か, 出力の行)"""
    a, b = pak_objects(old), pak_objects(new)
    if not a or not b:
        return True, ["pak の中身の一覧が読めない（makeobj list の出力に物の行が無い）"]
    lines = [f"新しい版の pak に無い: {obj} {name}" for obj, name in sorted(a - b)]
    return bool(lines), lines


def check_items(items, before):
    """敷いた物（踏切を除く。名前が script から読めない）が全部数に入っているか。(失敗か, 出力の行)"""
    counted = {k.partition(":")[2] for k in parse(before)}
    rows = [line.split(None, 1) for line in items.splitlines() if line.strip()]
    if not rows:
        return True, ["敷いた物の一覧が空"]
    lines = [f"敷いたのに数に入っていない: {obj} {name}" for obj, name in rows
             if obj != "crossing" and name not in counted]
    return bool(lines), lines


def check_log(log):
    """開き直したログの AMI の物の警告・エラー。(失敗か, 出力の行)"""
    if "obj_reader_t::read_file" not in log:
        return True, ["開き直したログに pak の読み込みの行が無い"]
    bad = sorted({line.strip() for line in log.splitlines()
                  if re.search("warning|error", line, re.I) and "ami_" in line})
    return bool(bad), [f"読み込みの警告: {line}" for line in bad]


def main(argv):
    if len(argv) != 6:
        sys.exit("使い方: save_compare.py <前の数> <後の数> <敷いた物> <前の pak の中身> <新の pak の中身> <ログ>")
    texts = []
    for path in argv:
        with open(path, encoding="utf-8", errors="replace") as f:
            texts.append(f.read())
    before, after, items, old, new, log = texts
    failed = False
    for bad, lines in (compare(before, after), check_paks(old, new), check_items(items, before), check_log(log)):
        failed |= bad
        for line in lines:
            print(f"[save_compare] {line}")
    print(f"[save_compare] {'違いがある' if failed else 'ok（一致した）'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
