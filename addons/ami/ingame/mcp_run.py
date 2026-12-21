"""squirrel を標準入力で受けて MCP のクライアント（mcp_client.py）の --run-squirrel に渡す（#1063）。

使い方: <squirrel を出すコマンド> | python -X utf8 ingame/mcp_run.py --port N [--timeout 秒] [mcp_client.py のほかの引数]
squirrel をコマンドラインの引数で渡すと、Windows の長さの上限（32,767 文字）で `Argument list too long` になる（beta_check.sh は
敷く物の一覧が物の増加で 29,000 文字を超えた）。この道具は squirrel を引数に載せず、同じ行程の中で mcp_client.py を呼ぶので、長さの上限が無い。
mcp_client.py の場所は環境変数 MCP_CLIENT（game_lib.sh・mcp_client.sh と同じ）。出力は mcp_client.py と同じ。
squirrel が空、mcp_client.py の場所が分からない、mcp_client.py が例外で落ちた、時間内に返事が無く何も出なかった（mcp_client.py は返事が無いと
何も出さずに 0 で終わる）ときは、理由を標準エラーに出して 0 でない終了コードで終わる。標準入力は UTF-8 で読む。
"""
import contextlib
import importlib.util
import io
import os
import sys


def load_client(path):
    spec = importlib.util.spec_from_file_location("mcp_client", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv, stdin, client_path):
    code = stdin.read()
    if not code.strip():
        print("[mcp_run] 標準入力の squirrel が空", file=sys.stderr)
        return 1
    if not client_path or not os.path.isfile(client_path):
        print(f"[mcp_run] MCP のクライアントが無い: {client_path!r}（環境変数 MCP_CLIENT で渡す）", file=sys.stderr)
        return 1
    client = load_client(client_path)
    saved = sys.argv
    sys.argv = [client_path, *argv, "--run-squirrel=" + code]  # 値が - で始まっても argparse が別のオプションと取り違えない形
    try:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = client.main() or 0
        if rc == 0 and not out.getvalue().strip():
            print("[mcp_run] 時間内にゲームの返事が無かった（--timeout を見直す。ゲームが止まっているか、ポートが違う）", file=sys.stderr)
            return 1
        sys.stdout.write(out.getvalue())
        return rc
    except SystemExit as e:  # argparse の誤りなど
        return e.code if isinstance(e.code, int) else 1
    except Exception as e:  # 接続できない・応答が無いなど
        print(f"[mcp_run] mcp_client.py が失敗した: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    finally:
        sys.argv = saved


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")  # -X utf8 を付け忘れても、日本語入りの squirrel を壊さない
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:], sys.stdin, os.environ.get("MCP_CLIENT")))
