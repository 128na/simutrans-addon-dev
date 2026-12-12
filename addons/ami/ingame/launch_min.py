"""ゲームを最小化・非アクティブで起動して、待たずに終わる（#654）。

Windows の起動の指定（STARTUPINFO の wShowWindow）は、起動した物の最初の ShowWindow を置き換える。本体（GDI 版）は窓を作って
ShowWindow(SW_SHOW) を呼ぶので、ユーザーが使っている窓から最前面を奪わずに起動できる。bash の「./exe &」ではこの指定を渡せない。

使い方（game_lib.sh の game_launch が、写しの中で呼ぶ。出力の向きは呼ぶ側が決める）:
    python -X utf8 launch_min.py <exe> [引数…]
"""
import os
import subprocess
import sys

SW_SHOWMINNOACTIVE = 7  # 最小化して、アクティブにしない


def main():
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = SW_SHOWMINNOACTIVE
    subprocess.Popen([os.path.abspath(sys.argv[1]), *sys.argv[2:]], startupinfo=si,
                     stdin=subprocess.DEVNULL, stdout=sys.stdout, stderr=sys.stderr)


if __name__ == "__main__":
    main()
