"""配る pak を、本家の Simutrans（OTRP ではない）で起動できるかを確かめる（#1322。v1.9 は本家で起動の途中に落ちた）。

    python -X utf8 pack/std_start.py --game-dir <本家のフォルダ> --paks <pak>... [--wait 60] [--work work/std_start]

本家のフォルダは書き換えない。写し（<work>/）に exe・dll・config・settings.xml を写し、pak128 などの大きいフォルダはジャンクション
（読むだけ）にして、addons/pak128/ には渡した pak だけを入れる。-set_workdir で写しを使う。
ウィンドウは最小化・非アクティブで起動する（ingame/launch_min.py と同じ指定。最前面を奪わない）。--wait 秒の間落ちず、ログに FATAL ERROR が無く、
addons の pak を読んで起動の画面まで進んでいれば 0、それ以外は 1。起動したゲームは必ず終了し、写しは消す（ジャンクションを先に外す）。
この道具が強制終了されても、ゲームは一緒に止まる（「閉じたら中を止める」Job に入れる。#1900）。写しは残り、次の回が消してから作る。
"""
import argparse
import ctypes
import glob
import os
import shutil
import subprocess
import sys
import time

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import render_slots  # noqa: E402  親と一緒に子を止める Job（#1900）

SW_SHOWMINNOACTIVE = 7  # 最小化して、アクティブにしない
# 写さずにジャンクションにするフォルダ（本家の中身を読むだけ）
LINKS = ("ai", "font", "music", "pak128", "scenario", "script", "text", "themes")
MARKER = ".std_start_copy"  # この道具が作った写しの目印。無いフォルダは消さない


def make_junction(link, target):
    import _winapi
    _winapi.CreateJunction(os.path.abspath(target), os.path.abspath(link))


def remove_tree(path):
    """写しを消す。ジャンクションは先にリンクだけを外し、外れないときは何も消さずに止まる（本家の中身を消さない）"""
    if not os.path.lexists(path):
        return
    for name in os.listdir(path):
        entry = os.path.join(path, name)
        if os.path.isjunction(entry):
            os.rmdir(entry)  # ジャンクションの rmdir はリンクだけを消す
        if os.path.isjunction(entry):
            raise OSError(f"ジャンクションを外せない: {entry}")
    shutil.rmtree(path)


def overlaps(a, b):
    """2 つのフォルダが同じか、片方がもう片方の中にある"""
    a, b = (os.path.normcase(os.path.realpath(p)) for p in (a, b))
    try:
        return os.path.commonpath([a, b]) in (a, b)
    except ValueError:  # ドライブが違う
        return False


def prepare_work(game_dir, work):
    """写しの置き場を空にして作る。本家のフォルダと重なる場所と、この道具の写しでないフォルダは、消さずに止まる"""
    if overlaps(game_dir, work):
        raise OSError(f"写しの置き場が本家のフォルダと重なる: {work}")
    if os.path.lexists(work) and not os.path.isfile(os.path.join(work, MARKER)):
        raise OSError(f"写しの置き場に、この道具の写しでないフォルダがある: {work}")
    remove_tree(work)
    os.makedirs(work)
    open(os.path.join(work, MARKER), "w").close()


def build_copy(game_dir, work, paks, exe):
    shutil.copy(os.path.join(game_dir, exe), work)
    for dll in glob.glob(os.path.join(glob.escape(game_dir), "*.dll")):
        shutil.copy(dll, work)
    shutil.copytree(os.path.join(game_dir, "config"), os.path.join(work, "config"))
    settings = os.path.join(game_dir, "settings.xml")
    if os.path.isfile(settings):
        shutil.copy(settings, work)
    for d in LINKS:
        if os.path.isdir(os.path.join(game_dir, d)):
            make_junction(os.path.join(work, d), os.path.join(game_dir, d))
    for d in ("save", "maps", "screenshot", os.path.join("addons", "pak128")):
        os.makedirs(os.path.join(work, d), exist_ok=True)
    for p in paks:
        shutil.copy(p, os.path.join(work, "addons", "pak128"))


