
"""rev49：尝试构造显示 owner（调用 0x024F1790），看是否初始化显示驱动全局。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,
                               UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
from k3ii.engine import snapshot as S

STUB=0x0F000FF0; STK=0x0F0007F0
OWNER=0x41700000     # 临时 owner 对象区
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))

for base,size in ((0x0F000000,0x1000),(0x41700000,0x10000)):
    try: uc.mem_read(base,4)
    except Exception: uc.mem_map(base,size)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
uc.mem_write(OWNER,b"\x00"*0x1000)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=8_000_000):
    done={"ok":False,"pc":None}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args[:4]): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    try:
        c.run(entry=entry,max_ins=c.max_ins)
    except Exception as e:
        done["pc"]="exc:"+repr(e)[:80]
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)
    return done

print("调用前 0x4041E878+0=0x%08X  +4=0x%08X"%(u32(0x4041E878) or 0, u32(0x4041E87C) or 0), flush=True)
d=call(0x024F1790,[OWNER],8_000_000)
print("0x024F1790 返回=%s 异常=%s"%(d["ok"], d["pc"]), flush=True)
print("调用后 0x4041E878+0=0x%08X  +4=0x%08X  +0xC=0x%08X  +0x14=0x%08X"%(
    u32(0x4041E878) or 0, u32(0x4041E87C) or 0, u32(0x4041E884) or 0, u32(0x4041E88C) or 0), flush=True)
print("owner 对象前 16 个字:", flush=True)
for i in range(0,0x40,4):
    print("   +0x%02X = 0x%08X"%(i,u32(OWNER+i) or 0), flush=True)
