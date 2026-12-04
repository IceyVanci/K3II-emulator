
"""0x02DE0000-0x02E20000 解码样本：确认是不是 UI 文本库。"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def dec(d):
    b=bytearray()
    for c in d:
        if 65<=c<=90: b.append((c-65-2)%26+65)
        elif 97<=c<=122: b.append((c-97-2)%26+97)
        else: b.append(c)
    return bytes(b)
for LO,HI,lbl in [(0x02DE0000,0x02DE1000,"0x02DE0000"),(0x02DE1000,0x02DE2000,"0x02DE1000")]:
    seg=dec(IMG[LO-BASE:HI-BASE])
    pat=re.compile(rb"[A-Za-z][A-Za-z0-9 ,.'%/<>=:_()\[\]!?&-]{5,}")
    print("=== %s 解码后的串 ==="%lbl)
    n=0
    for m in pat.finditer(seg):
        print("   0x%08X  %s"%(LO+m.start(), m.group().decode('latin1')[:90]))
        n+=1
        if n>=25: break
    print("")
