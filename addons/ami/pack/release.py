"""AMI の配る zip を作る（アドオンのディレクトリで。先に `python -X utf8 pack/build.py` で dist/ を作っておく）。

    python -X utf8 pack/release.py --version beta.<n> --paks <build.py の KINDS の種類別の pak 全部（ami_rail_old 以外）>
    旧描画位置は別の zip: --version beta.<n>-old --paks ami_rail_old --readme release/readme_old.txt --no-thumbnail
    KINDS の pak（build.py の UNRELEASED を除く）が --paks に無いと止まる（並べ忘れ。#422）。わざと減らすときは --omit <pak>... で指定する。
    release/readme.txt の「主な中身」の pak の行が KINDS と合わないときも止まる（--check・check.sh も）。256 の zip は pak の一部だけなので見ない

zip（work/release/ami-<版>.zip）の中身:
    pak128/<pak>.pak   --paks で選んだ dist/ の pak（名前は拡張子なし）。ゲームの addons/ に展開すると addons/pak128/ に入る
    ami_readme.txt     release/readme.txt の {version} を版の名前に置き換えたもの（遊ぶ人向けの簡潔な説明・導入方法・注意点。#137）
    ami_license.txt    release/license.txt（CC BY 4.0 と帰属）
    ami_lineup.txt     --paks で選んだ pak に入る物の一覧。src/ の dat から lineup.py が作る（#138）
    thumbnail.png      docs/thumbnail/thumbnail.png があれば入れる（#96）
    guide/*.png        置き方の画像（release/guide/。撮り直しは ingame/guide.sh。#544）。旧描画位置だけの zip には入れない。
                       readme.txt に書いた guide/ の名前とファイルが合わないと止まる（--check・check.sh も）
    pak128/tool/ami_place_*/・ami_open_windows/tool.nut・description.tab  スクリプトツール（景観を 1 クリックで置く物と、窓を開く物。script_tools/。#803）。旧描画位置だけの zip には入れない。
                       ゲームの addons/pak128/tool/ に入り、ゲームの「特殊ツール → スクリプトツールを読み込む」で選ぶ。release.py が script_tools/build_tools.py を呼んで作る
    pak128/text/ja_ami.tab・en_ami.tab  release/text/ の日本語・英語の名前（#122・#396。check_texts.py が dat の名前と突き合わせる）。
                       ゲームの addons/pak128/text/ に入り、本体はファイル名の先頭 2 文字で言語を決める（dataobj/translator.cc）。
                       読んでいない pak の物の訳は使われないだけ
pak の名前が dist/ に無いとき、--paks に ami（全部入り）と種類別を混ぜたとき（同じ物を二重に読む）は止まる。
展開した中身を ingame/beta_check.sh の PAKS に渡すと、配る形のままゲームで確かめられる（--extract で work/release/ami-<版>/ にも展開する）。

環境変数 SHEET_PAK_SIZE=256 を付けると、dist256/（build.py が作る 256 の pak）から、pak だけを入れた zip（work/release/ami-256-<版>.zip）を作る（#266）。
pak は zip の直下に置く。readme・許諾・一覧・訳・サムネイルは入れない。
--readme・--no-thumbnail は無視する。pak128 の zip とは名前が違うので混ざらない。

配る前の照合（#1193）: 作ったときと同じ引数に --verify を付けると、zip を作らず、できた zip の中の全部のファイルを、dist/ の pak・元のファイル・
作り直した readme などと 1 バイトずつ照らす（足りない・余分・中身違い・壊れた zip は 1 で終わる）。--prev <前の版の zip> を足すと、足した・無くなった・
変わったファイルの名前も出す。確かめた zip の SHA-256（出力の最後の行）は、最後に組み直した後の物を使う。

    python -X utf8 pack/release.py --version <版> --paks <pak>... --verify [<zip>] [--prev <前の版の zip>]

readme の元に固定の版名（v1.0・ami-v1.0.zip・beta.3・alpha.1 など）が書いてあると止まる（#345）。版ごとの変更は Release の説明に書き、
readme には {version} だけを書く（#341）。--check は、readme の「- 確かめた:」の行に ingame/game_lib.sh の既定の本体の版があるかも見る（#1992）。python -X utf8 pack/release.py --check で release/readme*.txt を全部確かめる（check.sh。--self-test は検出の確かめ）。
"""
import argparse
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import zlib

