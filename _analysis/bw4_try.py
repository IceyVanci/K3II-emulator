
"""给 LVS+0x9744 试不同子对象，看 LVS 构造能走多远。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
def once(p9744, arg1=0):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    STUB=0x0F000FF0; STK=0x0F000F00
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    uc.mem_write(LVS, b"\x00"*0x10000)
    uc.mem_write(LVS+0x9744, p9744.to_bytes(4,"little"))
    pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    uc.reg_write(UC_ARM_REG_R0,LVS); uc.reg_write(UC_ARM_REG_R1,arg1)
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c.max_ins=c.ins+500000; c._stop_reason=""
    st=c.run(entry=0x02672CE0, max_ins=c.max_ins)
    uc.hook_del(h)
    return o["ok"], st["stop_reason"], uc.reg_read(UC_ARM_REG_PC), st["instructions"]
for name,p in [("0x40BBDA60 显示对象",0x40BBDA60),
               ("0x40B627D0 子对象1C",0x40B627D0),
               ("0x40B62830 子对象20",0x40B62830),
               ("0x4047CC28 显示管理器",0x4047CC28)]:
    ok,st,pcv,ins=once(p)
    print("%-22s → 返回=%s stop=%-20s pc=0x%08X 执行%d"%(name,ok,st,pcv,ins))
