
"""最后一问：谁遍历 0x020D27E0 起的 vtable 表？"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
# 表项格式 {0x00000000, class_rec, funcs..., 0}；表里第一个 0 与 class_rec 相邻
print("=== 0x020D2700 - 0x020D27E8 ===")
for a in range(0x020D2700, 0x020D27E8, 4):
    v=u32(a)
    tag=""
    if 0x020D0300 <= v < 0x020D1000: tag="  <- 类记录"
    elif 0x02010000 <= v < 0x020D0000: tag="  <- 代码"
    print("  0x%08X: 0x%08X%s"%(a,v,tag))
print("")
found=[]
for t in range(0x020D2700, 0x020D2800, 4):
    pat=struct.pack("<I",t); k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        found.append((BASE+j,t)); k=j+1
print("指向 0x020D2700-0x020D2800 的字面量: %d 个"%len(found))
for w,t in found[:12]:
    print("   0x%08X -> 0x%08X"%(w,t))
