"""PyPI の bpy を、`blender` の実行ファイルのふりをして動かす（クラウドの Claude Code 用。#1243）。

クラウドには Blender の実行ファイルが無く、PyPI の bpy なら入る。このリポジトリの描画の道具は
`blender -b --factory-startup --python-exit-code 1 --python <スクリプト> [-- <引数…>]` を呼ぶので、
その引数を読んで、スクリプトを bpy のある Python の中で流す。`blender` という名前の呼び口は addons/ami/setup-cloud-render.sh が作る。
pak256 の tools/ci/bpy_blender.py（128-bit-net/pak256）を下敷きにした。

使い方（直に流すとき）: <bpy のある python> tools/ci/bpy_blender.py [-b] [--factory-startup] [--python-exit-code N]
    --python <スクリプト> [-- <スクリプトへの引数…>]
    <bpy のある python> tools/ci/bpy_blender.py --version

- 知らない引数は、黙って流さず、理由を出して止まる（Blender の引数を足したときに、気づかず効かないのを避ける）。
- スクリプトに渡る `sys.argv` は、本物の Blender と同じく、`--` を付けたときだけ `--` を含む（道具は `--` の有無で「全部を描く」を決める）。
- 描き終えた後は `os._exit` で終える（bpy の終わりの片付けを待たない。pak256 と同じ）。
- スクリプトが例外で落ちたら、終了コード 1（`--python-exit-code` の値は使わない）。
- `bpy.app.binary_path` は bpy では空なので、環境変数 BPY_BLENDER_BIN（呼び口の場所）を入れる（icons.py は自分で別の Blender を起こす）。
"""
import os
import sys

# 値を 1 つ取る引数 / 取らない引数
WITH_VALUE = ("--python-exit-code", "--python", "-P")
FLAGS = ("-b", "--background", "--factory-startup")


def parse(argv):
    """引数を {"script": パスか None, "rest": `--` より後ろ（`--` が無ければ None）, "version": 真偽} に分ける。"""
    out = {"script": None, "rest": None, "version": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            out["rest"] = list(argv[i + 1:])
            break
        if a in FLAGS:
            i += 1
        elif a in ("--version", "-v"):
            out["version"] = True
            i += 1
        elif a in WITH_VALUE:
            if i + 1 >= len(argv):
                raise SystemExit(f"[bpy_blender] {a} に値が無い")
            value = argv[i + 1]
            if a in ("--python", "-P"):
                out["script"] = value
            elif not value.isdecimal():
                raise SystemExit(f"[bpy_blender] --python-exit-code は数（{value!r}）")
            i += 2
        else:
            raise SystemExit(f"[bpy_blender] 知らない引数: {a}")
    if not out["version"] and out["script"] is None:
        raise SystemExit("[bpy_blender] --python <スクリプト> が無い")
    return out


def script_argv(rest):
    """スクリプトに見せる sys.argv。"""
    return [sys.executable] if rest is None else [sys.executable, "--", *rest]


def main(argv):
    opts = parse(argv)
    import bpy  # noqa: PLC0415 — test_bpy_blender.py は bpy 無しで parse を読むので、ここで読む
    if opts["version"]:
        print("Blender", bpy.app.version_string)
        return 0
    bpy.app.binary_path = os.environ.get("BPY_BLENDER_BIN", "")
    import runpy
    sys.argv = script_argv(opts["rest"])
    code = 0
    try:
        runpy.run_path(opts["script"], run_name="__main__")
    except SystemExit as e:
        if isinstance(e.code, int) or e.code is None:
            code = e.code or 0
        else:
            print(e.code, file=sys.stderr)
            code = 1
    except BaseException:
        import traceback
        traceback.print_exc()
        code = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
