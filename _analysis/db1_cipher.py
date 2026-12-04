
"""0x02DExxxx 区域的可读性测试：试几种简单变换，看哪种能还原成自然语言。"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
seg=IMG[0x02DE5000-BASE:0x02DE5300]
def show(name, data):
    pat=re.compile(rb"[A-Za-z][A-Za-z0-9 ,.'%/<>=:_()\[\]!?-]{6,}")
    out=[]
    for m in pat.finditer(data):
        out.append(m.group().decode('latin1'))
        if len(out)>=10: break
    print("=== %s ==="%name)
    print("   ", " | ".join(out))
    print("")
show("原始", seg)
def shift(d,k):
    b=bytearray()
    for c in d:
        if 65<=c<=90: b.append((c-65+k)%26+65)
        elif 97<=c<=122: b.append((c-97+k)%26+97)
        else: b.append(c)
    return bytes(b)
for k in (-1,-2,-3,1,2,3,13):
    show("字母移位 %+d"%k, shift(seg,k))
def xor(d,k):
    return bytes((c^k) if (65<=c<=90 or 97<=c<=122) else c for c in d)
for k in (0x01,0x02,0x20):
    show("异或 0x%02X"%k, xor(seg,k))
