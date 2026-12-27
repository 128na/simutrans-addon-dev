"""シートを Blender の別々のプロセスで同時に描く（Blender は使わず、ふつうの Python で動かす）。

使い方（アドオンのディレクトリで）:
    python -X utf8 ../../tools/blender/render_parallel.py [--jobs 16] [--entry blender/render.py] [--blender <blender の実行ファイル>] 対象1 対象2 ...

全対象の名前だけを出す（描かない。1 行に 1 つ。--shard i/n を付けるとその組だけ。#781）:
    python -X utf8 ../../tools/blender/render_parallel.py --list [--entry blender/render.py]

対象は --entry の入口（既定 blender/render.py）の対象と同じ名前（track・track_wall_back など）。アドオンのディレクトリで動かす（入口が今の場所に無ければ、何も書かずに終了コード 2 で止まる。#512）。対象ごとに 1 プロセスで、同時に動かすのは --jobs 個まで（既定は sheet_settings.JOBS）。
シートを分けて同時に描くと速い（全 28 枚を 16 並列で約 5 分。2026-11-17）。
同時に動く Blender の数は、マシン全体で共有する描画の枠（--slots。既定は sheet_settings.SLOTS = 論理コア数 − 4）でも抑える。
ほかの作業者（別の worktree・セッション）の render_parallel.py と枠を融通し合い、空きが無ければ空くまで待つ（render_slots.py。#74）。
--jobs はこの回だけの上限で、枠はマシン全体の上限。止めたり落ちたりした回の枠は OS が返し、その回の Blender も止まる。
Blender のプロセスは優先度「低」で起動する（--priority。既定は sheet_settings.PRIORITY）。ほかの作業が重くならないようにするため。
ほかの対象が書いたシートを読む対象（踏切など）は、入口の隣の render_after.py が挙げる先の対象が終わってから始める（render_order.py。#539）。
先の対象が失敗したら、始めずに失敗にする。
同じ対象を、別の回が同時に描かない（render_busy.py。#949）。渡した対象のどれかをほかの回が描画中なら、何も描かずに
対象の名前と相手の PID を出して 1 で終わる。止めるのは同じ作業ツリー・大きさ・出力先の回だけで、回が終われば（落ちても）印は外れる。
--shard は、--list --shard i/n で出した組の名前に重ねると 1/n² しか描かないので、描く前に止める（終了コード 2。#953）。
ログは work/render_<対象>.log（round.py などの環境変数で出力先が変わる入口は work/render_logs/<出力先>/。済みの印も出力先ごと。#886）。終わったら、失敗した対象（終了コードが 0 でないか、ログに Traceback がある）を出して 1 で終わる。
--skip-existing（別名 --resume）を付けると、前の回に描き終えた対象を飛ばす。描くコード・設定・出力の PNG が変わった対象と、
先に描く対象を描き直す対象は飛ばさない（印の決まりは render_done.py。#571）。

時間の見方（遅いときに、枠の順番待ちか Blender の失速かを分ける。#30）:
- 対象ごとの行 `[render] <対象>: ok (<開始からの秒>s) 待ち <秒>s 描画 <秒>s CPU <秒>s`
  - 待ち: --jobs の上限では動かせたのに、枠が無くて始められなかった秒（上限そのものによる順番待ちは数えない）
  - 描画: Blender を起こしてから終わりを拾うまでの秒（拾いは 1 秒ごと）
  - CPU: 起こした Blender が使った CPU の秒（Windows だけ。ほかは -）。render.py がアイコンのために起こす子の Blender は含まない。
    描画の秒だけ増えて CPU の秒が変わらなければ、ほかのプロセスに CPU を取られている
- 開始と終わりの時刻と、待ち・描画の合計は、最後の done の行の前に出す
"""
import argparse
import glob
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell_dirs  # noqa: E402
import render_busy  # noqa: E402
import render_done  # noqa: E402
import render_order  # noqa: E402
import render_slots  # noqa: E402
import sheet_settings  # noqa: E402

HERE = os.getcwd()  # アドオンのディレクトリ

ap = argparse.ArgumentParser()
ap.add_argument("--jobs", type=int, default=sheet_settings.JOBS, help="同時に描くプロセスの数（既定は sheet_settings.JOBS。環境変数 SHEET_JOBS）")
ap.add_argument("--entry", default=os.path.join("blender", "render.py"), help="アドオンの入口（アドオンのディレクトリからの相対）")
ap.add_argument("--blender", default=sheet_settings.BLENDER, help="Blender の実行ファイル（既定は環境変数 SHEET_BLENDER、無ければ PATH の blender）")
ap.add_argument("--priority", choices=("low", "below_normal", "normal"), default=sheet_settings.PRIORITY,
                help="Blender のプロセスの優先度（既定は sheet_settings.PRIORITY = low。環境変数 SHEET_PRIORITY）")
