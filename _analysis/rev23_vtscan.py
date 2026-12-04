
"""找 0x02714D00-0x02714F00 区间函数在数据里的指针（vtable 槽）。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def u32(a): return int.from_bytes(IMG[a-BASE:a-BASE+4],"little")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
# 先列出该区间里的函数起点（push{...,lr} 或紧跟在 pop pc / bx lr 之后）
bounds=[]
for a in range(0x02714C00,0x02715000,4):
    w=u32(a)
    if (w & 0xFFFF0000)==0xE92D0000 and (w & 0x4000):
        bounds.append(a)
print("=== 区间内函数起点（push {...,lr}）===")
print("  ", ", ".join("0x%08X"%b for b in bounds))
print("")
targets=set()
for b in bounds:
    targets.add(b)
    targets.add(b-4)   # 可能是 thunk（sub r0,r0,#8 之类）
print("=== 这些地址在数据段里的指针引用 ===")
for t in sorted(targets):
    pat=struct.pack("<I",t)
    out=[]; i=0
    while True:
        j=IMG.find(pat,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    if out:
        print("  0x%08X <- %s"%(t, ", ".join("0x%08X"%x for x in out[:6])))
print("")
print("=== 指向 0x02714E1C / 0x02714E20（thunk）的指针 ===")
for t in (0x02714E1C,0x02714E20,0x02714DB0,0x02714D8C):
    pat=struct.pack("<I",t)
    out=[]; i=0
    while True:
        j=IMG.find(pat,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    print("  0x%08X <- %s"%(t, ", ".join("0x%08X"%x for x in out[:6]) or "无"))
