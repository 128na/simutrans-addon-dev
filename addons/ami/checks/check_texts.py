"""名前の訳（release/text/ja_ami.tab・en_ami.tab）と dat の name= を突き合わせる（#396）。

    python -X utf8 checks/check_texts.py              # 検査
    python -X utf8 checks/check_texts.py --self-test  # 壊した訳を見つけられるかの確かめ

見るもの:
    - src/・src256/ の dat の name=（分岐の追加画像の提供用 ex_donors の物を除く）の全部が ja にある
    - en のキーが ja と同じで、並びも同じ。dat に無いキー・重複が無い
    - 訳のファイルの形（本体の dataobj/translator.cc の読み方）: 先頭は § （C2 A7）で始まる # の行。後は名前と訳の行が交互。
      空行は 1 つあるとそれ以降の組が 1 行ずれるので置かない。名前と同じ訳は本体が捨てる。% は書式の指定とみなされて、
      名前に無ければその組が捨てられる
    - 同じ物の ja と en の名前で、数字が同じ（英語の one〜seven・twin は数字に直す。#1047）
    - en の訳は ASCII だけ（日本語が混ざらない）で「(AMI」を含み、ja の訳は「（AMI」を含む
    - 停留所の名前に入る建物（type=cur）の訳は「名前\\n\\n（AMI）」の形（en は「name\\n\\n(AMI)」。群のある物は 2 行目が「（AMI・農村）」「(AMI, farm)」。#1823）で、1 行目が 62 バイト以内。
      本体は停留所の名前に訳の 2 行目の手前まで（改行 2 つで止まる）を 62 バイトまで写し、超えると字の途中でも切る
      （simhalt.cc の create_name・utils/simstring.cc の make_single_line_string。#1496）。1 行目は建物どうしで同じにしない（道具の一覧で見分けられなくなる）
配る zip には release.py が release/text/ の全部を入れる。
"""
import argparse
import os
import re
import sys
import tempfile

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib・catalog
from check_lib import DONOR_DAT, dat_blocks, dat_files  # noqa: E402
import landmark_names  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
TEXTS = os.path.join(HERE, "release", "text")
SRC_DIRS = ("src", "src256")
MARKS = {"ja": "（AMI", "en": "(AMI"}
NAMED_TYPE = "cur"  # 停留所の名前に訳が写る建物の type（mon は固定の名前が使われ、訳は写らない）
NAMED_LINE2 = {"ja": "（AMI）", "en": "(AMI)"}
MAX_BYTES = 62


def dat_names(root=HERE):
    """dat の全部の name= の値。read_dats は使わない: --- を忘れた dat で前の名前が消える。値の空白を落とさず、= の前に空白のある
    行も拾わない（書き損じを訳との食い違いとして落とす）。提供用の dat は check_lib の dat_files で除く（lineup・ingame/catalog と同じ除き方。#422）"""
    names = set()
    for d in SRC_DIRS:
        for path in dat_files(os.path.join(root, d)):
            for block in dat_blocks(path):
                names.update(v for k, v in block if k.lower() == "name")
    return names


def named_names(root=HERE):
    """停留所の名前に使われる建物の name="""
    names = set()
    for d in SRC_DIRS:
        for path in dat_files(os.path.join(root, d)):
            for block in dat_blocks(path):
                kv = {k.lower(): v for k, v in block}
                if kv.get("obj") == "building" and kv.get("type", "").lower() == NAMED_TYPE:
                    names.add(kv.get("name"))
    return names


def named_line2(lang, name):
    """停留所の名前に入る建物の訳の 2 行目。群のある物（landmark_names）は呼び名つき（#1823）"""
    g = landmark_names.group(name)
    if not g:
        return NAMED_LINE2[lang]
    ja, en = landmark_names.GROUPS[g]
    return f"（AMI・{ja}）" if lang == "ja" else f"(AMI, {en})"


def named_errors(lang, pairs, named):
    """停留所の名前に入る建物の訳の形と 1 行目の長さ・重なり"""
    errors = []
    firsts = {}
    for key, value in pairs:
        if key not in named:
            continue
        line2 = named_line2(lang, key)
        tail = "\\n\\n" + line2
        first = value[:-len(tail)]
        if not value.endswith(tail) or "\\" in first or first != first.rstrip():
            errors.append(f"{lang}: 停留所の名前に入る建物の訳は「名前\\n\\n{line2}」にする: {key} → {value}")
        elif len(first.encode()) > MAX_BYTES:
            errors.append(f"{lang}: 訳の 1 行目が {MAX_BYTES} バイトを超える（停留所の名前が途中で切れる）: {key} → {first}")
        elif firsts.setdefault(first, key) != key:
            errors.append(f"{lang}: 訳の 1 行目がほかの建物と同じ: {firsts[first]}・{key} → {first}")
    return errors


