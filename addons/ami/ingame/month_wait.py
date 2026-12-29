"""動いているゲームを、狙いの月になるまで早送りする（季節の絵を撮る前。#1893）。game.sh・checkmap_shot の MONTH はこれを使う。

スクリプトから月を直に変える手段は無いので、debug.set_game_speed で速くして world.get_time() を見張り、狙いの月になったら等速に戻して、
季節の絵が描き直されるのを待つ（docs/reference/script-api.md の 15 章）。月は暦の番号（1 = 1 月〜12 = 12 月）。すでにその月なら何もしない。
過ぎた月を指定すると、翌年のその月まで進む。--timeout 秒までにならなければ、等速に戻して終了コード 1。

    python -X utf8 ingame/month_wait.py --port 47300 --month 4
    python -X utf8 ingame/month_wait.py --self-test
"""
import argparse
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalog import load_client  # noqa: E402  MCP のクライアント
import state_shot  # noqa: E402  つないだままの MCP（Session）

SPEED = 200  # 早送りの倍率（本体の出せる速さで頭打ちになる）
SETTLE = 5.0  # 等速に戻してから、季節の絵の描き直しを待つ秒数
NOW = 'local t = world.get_time(); return "now=" + t.year + ":" + t.month;'  # t.month は 0 始まり


def parse_month(text):
    """1〜12 の整数だけ"""
    if not re.fullmatch(r"[0-9]{1,2}", text) or not 1 <= int(text) <= 12:
        raise argparse.ArgumentTypeError(f"月は 1〜12 の整数: {text}")
    return int(text)


def read_now(s):
    """今の (年, 月 1〜12)"""
    text = s.squirrel(NOW)
    m = re.search(r"now=(\d+):(\d+)", text)
    if not m:
        raise SystemExit(f"[month_wait] 月が読めない: {text[:300]}")
    return int(m.group(1)), int(m.group(2)) + 1


def set_speed(s, speed):
    text = s.squirrel(f'debug.set_game_speed({speed}); return "speed=ok";')
    if "speed=ok" not in text:
        raise SystemExit(f"[month_wait] ゲームの速さを替えられない: {text[:300]}")


def advance(s, month, timeout=900, speed=SPEED, settle=SETTLE, poll=0.2, clock=time.monotonic, sleep=time.sleep):
    """month（1〜12）になるまで早送りする。進めたら True、すでにその月なら False。ならなければ SystemExit"""
    year, now = read_now(s)
    if now == month:
        print(f"[month_wait] {year} 年 {now} 月（進めない）", flush=True)
        return False
    start, end = clock(), clock() + timeout
    try:
        set_speed(s, speed)
        while now != month:
            if clock() >= end:
                raise SystemExit(f"[month_wait] {timeout} 秒で {month} 月にならない（今は {year} 年 {now} 月）")
            sleep(poll)
            year, now = read_now(s)
    finally:
        set_speed(s, 1)
    sleep(settle)
    year, now = read_now(s)
    if now != month:  # 応答が遅れて、戻す前に次の月へ進んだ
        raise SystemExit(f"[month_wait] 等速に戻す前に {month} 月を過ぎた（今は {year} 年 {now} 月）")
    print(f"[month_wait] {year} 年 {now} 月まで進めた（{clock() - start:.0f} 秒）", flush=True)
    return True


def self_test():
    class Fake:
        def __init__(self, months):
            self.months, self.speeds = list(months), []

        def squirrel(self, code):
            if code == NOW:
                m = self.months.pop(0) if len(self.months) > 1 else self.months[0]
                return f"now=1930:{m - 1}"
            self.speeds.append(int(re.search(r"\((\d+)\)", code)[1]))
            return "speed=ok"

    errors = []

    def fails(f):
        try:
            f()
        except (SystemExit, argparse.ArgumentTypeError):
            return True
        return False

    quiet = dict(settle=0, sleep=lambda _: None)
    s = Fake([1, 2, 3, 4])
    if not advance(s, 4, **quiet) or s.speeds != [SPEED, 1]:
        errors.append(f"進め方が違う: {s.speeds}")
    s = Fake([4])
    if advance(s, 4, **quiet) or s.speeds:
        errors.append("狙いの月なのに進める")
    s = Fake([1])
    t = iter(range(100))
    if not fails(lambda: advance(s, 4, timeout=3, clock=lambda: next(t), **quiet)) or s.speeds != [SPEED, 1]:
        errors.append(f"時間切れで止まらない・速さを戻さない: {s.speeds}")
    s = Fake([1, 4, 5])
    if not fails(lambda: advance(s, 4, **quiet)):
        errors.append("戻す前に月を過ぎても成功にする")
    for bad in ("0", "13", "-1", "4.5", "summer", ""):
        if not fails(lambda: parse_month(bad)):
            errors.append(f"範囲外の月を通す: {bad!r}")
    if [parse_month(x) for x in ("1", "04", "12")] != [1, 4, 12]:
        errors.append("月の読み方が違う")
    if errors:
        sys.exit("[month_wait] self-test 失敗: " + " / ".join(errors))
    print("[month_wait] self-test ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int)
    ap.add_argument("--month", type=parse_month, help="1〜12")
    ap.add_argument("--timeout", type=float, default=900, help="早送りを打ち切る秒数")
    ap.add_argument("--speed", type=int, default=SPEED)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    if a.port is None or a.month is None:
        ap.error("--port と --month が要る")
    s = state_shot.Session(load_client(), a.port)
    try:
        advance(s, a.month, a.timeout, a.speed)
    finally:
        s.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
