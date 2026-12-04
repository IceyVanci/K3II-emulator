
# -*- coding: utf-8 -*-
"""B-14：SVC 第一次发生时，C-Core 的 SVC 模式栈指针是什么？自动补的页在哪？

如果 SP 是 0 或指向未映射区，那"死循环"就只是栈没初始化造成的假象。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import UC_HOOK_INSN_INVALID, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_SP,
                               UC_ARM_REG_LR, UC_ARM_REG_SPSR, UC_ARM_REG_R0)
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
for base,size in ((0x0,0x10000),(0x100000,0x100000),(0x1000000,0x100000)):
    try: uc.mem_map(base,size)
    except Exception: pass
uc.hook_add(UC_HOOK_INSN_INVALID, lambda u,user:(u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_PC)+4),True)[1])
NEW=[]
def on_unmapped(u, access, address, size, value, user):
    page=address & ~0xFFF
    if len(NEW)>64: return False
    try: u.mem_map(page,0x1000)
    except Exception: return False
    NEW.append((page, u.reg_read(UC_ARM_REG_PC), address))
    return True
uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
SV=[]
def on_intr(u, intno, user):
    pc=u.reg_read(UC_ARM_REG_PC)
    sp=u.reg_read(UC_ARM_REG_SP)
    cpsr=u.reg_read(UC_ARM_REG_CPSR)
    SV.append((intno, pc, sp, cpsr & 0x1F))
    if len(SV)>=4:
        u.emu_stop(); return False
    old=cpsr
    u.reg_write(UC_ARM_REG_CPSR,(old & ~0x1F)|0x13|0xC0)
    try: u.reg_write(UC_ARM_REG_SPSR, old)
    except Exception: pass
    u.reg_write(UC_ARM_REG_LR, pc+4)
    u.reg_write(UC_ARM_REG_PC, 0x08)
    return True
uc.hook_add(UC_HOOK_INTR, on_intr)
uc.reg_write(UC_ARM_REG_CPSR, 0x13|0xC0); uc.reg_write(UC_ARM_REG_SP, 0xC0008000)
try: uc.emu_start(0x02020100,0,timeout=20_000_000,count=400_000)
except unicorn.UcError as e: print("停止:", str(e)[:60])
print()
print("=== 前几次 SVC ===")
for i,(n,pc,sp,mode) in enumerate(SV):
    print("  #%d svc=0x%X 发生于 pc=0x%08X 之前模式=0x%02X 当时SP=0x%08X" % (i, n, pc, mode, sp))
print()
print("=== 自动补的页（前 20 个）===")
for page, pc, addr in NEW[:20]:
    print("  页 0x%08X 触发 pc=0x%08X 访问 0x%08X" % (page, pc, addr))
print("  共 %d 页" % len(NEW))
