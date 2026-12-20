"""render_parallel.py の「描画中」の印（#949）。同じ対象を 2 つの回が同時に描かないようにする。Blender は使わない。

印は work/render_busy/<pak の大きさ>/<出力先>/<対象>/ のロックで、仕組みは描画の枠と同じ（render_slots.py）。
プロセスが終わると OS が外すので、落ちた回・強制終了した回の印は残らない（ファイルは残るが、次の回はそのまま取れる）。
work/ の下なので、別の作業ツリーどうしは止めない。大きさ（128・256）と出力先（output_name）が違えば止めない。
"""
import os
import re

import render_slots

# 入口ごとの、出力先を変える環境変数と、渡さないときの値（AMI の精細化の道具。round.py・surface_calib.py）
ENTRY_ENV = {"round.py": (("AMI_FAMILY", "rail_ballast"), ("AMI_ROUND", "")),
             "surface_calib.py": (("AMI_SURFACE", ""),)}


def output_name(addon, entry, layout, only, env):
    """出力先の名前（フォルダ名にする）。入口と、試し描き（SHEET_LAYOUT・SHEET_ONLY）と、入口ごとの環境変数で決まる。
    SHEET_ONLY は値が違っても同じ work/only/ に書くので、付いているかだけを見る。layout は only より先に効く（run_targets）"""
    parts = [os.path.normcase(os.path.relpath(os.path.join(addon, entry), addon)).replace(os.sep, "/")]
    if layout:
        parts.append("layout")
    elif only:
        parts.append("only")
    parts += [env.get(name) or default for name, default in ENTRY_ENV.get(os.path.basename(entry), ())]
    return re.sub(r"[^0-9A-Za-z_.+-]+", "-", "+".join(parts))


def acquire(addon, pak_size, output, targets):
    """対象ごとの印を全部取る。(取った印, ほかの回が描画中の対象 [(対象, 相手の PID)])。
    1 つでも描画中なら、取った印を返して、取った印は空にする。取った印は、このプロセスが終わるまで持つ（release() でも返せる）"""
    held, busy = [], []
    for target in dict.fromkeys(targets):  # 同じ名前を 2 回渡しても、自分の印で止めない
        folder = os.path.join(addon, "work", "render_busy", str(pak_size), output, target)
        slot = render_slots.SlotPool(folder, 1).try_acquire()
        pid_file = os.path.join(folder, "pid")
        if slot is None:
            try:
                with open(pid_file, encoding="utf8") as f:
                    pid = f.read().strip()
            except OSError:
                pid = ""
            busy.append((target, pid or "不明"))
            continue
        held.append(slot)
        with open(pid_file, "w", encoding="utf8") as f:
            f.write(str(os.getpid()))
    if busy:
        for slot in held:
            slot.release()
        held = []
    return held, busy
