
# -*- coding: utf-8 -*-
"""B-18：矩阵 24 位。开关矩阵是挂在 USIO(0x30080000) 上的串行通道，
用 P 对象的三条线：控制 0x30080011 / 状态 0x30080013 / 数据 0x30080014。

固件协议（s-sram 解出 + 本脚本实测）：
    置 bit7(0x30080011) -> 写 0 到 u16(0x30080014) -> 轮询 bit2(0x30080013) 清零 -> 读 u16(0x30080014)
外部那颗「开关矩阵芯片」在模拟器里没有，所以这里补一个串行应答器：
    看到写 0x30080014（命令）后，下一条指令前把 0x30080013 的 bit2 清掉、
    并把 0x30080014 换成「当前选中组的位图」。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_WRITE)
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
for base,size in ((0x0,0x10000),(0x100000,0x100000),(0x1000000,0x100000),
                  (0x0D000000,0x10000),(0x30080000,0x1000)):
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
        u.reg_write(UC_ARM_REG_LR, pc+4); u.reg_write(UC_ARM_REG_PC, tgt); return True
    u.reg_write(UC_ARM_REG_R0,0); u.reg_write(UC_ARM_REG_PC, pc+4); return True
uc.hook_add(UC_HOOK_INTR,on_intr)
CAP={}
uc.hook_add(UC_HOOK_CODE, lambda u,a,s,us: CAP.setdefault(a,u.reg_read(UC_ARM_REG_R0))
            if a in (0x0209BDE4,0x0209C210) else None)
uc.reg_write(UC_ARM_REG_CPSR,0x13|0xC0); uc.reg_write(UC_ARM_REG_SP,0xC0008000)
pc=0x02020100
for rnd in range(60):
    try:
        uc.emu_start(pc,0,timeout=20_000_000,count=10_000); pc=uc.reg_read(UC_ARM_REG_PC)
    except unicorn.UcError: break
    if len(CAP)>=2: break
mtx=CAP.get(0x0209BDE4)
print("CMatrixSwitchService = %s" % (("0x%08X"%mtx) if mtx else "没拿到"))
r32=lambda a:int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8=lambda a:int.from_bytes(bytes(uc.mem_read(a,1)),"little")
# ---- 串行应答器 ----
GROUPS=[0,0,0]
PEND=[None]
def set_databyte(b):
    # 关键更正：0x010026D8 里的轮询是 cmp r0,#0 / beq 回跳 ——
    # 「等状态变成**非 0**」，不是等它清零。上一版把 bit2 清掉正好把条件弄反了。
    uc.mem_write(0x30080013, bytes([0x04]))
    uc.mem_write(0x30080014, (b & 0xFFFF).to_bytes(2,"little"))
def on_wr(u, access, address, size, value, user):
    if 0x30080010 <= address < 0x30080018:
        if address == 0x30080014:
            PEND[0]=True
uc.hook_add(UC_HOOK_MEM_WRITE, on_wr, 1, 0, 0x30080010, 0x30080018)
def on_code(u, address, size, user):
    if PEND[0]:
        PEND[0]=None
        g = r8(0x30080004+0)&0x38      # 0xD0002004 的 bit3/4/5... 这里先看 0xD0002004
        # 选中 = 位为 0
        sel = 0
        v = r32(0xD0002004)
        if not (v & 0x08): sel = 0
        elif not (v & 0x10): sel = 1
        elif not (v & 0x20): sel = 2
        set_databyte(GROUPS[sel])
uc.hook_add(UC_HOOK_CODE, on_code)
# ---- 调用真实 sample ----
SPIN=0x0D000FF0
uc.mem_write(SPIN,(0xEAFFFFFE).to_bytes(4,"little"))
def call(fn,args,limit=400_000):
    done={"ok":False}
    def h(u,address,size,user):
        if address==SPIN: done["ok"]=True; u.emu_stop()
    hh=uc.hook_add(UC_HOOK_CODE,h)
    lr0=uc.reg_read(UC_ARM_REG_LR); sp0=uc.reg_read(UC_ARM_REG_SP); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    uc.reg_write(UC_ARM_REG_LR,SPIN); uc.reg_write(UC_ARM_REG_SP,0xC0008000)
    uc.reg_write(UC_ARM_REG_CPSR,0x13|0xC0)
    for i,a in enumerate(args[:4]): uc.reg_write(UC_ARM_REG_R0+i,a)
    try: uc.emu_start(fn,0,timeout=20_000_000,count=limit)
    except unicorn.UcError: pass
    uc.hook_del(hh)
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,sp0); uc.reg_write(UC_ARM_REG_LR,lr0)
    return done["ok"]
print("轮询调用 0x0209C02C(this) 会遍历三组，每组走一次 0x0209BFE8 -> 0x010026D8")
GROUPS[0]=0x15; GROUPS[1]=0x22; GROUPS[2]=0x90
ok=call(0x0209C02C,[mtx],limit=600_000)
print("poll 返回=%s" % ok)
for g in range(3):
    cur=r8(mtx+g+0x09); pre=r8(mtx+g+0x0F); chg=r8(mtx+g+0x12)
    print("  组%d 当前=0x%02X 按下=0x%02X 变化=0x%02X (期望 0x%02X)"
          % (g, cur, pre, chg, GROUPS[g]))
