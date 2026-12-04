
"""试 LVS 构造的不同第二参数，并检查 LVS+0x9744 的来源。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
def once(arg1, watch9744=False):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    STUB=0x0F000FF0; STK=0x0F000F00
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS, b"\x00"*0x10000)
    pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    uc.reg_write(UC_ARM_REG_R0,LVS); uc.reg_write(UC_ARM_REG_R1,arg1)
    o={"ok":False}; w={"at":None}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
        if watch9744 and address==0x02672E28 and w["at"] is None:
            w["at"]=int.from_bytes(bytes(uc.mem_read(LVS+0x9744,4)),"little")
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c.max_ins=c.ins+300000; c._stop_reason=""
    st=c.run(entry=0x02672CE0, max_ins=c.max_ins)
    uc.hook_del(h)
    return o["ok"], st["stop_reason"], uc.reg_read(UC_ARM_REG_PC), w["at"]
for a1 in (0,1,LVS,0x40480000):
    ok,st,pcv,at9744=once(a1, watch9744=True)
    print("r1=0x%08X → 返回=%s stop=%s pc=0x%08X ; 首次到 0x02672E28 时 LVS+0x9744=0x%08X"%(a1,ok,st,pcv,at9744 or 0))
