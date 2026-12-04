
"""找谁引用 0x020BCBxx 那张函数表——这是本夜最后一环。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
found=[]
for t in range(0x020BCB40, 0x020BCC40, 4):
    pat=struct.pack("<I",t); k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        found.append((BASE+j, t)); k=j+1
print("指向 0x020BCB40-0x020BCC40 的字面量: %d 个"%len(found))
for w,t in found[:18]:
    print("   0x%08X -> 0x%08X"%(w,t))
print("")
# 也看看表头前是什么，判断表起点
print("=== 0x020BCB30 - 0x020BCB60 ===")
for a in range(0x020BCB30,0x020BCB60,4):
    print("  0x%08X: 0x%08X"%(a,u32(a)))