import lineup

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "blender"))
import sheet_settings  # noqa: E402  pak の大きさ（SHEET_PAK_SIZE。既定は pak128）

DIST = os.path.join(HERE, "dist" + sheet_settings.SUFFIX)
OUT = os.path.join(HERE, "work", "release")
TEMPLATE = os.path.join(HERE, "release")
TEXTS = os.path.join(TEMPLATE, "text")
GUIDE = os.path.join(TEMPLATE, "guide")
GUIDE_LINE = re.compile(r"guide/(\w+\.png)")  # readme の置き方の画像の名前
THUMBNAIL = os.path.join(HERE, "docs", "thumbnail", "thumbnail.png")
from build import KINDS as BUILD_KINDS, OLD_PAK, SEPARATE_PAKS, UNRELEASED  # noqa: E402  配る pak の表は build.py の KINDS を引く（#422。写しを持たない）
import landmark_names  # noqa: E402  名所の建物の名前の対応表（#1823。build.py が blender/ を path に足す）

KINDS = tuple(k[:-4] for k in BUILD_KINDS if k not in UNRELEASED)  # 配る pak の名前（拡張子なし）。UNRELEASED は作るだけ（#1702）
OLD = OLD_PAK[:-4]  # 旧描画位置（#26）。別の zip にするので、主の zip の並べ忘れの検査には入れない
MAIN_KINDS = tuple(k for k in KINDS if k != OLD)
PAK_LINE = re.compile(r"^\s+(ami_\w+)\.pak\s")  # readme の「主な中身」の pak の行
# 固定の版名（正式版は v<n>.<m>・タグは ami-v<n>.<m>。ベータは beta.<n>。256 の試しは alpha.<n>。README の「配る形」）。前が英数字なら版名ではない。
# v の形は大きい番号が 1 桁だけを版名とする（readme の「OTRP v63.3 以降」は本体の版で、AMI の版ではない）
FIXED_VERSION = re.compile(r"(?<![A-Za-z0-9])(?:(?:alpha|beta)\.\d+|v\d\.\d+)", re.IGNORECASE)


def fixed_versions(text):
    """readme の元の中の固定の版名を (行番号, 行) で返す。{version} の置き換えの記号は版名に当たらない"""
    return [(n, line.strip()) for n, line in enumerate(text.splitlines(), 1) if FIXED_VERSION.search(line)]


def check_readme(path):
    """readme の元に固定の版名があれば、場所を出して止まる（#345）"""
    with open(path, encoding="utf8") as f:
        hits = fixed_versions(f.read())
    if hits:
        where = "\n".join(f"  {path}:{n}: {line}" for n, line in hits)
        sys.exit(f"[release] readme に固定の版名がある（版ごとの変更は Release の説明に書き、readme は {{version}} だけにする。#341）:\n{where}")


def readme_paks(text):
    """readme の元の「主な中身」の pak の行から、pak の名前（拡張子なし）を並べた順で返す"""
    return [m.group(1) for m in map(PAK_LINE.match, text.splitlines()) if m]


def missing_readme_paks(text):
    """主の zip の pak（MAIN_KINDS）のうち readme の「主な中身」に行が無いもの、と、KINDS に無いのに行があるものを返す"""
    listed = readme_paks(text)
    return [k for k in MAIN_KINDS if k not in listed], [k for k in listed if k not in MAIN_KINDS]


def check_readme_paks(path):
    """release/readme.txt の「主な中身」が KINDS と合っているか（#422）。旧描画位置の readme_old.txt は見ない"""
    with open(path, encoding="utf8") as f:
        missing, extra = missing_readme_paks(f.read())
    if missing or extra:
        sys.exit(f"[release] {path} の「主な中身」の pak の行が build.py の KINDS と合わない: 行が無い {missing}・KINDS に無い {extra}")


