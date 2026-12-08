
# -*- coding: utf-8 -*-
"""m14_r03_callers —— R03 静态：4 个 draw_string 调用点各自的函数边界与 bl 上游。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)

def word(a): return struct.unpack_from("<I", IMG, a-BASE)[0]

# ARM 函数序言特征：push {..., lr} 且 lr 位（0x4000）
def is_prologue(a):
    w=word(a)
    return (w & 0xFFFF4000)==0xE92D4000

def boundaries():
    "扫全镜像取所有 push{...,lr} 站点，作为函数起点的候选集合。"
    out=set()
    for a in range(0x02000000, 0x02000000+N-4, 4):
        w=struct.unpack_from("<I", IMG, a-BASE)[0]
        if (w & 0xFFFF4000)==0xE92D4000:
            out.add(a)
    return out

PROLOGUES=boundaries()
print("全镜像 push{...,lr} 站点数：", len(PROLOGUES))

def enclosing(a):
    best=None
    for p in PROLOGUES:
        if p<=a and a-p < 0x2000:
            if best is None or p>best: best=p
    return best

SITES=[0x025C97BC, 0x0269F4DC, 0x0283EE6C, 0x02862900]
WANT={0x0282AC54:"draw_string"}
for s in SITES:
    f=enclosing(s)
    print("\n调用点 0x%08X → 所属函数起点 0x%08X（距离 0x%X）" % (s, f, s-f if f else -1))

# bl 调用者：反向找谁 bl 到这些函数
def bl_targets():
    t={}
    for a in range(0x02000000, 0x02000000+N-4, 4):
        w=struct.unpack_from("<I", IMG, a-BASE)[0]
        if (w & 0xFF000000)==0xEB000000:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            t.setdefault(a+8+imm*4, []).append(a)
    return t

BL=bl_targets()
for s in SITES:
    f=enclosing(s)
    callers=BL.get(f, [])
    print("函数 0x%08X 的 bl 调用者：%d 个 %s" % (f, len(callers), " ".join("0x%08X"%c for c in callers[:6])))