def parse(lang, data):
    """訳のファイルの中身（バイト列）を [(名前, 訳)] と誤りの一覧にする"""
    errors = []
    if not data.startswith("§#".encode()):
        errors.append(f"{lang}: 先頭が「§#」（C2 A7 23）でない")
    lines = data.decode("utf8").replace("\r\n", "\n").split("\n")
    if lines[-1] == "":
        lines.pop()
    body = lines[1:]
    for n, line in enumerate(body, 2):
        if not line.strip() or line != line.strip() or line.startswith("#"):
            errors.append(f"{lang}:{n}: 空行・前後の空白・2 行目より後の # の行は置かない: {line!r}")
    if len(body) % 2:
        errors.append(f"{lang}: 名前と訳の行の数が合わない（{len(body)} 行）")
    pairs = list(zip(body[::2], body[1::2]))
    seen = set()
    for key, value in pairs:
        if key in seen:
            errors.append(f"{lang}: 名前が重複: {key}")
        seen.add(key)
        if value == key or MARKS[lang] not in value:
            errors.append(f"{lang}: 訳に「{MARKS[lang]}」が無いか、名前のまま: {key} → {value}")
        if "%" in value:
            errors.append(f"{lang}: 訳に % がある: {key} → {value}")
        if lang == "en" and not value.isascii():
            errors.append(f"{lang}: 英語の訳に ASCII でない字がある: {key} → {value}")
    return pairs, errors


EN_NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "twin": "2"}
EN_NUMBER = re.compile(r"\d+(?:\.\d+)?|\b(?:%s)\b(?!-way)" % "|".join(EN_NUMBER_WORDS), re.IGNORECASE)


def numbers(lang, value):
    """訳の中の数字（並べ替えた文字列の組）。英語の one〜seven・twin は数字に直す（single・one-way は数にしない）。印の「（AMI」「(AMI」より後ろは見ない"""
    value = value.split(MARKS[lang])[0]
    return sorted(EN_NUMBER_WORDS.get(m.lower(), m) for m in EN_NUMBER.findall(value)) if lang == "en" else sorted(re.findall(r"\d+(?:\.\d+)?", value))


def number_errors(ja_pairs, en_pairs):
    """同じ物の日本語と英語の名前で、数字が違うもの（英語だけ「2」が抜けた、など。#1047）。並びが違うときは check が別に落とす"""
    return [f"ja と en の数字が違う: {k}: ja {numbers('ja', j)} ・ en {numbers('en', e)}（{j} / {e}）"
            for (k, j), (k2, e) in zip(ja_pairs, en_pairs) if k == k2 and numbers("ja", j) != numbers("en", e)]


def check(names, files, named=frozenset()):
    """names: dat の名前の集合。files: {言語: 中身のバイト列}。named: 停留所の名前に入る建物の名前。誤りの一覧を返す"""
    errors = []
    keys = {}
    pairs_by_lang = {}
    for lang, data in files.items():
        pairs, errs = parse(lang, data)
        errors += errs
        errors += named_errors(lang, pairs, named)
        keys[lang] = [k for k, _ in pairs]
        pairs_by_lang[lang] = pairs
    if "ja" in pairs_by_lang and "en" in pairs_by_lang:
        errors += number_errors(pairs_by_lang["ja"], pairs_by_lang["en"])
    for lang, ks in keys.items():
        errors += [f"{lang}: dat にある名前の訳が無い: {n}" for n in sorted(names - set(ks))]
        errors += [f"{lang}: dat に無い名前の訳がある: {n}" for n in sorted(set(ks) - names)]
    if keys["ja"] != keys["en"]:
        errors.append("ja と en の名前の並びが違う")
    return errors


def read_files():
    files = {}
    for lang in MARKS:
        with open(os.path.join(TEXTS, f"{lang}_ami.tab"), "rb") as f:
            files[lang] = f.read()
    return files