def sim_version(game_lib):
    """ingame/game_lib.sh の EXE の既定（検証に使う本体）の版。sim-WinGDI64-OTRPv64_3.exe なら v64_3"""
    with open(game_lib, encoding="utf8") as f:
        m = re.search(r"EXE=\$\{EXE:-sim-WinGDI64-OTRP(v\d+(?:_\d+)*)\.exe\}", f.read())
    if not m:
        sys.exit(f"[release] {game_lib} から検証に使う本体の版が読めない")
    return m.group(1)


def readme_confirms(text, version):
    """readme の「- 確かめた:」の行に、本体の版 version がそのまま書いてあるか（v64 は v64_3 に当たらない）"""
    return any(re.search(rf"(?<![A-Za-z0-9_]){version}(?![0-9_])", line) for line in text.splitlines() if line.startswith("- 確かめた:"))


def check_readme_sim(path, version):
    """readme の「動作確認」が、今の検証に使う本体の版を挙げているか（#1992。版が替わっても「OTRP v64」のまま配った）"""
    with open(path, encoding="utf8") as f:
        if not readme_confirms(f.read(), version):
            sys.exit(f"[release] {path} の「- 確かめた:」の行に、検証に使う本体の版 {version} が無い（確かめた版に直す。#1992）")


def guide_files():
    return sorted(glob.glob(os.path.join(GUIDE, "*.png")))


def guide_mismatch(text, files):
    """readme の行が無い画像と、行があるのにファイルが無い画像を返す"""
    listed = set(GUIDE_LINE.findall(text))
    return sorted(set(files) - listed), sorted(listed - set(files))


def check_readme_guides(path):
    """release/readme.txt に書いた置き方の画像と、release/guide/ のファイルが合っているか（#544）"""
    with open(path, encoding="utf8") as f:
        text = f.read()
    missing, extra = guide_mismatch(text, [os.path.basename(p) for p in guide_files()])
    if missing or extra:
        sys.exit(f"[release] {path} の guide/ の行と release/guide/ が合わない: 行が無い {missing}・ファイルが無い {extra}")


CARDS = os.path.join(HERE, "checks", "check_icon_cards.txt")  # アイコンの札の中身の控え（#767）。物の行: 物 色 絵の種類 左上 右上 左下 右下 カーソル
# readme の項の見出し → その項が説明する物の名前（正規表現）。項に書くアイコンの右下の字を、控えと比べる（#1047）
ICON_SECTIONS = (("盛土:", r"ami_embankment_(?:back|front)(?:_closed|_pyramid)?"),)


def icon_marks(path=CARDS):
    """控えの物の行から {物の名前: 右下の字（無ければ -）}"""
    marks = {}
    with open(path, encoding="utf8") as f:
        for line in f:
            f_ = line.split()
            if len(f_) == 8 and not line.startswith(("#", "色 ")):
                marks[f_[0]] = f_[6]
    return marks


def readme_section(text, head):
    """readme の「<見出し>」で始まる行と、続く字下げした行（なければ None）"""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(head):
            block = [line]
            for nxt in lines[i + 1:]:
                if not nxt.startswith((" ", "\t")):
                    break
                block.append(nxt)
            return "\n".join(block)
    return None


def icon_letter_errors(text, marks, sections=ICON_SECTIONS):
    """readme の項の「右下の字」の説明が、控えの札と食い違うところ。
    - 項が説明する物の右下の字（- を除く）が、項に「X」の形で 1 つも書かれていない
    - 「右下」を含む文の「X」が、その物のどの右下の字にもない
    - 右下に字の無い物が無いのに「右下の字が無い」と書いてある"""
    errors = []
    for head, pattern in sections:
        block = readme_section(text, head)
        if block is None:
            errors.append(f"readme に「{head}」の項が無い（ICON_SECTIONS）")
            continue
        own = {m for n, m in marks.items() if re.fullmatch(pattern, n)}
        if not own:
            errors.append(f"「{head}」の物（{pattern}）が控えに無い")
            continue
        letters = set(re.findall(r"「(.)」", block))
        errors += [f"「{head}」の項に、右下の字「{m}」の説明が無い" for m in sorted(own - {"-"} - letters)]
        for sentence in re.split(r"[。\n]", block):
            if "右下" in sentence:
                errors += [f"「{head}」の項の「右下」の文の「{c}」は、その物のアイコンの右下の字にない: {sentence.strip()}"
                           for c in re.findall(r"「(.)」", sentence) if c not in own]
        if "-" not in own and "右下の字が無い" in block:
            errors.append(f"「{head}」の物は全部右下に字があるのに、「右下の字が無い」と書いてある")
    return errors


