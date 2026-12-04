
"""在 0x02815964 处抓 r4 与 [r4]，确定虚表指针存在哪。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_R4,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000; OBJ=0x40A02B28
STUB=0x0F000FF0; STK=0x0F0007F0
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA"); uc.mem_write(LVS,b"\x00"*0x10000)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2_000_000):
    done={"ok":False}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]
TB=0x409F8008+68*0xF0
call(0x02662C04,[LVS],500_000)
sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
call(0x0213F068,[TB,0],300_000)
c.timer_enable=True; c._stop_reason=""
try: c.run(entry=pc0,max_ins=c.ins+8_000_000)
except Exception: pass
w=u32(OBJ)
call(0x0213F0C8,[w,0x00],300_000)
CAP=[]
ARR=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_LR,UC_ARM_REG_SP]
def p(uc,address,size,user):
    if 0x02815940<=address<=0x02815990 or address==0x028159B0:
        regs=[uc.reg_read(r) for r in ARR]
        CAP.append((address,regs,u32(regs[4]) if 0x40000000<=regs[4]<0x50000000 else None))
hh=uc.hook_add(unicorn.UC_HOOK_CODE,p)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0,max_ins=c.ins+30_000_000)
uc.hook_del(hh)
print("stop=%s error=%r"%(st["stop_reason"],st.get("error")))
print("在 0x02815940..0x02815990 命中 %d 次"%len(CAP))
for a,regs,obj in CAP[:20]:
    print("   pc=0x%08X r0=0x%08X r1=0x%08X r4=0x%08X lr=0x%08X sp=0x%08X  [r4]=%s"%(
        a,regs[0],regs[1],regs[4],regs[5],regs[6],("0x%08X"%obj) if obj is not None else "-"))
