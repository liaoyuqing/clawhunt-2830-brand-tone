import json, sys
from pathlib import Path
import fitz
pdf = fitz.open(sys.argv[1])
lines = []
blank = []
for i, page in enumerate(pdf, 1):
    text = page.get_text()
    lines.append(f"page {i}: chars={len(text.strip())}")
    if len(text.strip()) < 40:
        blank.append(i)
    rect = page.rect
    bad = []
    for b in page.get_text("blocks"):
        x0,y0,x1,y1 = b[:4]
        if x0 < -1 or y0 < -1 or x1 > rect.width+1 or y1 > rect.height+1:
            bad.append((round(x0,1),round(y0,1),round(x1,1),round(y1,1)))
    if bad:
        lines.append(f"  超出页面边界的文本块 {len(bad)} 个: {bad[:2]}")
print("\n".join(lines))
print("RESULT:", "PASS" if not blank else f"FAIL 疑似空白页 {blank}")