def check_readme_icon_letters(path):
    """release/readme.txt の盛土の項の右下の字が、アイコンの札の控えと合っているか（#1047）"""
    with open(path, encoding="utf8") as f:
        errors = icon_letter_errors(f.read(), icon_marks())
    if errors:
        sys.exit(f"[release] {path} のアイコンの字の説明が checks/check_icon_cards.txt と合わない:\n  " + "\n  ".join(errors))


def missing_paks(paks, omit):
    """主の zip の並べ忘れ。paks に無く、--omit にも無い MAIN_KINDS を返す。旧描画位置だけの zip は空。
    全部入りの ami を入れたときは、ami に入らない pak（SEPARATE_PAKS。#1513）だけを見る"""
    if all(p == OLD for p in paks):
        return []
    need = [k for k in MAIN_KINDS if k + ".pak" in SEPARATE_PAKS] if "ami" in paks else MAIN_KINDS
    return [k for k in need if k not in paks and k not in omit]


def self_test():
    """固定の版名を見つけるか、置き換えの記号や版名でない語を見逃すか、配る zip を組む経路で止まるかを確かめる"""
    bad = ["ami-beta.3 からの変更", "ami-beta.3.zip を消してから", "beta.3-old の zip", "（beta.12）", "alpha.1", "Beta.3 からの変更", "AMI v1.0", "ami-v1.0.zip", "v1.0-old の zip", "（V2.13）", "v1.2"]
    good = ["AMI（AI Marunage Infrastructure）{version}", "ami-{version}.zip", "beta 版", "alphabeta.3", "pak128.japan", "OTRP（pak128）v63.3以降", "本家 125.0.1", "v1-known-limitations.md", "CC BY 4.0", "rev1.0"]
    errors = [s for s in bad if not fixed_versions(s)] + [s for s in good if fixed_versions(s)]
    # pak の並べ忘れと readme の行の漏れ（#422）
    separate = [k for k in MAIN_KINDS if k + ".pak" in SEPARATE_PAKS]
    if missing_paks(list(MAIN_KINDS), []) or missing_paks([OLD], []) or missing_paks(["ami", *separate], []) or missing_paks(["ami"], []) != separate:
        errors.append("全部の pak・旧描画位置だけ・全部入りが並べ忘れ扱いになる")
    if missing_paks(list(MAIN_KINDS[1:]), []) != [MAIN_KINDS[0]]:
        errors.append("1 本減らした --paks を見逃す")
    if missing_paks(list(MAIN_KINDS[1:]), [MAIN_KINDS[0]]):
        errors.append("--omit で減らしたのに止まる")
    if sheet_settings.SCALE == 1:  # main が並べ忘れの検査を呼ぶか（dist/ を探す前に止まる）
        try:
            main(["--version", "selftest", "--paks", *MAIN_KINDS[1:]])
            errors.append("1 本減らした --paks で main が止まらない")
        except SystemExit as e:
            if "KINDS の pak が --paks に無い" not in str(e.code):
                errors.append(f"1 本減らした --paks で main が別の理由で止まった: {e.code}")
    # 動作確認の本体の版（#1992）
    line = "- 確かめた: Simutrans OTRP v64_3・v65（pak128）\n"
    if not (readme_confirms(line, "v64_3") and readme_confirms(line, "v65")):
        errors.append("動作確認の行の版を見つけない")
    if readme_confirms(line, "v64") or readme_confirms("- 確かめていない: Simutrans OTRP v64_3\n", "v64_3"):
        errors.append("動作確認に無い版を通す")
    with tempfile.TemporaryDirectory() as tmp:
        lib = os.path.join(tmp, "game_lib.sh")
        with open(lib, "w", encoding="utf8") as f:
            f.write("# 既定 sim-WinGDI64-OTRPv1.exe\nEXE=${EXE:-sim-WinGDI64-OTRPv64_3_1.exe}\n")
        if sim_version(lib) != "v64_3_1":
            errors.append("game_lib.sh の既定の版を読めない")
    real = sim_version
    globals()["sim_version"] = lambda _: "v999"  # --check が版の検査を呼んで止まるか
    try:
        main(["--check"])
        errors.append("動作確認の版が足りない readme で --check が止まらない")
    except SystemExit as e:
        if "検証に使う本体の版" not in str(e.code):
            errors.append(f"--check が別の理由で止まった: {e.code}")
    finally:
        globals()["sim_version"] = real
    full = "".join(f"  {k}.pak  x\n" for k in MAIN_KINDS)
    if missing_readme_paks(full) != ([], []):
        errors.append("全部の行がある readme が合わない")
    if missing_readme_paks(full.replace(f"  {MAIN_KINDS[0]}.pak  x\n", "")) != ([MAIN_KINDS[0]], []):
        errors.append("行を 1 つ消した readme を見逃す")
    if missing_readme_paks(full + "  ami_nothing.pak  x\n") != ([], ["ami_nothing"]):
        errors.append("KINDS に無い行を見逃す")
    # アイコンの右下の字の説明（#1047）
    marks = {"ami_embankment_back": "後", "ami_embankment_back_closed": "閉", "ami_embankment_front": "前", "ami_embankment_front_pyramid": "錐"}
    ok_text = "盛土: 高架の脇に「後」「前」を敷きます。\n  右下が「閉」の版は閉じた斜め用です。「錐」の版は四角錐です。\n次の項\n"
    if icon_letter_errors(ok_text, marks):
        errors.append("盛土の項の字が合っているのに止まる")
    # 字の説明が足りている文に 1 つだけ誤りを足し、その規則の文言で止まるか（1 つの誤りが別の規則にも当たらないように作る）
    for label, text, want in (("字が無いと書く", ok_text.replace("次の項", "  右下の字が無い版もあります。\n次の項"), "「右下の字が無い」"),
                              ("字の説明が抜ける", ok_text.replace("「錐」", "角"), "「錐」の説明が無い"),
                              ("控えに無い字", ok_text.replace("次の項", "  右下の字は「閉」「柱」です。\n次の項"), "「柱」は"),
                              ("項が無い", "高架:\n", "の項が無い")):
        errs = icon_letter_errors(text, marks)
        if len(errs) != 1 or want not in errs[0]:
            errors.append(f"盛土の項の誤りを見逃す・別の規則で止まる: {label}（{errs}）")
    # 置き方の画像の行の漏れとファイルの欠け（#544）
    if guide_mismatch("guide/a.png\n", ["a.png"]) != ([], []) or guide_mismatch("guide/a.png\n", ["b.png"]) != (["b.png"], ["a.png"]):
        errors.append("置き方の画像の行とファイルの食い違いを見分けられない")
    if sheet_settings.SCALE == 1:  # main が置き方の画像の検査を呼ぶか
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "readme.txt")
            with open(path, "w", encoding="utf8") as f:
                f.write(full + "guide/no_such.png\n")
            try:
                main(["--version", "selftest", "--paks", *MAIN_KINDS, "--readme", path])
                errors.append("画像の無い guide/ の行で main が止まらない")
            except SystemExit as e:
                if "guide/ の行" not in str(e.code):
                    errors.append(f"画像の無い guide/ の行で main が別の理由で止まった: {e.code}")
    # 組む経路: 版名入りの readme なら、pak を探す前に止まる（無い pak の名前を渡しても readme の件で止まる）。
    # 256 の zip は readme を入れないので、この確かめは pak128 のときだけ
    if sheet_settings.SCALE != 1:
        sys.exit("[release] --self-test は SHEET_PAK_SIZE を付けずに流す")
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "readme.txt")
        with open(path, "w", encoding="utf8") as f:
            f.write("AMI {version}\n## ami-beta.3 からの変更\n")
        try:
            main(["--version", "selftest", "--paks", "no_such_pak", "--readme", path])
            errors.append("版名入りの readme で main が止まらない")
        except SystemExit as e:
            if "固定の版名" not in str(e.code):
                errors.append(f"版名入りの readme で main が別の理由で止まった: {e.code}")
    if errors:
        sys.exit("[release] self-test 失敗: " + " / ".join(errors))
    print(f"[release] self-test ok（見つける {len(bad)}・見逃す {len(good)}・組む経路で止まる）")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", help="版の名前（zip の名前と readme に入る）")
    ap.add_argument("--paks", nargs="+", help="入れる dist/ の pak の名前（拡張子なし）")
    ap.add_argument("--readme", default=os.path.join(TEMPLATE, "readme.txt"), help="readme の元（既定 release/readme.txt。旧描画位置の zip は release/readme_old.txt）")
    ap.add_argument("--omit", nargs="+", default=[], help="わざと入れない主の pak（名前は拡張子なし）。指定しない並べ忘れは止まる（#422）")
    ap.add_argument("--no-thumbnail", action="store_true", help="thumbnail.png を入れない")
    ap.add_argument("--verify", nargs="?", const="", metavar="ZIP", help="zip を作らず、できた zip（省くと work/release の版の zip）を元のファイルと照らす（#1193）")
    ap.add_argument("--prev", metavar="ZIP", help="--verify で、前の版の zip との差（足した・無くなった・変わったファイル）も出す")
    ap.add_argument("--extract", action="store_true", help="work/release/ami-<版>/ にも展開する")
    ap.add_argument("--check", action="store_true", help="release/readme*.txt に固定の版名が無いか、readme.txt の pak の行が KINDS と合うか、動作確認の行に検証の本体の版があるか、などを確かめる（check.sh）")
    ap.add_argument("--check-tools", action="store_true", help="dist/tool/ が配る zip のスクリプトツールと同じかだけを確かめる（check.sh。#1923）")
    ap.add_argument("--self-test", action="store_true", help="固定の版名の検出を確かめる")
    a = ap.parse_args(argv)

    if a.self_test:
        self_test()
        return
    if a.check_tools:
        check_tools(DIST)
        return
    if a.check:
        readmes = sorted(glob.glob(os.path.join(TEMPLATE, "readme*.txt")))
        if not readmes:
            sys.exit(f"[release] {TEMPLATE} に readme*.txt が無い")
        for path in readmes:
            check_readme(path)
            check_readme_sim(path, sim_version(os.path.join(HERE, "ingame", "game_lib.sh")))
        check_readme_paks(os.path.join(TEMPLATE, "readme.txt"))
        check_readme_guides(os.path.join(TEMPLATE, "readme.txt"))
        check_readme_icon_letters(os.path.join(TEMPLATE, "readme.txt"))
        print(f"[release] readme に固定の版名なし（{len(readmes)} 個）、readme.txt の pak の行は KINDS と一致・guide/ の行はファイルと一致・盛土のアイコンの字は控えと一致・動作確認の行に検証の本体の版あり")
        return
    if not a.version or not a.paks:
        ap.error("--version と --paks が要る")
    if a.prev and a.verify is None:
        ap.error("--prev は --verify と一緒に使う")
    if a.extract and a.verify is not None:
        ap.error("--extract と --verify は一緒に使えない")

    scaled = sheet_settings.SCALE != 1  # pak128 以外の大きさ: pak だけの zip（#266）
    if not scaled:
        check_readme(a.readme)  # pak を作り直す前に気づけるよう、pak を探すより先に見る
    unreleased = [p for p in a.paks if p + ".pak" in UNRELEASED]
    if unreleased:
        sys.exit(f"[release] 配らない pak が --paks にある: {', '.join(unreleased)}（build.py の UNRELEASED。#1702）")
    if "ami" in a.paks and any(p in KINDS and p + ".pak" not in SEPARATE_PAKS for p in a.paks):  # ami に入らない pak（旧描画位置 #26・ロープウェイ #1513）は一緒に入れてよい
        sys.exit("[release] 全部入りの ami と種類別の pak を同時に入れると、同じ物を二重に読む")
    bad_omit = [p for p in a.omit if p not in MAIN_KINDS or p in a.paks]
    if bad_omit:
        sys.exit(f"[release] --omit は主の pak（{', '.join(MAIN_KINDS)}）のうち --paks に無いものだけ: {bad_omit}")
    if not scaled:  # 256 の zip は pak の一部だけを配る（README の「256」）
        lost = missing_paks(a.paks, a.omit)
        if lost:
            sys.exit(f"[release] build.py の KINDS の pak が --paks に無い: {', '.join(lost)}（わざと減らすなら --omit で指定する。旧描画位置は別の zip）")
        if os.path.basename(a.readme) == "readme.txt":
            check_readme_paks(a.readme)
            check_readme_guides(a.readme)
    paks = []
    for p in a.paks:
        path = os.path.join(DIST, p + ".pak")
        if not os.path.isfile(path):
            sys.exit(f"[release] {path} が無い（先に build.py）")
        paks.append(path)

    name =f"ami-{sheet_settings.PAK_SIZE}-{a.version}" if scaled else f"ami-{a.version}"
    os.makedirs(OUT, exist_ok=True)
    zpath = os.path.join(OUT, name + ".zip")
    entries = [(os.path.basename(path), path) for path in paks] + compat_entries(a.paks, "") if scaled else full_entries(a, paks)
    if a.verify is not None:
        verify(a.verify or zpath, entries, a.prev)
        return
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in entries:
            if isinstance(src, str):
                z.write(src, arc)
            else:
                z.writestr(arc, src)
    with zipfile.ZipFile(zpath) as z:
        for i in z.infolist():
            print(f"[release] {i.filename}  {i.file_size:,} B")
    print(f"[release] {zpath}  {os.path.getsize(zpath):,} B")

    if a.extract:
        dst = os.path.join(OUT, name)
        shutil.rmtree(dst, ignore_errors=True)
        with zipfile.ZipFile(zpath) as z:
            z.extractall(dst)
        print(f"[release] 展開した: {dst}")


