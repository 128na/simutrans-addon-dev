"""公開していない版の変更の行（changes/）を、敷き方の頁の「変更履歴」にまとめる（#1406。アドオンのディレクトリで流す）。

    python -X utf8 pack/changelog.py --version v1.14 [--date 2026-01-31]   # まとめる
    python -X utf8 pack/changelog.py --version v1.14 --check               # まとめ忘れの検査（版のタグの CI）
    python -X utf8 pack/changelog.py --version v1.14 --draft               # 公開の説明の素を出す（#2157）
    python -X utf8 pack/changelog.py --version v1.14 --missing <下書き>... # 下書きに載っていない行を挙げる

遊ぶ人に見える変更を入れる PR は、player-guide.md を直に書き換えず、changes/<入れる版>-<issue の番号>.md を足す（例 changes/v1.15-1414.md）。
中身は「変更履歴」の版の下に並ぶ行だけで、1 件を「- 」で始め、続きや内訳は字下げする。敷き方の頁の見出しへのリンクは
(../docs/player-guide.md#見出し) と書く（md のリンクの検査が通る。まとめるときに (#見出し) へ直す）。入れる版を変えるときは、名前を変える。

まとめると、その版の行を版の節（無ければ作る）に足して、使ったファイルを消す。ほかの版のファイルは残す。
節の日付は --date。無ければ、新しい節と「未公開」の節は今日にする。
--check は、指定の版かそれより前の版のファイルが残っていれば失敗する（次の版の分は通す）。名前や中身の形が違うファイルは、どちらでも失敗する。

--draft と --missing は、行を「行の名前」（ファイル名から .md を除き、ファイルの中で何件目かを足した物。例 v1.15-1414.2）で扱う。
--draft は、行を見出しに分けて、行の名前をコメントに付けた素を出す。分け方は言葉からの当て推量なので、人が直す。
--missing は、渡したファイルのどこにも行の名前が無い行を挙げて失敗する。中身が載っているかは見ない。
"""
import argparse
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
CHANGES = os.path.join(HERE, "changes")
GUIDE = os.path.join(HERE, "docs", "player-guide.md")
VERSION = r"v\d+(?:\.\d+)+"
NAME = re.compile(rf"^({VERSION})-[0-9a-z-]+\.md$")
SECTION = re.compile(rf"^- ({VERSION})（")
HEADING = "## 変更履歴"
GUIDE_URL = "https://github.com/128na/simutrans-addon-dev/blob/ami-{}/addons/ami/docs/player-guide.md#"
ORDER = ("増えた物", "見た目が変わる所", "直し", "手引きだけ")  # --draft の見出しを出す順
# 行の分け方。上から順に当て、どれにも当たらない行は「直し」
KINDS = (
    ("手引きだけ", r"敷き方の頁に[^。]*(足し|書い)|注意を足し|説明書の"),
    ("増えた物", r"を(?: ?\d+ ?つ)?足し(た|、)"),
    ("見た目が変わる所", r"雪|絵を|新しい絵|青い点|敷き直さなくても"),
    ("直し", r""),
)


def key(version):
    return tuple(int(n) for n in version[1:].split("."))


def fragments(changes):
    """changes の中のファイルを [(版, パス, 行の並び)] で返す。名前や中身の形が違えば止まる"""
    found, errors = [], []
    for name in sorted(os.listdir(changes)) if os.path.isdir(changes) else []:
        path = os.path.join(changes, name)
        m = NAME.match(name)
        if not m:
            errors.append(f"{name}: 名前は <版>-<issue の番号>.md（例 v1.15-1414.md）")
            continue
        with open(path, encoding="utf-8-sig") as f:
            lines = [line.rstrip() for line in f.read().split("\n") if line.strip()]
        if not lines or not lines[0].startswith("- ") or any(not line.startswith(("- ", " ")) for line in lines):
            errors.append(f"{name}: 中身は「- 」で始まる行と、字下げした続きの行だけ")
            continue
        found.append((m[1], path, lines))
    if errors:
        sys.exit("[changelog] 形の違うファイルがある:\n" + "\n".join(f"  {e}" for e in errors))
    return found


def entries(found, version):
    """version の行を [(行の名前, [1 行目, 続きの行...])] で返す。ファイルが無ければ止まる"""
    result = []
    for v, path, lines in found:
        if v != version:
            continue
        stem = os.path.splitext(os.path.basename(path))[0]
        items = []
        for line in lines:
            if line.startswith("- "):
                items.append([line])
            else:
                items[-1].append(line)
        result += [(f"{stem}.{n}", item) for n, item in enumerate(items, 1)]
    if not result:
        sys.exit(f"[changelog] {version} のファイルが無い")
    return result


