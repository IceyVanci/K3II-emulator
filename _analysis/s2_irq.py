# -*- coding: utf-8 -*-
"""s2_irq.py —— 中断注册表全量复核"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from capstone import *
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
TAB=u32(0x40308118); print("中断表基址 = 0x%08X"%TAB)
F=[("+0x00",0),("+0x04",4),("+0x08",8),("+0x0C",12),("+0x10",16),("+0x14",20),("+0x18",24)]
print("\n== 各字段非零项统计 ==")
for lab,off in F:
    nz=[i for i in range(256) if (u32(TAB+i*0x40+off) or 0)!=0]
    print("  %s 非零 %d 个: irq %s"%(lab,len(nz),nz[:30]))
print("\n== 详细：任何 +0x00/+0x04/+0x08/+0x0C 非零的项 ==")
for i in range(256):
    b=TAB+i*0x40
    v=[u32(b+k) for k in (0,4,8,12,16)]
    if not any(v): continue
    print("  irq%-3d @0x%08X  +0=0x%08X +4=0x%08X +8=0x%08X +C=0x%08X +10=0x%08X"%(
        i,b,v[0] or 0,v[1] or 0,v[2] or 0,v[3] or 0,v[4] or 0))
print("\n== 0x022F3524 系列 stub 就是这块吗？反汇编几处 ==")
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for a in (0x022F3524,0x022F3528,0x022F35B0,0x022F35B8,0x022F35C0):
    print("  --- 0x%08X ---"%a)
    for ins in md.disasm(IMG[a-0x02000000:a-0x02000000+16], a):
        print("    0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
print("\n== IRQ61 真实处理函数 0x025CD6DC ==")
for ins in md.disasm(IMG[0x025CD6DC-0x02000000:0x025CD6DC-0x02000000+0x60], 0x025CD6DC):
    print("    0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
print("\n== irq0/4/5/10 的 +0x00 处理函数 ==")
for a in (0x02152444,0x021524A8,0x02151800,0x02152314):
    print("  --- 0x%08X ---"%a)
    for ins in md.disasm(IMG[a-0x02000000:a-0x02000000+0x20], a):
        print("    0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
