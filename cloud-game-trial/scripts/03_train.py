"""試し 3: train.nut を流し、列車の座標・速さを時刻つきで往復するまで（最長 70 秒）記録して、途中を撮る。1 回目の折り返しの駅からは 4 倍速。引数: ROOT・AMI の pak・出力・ログ"""
import pathlib, re, sys, time
from trial import Game
root, pak, out, log = sys.argv[1:5]
here = pathlib.Path(__file__).parent
with Game(log, save=f"{root}/tools/ci/pak_names_scenario/empty-16x16.sve", extra_paks=[pak], port=47620) as g:
    print(f"起動 {g.wait():.1f}s")
    r = g.nut((here / "train.nut").read_text())
    print(r)
    cid = re.search(r"cnv=(\d+);", r)[1]
    probe = f'local c = convoy_x({cid}); local p = c.get_pos(); return "row=" + world.get_time().ticks + " " + p.x + " " + p.y + " " + c.get_speed() + ";";'
    rows, shots, t0, last, fast = [], 0, time.monotonic(), None, False
    while time.monotonic() - t0 < 70:
        v = [int(x) for x in re.search(r"row=([-\d ]+);", g.nut(probe))[1].split()]
        rows.append([round(time.monotonic() - t0, 2)] + v)
        if v[1] != last and v[1] in (5, 8, 11) and shots < 3:
            shots += 1
            g.shot(f"{out}/3_train_{shots}_x{v[1]}.png")
        if v[1] == 13 and not fast:
            fast = True
            print("4 倍速", g.nut("debug.set_game_speed(4); return 1;"), rows[-1])
        if fast and v[1] == 3 and v[3] == 0:
            g.shot(f"{out}/3_train_4_back.png")
            break
        last = v[1]
        time.sleep(0.25)
    (pathlib.Path(out) / "3_train_log.tsv").write_text("sec\tticks\tx\ty\tkmh\n" + "".join("\t".join(map(str, x)) + "\n" for x in rows))
    xs = [x[2] for x in rows]
    moves = [b - a for a, b in zip(xs, xs[1:]) if b != a]
    turns = sum(1 for a, b in zip(moves, moves[1:]) if a * b < 0)
    print(f"行数={len(rows)} x の範囲={min(xs)}..{max(xs)} 進んだタイル={sum(map(abs, moves))} 折り返し={turns} 最高={max(x[4] for x in rows)}km/h "
          f"ticks {rows[0][1]}->{rows[-1][1]}（{rows[-1][0] - rows[0][0]:.1f}s）")
