"""run_squirrel の戻り（mcp_client.py の出力）を、切り詰めずに読める形にする（#729）。

使い方: python -X utf8 <mcp_client.py> --port N --run-squirrel "…" 2>&1 | python -X utf8 ingame/mcp_result.py
戻りの文字列を、改行を戻してそのまま出す。スクリプトのエラー・空の出力（時間内に応答が無いと mcp_client.py は何も出さずに 0 で終わる）・
読めない出力は、理由を出して 1 で終わる。
"""
import json
import sys


def main():
    raw = sys.stdin.read().strip()
    if not raw:
        print("[mcp] 応答が無い（--timeout までに run_squirrel が終わらなかった）")
        return 1
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    if not isinstance(data, dict) or "result" not in data:
        print("[mcp] 失敗: " + (str(data["error"]) if isinstance(data, dict) and "error" in data else raw))
        return 1
    print(str(data["result"]).rstrip("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