ap.add_argument("--slots", type=int, default=sheet_settings.SLOTS,
                help="マシン全体で共有する描画の枠の合計（既定は sheet_settings.SLOTS = 論理コア数 − 4。環境変数 SHEET_SLOTS）")
ap.add_argument("--slot-dir", default=sheet_settings.SLOT_DIR, help="描画の枠を数える共有の場所（環境変数 SHEET_SLOT_DIR）")
ap.add_argument("--skip-existing", "--resume", action="store_true", dest="skip_existing",
                help="描き終えた対象を飛ばす（止まった回の続き。描くコードや出力が変わった対象は描き直す。render_done.py。#571）")
ap.add_argument("--shard", metavar="i/n", help="対象を n 組に分け、i 番目（1 から）だけ描く。先に描く対象（render_after.py）を持つ物を後ろに回し、連続で n 個に割る。組は 1 から順に流す（先に描く対象は同じ組か前の組。後の組にあれば失敗）")
ap.add_argument("--list", action="store_true", dest="list_targets",
                help="入口の全対象の名前を 1 行に 1 つ出して終わる（描かない。Blender は使う。--shard を付けるとその組だけ）")
ap.add_argument("targets", nargs="*")
args = ap.parse_args()
args.targets = [t.strip() for t in args.targets]  # Windows の出力を貼ると行末の \r が付く（#1077）
if args.list_targets and args.targets:
    ap.error("--list は対象を渡さずに使う")
if not args.list_targets and not args.targets:
    ap.error("描く対象を 1 つ以上渡す（全対象の名前は --list）")
if args.shard is not None:
    try:
        _i, _n = (int(x) for x in args.shard.split("/"))
        if not 1 <= _i <= _n:
            raise ValueError
    except ValueError:
        ap.error(f"--shard は i/n（1 <= i <= n の整数）: {args.shard!r}")
if args.jobs < 1 or args.slots < 1:
    ap.error(f"--jobs と --slots は 1 以上: jobs={args.jobs} slots={args.slots}")
if args.priority not in ("low", "below_normal", "normal"):  # choices は既定値（SHEET_PRIORITY）を検査しない
    ap.error(f"SHEET_PRIORITY は low・below_normal・normal のどれか: {args.priority}")
# Blender は --python のファイルが無くても終了コード 0 で終わるので、呼ぶ場所が違うと何も描かずに ok になる（#475）。
# 何か書く前（work/ を作る前）に止める
if not os.path.isfile(os.path.join(HERE, args.entry)):
    ap.error(f"入口 {args.entry} が今の場所に無い: {HERE}。アドオンのディレクトリ（addons/ami など）で呼ぶ")
if not args.blender:
    ap.error(sheet_settings.BLENDER_HELP)


def priority_opts(level):
    """Popen に渡す、プロセスの優先度を下げる引数。Windows は優先度クラス（タスクマネージャーの「低」「通常以下」）、ほかは nice 値"""
    if level == "normal":
        return {}
    if os.name == "nt":
        return {"creationflags": subprocess.IDLE_PRIORITY_CLASS if level == "low" else subprocess.BELOW_NORMAL_PRIORITY_CLASS}
    nice = 19 if level == "low" else 10
    return {"preexec_fn": lambda: os.nice(nice)}


POPEN_PRIORITY = priority_opts(args.priority)