def read_zip(path):
    """zip の {名前: 中身}。開けない・壊れている・同じ名前が 2 つあるときは止まる"""
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            if len(names) != len(set(names)):
                sys.exit(f"[release] {path} に同じ名前のファイルが 2 つある")
            return {n: z.read(n) for n in names}
    except (OSError, zipfile.BadZipFile, zlib.error) as err:
        sys.exit(f"[release] {path} を読めない: {err}")


def zip_diff(old, new):
    """{名前: 中身} 2 つの差を（足した, 無くなった, 中身が変わった）の名前の並びで返す"""
    return sorted(set(new) - set(old)), sorted(set(old) - set(new)), sorted(n for n in set(old) & set(new) if old[n] != new[n])


def verify(zpath, entries, prev=None):
    """zpath の中身が、作るときの中身（entries。名前と、元のファイルのパスかバイト列）と同じかを照らす。違えば 1 で終わる"""
    expected = {}
    for arc, src in entries:
        if isinstance(src, str):
            with open(src, "rb") as f:
                src = f.read()
        expected[arc] = src.encode("utf8") if isinstance(src, str) else src
    actual = read_zip(zpath)
    extra, lost, changed = zip_diff(expected, actual)
    if prev:
        added, removed, modified = zip_diff(read_zip(prev), actual)
        print(f"[release] 前の版の zip（{prev}）との差: 足した {len(added)}・無くなった {len(removed)}・変わった {len(modified)}")
        for label, names in (("足した", added), ("無くなった", removed), ("変わった", modified)):
            for n in names:
                print(f"[release]   {label}: {n}")
    if extra or lost or changed:
        lines = [f"  {label}: {n}" for label, names in (("足りない", lost), ("余分", extra), ("中身が違う", changed)) for n in names]
        sys.exit(f"[release] {zpath} が元のファイルと合わない:\n" + "\n".join(lines))
    with open(zpath, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    print(f"[release] 照合 ok: {len(actual)} ファイルが元と一致\n[release] {zpath}  {os.path.getsize(zpath):,} B  SHA-256 {digest}")


def script_tools():
    """script_tools/build_tools.py でスクリプトツール（tool.nut・description.tab）を作り、zip の中の名前と中身（バイト列）の一覧を返す（#803）"""
    out = os.path.join(OUT, "script_tools")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "script_tools", "build_tools.py"), "--out", out], check=True)
    files = []
    for name in sorted(os.listdir(out)):
        for f in sorted(os.listdir(os.path.join(out, name))):
            with open(os.path.join(out, name, f), "rb") as fh:
                files.append((f"pak128/tool/{name}/{f}", fh.read()))
    return files


