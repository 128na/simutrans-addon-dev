"""共有の部品（shared_parts.py）を使うシートの一覧を出す・書き換える（#1617）。Blender は使わない。

使い方（アドオンの直下で）:
    python -X utf8 ../../tools/blender/part_users.py [部品]            # 一覧を出す
    python -X utf8 ../../tools/blender/part_users.py --update          # 描いた控えから一覧と値の要約を書き換える

--update は、値を変えた部品では、一覧の全部のシートを今の値で描き直した控え（render_parallel.py の work/render_done/128/<対象>.parts）が
そろわないと書き換えない。部品を使うシートが増えたら足し、描き直して使わなくなったシートは外す。
値が変わっていない部品は、描いた分だけを足し引きする。
"""
import argparse
import json
import os
import sys

import shared_parts


def read_logs(folder):
    """控えの集まり → ({描いた対象}, {部品: {対象: 値の要約}})"""
    drawn, used = set(), {}
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".parts"):
                continue
            with open(os.path.join(folder, name), encoding="utf8") as f:
                for line in f:
                    cells = line.rstrip("\n").split("\t")
                    if cells[0] == "drawn" and len(cells) == 2:
                        drawn.add(cells[1])
                    elif cells[0] == "part" and len(cells) == 4:
                        used.setdefault(cells[2], {})[cells[1]] = cells[3]
    return drawn, used


def update(listed, drawn, used):
    """新しい一覧と、書き換えられない理由の一覧を返す"""
    out, errors = {}, []
    for part in shared_parts.PARTS:
        now = shared_parts.digest(part)
        old = listed.get(part, {})
        old_users = set(old.get("users", []))
        fresh = {t for t, d in used.get(part, {}).items() if d == now}
        # 今の値で描き直して、この部品を使わなくなった対象は外す
        gone = {t for t in old_users & drawn if t not in used.get(part, {})}
        users = (old_users - gone) | fresh
        if old.get("digest") != now:
            missing = sorted(users - fresh)
            if missing:
                errors.append(f"{part}: 値を変えたので、次を描き直す（今の値の控えが無い）: {' '.join(missing)}")
            if not users:
                errors.append(f"{part}: 使うシートの控えが 1 つも無い。部品を使うシートを描く")
        out[part] = {"digest": now, "users": sorted(users)}
    return out, errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("part", nargs="?")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--size", default="128")
    args = ap.parse_args(argv)
    addon = os.getcwd()
    listed = shared_parts.load_list(addon) or {}
    if not args.update:
        for part, entry in listed.items():
            if args.part in (None, part):
                print(f"{part}（{len(entry['users'])}）: {' '.join(entry['users'])}")
        return 0
    drawn, used = read_logs(os.path.join(addon, "work", "render_done", args.size))
    out, errors = update(listed, drawn, used)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    with open(os.path.join(addon, shared_parts.LIST_NAME), "w", encoding="utf8", newline="\n") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    for part, entry in out.items():
        print(f"{part}: {len(entry['users'])} 枚")
    return 0


if __name__ == "__main__":
    sys.exit(main())
