"""描く → pak を組む → ゲームで撮る、を 1 本で流す（#455）。

ラウンドの試しや撮り直しで、描く手順を飛ばして pak だけ作り、古い絵のまま撮った例が 2 回あった（#444 ほか）ので、
3 つの手順を続けて流し、間に「絵が直したコードより新しいか」「下の way の絵が揃っているか」を確かめて、違えば止まる。
アドオンのディレクトリ（addons/ami/）で:

    # 本番のシートを直したとき（ラウンドアバウトを 128 と 256 で）
    python -X utf8 ingame/shoot.py --size 128 --base-port 47320 --game-dir <検証用のフォルダ> \
        --nut ingame/scenic_sample.nut --spots RA:6:6 --out work/shoot128 ami_mark_roundabout
    python -X utf8 ingame/shoot.py --size 256 --base-port 47330 --game-dir <検証用のフォルダ> \
        --pakset-src <pak256 の checkout>/work/pak256poc --nut ingame/scenic_sample.nut --spots RA:6:6 --out work/shoot256 ami_mark_roundabout

    # ラウンドの試しの鍵を撮るとき（128 だけ。--family は blender/refine/round.py の FAMILIES）。--nut は行頭の `local SUFFIX = ` を持つ物だけ（#612）
    python -X utf8 ingame/shoot.py --size 128 --family wave6 --round 444a --base-port 47320 --game-dir <検証用のフォルダ> \
        --nut ingame/scenic_sample.nut --spots RA:6:6 ami_mark_roundabout

    # 踏切（シート名は道路の種類ごと。dat は線路との組の名前）。crossing_sample.nut は道路 4 種 × 線路 5 種を敷くので 4 枚とも渡す。
    # 撮る区画と季節の既定は sample_spots.sh にある（全 40 区画 × 温暖・降雪。#492）。絞るときだけ --spots "H5:40:2 V5:4:52" --seasons "temperate:20:24" を足す
    python -X utf8 ingame/shoot.py --size 128 --base-port 47350 --game-dir <検証用のフォルダ> --nut ingame/crossing_sample.nut \
        --out work/shoot128 \
        ami_crossing_road_local ami_crossing_road_general ami_crossing_road_trunk ami_crossing_road_expressway

位置引数は描く対象（render.py の SHEETS の名前）。同じ名前の dat が無いシート（踏切など）は、そのシートを指す dat の全部を見る。手順:
  1. 描く: render_parallel.py（256 は SHEET_PAK_SIZE=256 で src256/ へ）。対象に加えて、重なる下の way（--under。
     ami_mark_* は既定で ami_road_general、盛土は見本が使う高架・壁・橋脚の 5 つ（#621）。踏切のシートは、その踏切の dat が組にする道路・線路・運河の全部）も描く。
     踏切のシートは下の way のセルを写すので、下の way などを描き終えてから別に描く（2 回に分ける。1 回に渡しても render_after.py の順で待つが（#539）、線路など順に書いていない下の way も先に描き終える）。256 は、下の way の絵が無いと pak に組まれず、腕の先の道路が無いまま撮れてしまう（#453）。
     --no-draw で描く手順を飛ばせるが、その場合も 2 へ進む前に更新時刻を確かめる。
  2. 確かめる: 対象と下の way の dat が指すシートが全部あり、更新時刻が「描くコード」（tools/blender/ と addons/ami/blender/ の *.py。
     ラウンドの系統は --family の round_<系統>.py だけ。その物が無い系統は共有の round_null.py）のいちばん新しい更新より新しいこと。.py 以外（設定の JSON など）は見ない。
     git の持ち出しはファイルをパスの順に書くので、時刻だけでは作りたての作業ツリーのコミット済みの絵が「古い」になる（絵は tools/blender/ より先。#588）。
     コミットしたままの絵が時刻で古いときは、次の 2 つで比べ直す。どちらも無ければ通す。
       - 未コミット・未追跡のコード: 更新時刻が絵より新しい（または消した）。
       - origin/main との分かれ目より後にコミットしたコード: 絵を最後に変えたコミットに入っていない（時刻でなく git の履歴で見る）。
     分かれ目より前（origin/main）の絵は、コードと合っている前提で信じる。
     main を取り込んで絵が衝突したときは、どちらかを残すのでなく描き直す（残すと、この確かめでは古いと分からない）。
     手元で描いた絵（未追跡・変更あり）と、git で確かめられないときは、全部のコードの更新時刻と比べる。
     無い・古いときは止める（絵を描き直すか、コードの直しを入れ直す）。
     描かないコードだけを直した（round.py の FAMILIES の登録だけ、など）のに止まるときは、直した物を --ignore-code <パス> で名指しして確かめから外す（何度でも渡せる。外した物は出力に出る。
     外していないコードが新しければ今までどおり止まる。描く物に効く直しを外さない。#882）。
     比べる前に ami_dat.py を流して、dat を今のコードで出し直す（128 も。古い dat のまま撮らない。#588）。
  3. 組む: 128 は build.py、256 は SHEET_PAK_SIZE=256 で build.py（シートの無い dat は組まない BUILD_SKIP_MISSING=1。
     2 で絵が揃っていると確かめたので、欠けのまま撮ることはない）。ラウンドの鍵は round.py <鍵>（work/rounds/ にラウンドの pak）。
     組んだ pak が絵より新しいことも確かめる。
  4. 撮る（--stop-vehicles <秒> で、見本の車両を止めて撮る。#614）: ingame/sample_parallel.sh（検証用のフォルダの写しで起動し、撮ったら閉じる。save/ の .sve は書かない）。256 は pak256poc の
     ジャンクションで起動する（--pakset-src）。ポートは --base-port から --jobs 個。起動の前に、そのポートが空くまで待つ（#606。
     前の回のゲームが閉じきる前に次の回を流しても「ポート使用中」で止まらない）。待っても空かないときは、使っているプロセスを出して止まる。
最後に、各手順の時刻と撮った画像の場所を出す（PR に書く流した記録の元）。ゲームのログは work/shoot_<ポート>.log。
Windows では、この道具が強制終了されても（道具の Python だけでも、子ごとでも）、描画・組み・撮影の bash・ゲームは一緒に止まる
（起こす物を「閉じたら中を止める」Job に入れる。#1900）。EXIT の後始末は走らないので、写し work/parallel/<ポート>/ は残り、次の回が消してから作り直す。
Linux では何もしない。
見本の nut が check（敷けていないか期待と違う物がある）を返したら、撮り終えた後にその行を出して終了コード 1 で終わる（#487）。
ng など ok・check で始まらない返り値は、撮る前に「撮影が失敗」で止まる。
"""
import argparse
import contextlib
import glob
import io
import math
import os
import re
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # addons/ami
REPO = os.path.dirname(os.path.dirname(HERE))
CODE_DIRS = (os.path.join(REPO, "tools", "blender"), os.path.join(HERE, "blender"))
sys.path[:0] = [os.path.join(HERE, "blender"), os.path.join(REPO, "tools", "blender")]
import catalog  # noqa: E402  踏切の組（Blender なしで読める）
import icon_info  # noqa: E402  アイコンの札の字の確かめ（描く前。#896）
import render_slots  # noqa: E402  親と一緒に子を止める Job（#1900）
from donor_dat import DONOR_DAT  # noqa: E402
import mcp_result  # noqa: E402  見本の報告の読み方（このスクリプトと同じ ingame/）
# 重なる下の way（対象の名前 glob → 名前）。ラウンドアバウトは一般道路の上に重ねる（ingame/scenic_sample.nut）
# 盛土の見本（ingame/embankment_sample.nut）は、盛土のほかに高架・壁・橋脚の desc が全部そろわないと何も敷かない（#621）。
# 下の way を描いて組まないと pak に入らず（256 はシートの無い dat を組まない）、見本は「desc=[missing]」で空のまま地面だけが写る。
# 名前は nut の RAIL_ELEV・ROAD_ELEV・ROAD_WALL・PIER。線路の壁 RAIL_WALL（ami_wall_rail_single）は 256 の描く対象ではなく（catalog.SCALED_WALL_SINGLES）、
# 基盤の版 ami_rail_ballast_base_single と一緒に描かれる。地面の線路・道路は見本が敷かないので挙げない。128 でも同じ下の way を描き、絵の新しさを確かめる
_EMBANKMENT_UNDER = ["ami_rail_ballast_elev_single", "ami_rail_ballast_base_single", "ami_road_general_elev_single", "ami_wall_road_single_arc", "ami_pier_rail"]
DEFAULT_UNDER = {"ami_mark_*": ["ami_road_general"], "ami_embankment_front": _EMBANKMENT_UNDER, "ami_embankment_back": _EMBANKMENT_UNDER}
START = time.time()
LOG = []


