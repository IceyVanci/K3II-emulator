
"""定位 -2 解码后出现的 FONT，以及原样的 Font，看字库结构。"""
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
D=dec(IMG)
print("=== -2 解码后 'FONT' 的位置 ===")
i=0
while True:
    j=D.find(b"FONT",i)
    if j<0: break
    a=BASE+j
    lo=max(0,j-32); hi=min(len(D),j+64)
    txt="".join(chr(c) if 32<=c<127 else "." for c in D[lo:hi])
    print("   0x%08X  解码上下文: ...%s..."%(a,txt))
    print("              原始字节 : %s"%(IMG[lo:hi].hex(" ")[:120]))
    i=j+1
print("")
j=IMG.find(b"Font")
print("=== 原样 'Font' @0x%08X ==="%(BASE+j))
txt="".join(chr(c) if 32<=c<127 else "." for c in IMG[j-40:j+60])
print("   ...%s..."%txt)
