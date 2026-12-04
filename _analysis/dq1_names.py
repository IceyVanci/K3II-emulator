
"""打印语种表每一项解出的第一个串（语言自称），不做过严过滤。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=len(IMG)-4 else 0
def sb(c):
    if 65<=c<=90: return (c-65-2)%26+65
    if 97<=c<=122: return (c-97-2)%26+97
    return c
def _ll(b): return (65<=b<=90) or (97<=b<=122)
def dec1(s):
    if not s: return ""
    out=[chr(sb((s[0]+0x20)&0xFF))]
    for c in s[1:]:
        if not _ll(c) and _ll((c+0x20)&0xFF): out.append(chr(sb((c+0x20)&0xFF)))
        else: out.append(chr(sb(c)))
    return "".join(out)
print("语种表 0x02E4B000 逐项（含原始字节）：")
for k in range(40):
    p=u32(0x02E4B000+4*k)
    if not (0x02DD0000<=p<0x02F80000):
        print("   [%2d] 0x%08X  <非文本>"%(k,p)); continue
    j=IMG.find(b"\x00", p-BASE)
    raw=IMG[p-BASE:j]
    print("   [%2d] 0x%08X  raw=%-22s dec=%s"%(k,p,raw.hex(" "),dec1(raw)))
