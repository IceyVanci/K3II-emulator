
"""修正切分：把解码后的整串按"首字节是长度/控制码"处理，同时尝试不同起始偏移。"""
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
LO,HI=0x02DE0000,0x02E20000
raw=IMG[LO-BASE:HI-BASE]
print("原始字节（0x02DE0A50 起 64 字节）:", raw[0xA50:0xA90].hex(" "))
print("解码后            :", "".join(chr(c) if 32<=c<127 else "." for c in dec(raw)[0xA50:0xA90]))
print("")
# 用解码后的串列表，检查首字符到底是不是控制码
D=dec(raw)
i=0; shown=0
while i < len(D) and shown < 15:
    j=D.find(b"\x00", i)
    if j<0: break
    s=D[i:j]
    if 4<=len(s)<=40 and all(32<=c<127 for c in s) and re.search(rb"[A-Za-z]{3}", s):
        print("   [%d] %-20s  首字节=0x%02X ('%s')  长度=%d"%(shown, s.decode('latin1'), s[0], chr(s[0]), len(s)))
        shown+=1
    i=j+1