def draft(items, version):
    """公開の説明の素。見出しに分け、増えた物は表にする。行の名前は、貼った先で見えないコメントに入れる"""
    groups = {kind: [] for kind in ORDER}
    for name, lines in items:
        text = "\n".join([lines[0][2:]] + lines[1:])
        kind = next(kind for kind, pattern in KINDS if re.search(pattern, text))
        text = text.replace("](../docs/player-guide.md#", "](" + GUIDE_URL.format(version))
        text = re.sub(r"（#\d+(?:・#\d+)*）|。#\d+(?:・#\d+)*(?=）)", "", text)
        groups[kind].append((name, text))
    out = []
    for kind, rows in groups.items():
        if not rows:
            continue
        out += [f"## {kind}", ""]
        if kind == "増えた物":
            out += ["| 物 | 置き場所 |", "|---|---|"]
            out += ["| {} <!-- {} --> |  |".format(re.sub(r"\n\s*(?:- )?", " ", text).replace("|", "\\|"), name) for name, text in rows]
        else:
            for name, text in rows:
                first, *rest = text.split("\n")
                out += [f"- {first} <!-- {name} -->"] + rest
        out.append("")
    return "\n".join(out)


def missing(items, texts):
    """items のうち、texts のどれにも行の名前が無いもの"""
    seen = set()
    for text in texts:
        seen.update(re.findall(rf"{VERSION}-[0-9a-z-]+\.\d+", text))
    return [(name, lines) for name, lines in items if name not in seen]


def insert(text, version, items, date):
    """「変更履歴」の version の節に items を足した本文を返す。節が無ければ、古い版の節の前に作る"""
    lines = text.split("\n")
    if HEADING not in lines:
        sys.exit(f"[changelog] 敷き方の頁に「{HEADING}」が無い")
    start = lines.index(HEADING) + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    sections = [(i, m[1]) for i in range(start, end) if (m := SECTION.match(lines[i]))]
    body = ["  " + item.replace("](../docs/player-guide.md#", "](#") for item in items]
    at = next((i for i, v in sections if v == version), None)
    if at is None:
        at = next((i for i, v in sections if key(v) < key(version)), end)
        body.insert(0, f"- {version}（{date or datetime.date.today().isoformat()}）")
    else:
        if date or lines[at].endswith("（未公開）"):
            lines[at] = f"- {version}（{date or datetime.date.today().isoformat()}）"
        at += 1
        while at < end and lines[at].startswith(" "):
            at += 1
    lines[at:at] = body
    return "\n".join(lines)


def main(argv=None, changes=CHANGES, guide=GUIDE):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--version", required=True, help="版の名前（v1.14 の形）")
    ap.add_argument("--date", help="版の節の日付（公開する日）。無ければ新しい節は今日")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="まとめ忘れが無いかだけを確かめる")
    mode.add_argument("--draft", action="store_true", help="公開の説明の素を出す")
    mode.add_argument("--missing", nargs="+", metavar="ファイル", help="行の名前がどのファイルにも無い行を挙げる")
    a = ap.parse_args(argv)
    if not re.fullmatch(VERSION, a.version):
        sys.exit(f"[changelog] 版の名前は v1.14 の形: {a.version}")
    found = fragments(changes)
    if a.check:
        left = [os.path.basename(path) for v, path, _ in found if key(v) <= key(a.version)]
        if left:
            sys.exit(f"[changelog] {a.version} までの変更の行がまとめられていない: {', '.join(left)}\n"
                     f"  python -X utf8 pack/changelog.py --version <版> でまとめ、コミットしてからタグを付け直す（公開済みの版のファイルは、まとめずに次の版の名前に変える）")
        print(f"[changelog] {a.version} までのまとめ忘れは無い")
        return
    if a.draft:
        print(draft(entries(found, a.version), a.version))
        return
    if a.missing:
        texts = []
        for path in a.missing:
            with open(path, encoding="utf-8-sig") as f:
                texts.append(f.read())
        items = entries(found, a.version)
        left = missing(items, texts)
        if left:
            sys.exit(f"[changelog] {a.version} の {len(items)} 行のうち {len(left)} 行が載っていない:\n"
                     + "\n".join(f"  {name} {lines[0][2:]}" for name, lines in left))
        print(f"[changelog] {a.version} の {len(items)} 行は全部載っている")
        return
    used = [(path, lines) for v, path, lines in found if v == a.version]
    if not used:
        sys.exit(f"[changelog] {a.version} のファイルが {changes} に無い")
    with open(guide, encoding="utf-8", newline="") as f:
        text = f.read()
    text = insert(text, a.version, [line for _, lines in used for line in lines], a.date)
    with open(guide, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    for path, _ in used:
        os.remove(path)
    print(f"[changelog] {a.version}: {', '.join(os.path.basename(p) for p, _ in used)} を {guide} にまとめて消した")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
