
"""表头 0x020D276C 被谁引用？这就是整个系统的启动器。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
for t in (0x020D276C, 0x020D2770, 0x020D2768):
    pat=struct.pack("<I",t); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    print("0x%08X 被引用 %d: %s"%(t,len(out),[("0x%08X"%x) for x in out[:8]]))
print("")
# 也搜表尾之后（表可能很长，尾部地址被引用）
found=[]
for t in range(0x020D276C, 0x020D4000, 4):
    pat=struct.pack("<I",t); k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        w=BASE+j
        if not (0x020D2000 <= w < 0x020D5000):
            found.append((w,t))
        k=j+1
print("表区间 0x020D276C-0x020D4000 的**表外**引用: %d 个"%len(found))
for w,t in found[:15]:
    print("   0x%08X -> 0x%08X"%(w,t))