def self_test():
    def tab(lang, *pairs):
        mark = "（AMI）" if lang == "ja" else " (AMI)"
        return ("§# x\n" + "".join(f"{k}\n{v}{mark}\n" for k, v in pairs)).encode()

    names = {"a", "b"}
    good = {"ja": tab("ja", ("a", "あ"), ("b", "い")), "en": tab("en", ("a", "A"), ("b", "B"))}
    bad = {
        "訳の抜け": {**good, "ja": tab("ja", ("a", "あ"))},
        # ja と en が同じように欠けると並びの比べでは出ないので、dat との比べだけで見つける
        "両方の訳の抜け": {"ja": tab("ja", ("a", "あ")), "en": tab("en", ("a", "A"))},
        "両方に dat に無い名前": {"ja": tab("ja", ("a", "あ"), ("b", "い"), ("c", "う")), "en": tab("en", ("a", "A"), ("b", "B"), ("c", "C"))},
        "dat に無い名前": {**good, "en": tab("en", ("a", "A"), ("b", "B"), ("c", "C"))},
        "並びの違い": {**good, "en": tab("en", ("b", "B"), ("a", "A"))},
        "重複": {**good, "en": tab("en", ("a", "A"), ("a", "A"), ("b", "B"))},
        "空行": {**good, "en": good["en"].replace(b"A (AMI)\n", b"A (AMI)\n\n")},
        "印が無い": {**good, "en": good["en"].replace("§".encode(), b"")},
        "日本語が混ざる": {**good, "en": tab("en", ("a", "あ"), ("b", "B"))},
        "%": {**good, "en": tab("en", ("a", "50%"), ("b", "B"))},
        "英語だけ数字が抜ける": {"ja": tab("ja", ("a", "ラウンドアバウト 2"), ("b", "い")), "en": tab("en", ("a", "Roundabout"), ("b", "B"))},
        "数字が違う": {"ja": tab("ja", ("a", "7 マス"), ("b", "い")), "en": tab("en", ("a", "6 tiles"), ("b", "B"))},
    }
    same = {"ja": tab("ja", ("a", "出入口 1 車線ずつ・2 車線"), ("b", "一方通行・単線")),
            "en": tab("en", ("a", "one lane each way, 2 lanes"), ("b", "One-way, single track"))}
    errors = [f"正しい訳で誤り: {e}" for e in check(names, good)]
    errors += [f"数字が合う訳で誤り（one→1・single・one-way を数えない）: {e}" for e in check(names, same)]
    errors += [f"見逃した: {label}" for label, files in bad.items() if not check(names, files)]

    def named_tab(lang, value):
        other = {"ja": "い（AMI）", "en": "B (AMI)"}[lang]
        return f"§# x\na\n{value}\nb\n{other}\n".encode()

    def named_check(ja, en):
        return check(names, {"ja": named_tab("ja", ja), "en": named_tab("en", en)}, named={"a"})

    ok = ("あ" * 20 + "\\n\\n（AMI）", "a" * 62 + "\\n\\n(AMI)")
    errors += [f"正しい建物の訳で誤り: {e}" for e in named_check(*ok)]
    for label, ja, en in (("（AMI）が 1 行目", "あ（AMI）", ok[1]), ("改行が 1 つ", "あ\\n（AMI）", ok[1]),
                          ("ja の 1 行目が長い", "あ" * 21 + "\\n\\n（AMI）", ok[1]), ("en の 1 行目が長い", ok[0], "a" * 63 + "\\n\\n(AMI)"),
                          ("1 行目に改行", "あ\\nい\\n\\n（AMI）", ok[1]), ("1 行目の末尾に空白", "あ \\n\\n（AMI）", ok[1])):
        if not named_check(ja, en):
            errors.append(f"見逃した: {label}")
    for lang, mark in (("ja", "（AMI）"), ("en", "(AMI)")):
        twice = [(k, "x\\n\\n" + mark) for k in ("a", "b")]
        if not named_errors(lang, twice, {"a", "b"}):
            errors.append(f"見逃した: {lang} の 1 行目が同じ建物")
    with tempfile.TemporaryDirectory() as d:  # --- を忘れた dat でも、前の物の名前が消えない
        os.mkdir(os.path.join(d, "src"))
        with open(os.path.join(d, "src", "t.dat"), "w", encoding="utf8") as f:
            f.write("obj=way\nname=a\nobj=way\nname=b\n")
        with open(os.path.join(d, "src", DONOR_DAT), "w", encoding="utf8") as f:  # 提供用の dat の名前は訳を求めない
            f.write("obj=way\nname=a__ex_donor\n")
        with open(os.path.join(d, "src", "u.dat"), "w", encoding="utf8") as f:
            f.write("obj=building\nname=c\ntype=cur\n---\nobj=building\nname=d\ntype=stop\n")
        if named_names(d) != {"c"}:
            errors.append(f"停留所の名前に入る建物が拾えない: {sorted(named_names(d))}")
        os.remove(os.path.join(d, "src", "u.dat"))
        if dat_names(d) != names:
            errors.append(f"--- の無い dat の名前が欠ける・提供用の dat を除けない: {sorted(dat_names(d))}")
    if errors:
        sys.exit("[check_texts] self-test 失敗: " + " / ".join(errors))
    print(f"[check_texts] self-test ok（見つける {len(bad) + 8}）")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test:
        self_test()
        return
    names = dat_names()
    if not names:
        sys.exit("[check_texts] dat の名前が 1 つも読めない")
    named = named_names()
    if not named:
        sys.exit("[check_texts] 名所の建物の dat が 1 つも読めない")
    errors = check(names, read_files(), named)
    if errors:
        sys.exit("[check_texts] 失敗:\n  " + "\n  ".join(errors))
    print(f"[check_texts] ok（dat の名前 {len(names)}、ja・en の訳がそろっている）")


if __name__ == "__main__":
    main()
