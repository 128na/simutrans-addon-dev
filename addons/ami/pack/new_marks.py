"""公開済みの版に無い物を「v<番号> から」の断りなしで書いている所の一覧を出す（#1845。版のタグを付ける前に人が見る）。

    python -X utf8 pack/new_marks.py --since v<公開済みの最後の版>

敷き方の頁と「直さない見た目と制限」は main が読まれ、公開済みの版の利用者も開くので、まだ公開していない版の物には断りを足す
（README の「版の変更の行」。#1579）。zip に入る readme はその版の物なので見ない。変更履歴の節も、版ごとの節なので見ない。

- 新しい物: 今の dat の名前のうち、checks/released_names.tsv に無いか、最初の版が --since より後の物（--update --next の前後どちらでも同じ。改名した物は除く）
- 探す語: その物の日本語の名前と、「（」の前の部分（同じ語で始まる物が全部新しいときだけ）。古い物の長い名前の中の一部は数えない
- 断りがあるとみなす所: 同じ行か、その節（上の節を含む）の最初の文に、--since より後の「v<番号> から」がある

出るのは候補で、合否ではない（終了コードは 0）。次の抜けは出ないので、人が読む:
- 古い物と同じ名前の新しい物と、名前の出ない変化（置き方が変わったなど）
- 訳の名前を略した書き方（「中央棟」「搭乗棟の直線」など）
- 同じ行か、節・上の節の最初の文に別の断りがある所（どの物の断りかは見分けない）
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(AMI, "checks"), os.path.join(AMI, "blender")]
import check_released_names  # noqa: E402
import landmark_names  # noqa: E402
import lineup  # noqa: E402

DOCS = ("docs/player-guide.md", "docs/v1-known-limitations.md")
SKIP_SECTION = "変更履歴"
MARK = re.compile(r"v(\d+(?:\.\d+)*) ?\**から")


def version(text):
    """'v1.20'・'ami-v1.20' → (1, 20)。ami-beta.N はどの v よりも前の ()"""
    m = re.fullmatch(r"(?:ami-)?v(\d+(?:\.\d+)*)", text)
    return tuple(int(x) for x in m[1].split(".")) if m else ()


def new_names(current, rows, since, compat):
    """current は {(obj, 名前)}、rows は一覧の行、compat は {古い名前: 新しい名前} → since の版に無い物の dat の名前。
    since の版にあった物の改名（compat か一覧の替わる物）は、新しい物に数えない"""
    first = {(r[0], r[1]): version(r[2]) for r in rows}
    renamed = {(r[0], r[5] or compat.get(r[1], "")) for r in rows if version(r[2]) <= since}
    return {key[1] for key in current if (key not in first or first[key] > since) and key not in renamed}


def terms(ja, new):
    """ja は {dat の名前: 日本語の名前}。(全部の語, そのうち新しい物だけを指す語)"""
    users = {}
    for key, name in ja.items():
        for term in {name, name.split("（")[0].strip()}:
            if term:
                users.setdefault(term, set()).add(key)
    found = {t for t, keys in users.items() if keys <= new}
    old = set(users) - found
    names = set(ja.values())
    # 「（」の前の部分が古い語の中にも出るなら、総称（「送電線」など）とみなして探さない
    return set(users), {t for t in found if t in names or not any(t in o for o in old)}


def marked(line, since):
    return any(tuple(int(x) for x in v.split(".")) > since for v in MARK.findall(line))


def unmarked(text, all_terms, new_terms, since):
    """md の中身 → [(行番号, 節の見出し, [新しい語])]"""
    pattern = re.compile("|".join(map(re.escape, sorted(all_terms, key=lambda t: (-len(t), t)))))
    lines = text.split("\n")
    # 見出しごとの節: (行, 深さ, 見出し, 最初の文に断りがあるか)
    heads = {}
    for i, line in enumerate(lines):
        m = re.match(r"(#+) +(.*)", line)
        if not m:
            continue
        intro = next((x for x in lines[i + 1:] if x.strip() and not x.lstrip().startswith(("!", "|"))), "")
        # 段落の 2 文目より後と、見出し・箇条書きの断りは、節の全体には効かせない
        first = "" if re.match(r"\s*(#|[-*] |\d+\. )", intro) else intro.split("。")[0]
        heads[i] = (len(m[1]), m[2].strip(), marked(first, since))
    out, stack = [], []
    for i, line in enumerate(lines):
        if i in heads:
            depth = heads[i][0]
            stack = [h for h in stack if h[0] < depth] + [heads[i]]
        if any(h[1] == SKIP_SECTION for h in stack) or line.lstrip().startswith("!["):
            continue
        if marked(line, since) or any(h[2] for h in stack):
            continue
        visible = re.sub(r"\]\([^)]*\)", "]", line)  # リンク先は読む人に見えない
        hit = sorted({t for t in pattern.findall(visible) if t in new_terms})
        if hit:
            out.append((i + 1, stack[-1][1] if stack else "（先頭）", hit))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", required=True, help="公開済みの最後の版（例 v1.20）")
    since = version(ap.parse_args(argv).since)
    if not since:
        ap.error("--since は v1.20 の形で渡す")
    with open(check_released_names.LIST, encoding="utf-8") as f:
        rows = check_released_names.read_list(f.read())
    ja = lineup.ja_names()
    new = new_names(set(check_released_names.current_names()), rows, since, landmark_names.compat_pairs())
    all_terms, new_terms = terms(ja, new)
    total = 0
    for doc in DOCS:
        with open(os.path.join(AMI, doc), encoding="utf-8") as f:
            found = unmarked(f.read(), all_terms, new_terms, since)
        total += len(found)
        section = None
        for number, head, hit in found:
            if head != section:
                section = head
                print(f"{doc} 「{head}」")
            print(f"  {number}: {'、'.join(hit)}")
    print(f"新しい物 {len(new)} 個。断りの無い行 {total} 行")


if __name__ == "__main__":
    main()
