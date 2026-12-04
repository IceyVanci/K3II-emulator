
"""看 0x020D1xxx 那一片到底是什么结构（怀疑是类名/符号表）。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def cstr(a,maxn=80):
    out=[]
    for k in range(maxn):
        b=IMG[a-BASE+k]
        if b==0: break
        out.append(chr(b) if 32<=b<127 else ".")
    return "".join(out)
print("=== 0x020D1450 - 0x020D14C0 逐字节(按 16 一行) + ascii ===")
for row in range(0x020D1450,0x020D14C0,16):
    bs=IMG[row-BASE:row-BASE+16]
    print("  0x%08X  %s  %s"%(row, " ".join("%02X"%b for b in bs),
          "".join(chr(b) if 32<=b<127 else "." for b in bs)))
print("")
print("=== 0x020D1489 (CSwitchService) 上下文 ===")
a=0x020D1489
print("  cstr: %r"%cstr(a,60))
# 往前找这个字符串的开头，看它前面是不是长度字节
for back in range(1,8):
    print("   -%d: byte=0x%02X"%(back, IMG[a-BASE-back]))
print("")
print("=== 0x020D1300-0x020D1420 中所有可读串 ===")
i=0x020D1300
while i<0x020D1420:
    b=IMG[i-BASE]
    if 32<=b<127:
        s=cstr(i,60)
        if len(s)>=4:
            print("   0x%08X %r"%(i,s))
            i+=len(s)+1; continue
    i+=1