def check_tools(dist):
    """dist/tool/（build.py が作る。CI の成果物 ami-pak に入る）が、配る zip に入るスクリプトツールと同じかを照らす。違えば 1 で終わる（#1923）"""
    expected = {arc[len("pak128/"):]: data for arc, data in script_tools()}
    actual = {}
    for root, _, files in os.walk(os.path.join(dist, "tool")):
        for f in files:
            path = os.path.join(root, f)
            with open(path, "rb") as fh:
                actual[os.path.relpath(path, dist).replace(os.sep, "/")] = fh.read()
    extra, lost, changed = zip_diff(expected, actual)
    if extra or lost or changed:
        lines = [f"  {label}: {n}" for label, names in (("足りない", lost), ("余分", extra), ("中身が違う", changed)) for n in names]
        sys.exit(f"[release] {dist} の tool/ が、配る zip のスクリプトツールと合わない（先に build.py）:\n" + "\n".join(lines))
    print(f"[release] 照合 ok: {dist} の tool/ の {len(actual)} ファイルが、配る zip のスクリプトツールと一致")


def crlf_bom(text):
    """Windows のメモ帳でも読めるよう、改行は CRLF・UTF-8（BOM つき）にする"""
    return ("\ufeff" + text.replace("\r\n", "\n").replace("\n", "\r\n")).encode("utf8")


