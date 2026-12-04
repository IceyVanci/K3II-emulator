
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TCB66=0x409FBDE8; DISP=0x40BBDA60
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
uc.mem_write(DISP+0x44, b"\x01")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR, cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
uc.reg_write(UC_ARM_REG_R0, TCB66); uc.reg_write(UC_ARM_REG_R1, 0)
r0={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: r0["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068, max_ins=c.max_ins)
uc.hook_del(h)
print("唤醒完成 ret=%s state=%s cur=0x%08X ready=0x%08X"%(r0["ok"],rd(TCB66+0x3B,1),rd(0x409F6820) or 0,rd(0x409F6824) or 0))
# 恢复现场，短窗追踪 PC 轨迹
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
seen=[]
order={}
def p1(uc,address,size,user):
    if address not in order:
        order[address]=len(seen); seen.append(address)
    if len(seen)>=60: unicorn.Uc.emu_stop(uc)
h2=uc.hook_add(unicorn.UC_HOOK_CODE,p1)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+2_000_000)
print("追踪窗口停止: pc=0x%08X seen=%d"%(uc.reg_read(UC_ARM_REG_PC),len(seen)))
print("PC 轨迹（前 60 个新地址）：")
for i,a in enumerate(seen):
    print("   %2d  0x%08X"%(i,a))
