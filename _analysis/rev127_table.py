
"""0x020BCB80 起的函数指针表——这是谁的表？"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
print("=== 0x020BCB60 - 0x020BCC40 ===")
for a in range(0x020BCB60, 0x020BCC40, 4):
    v=u32(a)
    tag=""
    if 0x02000000 <= v < 0x02100000: tag="  <- 代码指针"
    print("  0x%08X: 0x%08X%s"%(a,v,tag))
print("")
print("=== 谁引用 0x020BCB80 附近 ===")
import struct
for t in (0x020BCB80, 0x020BCB90):
    pat=struct.pack("<I",t); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    print("   0x%08X 被引用: %s"%(t,[("0x%08X"%x) for x in out[:6]] or "无"))