def say(msg):
    line = f"[shoot {time.strftime('%H:%M:%S')} +{int(time.time() - START)}s] {msg}"
    LOG.append(line)
    print(line, flush=True)


def rel_here(p):
    """表示用に HERE からの相対パスにする。別のドライブなど relpath が使えないときは絶対パスのまま（#862）"""
    try:
        return os.path.relpath(p, HERE)
    except ValueError:
        return p


def die(msg):
    say("止める: " + msg)
    sys.exit(1)


def run(cmd, env, timeout, log, cwd=HERE):
    """出力はファイルに向ける（子のゲームがパイプを握り続けるのを避ける）。終了コードを返す"""
    say("実行: " + " ".join(cmd))
    with open(log, "w", encoding="utf8", errors="replace") as f:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
        try:
            return p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            # 自分が起こした木を止める。起動役が先に終わったゲームは木に入らないが、この道具が終わるときに Job が止める（#1900）
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, env=dict(os.environ, MSYS_NO_PATHCONV="1"))
            else:
                p.kill()
            p.wait()
            say(f"時間切れ（{timeout}s）。ログ: {log}。写し work/parallel/<ポート>/ が残っていれば手で片付ける")
            return 124


PORT_WAIT = 90   # 起動の前に、使うポートが空くのを待つ上限の秒数（#606）


def parse_listening(text, port):
    """netstat -ano の出力から、port で LISTENING しているプロセスの PID を返す（#606）。
    sample_parallel.sh の pids と同じ読み方（ローカルアドレスの末尾が :port で、状態が LISTENING）"""
    pids = set()
    for line in text.splitlines():
        cols = line.split()
        if len(cols) >= 5 and cols[0].upper().startswith("TCP") and cols[3] == "LISTENING" and cols[1].endswith(f":{port}"):
            pids.add(cols[4])
    return sorted(pids)


