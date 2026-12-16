"""run_squirrel の戻り（mcp_client.py の出力）を、切り詰めずに読める形にする（#729）。

使い方: python -X utf8 <mcp_client.py> --port N --run-squirrel "…" 2>&1 | python -X utf8 ingame/mcp_result.py
戻りの文字列を、改行を戻してそのまま出す。スクリプトのエラー・空の出力（時間内に応答が無いと mcp_client.py は何も出さずに 0 で終わる）・
読めない出力は、理由を出して 1 で終わる。

sample_parallel.sh の見本の報告（#737）: … | python -X utf8 ingame/mcp_result.py --sample --who <台番号> [--out <ファイル>]
返り値の全文は --out のファイルに書き、標準出力には要約だけ（[parallel] の行）を出す。--out が無い台は、敷ければ何も出さない。
返り値の先頭の行が ok か check でなければ、理由を出して 1 で終わる。
"""
import argparse
import json
import sys


NOTE_TAGS = ("[check]", "[info]", "[v]")  # 見本の nut が付ける、確かめた値の行（失敗ではない）


def failure_lines(result):
    """見本の nut の返り値の先頭が check なら、敷けなかった物・期待と違う物の行（同じ行は 1 つ）。それ以外は空"""
    head, _, rest = result.partition("\n")
    if head != "check":
        return []
    return list(dict.fromkeys(x for x in rest.splitlines() if x and not x.startswith(NOTE_TAGS))) or [result]


def read_result(raw):
    """mcp_client.py の出力から (返り値, None) か (None, 理由) を返す"""
    raw = raw.strip()
    if not raw:
        return None, "[mcp] 応答が無い（--timeout までに run_squirrel が終わらなかった）"
    try:
        data = json.loads(raw, strict=False)
    except ValueError:
        data = None
    if not isinstance(data, dict) or "result" not in data:
        return None, "[mcp] 失敗: " + (str(data["error"]) if isinstance(data, dict) and "error" in data else raw)
    return str(data["result"]), None


def brief(lines, limit):
    """要約の行: 先頭の limit 行だけを、1 行 200 字までで"""
    out = ["  " + x[:200] for x in lines[:limit]]
    if len(lines) > limit:
        out.append(f"  ほか {len(lines) - limit} 行")
    return out


def sample_summary(result, error, who, out):
    """sample_parallel.sh の見本の報告の要約（行の一覧）と終了コード。out があれば全文を書く"""
    text = error if result is None else result
    if out:
        with open(out, "w", encoding="utf8", newline="\n") as f:
            f.write(text.rstrip("\n") + "\n")
    where = f"。全文: {out}" if out else ""
    head = text.partition("\n")[0]
    if result is None or head not in ("ok", "check"):
        return [f"{who} 台目: 見本を敷けない{where}"] + brief(text.splitlines(), 20), 1
    if not out:
        return [], 0
    fails = failure_lines(text)
    notes = sum(1 for x in text.splitlines() if x.startswith(NOTE_TAGS))
    count = f"敷けないか期待と違う物 {len(fails)} 件、" if head == "check" else ""
    return [f"見本の報告: {head}（{count}確かめた値 {notes} 行）{where}"] + brief(fails, 10), 0


def main(argv=()):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--who", default="0")
    ap.add_argument("--out")
    a = ap.parse_args(list(argv))
    result, error = read_result(sys.stdin.read())
    if a.sample:
        lines, code = sample_summary(result, error, a.who, a.out)
        for line in lines:
            print("[parallel] " + line)
        return code
    if result is None:
        print(error)
        return 1
    print(result.rstrip("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
