# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from capstone import *
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("== 通用中断分发器 0x025CD64C ==")
for ins in md.disasm(IMG[0x025CD64C-BASE:0x025CD64C-BASE+0x70],0x025CD64C):
    print("   0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
print("\n== 0x025CD6DC 前 8 条 (irq61 处理函数真实入口?) ==")
print("   [0x025CD6C0..0x025CD6E0] 原始:", IMG[0x025CD6C0-BASE:0x025CD6E0-BASE].hex())
for ins in md.disasm(IMG[0x025CD6C0-BASE:0x025CD6E0-BASE],0x025CD6C0):
    print("   0x%08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
print("\n== irq61 的 +0x08 = 0x403089FC 内容 ==")
for a in range(0x403089F0,0x40308A40,0x10):
    print("   %08X  %s"%(a," ".join("%08X"%(u32(a+i) or 0) for i in range(0,16,4))))
print("\n== 0x40308D40..0x40308DD0 (另有 0x409F2800/0x409F6FF8 指针处) ==")
for a in range(0x40308D40,0x40308DD0,0x10):
    print("   %08X  %s"%(a," ".join("%08X"%(u32(a+i) or 0) for i in range(0,16,4))))
