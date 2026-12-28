"""田園と里山の精細化（#1762）の案の切り替え。環境変数 AMI_COUNTRY="hasa=1,ridge=2" を読む。無い観点と 0 は今の絵。案を選び終えたら、このファイルと呼ぶ所を消す。"""
import os

NAMES = ("hasa", "ridge", "autumn", "rows", "grid", "edge", "shrine", "snow", "ditch", "field")


def _read(text):
    out = {}
    for part in filter(None, (p.strip() for p in text.split(","))):
        name, _, value = part.partition("=")
        if name not in NAMES or not value.isdigit():
            raise ValueError(f"AMI_COUNTRY の書き方が違う: {part}（観点 = {'・'.join(NAMES)}）")
        out[name] = int(value)
    return out


_ON = _read(os.environ.get("AMI_COUNTRY", ""))


def opt(name):
    """観点 name の案の番号（0 = 今の絵）"""
    if name not in NAMES:
        raise KeyError(name)
    return _ON.get(name, 0)
