"""src/（src256/）の dat が今の ami_dat.py の出力と合うかを比べる。check.sh と pack/build.py が使う（#326・#952）。Blender なし。

    python -X utf8 blender/dat_check.py <dat のフォルダ> <SHEET_PAK_SIZE>

終了コードは、0 = 合う、1 = 合わない（違いを出す）、2 = 比べられない（ami_dat.py が落ちたなど）。
ami_dat.py に一時のフォルダへ書かせて比べるので、dat のフォルダは書き換えない。改行の違い（CRLF）は見ない。
"""
import difflib
import glob
import os
import subprocess
import sys
import tempfile

AMI_DAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ami_dat.py")
DIFF_LINES = 20  # 中身が違う dat 1 つにつき出す行の数


def read(path):
    """path の中身。CRLF は LF にそろえる"""
    with open(path, "rb") as f:
        return f.read().replace(b"\r\n", b"\n")


def compare(src, gen):
    """src と gen の *.dat の違いを、出す行の並びで返す（合えば空）"""
    name = os.path.basename(os.path.normpath(src))
    have, want = ({os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(d), "*.dat"))} for d in (src, gen))
    report = []
    for n in sorted(have | want):
        if n not in have:
            report.append(f"生成されたが {name}/ に無い: {n}")
        elif n not in want:
            report.append(f"{name}/ にあるが生成されない: {n}")
        else:
            a, b = read(os.path.join(src, n)), read(os.path.join(gen, n))
            if a != b:  # 末尾の改行の有無も違いに数えるので、行に分ける前に比べる
                report.append(f"中身が違う: {n}")
                a, b = (x.decode("utf8", errors="replace").splitlines() for x in (a, b))
                report += list(difflib.unified_diff(a, b, f"{name}/{n}", "ami_dat.py の出力", n=0, lineterm=""))[:DIFF_LINES]
    return report


def stale(src, pak_size):
    """src の dat と、今の ami_dat.py が pak_size で書く dat の違い（compare の返り値）。ami_dat.py が落ちたら RuntimeError"""
    with tempfile.TemporaryDirectory() as gen:
        r = subprocess.run([sys.executable, "-X", "utf8", AMI_DAT, "--out", gen], env=dict(os.environ, SHEET_PAK_SIZE=str(pak_size)),
                           capture_output=True)
        if r.returncode != 0:
            raise RuntimeError(f"blender/ami_dat.py が落ちた（SHEET_PAK_SIZE={pak_size}）\n" + r.stderr.decode("utf8", errors="replace"))
        return compare(src, gen)


def main():
    if len(sys.argv) != 3:
        print("使い方: dat_check.py <dat のフォルダ> <SHEET_PAK_SIZE>")
        return 2
    try:
        report = stale(sys.argv[1], sys.argv[2])
    except Exception as e:  # 1（合わない）と取り違えないように、何で落ちても 2
        print(e)
        return 2
    for line in report:
        print(line)
    return 1 if report else 0


if __name__ == "__main__":
    sys.exit(main())
