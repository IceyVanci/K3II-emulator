
# -*- coding: utf-8 -*-
"""B-17：把 CMatrixSwitchService 对象拆开，找出串行读那三条线落在哪几个地址。

已知（s-sram 静态解出）：0x010026D8 的读法 = 对 P 做
    置位 bit7(P+0x1C) / 写 0 到 u16(P+0x2C) / 轮询 bit2(P+0x24) / 读 u16(P+0x2C)
而 P 来自 dev+0x4C，dev 就是开关对象的 [this+0x24]。
把地址全读出来，就能给模拟器建模。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED)
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_SPSR)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
a9, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
ROM=(0x02000000,0x0300F000); DRAM=(0x40000000,0x40C00000)
uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
for b,e,p in a9.mu.mem_regions():
    size=e-b+1
    if size>0x2000000: continue
    lo,hi=b,e+1
    if lo<ROM[1] and ROM[0]<hi: lo,hi=max(lo,ROM[0]),min(hi,ROM[1])
    elif DRAM[0]<=lo<DRAM[1]: hi=min(hi,DRAM[1])
    if hi<=0x10000: continue
    try: uc.mem_map(lo,hi-lo)
    except Exception: continue
    try: uc.mem_write(lo, bytes(a9.mu.mem_read(lo,hi-lo)))
    except Exception: pass
for base,size in ((0x0,0x10000),(0x100000,0x100000),(0x1000000,0x100000),(0x0D000000,0x10000)):
    try: uc.mem_map(base,size)
    except Exception: pass
uc.hook_add(UC_HOOK_INSN_INVALID, lambda u,user:(u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_PC)+4),True)[1])
TRIED=set()
def on_unmapped(u, access, address, size, value, user):
    page=address & ~0xFFF
    if page in TRIED or len(TRIED)>20000: return False
    TRIED.add(page)
    try: u.mem_map(page,0x1000)
    except Exception: pass
    return True
uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
def on_intr(u, intno, user):
    pc=u.reg_read(UC_ARM_REG_PC)
    tgt = 0x020B4EC4 if 0<=intno<=5 else None
    if tgt is None and 6<=intno<=0x10:
        try: tgt=int.from_bytes(bytes(u.mem_read(0x37AC+(intno-6)*4,4)),"little")
        except Exception: tgt=None
    if tgt:
        old=u.reg_read(UC_ARM_REG_CPSR)
        u.reg_write(UC_ARM_REG_CPSR,(old & ~0x1F)|0x13|0xC0)
        try: u.reg_write(UC_ARM_REG_SPSR, old)
        except Exception: pass
        u.reg_write(UC_ARM_REG_LR, pc+4)
        u.reg_write(UC_ARM_REG_PC, tgt); return True
    u.reg_write(UC_ARM_REG_R0,0); u.reg_write(UC_ARM_REG_PC, pc+4); return True
uc.hook_add(UC_HOOK_INTR,on_intr)
CAP={}
def on_code(u,address,size,user):
    if address in (0x0209BDE4,0x0209C210) and address not in CAP:
        CAP[address]=u.reg_read(UC_ARM_REG_R0)
uc.hook_add(UC_HOOK_CODE,on_code)
uc.reg_write(UC_ARM_REG_CPSR,0x13|0xC0); uc.reg_write(UC_ARM_REG_SP,0xC0008000)
pc=0x02020100
for rnd in range(60):
    try:
        uc.emu_start(pc,0,timeout=20_000_000,count=10_000); pc=uc.reg_read(UC_ARM_REG_PC)
    except unicorn.UcError: break
    if len(CAP)>=2: break
r32=lambda a:int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8=lambda a:int.from_bytes(bytes(uc.mem_read(a,1)),"little")
mtx=CAP.get(0x0209BDE4); sw=CAP.get(0x0209C210)
print("CMatrixSwitchService this = %s" % (("0x%08X"%mtx) if mtx else "没拿到"))
if mtx:
    print("  +0x08 当前组 = 0x%02X" % r8(mtx+8))
    for off,nm in ((0x18,"组0设备"),(0x1C,"组1设备"),(0x20,"组2设备"),(0x24,"读电平对象")):
        o=r32(mtx+off)
        line="  +0x%02X %-10s = 0x%08X" % (off,nm,o)
        if o:
            try:
                a=r32(o+0x10); m=r32(o+0x24)
                line += "  其 +0x10=0x%08X +0x24=0x%08X" % (a,m)
            except Exception: pass
        print(line)
    print()
    dev=r32(mtx+0x24)
    if dev:
        print("读电平对象 0x%08X 的前 0x40 字：" % dev)
        for row in range(0,0x40,16):
            print("   +0x%02X: %s" % (row,"  ".join("%08X"%r32(dev+row+4*k) for k in range(4))))
        P=r32(dev+0x4C)
        print()
        print("  dev+0x4C = P = 0x%08X" % P)
        if P:
            for row in range(0,0x40,16):
                print("   P+0x%02X: %s" % (row,"  ".join("%08X"%r32(P+row+4*k) for k in range(4))))
            print()
            print("  P+0x1C(控制字节，bit7=启动) = 0x%02X" % r8(P+0x1C))
            print("  P+0x24(状态字节，bit2=忙)   = 0x%02X" % r8(P+0x24))
            print("  P+0x2C(u16 数据寄存器)      = 0x%04X" % (r32(P+0x2C)&0xFFFF))
