"""版を配る前に、前の版と新しい版の dat の値を比べる（#1159）。
使い方（アドオンのディレクトリで）: python -X utf8 pack/dat_diff.py <前の版の src> [<新しい版の src>]（既定は src）
物は (obj, name) で突き合わせ、増えた物・無くなった物（名前の変更は両方に出る）・画像以外の値が変わった物を出す。
画像の参照（<シート>.<行>.<列> と、絵の無い -）だけの違いは数えない。分岐の追加画像の提供用の dat は配らないので除く。
どちらかの dat が 0 件か、同じ物が 2 つあれば 1 で終わる（差があるだけなら 0）。
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "blender"))
import check_lib  # noqa: E402


def load(src):
    """(obj, name) → {キー: 値} と、2 回出た (obj, name) の並び"""
    objs, dup = {}, []
    for o in check_lib.read_dats(src):
        if o["file"] == check_lib.DONOR_DAT:
            continue
        key = (o["obj"] or "", o["name"])
        if key in objs:
            dup.append(key)
        objs[key] = o["keys"]
    return objs, dup


def is_image(value):
    return value is None or value == "-" or check_lib.REF.match(value) is not None


def diff(old, new):
    """(増えた, 無くなった, {(obj, name): {キー: (前, 後)}})"""
    changed = {}
    for key in sorted(set(old) & set(new)):
        a, b = old[key], new[key]
        d = {k: (a.get(k), b.get(k)) for k in sorted(set(a) | set(b))
             if a.get(k) != b.get(k) and not (is_image(a.get(k)) and is_image(b.get(k)))}
        if d:
            changed[key] = d
    return sorted(set(new) - set(old)), sorted(set(old) - set(new)), changed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("old", help="前の版の dat のフォルダ")
    ap.add_argument("new", nargs="?", default="src", help="新しい版の dat のフォルダ")
    args = ap.parse_args(argv)
    (old, old_dup), (new, new_dup) = load(args.old), load(args.new)
    if not old or not new:
        print(f"[dat_diff] 物が無い: {args.old} は {len(old)} 件、{args.new} は {len(new)} 件")
        return 1
    added, removed, changed = diff(old, new)
    print(f"[dat_diff] 物の数: {len(old)} → {len(new)}")
    for label, keys in (("増えた", added), ("無くなった", removed)):
        print(f"{label} {len(keys)}")
        for obj, name in keys:
            print(f"  {obj} {name}")
    print(f"画像以外の値が変わった {len(changed)}")
    for (obj, name), d in changed.items():
        print(f"  {obj} {name}: " + "、".join(f"{k} {a} → {b}" for k, (a, b) in d.items()))
    for src, dup in ((args.old, old_dup), (args.new, new_dup)):
        for obj, name in dup:
            print(f"[dat_diff] {src} に同じ物が 2 つある: {obj} {name}")
    return 1 if old_dup or new_dup else 0


if __name__ == "__main__":
    sys.exit(main())
