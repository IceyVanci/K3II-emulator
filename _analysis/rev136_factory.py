
"""谁创建/调用 CAfFactory？搜 vtable 0x020D2804 与类记录 0x020D032C 的引用。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
for t,label in ((0x020D2804,"CAfFactory 的 vtable"),(0x020D2800,"CAfFactory 表项头"),
                (0x020D032C,"CAfFactory 类记录"),(0x02048E80,"工厂初始化方法")):
    pat=struct.pack("<I",t); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        out.append(BASE+j); k=j+1
    print("%-22s 0x%08X 引用 %d: %s"%(label,t,len(out),[("0x%08X"%x) for x in out[:8]]))
print("")
print("=== 0x020D2800 表项前一条 ===")
for a in range(0x020D27C0,0x020D2808,4):
    print("  0x%08X: 0x%08X"%(a,u32(a)))