def list_names():
    """入口の全対象の名前（list_targets.py。何も書かない）。取れなければ Blender の出力を出して終わる"""
    lister = os.path.join(os.path.dirname(os.path.abspath(__file__)), "list_targets.py")
    p = subprocess.run([args.blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", lister, "--", args.entry],
                       cwd=HERE, capture_output=True, **POPEN_PRIORITY)
    text = p.stdout.decode("utf-8", errors="replace")
    names = [line[len("[target] "):].strip() for line in text.splitlines() if line.startswith("[target] ")]
    if p.returncode != 0 or not names:
        sys.stderr.buffer.write(p.stdout + p.stderr)
        raise SystemExit(f"[render] 対象の名前を取れない（Blender の終了コード {p.returncode}、{len(names)} 件）")
    return names


def cpu_seconds(p):
    """終わったプロセスが使った CPU の秒（ユーザー + カーネル）。取れなければ None（時間の表示のためだけなので、描画は止めない）。

    Windows は、Popen がプロセスのハンドルを持ち続けるので、終わった後でも GetProcessTimes で読める。
    """
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        ft = ctypes.POINTER(wintypes.FILETIME)
        k32.GetProcessTimes.argtypes = (wintypes.HANDLE, ft, ft, ft, ft)
        k32.GetProcessTimes.restype = wintypes.BOOL
        times = [wintypes.FILETIME() for _ in range(4)]  # 作成・終了・カーネル・ユーザー
        if not k32.GetProcessTimes(int(p._handle), *(ctypes.byref(t) for t in times)):
            return None
        return sum((t.dwHighDateTime << 32 | t.dwLowDateTime) for t in times[2:]) / 1e7  # 100 ナノ秒単位
    except Exception:
        return None


def now_text():
    return time.strftime("%Y-%m-%d %H:%M:%S")


after = render_order.load_after(os.path.join(HERE, args.entry))
if args.list_targets:
    names = list_names()
    if args.shard is not None:
        names = render_order.shard_targets(names, after, _i, _n)[0]
    sys.stdout.reconfigure(newline="\n")  # bash の $(...) に CR を混ぜない
    for name in names:
        print(name)
    sys.exit(0)
if args.shard is not None:
    # --list --shard i/n の組の名前に --shard i/n を重ねた呼び方を止める（#953）。全対象の名前を取るので Blender を 1 回起こす。
    # 入口は run_targets を呼ぶ物に限る（呼ばない入口は、一覧のつもりで描いてしまう。list_targets.py）
    begun = time.time()
    everything = list_names()
    mine = render_order.shard_targets(everything, after, _i, _n)[0]
    print(f"[render] --shard の二重がけを確かめた（{time.time() - begun:.0f}s）", flush=True)
    if set(args.targets) == set(mine) and set(mine) != set(everything):
        ap.error(f"渡した対象は --list --shard {_i}/{_n} の組そのもの。--shard {_i}/{_n} を重ねると 1/{_n * _n} しか描かない。"
                 f"全対象の名前（--list）に --shard {_i}/{_n} を付けるか、--list --shard {_i}/{_n} の名前だけを --shard なしで渡す")
    args.targets, _late = render_order.shard_targets(args.targets, after, _i, _n)
    print(f"[render] --shard {_i}/{_n}: {len(args.targets)} 対象（{' '.join(args.targets) or 'なし'}）", flush=True)
    if _late:  # 並べ方で必ず前の組になるはずだが、念のため（先に描く対象が後の組にあると、古いシートを読む）
        raise SystemExit(f"[render] 先に描く対象が後の組にある: {' '.join(_late)}")
os.makedirs(os.path.join(HERE, "work"), exist_ok=True)
# 印は回が終わるまで持つ（描き終えた対象も。後の対象がそのシートを読むことがある）。busy_marks は持ち続けるための名前
busy_marks, busy = render_busy.acquire(HERE, sheet_settings.PAK_SIZE, render_busy.output_name(
    HERE, args.entry, os.environ), args.targets)
if busy:
    raise SystemExit("[render] ほかの回が描画中の対象があるので、何も描かずに止める（相手が終わるのを待つ）: "
                     + ", ".join(f"{t}（PID {pid}）" for t, pid in busy))
pool = render_slots.SlotPool(args.slot_dir, args.slots)
jobbed = render_slots.kill_children_with_parent()
print(f"[render] 枠: 合計 {pool.total}（{pool.directory}）、この回の上限 {args.jobs}"
      + ("" if jobbed or os.name != "nt" else "。Job に入れられなかったので、強制終了したときは Blender が残る"), flush=True)
print(f"[render] 開始 {now_text()}（{len(args.targets)} 対象）", flush=True)
queue, running, failed = list(args.targets), {}, []
start = time.time()
# 環境変数で出力先が変わる入口（round.py など）は、別の鍵の回が同じ対象を同時に描くので、印とログを出力先ごとに分ける（#886）
sub = render_busy.output_folder(HERE, args.entry, os.environ)
log_dir = os.path.join(HERE, "work", "render_logs", sub) if sub else os.path.join(HERE, "work")
os.makedirs(log_dir, exist_ok=True)
if sub:
    print(f"[render] ログ: {log_dir}", flush=True)
done_dir = os.path.join(render_done.marker_dir(HERE, sheet_settings.PAK_SIZE), sub)
done_key = render_done.input_key(HERE, args.entry, os.path.dirname(os.path.abspath(__file__)), sheet_settings.SUFFIX,
                                 args.blender, os.environ)
if args.skip_existing:
    skipped = render_done.skippable(queue, after, lambda t: render_done.is_done(done_dir, t, done_key, HERE))
    queue = [t for t in queue if t not in skipped]
    # 名前の変わった古い対象の印が残っていて、その名前を渡されたときは、描かずに知らせて飛ばす（描くと「知らない対象」で失敗して回が止まる）
    marked = [t for t in queue if any(os.path.isfile(os.path.join(done_dir, t + e)) for e in (".json", ".files"))]
    if marked:
        stale = render_order.stale_markers(done_dir, marked, set(list_names()))
        if stale:
            queue = [t for t in queue if t not in stale]
            print(f"[render] 今の対象の一覧に無い名前なので描かない（古い印が {done_dir} に残っている）: {' '.join(stale)}", flush=True)
    print(f"[render] 描き終えているので飛ばす: {len(skipped)} 対象（描くのは {len(queue)} 対象）"
          + (f": {' '.join(skipped)}" if skipped else ""), flush=True)
waiting_shown = None  # 最後に表示した、枠を待っている本数（変わったときだけ表示する）
blocked = {}  # 対象 -> 枠が無くて始められなくなった時刻（--jobs の上限では動かせるようになった最初の時刻）
times = {}  # 対象 -> (待ちの秒, 描画の秒, CPU の秒か None)
try:
    while queue or running:
        ready, doomed = render_order.split_queue(queue, running, failed, after)
        for t in doomed:  # 先に描く物が失敗した対象は、始めない
            queue.remove(t)
            failed.append(t)
            why = f"先に描く対象が失敗: {' '.join(b for b in after[t] if b in failed)}"
            with open(os.path.join(log_dir, f"render_{t}.log"), "w", encoding="utf8") as f:
                f.write(why + "\n")
            print(f"[render] {t}: FAILED ({time.time() - start:.0f}s) {why}", flush=True)
        if queue and not (ready or doomed or running):
            raise SystemExit(f"[render] render_after.py の順が輪になっていて始められない: {' '.join(queue)}")
        while ready and len(running) < args.jobs:
            slot = pool.try_acquire()
            if slot is None:
                break
            t = ready.pop(0)
            queue.remove(t)
            begun = time.time()
            waited = begun - blocked.pop(t) if t in blocked else 0.0
            log = open(os.path.join(log_dir, f"render_{t}.log"), "w", encoding="utf8")
            # --python-exit-code: ログは並んで動く別の大きさ・鍵の回と同じ名前なので、Traceback の字だけに頼らない
            cmd = [args.blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", args.entry, "--", t]
            try:
                env = dict(os.environ, **{render_done.LOG_ENV: render_done.clear(done_dir, t), cell_dirs.ENV: t})  # 途中の物は対象ごと（#1631）
                p = subprocess.Popen(cmd, cwd=HERE, env=env, stdout=log, stderr=subprocess.STDOUT, **POPEN_PRIORITY)
            except BaseException:
                log.close()
                slot.release()
                raise
            running[t] = (p, log, slot, begun, waited)
        # この回の上限では動かせるのに始まっていない対象は、枠の待ちを数え始める
        for t in ready[:max(0, args.jobs - len(running))]:
            blocked.setdefault(t, time.time())
        # 枠が足りずに、この回の上限より少なくしか動かせていない本数（ほかの作業者が枠を使っている。先の対象を待つ物は数えない）
        waiting = min(len(ready), args.jobs - len(running))
        if waiting != waiting_shown and (waiting or waiting_shown):
            print(f"[render] 枠待ち: {waiting} 本（動いている {len(running)} 本、残り {len(queue)} 対象。枠の合計 {pool.total}）"
                  if waiting else "[render] 枠待ちが解けた", flush=True)
            waiting_shown = waiting
        for t, (p, log, slot, begun, waited) in list(running.items()):
            if p.poll() is not None:
                took, cpu = time.time() - begun, cpu_seconds(p)
                times[t] = (waited, took, cpu)
                slot.release()
                log.close()
                text = open(log.name, encoding="utf8", errors="replace").read()
                ok = p.returncode == 0 and "Traceback" not in text
                if ok:
                    try:
                        render_done.write(done_dir, t, done_key, HERE)
                    except OSError as e:  # 印が置けないだけ（次の --skip-existing で描き直す）。回は止めない
                        print(f"[render] {t}: 印を書けない: {e}", flush=True)
                else:
                    failed.append(t)
                print(f"[render] {t}: {'ok' if ok else 'FAILED'} ({time.time() - start:.0f}s)"
                      f" 待ち {waited:.0f}s 描画 {took:.0f}s CPU {'-' if cpu is None else f'{cpu:.0f}'}s", flush=True)
                for line in text.splitlines():
                    if line.startswith("[shared_parts]"):  # 共有の部品の一覧に無いシート（#1617）。ログの中に埋もれないように出す
                        print(line, flush=True)
                del running[t]
        time.sleep(1)
finally:
    # Ctrl+C などで抜けたとき: 動いている Blender を止めて枠を返す（強制終了のときは Job と OS が同じことをする）
    for t, (p, log, slot, begun, waited) in running.items():
        if p.poll() is None:
            p.kill()
            p.wait()
        slot.release()
        log.close()
waits = {t: w for t, (w, _, _) in times.items() if w >= 0.5}
cpus = [c for _, _, c in times.values() if c is not None]
slowest = sorted(times, key=lambda t: -times[t][1])[:5]
print(f"[render] 終了 {now_text()}。枠待ち 合計 {sum(w for w, _, _ in times.values()):.0f}s（待った対象 {len(waits)}"
      + (f"、最大 {max(waits.values()):.0f}s {max(waits, key=waits.get)}" if waits else "")
      + f"）、描画 合計 {sum(d for _, d, _ in times.values()):.0f}s"
      + (f"、CPU 合計 {sum(cpus):.0f}s" if cpus else ""))
print("[render] 描画が長い対象: " + ", ".join(f"{t} {times[t][1]:.0f}s" for t in slowest))
try:  # 警告だけ。拾えなくても、最後の行と終了コードは変えない
    findings = render_order.uncovered(render_done.cross_reads(HERE, done_dir), after)
    if findings:  # 古い名前の印の控えは、描けない対象を指すので数えない（全対象の名前を取るので Blender を 1 回起こす）
        try:
            findings, stale = render_order.drop_stale(findings, set(list_names()))
            if stale:
                print(f"[render] 今の対象の一覧に無い名前の印は数えない（{done_dir}）: {' '.join(stale)}")
        except SystemExit as e:  # 名前が取れないだけ。回は止めず、そのまま警告する
            print(e)
    for t, owner, sheets in findings:
        print(f"[render] 警告: 描く順（render_after.py）に足りない: {t} は {owner} が描いたシートを読む（{', '.join(sheets)}）。"
              f"{owner} を描き直すと {t} の「済み」が合わなくなる（前の回の控えを含む。#611）")
except Exception as e:  # noqa: BLE001
    print(f"[render] 警告: 描く順の不足を拾えない: {e!r}")
# 描いたシートを、ゲームの色（8 段きざみ）で見た数字と図にする（game_colors.py。#1375）。基点と画素が同じ絵は出ない。
# 失敗しても描画の結果（終了コード）は変えない。SHEET_GAME_COLORS=0 で出さない
if os.environ.get("SHEET_GAME_COLORS") != "0":
    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game_colors.py")
    try:
        # パスは相対にして分けて渡す（全部の絵を 1 本に渡すと、Windows のコマンドの長さの上限を超える）
        drawn = sorted(os.path.relpath(p, HERE)
                       for folder in (f"src{sheet_settings.SUFFIX}", os.path.join(f"work{sheet_settings.SUFFIX}", "only"))
                       for p in glob.glob(os.path.join(HERE, folder, "*.png")) if os.path.getmtime(p) >= start - 2)
        if drawn:
            print("[render] ゲームの色（8 段きざみ）で見た数字。★平ら は濃淡がほぼ消えた絵:", flush=True)
        for i in range(0, len(drawn), 200):
            subprocess.run([sys.executable, "-X", "utf8", tool, "--brief", *drawn[i:i + 200]], cwd=HERE, timeout=600, check=True)
    except (OSError, subprocess.SubprocessError) as e:
        print(f"[render] 警告: ゲームの色の数字を出せない: {e}")
# tools/ci/test_render_busy.py が次の行の先頭（[render] done in）を見る（assertNotIn なので、形を変えると素通りになる）
print(f"[render] done in {time.time() - start:.0f}s" + (f", failed: {' '.join(failed)}" if failed else ""))
sys.exit(1 if failed else 0)
