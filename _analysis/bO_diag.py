
# -*- coding: utf-8 -*-
"""B-19：诊断 —— 单次 sample(组0) 到底卡在哪。
记录：0x30080000 区的每次读写、最近 40 个 PC、以及 0x010026D8 里的调用点。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import unicorn
from unicorn import (UC_HOOK_CODE, UC_HOOK_INSN_INVALID, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE)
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
                  (0x0D000000,0x10000),(0x30080000,0x1000),(0xD0000000,0x10000)):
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
uc.hook_add(UC_HOOK_MEM_UNMAPPED,on_unmapped)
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
        u.reg_write(UC_ARM_REG_LR,pc+4); u.reg_write(UC_ARM_REG_PC,tgt); return True
    u.reg_write(UC_ARM_REG_R0,0); u.reg_write(UC_ARM_REG_PC,pc+4); return True
uc.hook_add(UC_HOOK_INTR,on_intr)
CAP={}
uc.hook_add(UC_HOOK_CODE, lambda u,a,s,us: CAP.setdefault(a,u.reg_read(UC_ARM_REG_R0))
            if a in (0x0209BDE4,0x0209C210) else None)
uc.reg_write(UC_ARM_REG_CPSR,0x13|0xC0); uc.reg_write(UC_ARM_REG_SP,0xC0008000)
pc=0x02020100
for _ in range(60):
    try:
        uc.emu_start(pc,0,timeout=20_000_000,count=10_000); pc=uc.reg_read(UC_ARM_REG_PC)
    except unicorn.UcError: break
    if len(CAP)>=2: break
mtx=CAP.get(0x0209BDE4)
r8=lambda a:int.from_bytes(bytes(uc.mem_read(a,1)),"little")
# 选中组 0：把 0xD0002004 的 bit3 清 0，bit4/bit5 置 1
uc.mem_write(0xD0002004, (0x30).to_bytes(4,"little"))
LOG=[]
def on_r(u, access, address, size, value, user):
    if 0x30080000 <= address < 0x30080020:
        v=None
        try: v=int.from_bytes(bytes(u.mem_read(address,size)),"little")
        except Exception: pass
        LOG.append(("R", address, size, u.reg_read(UC_ARM_REG_PC), v))
def on_w(u, access, address, size, value, user):
    if 0x30080000 <= address < 0x30080020:
        LOG.append(("W", address, size, u.reg_read(UC_ARM_REG_PC), value))
uc.hook_add(UC_HOOK_MEM_READ,on_r); uc.hook_add(UC_HOOK_MEM_WRITE,on_w)
# ---- 开关矩阵应答器：写 0x14（命令）后，下一条指令前把位图塞进 0x14、并让状态非 0 ----
GROUPS=[0x15,0x22,0x90]
PEND=[False]
def on_aw(u, access, address, size, value, user):
    if address == 0x30080014:
        PEND[0]=True
uc.hook_add(UC_HOOK_MEM_WRITE, on_aw, 1, 0, 0x30080014, 0x30080016)
def on_ac(u, address, size, user):
    if PEND[0]:
        PEND[0]=False
        v = int.from_bytes(bytes(u.mem_read(0xD0002004,4)),"little")
        sel = 0 if not (v & 0x08) else (1 if not (v & 0x10) else (2 if not (v & 0x20) else 0))
        u.mem_write(0x30080013, bytes([0x04]))
        u.mem_write(0x30080014, GROUPS[sel].to_bytes(2,"little"))
        LOG.append(("FIX", 0x30080014, sel, u.reg_read(UC_ARM_REG_PC), GROUPS[sel]))
uc.hook_add(UC_HOOK_CODE, on_ac)
TAIL=collections.deque(maxlen=30)
def tr(u,a,s,us): TAIL.append(a)
uc.hook_add(UC_HOOK_CODE,tr)
SPIN=0x0D000FF0
uc.mem_write(SPIN,(0xEAFFFFFE).to_bytes(4,"little"))
def call(fn,args,limit=200_000):
    done={"ok":False}
    def h(u,address,size,user):
        if address==SPIN: done["ok"]=True; u.emu_stop()
    hh=uc.hook_add(UC_HOOK_CODE,h)
    uc.reg_write(UC_ARM_REG_LR,SPIN); uc.reg_write(UC_ARM_REG_SP,0xC0008000)
    uc.reg_write(UC_ARM_REG_CPSR,0x13|0xC0)
    for i,a in enumerate(args[:4]): uc.reg_write(UC_ARM_REG_R0+i,a)
    try: uc.emu_start(fn,0,timeout=20_000_000,count=limit)
    except unicorn.UcError: pass
    uc.hook_del(hh); return done["ok"]
ok=call(0x0209BFE8,[mtx,0])
print("sample(mtx,0) 返回=%s  USIO 访问 %d 次" % (ok,len(LOG)))
print("最近 30 个 PC: %s" % " ".join("%08X"%a for a in TAIL))
print()
print("=== 0x30080000 区访问序列（前 40 条）===")
for k,(kind,addr,size,pcp,val) in enumerate(LOG[:40]):
    print("  %2d %s 0x%08X sz%d pc=0x%08X val=%s" % (k,kind,addr,size,pcp,
          ("0x%X"%val) if val is not None else "--"))
print()
print("组0 字节: 当前=0x%02X 按下=0x%02X (期望 0x15)" % (r8(mtx+9), r8(mtx+0x0F)))
