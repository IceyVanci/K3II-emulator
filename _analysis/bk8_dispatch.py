
"""svc #6 分派：看显示提交的调用走的是「错误返回」还是「查表分派」。"""
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TCB66=0x409F8008+66*0xF0; DISP=0x40BBDA60
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(DISP+0x44, b"\x01")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR, cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
uc.reg_write(UC_ARM_REG_R0, TCB66); uc.reg_write(UC_ARM_REG_R1, 0)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068, max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
uc.mem_write(0xD0002054, (2).to_bytes(4,"little"))
T={0x02151EC0:"svc6 handler entry",0x02151F50:"class compute",0x02151F5C:"ERROR path",
   0x02151F94:"TABLE dispatch",0x02151F20:"far branch",0x02151F28:"alt path"}
hh={x:0 for x in T}
cls=collections.Counter()
def p1(uc,address,size,user):
    if address in hh:
        hh[address]+=1
        if address==0x02151F50:
            cls[(uc.reg_read(UC_ARM_REG_R1)>>16)&0xFFFF]+=1
hp=uc.hook_add(unicorn.UC_HOOK_CODE,p1)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+20_000_000)
print("唤醒=%s stop=%s ticks=%d"%(o["ok"],st["stop_reason"],st["timer_ticks"]))
for a in sorted(T,key=lambda x:T[x]): print("   %-20s 0x%08X  %d"%(T[a],a,hh[a]))
print("")
print("class 值分布（r1>>16）：")
for k,v in cls.most_common(10):
    print("   0x%04X  x%d"%(k,v))
