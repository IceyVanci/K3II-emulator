
"""LVS 构造在 0x40BBDA60 作为子对象时，走到哪一步、哪个空函数指针被调用。"""
import sys, collections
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
uc.mem_write(LVS+0x9744, (0x40BBDA60).to_bytes(4,"little"))
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,LVS); uc.reg_write(UC_ARM_REG_R1,0)
last={"pc":0}; seq=[]
def p0(uc,address,size,user):
    if address in (0,STUB) and len(seq)<3:
        seq.append((last["pc"],uc.reg_read(UC_ARM_REG_LR),uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R12)))
        unicorn.Uc.emu_stop(uc)
    last["pc"]=address
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+500000; c._stop_reason=""
st=c.run(entry=0x02672CE0, max_ins=c.max_ins)
uc.hook_del(h)
print("stop=%s pc=0x%08X 执行=%d"%(st["stop_reason"],uc.reg_read(UC_ARM_REG_PC),st["instructions"]))
print("跳飞记录（上一条PC, LR, R0, R12）：")
for t in seq:
    print("   prev=0x%08X lr=0x%08X r0=0x%08X r12=0x%08X"%t)
print("")
print("=== 0x40BBDA60 的 vtable 0x02A73120 前 8 项 ===")
vt=int.from_bytes(bytes(uc.mem_read(0x02A73120,4)),"little")
for k in range(8):
    v=int.from_bytes(bytes(uc.mem_read(0x02A73120+k*4,4)),"little")
    print("   vt[%d] = 0x%08X"%(k,v))
