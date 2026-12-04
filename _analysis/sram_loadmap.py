# -*- coding: utf-8 -*-
"""sram_loadmap.py - 读启动加载表 0x020D5258 附近, 列出所有 memcpy/memset 项, 建立内存布局。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read()
def u32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<len(data)-3 else None
def bl_target(a):
    w=u32(a)
    if w is None: return None
    if (w & 0x0F000000)!=0x0B000000: return None
    imm=w & 0x00FFFFFF
    if imm & 0x800000: imm-=0x1000000
    return (a+8+(imm<<2)) & 0xFFFFFFFF

md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("=== 加载表候选 0x020D5200..0x020D5330 ===")
for a in range(0x020D5200, 0x020D5330, 4):
    print("0x%08X  %08X" % (a, u32(a) or 0))

print("\n=== 0x020D5258 起 16 字节项 (fn/src/dst/size) ===")
for i in range(40):
    a = 0x020D5258 + i*16
    fn, src, dst, size = u32(a), u32(a+4), u32(a+8), u32(a+12)
    print("[%2d] 0x%08X: fn=0x%08X src=0x%08X dst=0x%08X size=0x%X (%d)" % (i, a, fn, src, dst, size))
    if fn in (0, 0xFFFFFFFF): break

print("\n=== 全镜像扫描 16 字节项: fn=0x02021540(memcpy) / 0x02021568(memset) ===")
hits=[]
for a in range(BASE, BASE+len(data)-16, 4):
    fn=u32(a)
    if fn in (0x02021540, 0x02021568):
        src,dst,size=u32(a+4),u32(a+8),u32(a+12)
        hits.append((a,fn,src,dst,size))
for h in hits:
    print("0x%08X fn=0x%08X src=0x%08X dst=0x%08X size=0x%X (%d)" % h)

print("\n=== 谁调用 0x020D5258 / 谁执行这些加载 (xref) ===")
for a in range(BASE, BASE+len(data)-4, 4):
    t=bl_target(a)
    if t in (0x020D5258, 0x020D5240, 0x020D5200, 0x020D524C, 0x020D525C):
        print("  0x%08X bl 0x%08X" % (a,t))