def run(exe_path, work, wait):
    """起動して wait 秒待つ。(終了コード。動き続けていれば None, 経った秒) を返す。動いていれば終了させる"""
    # 落ちたときに Windows のエラーの窓を出さない（子に引き継がれる）
    ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002)
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = SW_SHOWMINNOACTIVE
    cmd = [exe_path, "-singleuser", "-set_workdir", work, "-objects", "pak128/", "-addons", "-log", "1", "-debug", "3", "-mute"]
    start = time.time()
    proc = subprocess.Popen(cmd, cwd=work, startupinfo=si, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        while proc.poll() is None and time.time() - start < wait:
            time.sleep(0.2)
        return proc.poll(), time.time() - start
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def check(game_dir, paks, work, wait, exe="simutrans.exe"):
    """(合否, 結果の 1 行) を返す。起動の準備ができないときは OSError"""
    work = os.path.abspath(work)
    prepare_work(game_dir, work)
    log = os.path.join(work, "simu.log")
    try:
        build_copy(game_dir, work, paks, exe)
        code, seconds = run(os.path.join(work, exe), work, wait)
        text = ""
        if os.path.isfile(log):
            shutil.copy(log, work + ".log")  # 写しを消した後も読めるように
            with open(log, encoding="utf8", errors="replace") as f:
                text = f.read()
    finally:
        remove_tree(work)
    return judge(code, seconds, text, work + ".log")


# 本家のログは読んだ pak のファイル名を出さないので、起動が進んだ印の行で見る
ADDONS_LINE = "Reading from 'addons/pak128"  # addons の pak を読み始めた
READY_LINE = "Show banner"  # pak を全部読んで、起動の画面まで進んだ


def judge(code, seconds, text, log_path):
    if code is not None:
        return False, f"起動の途中で終わった（終了コード 0x{code & 0xffffffff:08X}、{seconds:.0f} 秒。ログ {log_path}）"
    fatal = [l for l in text.splitlines() if "FATAL ERROR" in l]
    if fatal:
        return False, f"ログに FATAL ERROR: {fatal[0].strip()}（ログ {log_path}）"
    for line, what in ((ADDONS_LINE, "addons の pak の読み込み"), (READY_LINE, "起動の画面まで")):
        if line not in text:
            return False, f"ログに {what}の行が無い（{line}。{seconds:.0f} 秒待った。遅いだけなら --wait を延ばす。ログ {log_path}）"
    if "ami_" not in text:
        return False, f"ログに AMI の物の名前が 1 つも無い（ログ {log_path}）"
    return True, f"起動の画面まで進み、{seconds:.0f} 秒の間落ちなかった"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--game-dir", required=True, help="本家のフォルダ（読むだけ）")
    ap.add_argument("--paks", nargs="+", required=True, help="addons/pak128/ に入れる pak")
    ap.add_argument("--work", default=os.path.join("work", "std_start"), help="写しの置き場（消してから作る）")
    ap.add_argument("--wait", type=float, default=60, help="落ちないことを見る秒数")
    ap.add_argument("--exe", default="simutrans.exe")
    a = ap.parse_args(argv)
    for p in a.paks:
        if not os.path.isfile(p):
            sys.exit(f"[std_start] pak が無い: {p}")
    if not os.path.isfile(os.path.join(a.game_dir, a.exe)):
        sys.exit(f"[std_start] 本家の実行ファイルが無い: {os.path.join(a.game_dir, a.exe)}")
    if not render_slots.kill_children_with_parent():
        print("[std_start] 警告: Job に入れられない。この道具を強制終了すると、ゲームが残りうる")
    ok, message = check(a.game_dir, a.paks, a.work, a.wait, a.exe)
    print(f"[std_start] {'ok' if ok else 'NG'}: {message}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