def netstat_text():
    """netstat -ano の出力。読めなければ警告を出して空を返す（その回は「全部空き」に見えるので、見逃しに気づけるように）"""
    try:
        r = subprocess.run(["netstat", "-ano"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        say(f"警告: netstat を読めない（{e}）。ポートの空きを確かめられない")
        return ""
    text = r.stdout.decode("cp932", errors="replace")
    if r.returncode != 0 or not text.strip():
        say(f"警告: netstat が失敗か空（終了コード {r.returncode}）。ポートの空きを確かめられない")
    return text


def port_busy(port, text=None):
    """port で待ち受けているプロセスの PID の一覧（Windows）。text があればそれを読む（無ければ netstat を流す）。
    Windows 以外は、つながるかだけを見て ["?"] か []（#606）"""
    if os.name == "nt":
        return parse_listening(netstat_text() if text is None else text, port)
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return ["?"] if sock.connect_ex(("127.0.0.1", port)) == 0 else []


def process_name(pid):
    """PID のプロセスの名前（出せなければ ?）。止まった理由を出すのに使う"""
    if os.name != "nt" or not pid.isdigit():
        return "?"
    r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, env=dict(os.environ, MSYS_NO_PATHCONV="1"))
    out = r.stdout.decode("cp932", errors="replace").strip()
    return out.split(",")[0].strip('"') if out.startswith('"') else "?"


def wait_ports_free(base, jobs, limit=PORT_WAIT, poll=2.0, busy=port_busy, sleep=time.sleep, clock=time.time):
    """base から jobs 個のポートが空くまで待つ（#606）。前の回のゲームは、撮影が終わって bash が戻った後も、閉じきるまでポートを握っていることがある。
    limit 秒待っても空かなければ {ポート: [PID...]} を返す（空なら全部空いた）。busy・sleep・clock は確かめ用に差し替える"""
    ports = [base + i for i in range(jobs)]
    t0 = clock()
    waited = False
    while True:
        text = netstat_text() if (busy is port_busy and os.name == "nt") else None   # 1 回の確認で netstat は 1 回だけ流す
        held = {p: b for p in ports if (b := (busy(p, text) if text is not None else busy(p)))}
        if not held:
            if waited:
                say(f"ポートが空いた（{int(clock() - t0)}s 待った）")
            return {}
        if clock() - t0 >= limit:
            return held
        if not waited:
            say("ポートが使用中。前の回のゲームが閉じきるのを待つ（上限 " + str(int(limit)) + "s）: "
                + " ".join(f"{p}(PID {','.join(b)})" for p, b in held.items()))
            waited = True
        sleep(poll)


def tail(log, n=12):
    try:
        with open(log, encoding="utf8", errors="replace") as f:
            for line in f.read().splitlines()[-n:]:
                print("    | " + line)
    except OSError:
        pass


def sample_failures(out):
    """sample_parallel.sh が OUT に書いた見本の報告（report*.txt。1 台目の run_squirrel の返り値の全文）が check なら、失敗の行を返す（#487）。
    見本の nut は「check\\n<敷けなかった物の行>」の後ろに確かめた値の行を付けて返すので、それは除く（mcp_result.failure_lines）。
    ok・check で始まらない返り値は sample_parallel.sh が失敗にする。
    報告が 1 つも無ければ None（確かめられないので、呼ぶ側は成功にしない）"""
    found = []
    paths = sorted(glob.glob(os.path.join(out, "report.txt")) + glob.glob(os.path.join(out, "report_*.txt")))
    for path in paths:
        with open(path, encoding="utf8", errors="replace") as f:
            found += mcp_result.failure_lines(f.read())
    return list(dict.fromkeys(found)) if paths else None


def self_test():
    """sample_failures の読み方と、ポートの空きを待つ所の確かめ（check.sh から。ゲームは要らない）"""
    cases = [
        ({}, None),
        ({"report.txt": "ok\n[check] a\n"}, []),
        ({"report.txt": "check\nx desc=[missing]\nx desc=[missing]\n[info] i\n[v] v\n[check] c\n"}, ["x desc=[missing]"]),
        ({"report_snow.txt": "check\ny\n", "report_temperate.txt": "ok\n"}, ["y"]),
    ]
    for files, want in cases:
        with tempfile.TemporaryDirectory() as d:
            for name, body in files.items():
                with open(os.path.join(d, name), "w", encoding="utf8") as f:
                    f.write(body)
            got = sample_failures(d)
            if got != want:
                sys.exit(f"shoot.py --self-test: 失敗 {files!r}: {got!r} != {want!r}")
    # 表示用の相対パス（#862）: HERE 配下は相対、relpath が ValueError になる別のドライブは絶対パスのまま
    real_relpath = os.path.relpath
    try:
        def _other_drive(p, start=None):
            raise ValueError("path is on mount 'X:', start on mount 'E:'")
        os.path.relpath = _other_drive
        if rel_here("X:/x/a.png") != "X:/x/a.png":
            sys.exit("shoot.py --self-test: rel_here が別ドライブで絶対パスを返さない")
    finally:
        os.path.relpath = real_relpath
    if rel_here(os.path.join(HERE, "work", "a.png")) != os.path.join("work", "a.png"):
        sys.exit("shoot.py --self-test: rel_here が HERE 配下で相対パスを返さない")
    # 絵の古さ（#588）: 仮のリポジトリで、更新時刻を決めて確かめる。持ち出しと同じ「addons/ami/blender → 絵 → tools/blender」の順
    with tempfile.TemporaryDirectory() as d:
        own, sheet, tool = "addons/ami/blender/render.py", "addons/ami/src/s.png", "tools/blender/a.py"
        rnd = "addons/ami/blender/refine/round_monorail_straddle.py"
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

        def git(*args):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args],
                           cwd=d, env=env, check=True, capture_output=True, timeout=60)

        def write(rel, body, mtime):
            full = os.path.join(d, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf8") as f:
                f.write(body)
            os.utime(full, (mtime, mtime))

        def commit():
            git("add", ".")
            git("commit", "-qm", "c")

        def expect(label, stale, rel=sheet, family=None, ignore=frozenset(), ref=(3000.0, tool)):
            got = stale_reason(os.path.join(d, rel), ref, git_state(d), family, repo=d, ignore=ignore)
            if (got is not None) != stale:
                sys.exit(f"shoot.py --self-test: stale_reason（{label}）: {got!r}")

        write(own, "1\n", 1000)
        write(sheet, "1\n", 2000)
        write(tool, "1\n", 3000)
        git("init", "-q")
        commit()
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        expect("作りたて", False)
        write("addons/ami/src/new.png", "1\n", 2000)
        expect("手元で描いた絵（未追跡）", True, "addons/ami/src/new.png")
        os.remove(os.path.join(d, "addons/ami/src/new.png"))
        write(own, "22\n", 1500)
        expect("絵より前の未コミットの直し", False)
        write(own, "333\n", 2500)
        expect("絵より後の未コミットの直し", True)
        os.utime(os.path.join(d, own), (1000, 1000))
        commit()
        expect("コミットして描き直していない（持ち出しで絵より先に書かれる側）", True)
        write(sheet, "22\n", 2000)
        commit()
        expect("描き直してコミットした", False)
        write(tool, "22\n", 3000)
        write(sheet, "333\n", 2000)
        commit()
        expect("tools の直しと絵を一緒にコミットした", False)
        write(rnd, "1\n", 1000)
        commit()
        expect("ほかの系統の round の直し", False)
        expect("その系統の round の直し", True, family="monorail_straddle")
        null = "addons/ami/blender/refine/round_null.py"
        write(null, "1\n", 1000)
        commit()
        expect("鍵を持たない系統（round_null）は round_null の直しを数える", True, family="wave6")
        for fam, rel, want in (("monorail_straddle", null, False), ("wave6", null, True), (None, null, False), ("wave6", rnd, False)):
            if counts_as_code(rel, fam, repo=d) != want:
                sys.exit(f"shoot.py --self-test: counts_as_code（系統 {fam}、{rel}）が {want} でない")
        write(own, "4444\n", 1000)
        commit()
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        expect("origin/main に入ったコードは信じる", False)
        write(sheet, "55555\n", 2000)
        expect("手元で直した絵（変更あり）", True)
        git("checkout", "--", sheet)
        os.utime(os.path.join(d, sheet), (2000, 2000))
        write("tools/blender/new.py", "1\n", 2500)
        expect("未追跡のコード", True)
        os.remove(os.path.join(d, "tools/blender/new.py"))
        if stale_reason(os.path.join(d, sheet), (3000.0, tool), None, repo=d) is None:
            sys.exit("shoot.py --self-test: git で確かめられないのに通した")
        os.remove(os.path.join(d, tool))
        expect("コードを消した（未コミット）", True)
        # --ignore-code（#882）: 外した物の直しでは止まらず、外していない物が新しければ止まる。外しても絵が本当に古い（別のコードが新しい）なら止まる
        git("checkout", "--", tool)
        os.utime(os.path.join(d, tool), (2000, 2000))
        write(own, "6666666\n", 2500)
        expect("未コミットの直し（外さない）", True)
        cm = lambda ig: code_mtime(None, ig, dirs=[os.path.join(d, "tools/blender"), os.path.join(d, "addons/ami/blender")], repo=d)
        if cm(frozenset())[0] != 2500.0 or cm(frozenset({own}))[0] != 2000.0 or cm(frozenset({own, tool}))[0] != 0.0:
            sys.exit(f"shoot.py --self-test: code_mtime が ignore を守らない: {cm(frozenset())} {cm(frozenset({own}))}")
        expect("未コミットの直し（--ignore-code で外した）", False, ignore={own}, ref=(2400.0, tool))
        write("tools/blender/new.py", "1\n", 2500)
        expect("未追跡のコード（外さない）", True, ref=(2500.0, tool))
        expect("未追跡のコード（外した）", False, ignore={"tools/blender/new.py", own}, ref=(2400.0, tool))
        os.remove(os.path.join(d, "tools/blender/new.py"))
        write(tool, "7777777\n", 2600)
        expect("外していない別のコードも新しい", True, ignore={own}, ref=(2600.0, tool))
        git("checkout", "--", own, tool)
        os.utime(os.path.join(d, own), (1000, 1000))
        os.utime(os.path.join(d, tool), (2000, 2000))
        write(own, "88888888\n", 1000)
        commit()
        expect("コミットしたコードが絵より後（外さない）", True)
        expect("コミットしたコードが絵より後（外した）", False, ignore={own})
        write(tool, "99999999\n", 2000)
        commit()
        expect("外した物と外していない物を一緒にコミットし、絵は直前", True, ignore={own})
        write(sheet, "aaaaaaaaa\n", 2000)
        commit()
        expect("描き直した", False, ignore={own})
    # --ignore-code の値の検査（#882）: 描くコードの既存の .py だけ受ける
    for path, fam, ok in (("blender/refine/round.py", None, True), ("blender/refine/round_monorail_straddle.py", None, False), ("blender/refine/round_monorail_straddle.py", "monorail_straddle", True),
                          ("ingame/shoot.py", None, False), ("blender/nothing.py", None, False), ("blender/icon_font.bdf", None, False)):
        try:
            ignore_code_set([os.path.join(HERE, path)], fam)
            got = True
        except ValueError:
            got = False
        if got != ok:
            sys.exit(f"shoot.py --self-test: ignore_code_set({path!r}, {fam!r}) の受け入れが {got} （期待 {ok}）")
    # ラウンドの鍵に置き換えられる行（#612）: 字下げした行・コメントの中・別の名前の local・SUFFIX_X は数えない
    with tempfile.TemporaryDirectory() as d:
        nut = os.path.join(d, "a.nut")
        for text, want in (('local SUFFIX = "";\n', True), ('local SUFFIX = "";  // 説明\r\n', True), ('  local SUFFIX = "";\n', False), ('// local SUFFIX = ""\n', False),
                           ('local SUFFIX2 = "";\n', False), ('local suffix = "";\n', False), ('local X = 1;\n', False), ('', False)):
            with open(nut, "w", encoding="utf8", newline="") as f:
                f.write(text)
            if has_suffix_line(nut) != want:
                sys.exit(f"shoot.py --self-test: has_suffix_line({text!r}) != {want}")
    # --stop-vehicles の値（#614）: 渡さない・0・小数・上限は正しい。負・上限超え・nan・inf は誤り
    for v, bad in ((None, False), (0.0, False), (12.5, False), (600.0, False), (-1.0, True), (601.0, True), (float("nan"), True), (float("inf"), True)):
        if bool(stop_vehicles_error(v)) != bad:
            sys.exit(f"shoot.py --self-test: stop_vehicles_error({v!r}) の判定が違う")
    # 本物の nut（#612）: 名前の末尾を替える行がある見本と、無い見本
    for name, want in (("marking_sample", True), ("scenic_sample", True), ("surface_sample", False), ("embankment_sample", False)):
        if has_suffix_line(os.path.join(HERE, "ingame", name + ".nut")) != want:
            sys.exit(f"shoot.py --self-test: has_suffix_line({name}.nut) != {want}")
    # 盛土のシートの下の way（#621）: 盛土の見本が引く desc の名前（RAIL_ELEV・ROAD_ELEV・ROAD_WALL・PIER。RAIL_WALL は基盤の版と一緒に描かれる）が全部入り、256 で描ける対象であること
    nut_text = open(os.path.join(HERE, "ingame", "embankment_sample.nut"), encoding="utf8").read()
    want = {m.group(1) for m in re.finditer(r'^local (?:RAIL_ELEV|ROAD_ELEV|ROAD_WALL|PIER) = "([a-z0-9_]+)"', nut_text, re.M)}
    want = {"ami_rail_ballast_base_single" if n == "ami_wall_rail_single" else n for n in want} | {"ami_rail_ballast_base_single"}
    got = default_under(["ami_embankment_front"])
    if len(want) != 5 or set(got) != want or got != default_under(["ami_embankment_back"]):
        sys.exit(f"shoot.py --self-test: 盛土の下の way が nut と合わない（nut {sorted(want)}、下の way {got}）")
    scaled = set(catalog.SCALED_TARGETS)
    if any(n not in scaled for n in got + ["ami_embankment_front", "ami_embankment_back"]):
        sys.exit("shoot.py --self-test: 盛土の下の way に 256 で描けない対象がある")
    if default_under(["ami_mark_x"]) != ["ami_road_general"] or default_under(["ami_rail_ballast"]):
        sys.exit("shoot.py --self-test: DEFAULT_UNDER の当たり方が違う")
    # ポートが使用中かの読み方（#606）。UDP・別の状態・ポートの前方一致（47200 に 147200・472001）は数えない
    ns = ("  TCP    0.0.0.0:47200          0.0.0.0:0              LISTENING       1234\n"
          "  TCP    [::]:47200             [::]:0                 LISTENING       1234\n"
          "  TCP    127.0.0.1:47201        0.0.0.0:0              LISTENING       5678\n"
          "  TCP    127.0.0.1:47200        127.0.0.1:50000        ESTABLISHED     1234\n"
          "  TCP    127.0.0.1:47202        127.0.0.1:50001        TIME_WAIT       0\n"
          "  TCP    0.0.0.0:147200         0.0.0.0:0              LISTENING       99\n"
          "  UDP    0.0.0.0:47203          *:*                                    77\n")
    for port, want in ((47200, ["1234"]), (47201, ["5678"]), (47202, []), (47203, []), (47204, [])):
        got = parse_listening(ns, port)
        if got != want:
            sys.exit(f"shoot.py --self-test: parse_listening({port}): {got!r} != {want!r}")
    # 待つ所: 最初は使用中で、少し後に空く → 空くまで待って {} を返す。空かない → 上限で、握っているポートと PID を返す。最初から空き → 待たない
    now = [0.0]
    slept = []

    def clock():
        return now[0]

    def sleep(sec):
        slept.append(sec)
        now[0] += sec

    def busy_until(t_free, pid="1234"):
        return lambda p: [pid] if (p == 47210 and now[0] < t_free) else []

    saved = LOG[:]
    quiet = io.StringIO()
    try:
        with contextlib.redirect_stdout(quiet):
            got = wait_ports_free(47210, 2, limit=60, poll=2, busy=busy_until(6), sleep=sleep, clock=clock)
            if got != {} or slept != [2, 2, 2]:
                sys.exit(f"shoot.py --self-test: 空くのを待てない: {got!r} {slept!r}")
            slept.clear(); now[0] = 0.0
            got = wait_ports_free(47210, 2, limit=10, poll=2, busy=busy_until(1e9), sleep=sleep, clock=clock)
            if got != {47210: ["1234"]} or len(slept) != 5:
                sys.exit(f"shoot.py --self-test: 上限で止まらない: {got!r} {slept!r}")
            slept.clear(); now[0] = 0.0
            got = wait_ports_free(47210, 2, limit=10, poll=2, busy=lambda p: [], sleep=sleep, clock=clock)
            if got != {} or slept:
                sys.exit(f"shoot.py --self-test: 空いているのに待った: {got!r} {slept!r}")
    finally:
        LOG[:] = saved
    print(f"shoot.py --self-test: ok（{len(cases)} 件と、SUFFIX の行・ポートの待ち・絵の古さ）")


def ignore_key(path):
    """--ignore-code の比べ用の綴り（/ 区切り。Windows は大文字小文字も区別しない）"""
    return os.path.normcase(path).replace("\\", "/")


def counts_as_code(path, family=None, ignore=frozenset(), repo=REPO):
    """描くコードか。.py だけで、ラウンドの系統の描き分け（round_<系統>.py）は渡した系統のものだけ。
    鍵を持たない系統は共有の round_null.py を使う（#1076）ので、round_<系統>.py が無い系統には round_null.py も数える
    （数えないと、round_null.py の直しを、絵が古いと見つけられない。#1077）。
    ignore は --ignore-code で外した物（リポジトリからの / 区切りのパス。#882）"""
    fn = os.path.basename(path)
    if ignore_key(path) in ignore:
        return False
    if not fn.endswith(".py"):
        return False
    if not fn.startswith("round_"):
        return True
    if fn == f"round_{family}.py":
        return True
    own = os.path.join(repo, os.path.dirname(path), f"round_{family}.py")
    return fn == "round_null.py" and family is not None and not os.path.isfile(own)


def ignore_code_set(paths, family=None):
    """--ignore-code の値（HERE = addons/ami からの相対か絶対。--nut・--out と同じ）を、リポジトリからの / 区切りのパスの集合にする（#882）。
    確かめの対象（tools/blender/・addons/ami/blender/ の描くコード）にある既存の .py だけ受ける。誤りなら ValueError"""
    out = set()
    for p in paths:
        try:
            rel = os.path.relpath(os.path.join(HERE, p), REPO).replace("\\", "/")
        except ValueError:
            raise ValueError(f"{p}: 別のドライブにある")
        if not any(rel.startswith(c + "/") for c in GIT_CODE):
            raise ValueError(f"{p}: 確かめの対象（{' ・ '.join(GIT_CODE)} の下）の外にある")
        if not os.path.isfile(os.path.join(REPO, rel)):
            raise ValueError(f"{p}: ファイルが無い")
        if not counts_as_code(rel, family):
            raise ValueError(f"{p}: 描くコードとして数えていない物（.py でないか、ほかの系統の round_*.py）で、外す意味が無い")
        out.add(ignore_key(rel))
    return out


def code_mtime(family=None, ignore=frozenset(), dirs=None, repo=REPO):
    """描くコードの更新時刻の最新と、その file。見るのは tools/blender/ と addons/ami/blender/ の *.py だけ
    （設定の JSON など .py でない物は見ない。使われないコードの更新でも新しい側に倒れる＝誤って止まることはあっても、素通りはしない）。
    ラウンドの系統の描き分け（round_<系統>.py）は、渡した系統のものだけ見る。ignore の物は見ない（#882）"""
    best, who = 0.0, ""
    for d in dirs or CODE_DIRS:
        for root, subs, files in os.walk(d):
            subs[:] = [x for x in subs if x != "__pycache__"]
            for fn in files:
                p = os.path.join(root, fn)
                if counts_as_code(os.path.relpath(p, repo), family, ignore, repo):
                    m = os.path.getmtime(p)
                    if m > best:
                        best, who = m, os.path.relpath(p, repo)
    return best, who


GIT_CODE = ("tools/blender", "addons/ami/blender")


def git_lines(repo, *args):
    """repo で git を流し、-z の出力を分けて返す。失敗は OSError"""
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    r = subprocess.run(["git", *args], cwd=repo, env=env, capture_output=True, timeout=120)
    if r.returncode != 0:
        raise OSError(r.stderr.decode("utf8", errors="replace").strip())
    return [x.strip("\n") for x in r.stdout.decode("utf8", errors="replace").split("\0") if x.strip()]


def git_state(repo=REPO):
    """(origin/main との分かれ目, 未コミット・未追跡のコード, コミットしたままの絵)。パスはリポジトリからの / 区切り。
    git で確かめられなければ None（#588）"""
    sheets = ("addons/ami/src", "addons/ami/src256")
    try:
        base = git_lines(repo, "merge-base", "origin/main", "HEAD")[0].strip()
        loose = git_lines(repo, "diff", "--name-only", "--no-renames", "-z", "HEAD", "--", *GIT_CODE)
        loose += git_lines(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", *GIT_CODE)
        tracked = git_lines(repo, "ls-files", "-z", "--", *sheets)
        dirty = git_lines(repo, "diff", "--name-only", "--no-renames", "-z", "HEAD", "--", *sheets)
    except (OSError, IndexError, subprocess.TimeoutExpired) as e:
        say(f"警告: git で確かめられない（{e}）。絵は全部のコードの更新時刻と比べる")
        return None
    return base, set(loose), set(tracked) - set(dirty)


def stale_reason(path, all_ref, state, family=None, repo=REPO, ignore=frozenset()):
    """絵 path が古ければ理由（「…より前」など）を、新しければ None を返す（#588）。all_ref は code_mtime の返り値。
    ignore は --ignore-code で外したコード（#882）"""
    mtime = os.path.getmtime(path)
    if mtime >= all_ref[0]:
        return None

    def older(code, t):
        return f"{code} より前（{time.strftime('%H:%M:%S', time.localtime(mtime))} < {time.strftime('%H:%M:%S', time.localtime(t))}）"

    sheet = os.path.relpath(path, repo).replace("\\", "/")
    if state is None or sheet not in state[2]:
        return older(all_ref[1], all_ref[0])
    base, loose, _ = state
    for p in sorted(x for x in loose if counts_as_code(x, family, ignore, repo)):
        full = os.path.join(repo, p)
        if not os.path.exists(full):
            return f"消した {p}（未コミット）より前"
        if os.path.getmtime(full) > mtime:
            return older(p + "（未コミット）", os.path.getmtime(full))
    try:
        # 分かれ目より後で、絵を最後に変えたコミットに入っていないコミットが触ったコード
        last = git_lines(repo, "log", "-1", "--format=%H", "HEAD", "--", sheet)[0].strip()
        names = git_lines(repo, "log", "--format=", "--name-only", "--no-renames", "--diff-merges=c", "-z",
                          "HEAD", "^" + base, "^" + last, "--", *GIT_CODE)
    except (OSError, IndexError, subprocess.TimeoutExpired) as e:
        say(f"警告: git で確かめられない（{e}）")
        return older(all_ref[1], all_ref[0])
    newer = sorted(x for x in names if counts_as_code(x, family, ignore, repo))
    if newer:
        return f"{newer[0]} を直したコミットより前（絵が描き直されていない）"
    return None


def stop_vehicles_error(sec):
    """--stop-vehicles の値の検査（#614）。None（渡さない）は正しい。誤りなら理由、正しければ空を返す"""
    if sec is None or (math.isfinite(sec) and 0 <= sec <= 600):
        return ""
    return "--stop-vehicles は 0 以上 600 以下の秒数"


def has_suffix_line(nut_path):
    """見本の nut が、ラウンドの名前の末尾を替える行（行頭の `local SUFFIX = `）を持つか（#612）。
    sample_parallel.sh は、この行を `--round` の鍵（_round<鍵>）に置き換える（字下げした行には当たらない）。無い nut では置き換えが効かず、
    前の回と同じ名前のまま黙って撮れてしまう"""
    with open(nut_path, encoding="utf8", errors="replace") as f:
        return any(re.match(r"local SUFFIX = ", line) for line in f)


def sheets_of(dat_path):
    """dat が指すシートの名前（round.py と同じ読み方）"""
    with open(dat_path, encoding="utf8") as f:
        return sorted(set(re.findall(r"=\s*>?\s*(ami_[a-z0-9_]+)\.\d", f.read())))


def dats_of(src_dir, name):
    """対象のシート name を組む dat。同じ名前の dat があればそれだけ。無ければ（踏切など、シート名と dat の名前が違う物）このシートを指す dat の全部"""
    own = os.path.join(src_dir, name + ".dat")
    if os.path.exists(own):
        return [own]
    return [d for d in sorted(glob.glob(os.path.join(src_dir, "ami_*.dat"))) if name in sheets_of(d)]


def default_under(targets):
    """DEFAULT_UNDER の、対象に当たる下の way（名前の glob は * だけ）"""
    under = []
    for pat, names in DEFAULT_UNDER.items():
        if any(re.fullmatch(pat.replace("*", ".*"), t) for t in targets):
            under += [n for n in names if n not in under]
    return under


def crossing_under(sheet):
    """踏切のシートの下の way（その踏切の dat が組にする way の全部と、道路の踏切では専用の踏切を持たない線路。見本でもその way を敷く）。踏切のシートでなければ空"""
    names = []
    for track, road in catalog.CROSSINGS.values():
        if catalog.crossing_sheet(road) == sheet:
            names += [road.way, track.way]
    for track, road in catalog.STREET_CROSSINGS.values():
        if catalog.crossing_sheet(road) == sheet:
            names += [road.way, track.way]
    for track, road in catalog.SIDEWALK_CROSSINGS.values():   # 歩道の踏切（#1373）。道は道路の属性の歩道 4 物と、その絵の歩道
        if catalog.crossing_sheet(road) == sheet:
            names += [track.way, *catalog.SIDEWALK_ROADS.values(), *catalog.SIDEWALK_ROADS]
    if names:   # crossing_sample.nut は専用の踏切を持たない線路（木まくらぎ。#476）も敷く
        names += [t.way for t in catalog.TRACKS if not t.crossing]
    for way in catalog.CANAL_CROSSINGS.values():
        if catalog.canal_crossing_sheet(way) == sheet:
            names += [catalog.CANAL, way.way]
    return list(dict.fromkeys(names))


def git_bash():
    """Git for Windows の bash（PATH の bash は WSL のことがあり、/mnt/ のパスになって動かない）。環境変数 GIT_BASH で替えられる。
    autocrlf=true の持ち出しでは .sh が CRLF なので、呼ぶ側が -o igncr を付ける"""
    if os.environ.get("GIT_BASH"):
        return os.environ["GIT_BASH"]
    import shutil
    roots = [r"C:\Program Files\Git"]
    g = shutil.which("git")
    d = os.path.dirname(g) if g else ""
    while d and os.path.dirname(d) != d:   # git.exe の親をたどる（<Git>\cmd・<Git>\mingw64\bin のどちらでも <Git> に着く）
        roots.insert(0, d)
        d = os.path.dirname(d)
    for root in roots:
        for rel in ("bin", os.path.join("usr", "bin")):
            p = os.path.join(root, rel, "bash.exe")
            if os.path.exists(p):
                return p
    die("Git for Windows の bash が見つからない（環境変数 GIT_BASH で渡す。PATH の bash は WSL のことがある）")


def main():
    ap = argparse.ArgumentParser(prog="shoot.py", allow_abbrev=False, description="描く → 組む → 撮るを 1 本で流す（#455）。docstring 参照")
    ap.add_argument("targets", nargs="+", help="描く対象（render.py の SHEETS の名前）")
    ap.add_argument("--size", type=int, choices=(128, 256), default=128, help="pak の大きさ（SHEET_PAK_SIZE）")
    ap.add_argument("--under", nargs="*", default=None, help="重なる下の way の名前。既定は DEFAULT_UNDER（ami_mark_* → ami_road_general、盛土 → 高架・壁・橋脚）と、踏切のシートは組の way の全部。渡すと既定の代わりになる（挙げない way は描かず、確かめもしない）。無いなら --under だけ渡す")
    ap.add_argument("--family", help="ラウンドの系統（AMI_FAMILY）。--round と一緒に渡す")
    ap.add_argument("--round", dest="round_key", help="ラウンドの試しの鍵（128 だけ）")
    ap.add_argument("--no-draw", action="store_true", help="描かない（絵が新しいかの確かめは行う）")
    ap.add_argument("--ignore-code", action="append", default=[], metavar="パス",
                    help="絵の新しさの確かめから外すコード（tools/blender/・addons/ami/blender/ の .py。何度でも渡せる）。描かないコードだけを直した（round.py の FAMILIES の登録だけ、など）のに古いと止まるときに、直した物を名指しで外す。外した物と理由は PR に書く。ほかのコードが絵より新しければ今までどおり止まる（#882）")
    ap.add_argument("--game-dir", required=True, help="検証用のフォルダ（addon_check。写して使う）")
    ap.add_argument("--base-port", type=int, required=True, help="割り当てられたポートの範囲の先頭（既定を持たない）")
    ap.add_argument("--jobs", type=int, default=2, help="同時に撮るゲームの台数（既定 2）")
    ap.add_argument("--nut", default="ingame/sample.nut")
    ap.add_argument("--spots", help="撮る区画（sample_spots.sh の SPOTS。例 RA:6:6）")
    ap.add_argument("--seasons", help="SEASONS（例 temperate:20:20 snow:532:20）")
    ap.add_argument("--pak", help="ゲームに入れる pak（既定は dist/ami.pak か dist256/ami.pak）")
    ap.add_argument("--pakset-src", help="256: pak256poc の場所（ジャンクションにする）")
    ap.add_argument("--stop-vehicles", type=float, metavar="秒", help="車両を止めて撮る（#614）。見本を敷いて SETTLE（5 秒）の後、さらにこの秒数走らせてから debug.set_game_speed(0) で（本体は 0 を 1 にするので等速の 1/16 に）落とし、撮り終えたら等速に戻す。前後で同じ秒数なら車両はほぼ同じ位置に止まる")
    ap.add_argument("--out", help="撮った画像の場所（既定 work/shoot<大きさ>）")
    a = ap.parse_args()

    if bool(a.family) != bool(a.round_key):
        ap.error("--family と --round は一緒に渡す")
    if a.round_key and a.size != 128:
        ap.error("ラウンドの試し（round.py）は 128 だけ。256 は本番のシートで流す")
    if a.round_key:   # 描く前に止める（SUFFIX の行が無い nut では、ラウンドの名前に置き換わらない。#612）
        nut_path = os.path.join(HERE, a.nut)
        if not os.path.isfile(nut_path):
            ap.error(f"--nut の見本が無い: {a.nut}")
        if not has_suffix_line(nut_path):
            ap.error(f"--round は、行頭に `local SUFFIX = \"\";` を持つ見本の nut だけで使える（{a.nut} には無い）。"
                     "SUFFIX が効かず、前の回と同じ名前のまま撮れてしまうため止める。nut に SUFFIX の行を足して名前の引き方に使うか（例: ingame/marking_sample.nut）、"
                     "--family・--round を外して本番の絵で撮る")
    if a.size == 256 and not a.pakset_src:
        ap.error("256 は --pakset-src（pak256poc の場所）が要る")
    if a.jobs < 1:
        ap.error("--jobs は 1 以上")
    err = stop_vehicles_error(a.stop_vehicles)
    if err:
        ap.error(err)
    try:
        ignore = ignore_code_set(a.ignore_code, a.family)
    except ValueError as e:
        ap.error(f"--ignore-code {e}")
    # この道具が強制終了されても、起こした bash とゲームを残さない（起動役が先に終わったゲームも Job には入っている）。ほかの OS では何もしない
    if not render_slots.kill_children_with_parent() and os.name == "nt":
        say("警告: Job に入れられない。この道具を強制終了すると、ゲームが残りうる")
    src = "src" if a.size == 128 else "src256"
    dist = "dist" if a.size == 128 else "dist256"
    out = a.out or f"work/shoot{a.size}"
    under = a.under
    if under is None:
        under = default_under(a.targets)
        for t in a.targets:
            under += [n for n in crossing_under(t) if n not in under]
    all_sheets_targets = list(a.targets) + [u for u in under if u not in a.targets]
    os.makedirs(os.path.join(HERE, "work"), exist_ok=True)
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    if a.size == 256:
        env["SHEET_PAK_SIZE"] = "256"
    else:
        env.pop("SHEET_PAK_SIZE", None)
    env.pop("BUILD_SKIP_MISSING", None)
    if a.round_key:
        env["AMI_FAMILY"] = a.family
        env["AMI_ROUND"] = a.round_key
        # ラウンド 0 は描かずに今の src/ の絵を使う（round.py）
        sheet_dir = os.path.join(HERE, src if a.round_key == "0" else os.path.join("work", "rounds", a.family, f"round{a.round_key}", "src"))
        if a.round_key == "0":
            a.no_draw = True
    else:
        sheet_dir = os.path.join(HERE, src)
    say(f"大きさ {a.size}、対象 {' '.join(a.targets)}、下の way {' '.join(under) or '-'}"
        + (f"、ラウンド {a.family}/{a.round_key}" if a.round_key else ""))

    # 1. 描く
    t0 = time.time()
    if not a.no_draw:
        icon_info.stop_on_missing_glyphs(icon_info.read_dat(p) for p in sorted(glob.glob(os.path.join(HERE, "src", "*.dat")))
                                         if os.path.basename(p) != DONOR_DAT)   # アイコンの札の字が無いと描いた後に止まる。先に止める（#896）
    if a.no_draw:
        say("描く手順を飛ばす（--no-draw）")
    else:
        # ラウンドは対象だけを描く（下の way は本番の絵を使う）。本番は下の way も描く
        draw = a.targets if a.round_key else all_sheets_targets
        cmd = [sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "blender", "render_parallel.py")]
        if a.round_key:
            cmd += ["--entry", os.path.join("blender", "refine", "round.py")]
        # 踏切のシートは下の way のセルを写すので、ほか（下の way など）を描き終えてから描く
        later = [t for t in draw if crossing_under(t)]
        for part, log in (([t for t in draw if t not in later], "shoot_draw.log"), (later, "shoot_draw_crossing.log")):
            if not part:
                continue
            rc = run(cmd + part, env, 3600, os.path.join(HERE, "work", log))
            tail(os.path.join(HERE, "work", log), 6)
            if rc != 0:
                die(f"描画が失敗（終了コード {rc}）。work/{log}")
        say(f"描いた（{int(time.time() - t0)}s）")

    # 2. 絵が揃い、直したコードより新しいかを確かめる
    all_ref = code_mtime(a.family, ignore)
    if ignore:
        say("絵の新しさの確かめから外したコード（--ignore-code。描く物に効かない前提）: " + " ".join(sorted(ignore)))
    state = git_state()
    problems = []
    check = []   # (名前, シートの場所)
    for t in a.targets:
        check.append((t, sheet_dir))
    for u in under:
        check.append((u, os.path.join(HERE, src)))   # 下の way は本番のシート
    # dat は今のコードで出し直してから読む（組む手順と同じ大きさ。128 も流さないと古い dat のまま撮る。#588）
    if run([sys.executable, "-X", "utf8", os.path.join("blender", "ami_dat.py")], env, 600, os.path.join(HERE, "work", "shoot_dat.log")) != 0:
        tail(os.path.join(HERE, "work", "shoot_dat.log"))
        die("ami_dat.py が失敗")
    used = []   # (シートの名前, 場所)。組んだ pak の新しさを見るのにも使う
    for name, sdir in check:
        dats = dats_of(os.path.join(HERE, src), name)
        if not dats:
            problems.append(f"{name}: dat が無い（{src}/{name}.dat も、このシートを指す dat も無い。ami_dat.py）")
            continue
        for sheet in sorted({s for d in dats for s in sheets_of(d)}):
            used.append((sheet, sdir))
            p = os.path.join(sdir, sheet + ".png")
            if a.round_key and not os.path.exists(p):
                p = os.path.join(HERE, src, sheet + ".png")   # ラウンドで描かなかったシートは src/ のものが入る（round.py の _pack）
            if not os.path.exists(p):
                problems.append(f"絵が無い: {rel_here(p)}（{name} の dat が指す）")
            elif reason := stale_reason(p, all_ref, state, a.family, ignore=ignore):
                problems.append(f"絵が古い: {rel_here(p)} は {reason}。"
                                + ("ラウンド 0 は描けない。本番の絵を、--family・--round を外して流して描き直す" if a.round_key == "0" else "--no-draw を外して描き直す"))
    if problems:
        for p in problems:
            say("  " + p)
        die("絵が揃っていないか古い（上）。描いてから組む")
    say(f"絵を確かめた（対象と下の way のシート。コードの最新は {all_ref[1]}）")

    # 3. 組む
    t1 = time.time()
    if a.size == 256:
        env["BUILD_SKIP_MISSING"] = "1"   # 絵が揃っていると確かめた。ほかの物（描いていない 256 の物）は組まない
    if run([sys.executable, "-X", "utf8", os.path.join("pack", "build.py")], env, 1800, os.path.join(HERE, "work", "shoot_build.log")) != 0:
        tail(os.path.join(HERE, "work", "shoot_build.log"))
        die("build.py が失敗")
    base_pak = os.path.join(HERE, a.pak or os.path.join(dist, "ami.pak"))
    if not os.path.exists(base_pak):
        die(f"pak が無い: {base_pak}")
    extra = ""
    if a.round_key:
        if run([sys.executable, "-X", "utf8", os.path.join("blender", "refine", "round.py"), a.round_key], env, 900, os.path.join(HERE, "work", "shoot_round.log")) != 0:
            tail(os.path.join(HERE, "work", "shoot_round.log"))
            die("round.py が失敗")
        extra = subprocess.check_output([sys.executable, "-X", "utf8", os.path.join("blender", "refine", "round.py"), "--pak-path", a.round_key],
                                        cwd=HERE, env=env, timeout=60).decode("utf8", errors="replace").strip()
        if not os.path.exists(os.path.join(HERE, extra)):
            die(f"ラウンドの pak が無い: {extra}")
    newest_sheet = max(os.path.getmtime(p) for p in (os.path.join(sdir, s + ".png") if os.path.exists(os.path.join(sdir, s + ".png"))
                                                      else os.path.join(HERE, src, s + ".png") for s, sdir in used))
    for p in (base_pak, os.path.join(HERE, extra) if extra else None):
        if p and os.path.getmtime(p) < newest_sheet:
            die(f"pak が絵より古い: {p}")
    say(f"組んだ（{int(time.time() - t1)}s）: {rel_here(base_pak)} {extra}".rstrip())

    # 4. 撮る
    t2 = time.time()
    env.pop("BUILD_SKIP_MISSING", None)
    fwd = lambda s: s.replace("\\", "/")   # bash に渡すパスは / 区切り
    pak_arg = rel_here(base_pak)   # 別のドライブの絶対パスなら絶対パスのまま
    # 前の回のゲームが閉じきるのを待つ（#606）。止まったときに前の画像が残るよう、画像を消す前に
    held = wait_ports_free(a.base_port, a.jobs)
    if held:
        for p, pids in held.items():
            say(f"  ポート {p}: " + ", ".join(f"PID {x}（{process_name(x)}）" for x in pids))
        die(f"ポートが {PORT_WAIT}s 待っても空かない（上）。前のゲームが残っているなら、その PID を閉じるか、--base-port を替える")
    for old_png in glob.glob(os.path.join(HERE, out, "*.png")):   # 前の撮影の画像を残さない（古い画像の判定に混ざる）
        os.remove(old_png)
    env.update({"GAME_DIR": fwd(a.game_dir), "BASE_PORT": str(a.base_port), "JOBS": str(a.jobs), "NUT": fwd(a.nut), "OUT": fwd(out),
                "PAK": fwd(pak_arg)})
    if a.stop_vehicles is not None:
        env["STOP_VEHICLES"] = f"{a.stop_vehicles:g}"
    else:
        env.pop("STOP_VEHICLES", None)   # 環境に残っていた値で、意図せず止めない
    if a.spots:
        env["SPOTS"] = a.spots
    if a.seasons:
        env["SEASONS"] = a.seasons
    if a.size == 256:
        env["PAKSET"] = "pak256poc"
        env["PAKSET_SRC"] = fwd(a.pakset_src)
    if a.round_key:
        env["SUFFIX"] = f"_round{a.round_key}"
        env["EXTRA_PAKS"] = extra.replace("\\", "/")
    glog = os.path.join(HERE, "work", f"shoot_{a.base_port}.log")
    rc = run([git_bash(), "-o", "igncr", "ingame/sample_parallel.sh"], env, 1500, glog)
    tail(glog, 30)
    if rc != 0:
        die(f"撮影が失敗（終了コード {rc}）。{glog}")
    shots = sorted(glob.glob(os.path.join(HERE, out, "*.png")))
    old = [s for s in shots if os.path.getmtime(s) < t2]
    if not shots or old:
        die(f"撮った画像が無いか古い: {out}")
    say(f"撮った（{int(time.time() - t2)}s）: {out} に {len(shots)} 枚")
    for s in shots:
        say("  " + rel_here(s).replace("\\", "/"))
    say(f"全部で {int(time.time() - START)}s")
    failures = sample_failures(os.path.join(HERE, out))
    if failures is None:
        die(f"見本の報告が読めない（敷けたかを確かめられない）。{glog}")
    if failures:   # 画像は撮れているが、敷けていないか期待と違う物がある
        say(f"見本の check が失敗（{len(failures)} 件。全文は {out}/report*.txt）:")
        for x in failures:
            say("  " + x)
        die("見本に敷けていないか期待と違う物がある（上）")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        main()
