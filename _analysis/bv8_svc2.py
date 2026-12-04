
"""抓 LVS 构造里那次 svc #6 的服务选择字与参数。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
LVS=0x41800000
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
uc.reg_write(UC_ARM_REG_R0,LVS)
o={"ok":False}; log=[]; pcs=collections.Counter()
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    pcs[address]+=1
    if address==0x02544CB8 and len(log)<20:
        log.append((uc.reg_read(UC_ARM_REG_R1),uc.reg_read(UC_ARM_REG_LR),uc.reg_read(UC_ARM_REG_R0)))
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+200000; c._stop_reason=""
st=c.run(entry=0x02672CE0, max_ins=c.max_ins)
uc.hook_del(h)
print("返回=%s stop=%s 停在 pc=0x%08X"%(o["ok"],st["stop_reason"],uc.reg_read(UC_ARM_REG_PC)))
print("svc #6 调用次数=%d"%len(log))
for r1,lr,r0 in log:
    print("   svc: r1=0x%08X (class 0x%04X)  lr=0x%08X  r0=0x%08X"%(r1,(r1>>16)&0xFFFF,lr,r0))
print("")
print("最后执行到的 12 个 PC：")
for a,n in list(pcs.items())[-12:]:
    print("   0x%08X x%d"%(a,n))
