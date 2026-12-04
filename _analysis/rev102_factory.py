
"""继续往上追：谁引用 0x020D3000 附近的工厂表。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
def refs(target, exclude_lo, exclude_hi):
    pat=struct.pack("<I",target); out=[]; k=0
    while True:
        j=IMG.find(pat,k)
        if j<0: break
        w=BASE+j
        if not (exclude_lo <= w < exclude_hi):
            out.append(w)
        k=j+1
    return out
# 工厂表起点候选
for target in (0x020D3000, 0x020D2FF0, 0x020D2FE0, 0x020D0F00, 0x020D0F34):
    r=refs(target, 0x020D0000, 0x020D4000)
    print("0x%08X 表外引用 %d: %s"%(target, len(r), [("0x%08X"%x) for x in r[:8]]))
print("")
# 看 0x020D3000 前面是什么
print("=== 0x020D2FC0 - 0x020D3040 ===")
for a in range(0x020D2FC0, 0x020D3040, 4):
    print("  0x%08X: 0x%08X"%(a,u32(a)))
