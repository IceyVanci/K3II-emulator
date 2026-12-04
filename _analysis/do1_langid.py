
"""用固件自己的语种表（0x02E4B000）逐项识别语言。"""
import sys, struct, re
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
def first_strings(a, k=4):
    out=[]; i=a
    for _ in range(k*6):
        if i>=BASE+len(IMG): break
        j=IMG.find(b"\x00", i-BASE)
        if j<0: break
        s=IMG[i-BASE:j]
        if 2<=len(s)<=60:
            t=dec1(s)
            if re.fullmatch(r"[A-Za-z][A-Za-z '()\-\.&/]{1,}", t):
                out.append(t)
                if len(out)>=k: break
        i=BASE+j+1
    return out
print("固件语种表（0x02E4B000）逐项：")
for k in range(24):
    p=u32(0x02E4B000+4*k)
    if not (0x02D00000<=p<0x02F00000): 
        print("   [%2d] 0x%08X （不是文本指针）"%(k,p)); continue
    print("   [%2d] 0x%08X  ->  %s"%(k,p," | ".join(first_strings(p))))
