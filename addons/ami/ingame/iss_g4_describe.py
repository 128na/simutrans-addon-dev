"""iss の debug_describe.ai の描き出し（全体）と、AMI の説明用の線の見本（docs/372_scenic/DG.png）を左右に並べる（#447 群 4）。
使い方: python -X utf8 ingame/iss_g4_describe.py <iss_ai_layers のフォルダ> <出力 PNG>   （アドオンのディレクトリで）
"""

import sys
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
a = Image.open(f"{src}/debug_describe/all.png").convert("RGB")
b = Image.open("docs/372_scenic/DG.png").convert("RGB")
h = 600
a = a.resize((round(a.width * h / a.height), h), Image.LANCZOS)
b = b.resize((round(b.width * h / b.height), h), Image.LANCZOS)
sheet = Image.new("RGB", (a.width + b.width + 4, h), (255, 0, 255))
sheet.paste(a, (0, 0))
sheet.paste(b, (a.width + 4, 0))
sheet.save(out)
print(out, sheet.size)
