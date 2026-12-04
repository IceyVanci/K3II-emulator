
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
STUB=0x0F000FF0; STK=0x0F000F00
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
cpsr=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=200000):
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    st=c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    return o["ok"], st["stop_reason"], uc.reg_read(UC_ARM_REG_R0)
ok1,st1,P1=call(0x2794750); print("0x2794750() -> 0x%08X (%s)"%(P1,st1))
ok2,st2,P9744=call(0x272D864,[P1]); print("0x272D864(0x%08X) -> 0x%08X (%s)"%(P1,P9744,st2))
ok3,st3,P9758=call(0x281D25C); print("0x281D25C() -> 0x%08X (%s)"%(P9758,st3))
ok4,st4,P9750=call(0x2833F1C); ok5,st5,P9754=call(0x2833F24)
print("0x2833F1C/24 -> 0x%08X / 0x%08X"%(P9750,P9754))
print("")
for off,val in [(0x9744,P9744),(0x9758,P9758),(0x9750,P9750),(0x9754,P9754)]:
    uc.mem_write(LVS+off, (val & 0xFFFFFFFF).to_bytes(4,"little"))
ok,st,pcv=call(0x02672CE0,[LVS,0],limit=2_000_000)
print("LVS 构造 0x02672CE0(LVS,0) -> 返回=%s stop=%s pc=0x%08X"%(ok,st,pcv))
