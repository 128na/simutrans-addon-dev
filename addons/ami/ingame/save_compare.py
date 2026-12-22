"""保存の前と開き直した後の物の数を比べる（#1107。save_compare.sh が呼ぶ）。

    python -X utf8 ingame/save_compare.py <前> <後>

入力は count_lib.sh の count_objects の出力（"<種類>:<名前>=<数>;" の並び）。種類は本体の obj_t の番号。
全部の数が同じなら 0、違えば違う物の名前と数を出して 1。前に AMI の物が 1 つも無いときも 1（空の比べを通さない）。
"""
import collections
import sys


def parse(text):
    counts = collections.Counter()
    for item in text.replace("\r", "").replace("\n", "").split(";"):
        if "=" in item:
            key, value = item.rsplit("=", 1)
            counts[key] += int(value)
    return counts


def compare(before, after):
    """(失敗か, 出力の行) を返す"""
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


def main(argv):
    if len(argv) != 2:
        sys.exit("使い方: save_compare.py <前> <後>")
    texts = []
    for path in argv:
        with open(path, encoding="utf-8", errors="replace") as f:
            texts.append(f.read())
    failed, lines = compare(*texts)
    for line in lines:
        print(f"[save_compare] {line}")
    print(f"[save_compare] {'違いがある' if failed else 'ok（一致した）'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