def compat_entries(paks, folder):
    """名所の建物の古い名前を読み替える compat.tab と、書き足し用の写し compat_ami.tab（ゲームは読まない。#1823）。旧描画位置だけの zip には要らない"""
    if all(p == OLD for p in paks):
        return []
    data = landmark_names.compat_tab().encode("ascii")
    return [(folder + n, data) for n in ("compat.tab", "compat_ami.tab")]


def full_entries(a, paks):
    """pak128 の配る zip の中身（pak・readme・許諾・一覧・訳・サムネイルなど）を、(zip の中の名前, 元のファイルのパスかバイト列) の並びで返す"""
    with open(a.readme, encoding="utf8") as f:
        readme = f.read().replace("{version}", a.version)
    try:
        listing = lineup.lineup(a.paks, a.version)
    except ValueError as err:
        sys.exit(f"[release] 一覧を作れない: {err}")
    entries = [("pak128/" + os.path.basename(path), path) for path in paks]
    entries += compat_entries(a.paks, "pak128/")
    entries.append(("ami_readme.txt", crlf_bom(readme)))
    with open(os.path.join(TEMPLATE, "license.txt"), encoding="utf8") as f:
        entries.append(("ami_license.txt", crlf_bom(f.read())))
    entries.append(("ami_lineup.txt", crlf_bom(listing)))
    for t in sorted(os.listdir(TEXTS)) if os.path.isdir(TEXTS) else ():  # 訳は手を加えずそのまま（先頭の § を残す）
        entries.append(("pak128/text/" + t, os.path.join(TEXTS, t)))
    if os.path.isfile(THUMBNAIL) and not a.no_thumbnail:
        entries.append(("thumbnail.png", THUMBNAIL))
    if any(p != OLD for p in a.paks):  # 旧描画位置だけの zip には、置き方の画像・スクリプトツールの物が無い
        entries += [("guide/" + os.path.basename(path), path) for path in guide_files()]
        entries += script_tools()
    return entries


if __name__ == "__main__":
    main()
