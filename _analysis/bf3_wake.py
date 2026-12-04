
"""尝试用固件自己的内核 API 唤醒显示任务（槽 66）。

set_event(0x0213EBA4) 反汇编得出：r0 = 任务 ID（TCB = base + 0xF0*(id-1)），
r1 = 位号 1..9（掩码 1<<(r1-1)）。槽 66 → tid = 67。
"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
TB=0x409F8008; STR=0xF0
def st66(): return rd(TB+66*STR+0x3B,1)
print("调用前 slot66 state=%s"%st66())
pc0=uc.reg_read(UC_ARM_REG_PC)
cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR, cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
uc.reg_write(UC_ARM_REG_R0, 67)
uc.reg_write(UC_ARM_REG_R1, 1)
ret={"ok":False}
def probe(uc,address,size,user):
    if address==STUB: ret["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,probe)
c.max_ins=c.ins+200_000; c._stop_reason=""
n0=len(c.journal.records)
st=c.run(entry=0x0213EBA4, max_ins=c.max_ins)
print("set_event(67,1): ret=%s stop=%s pc=0x%08X journal+%d"%(ret["ok"],st["stop_reason"],uc.reg_read(UC_ARM_REG_PC),len(c.journal.records)-n0))
for r in c.journal.records[n0:n0+6]:
    print("   pc=0x%08X %s addr=0x%08X val=0x%08X %s %s"%(r.pc,r.kind,r.addr,r.value,r.region,r.reason))
print("调用后 slot66 state=%s"%st66())
print("事件条目105: +0x10=0x%08X +0x1C=0x%08X"%(rd(0x40A02528+0x10) or 0, rd(0x40A02528+0x1C) or 0))
uc.hook_del(h)
# 恢复现场，继续让系统跑
uc.reg_write(UC_ARM_REG_SP, 0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
T={0x02714E1C:"disp task66 main",0x02714F54:"start-work",0x02139934:"tick ISR(对照)"}
hh={k:0 for k in T}
def p2(uc,address,size,user):
    if address in hh: hh[address]+=1
h2=uc.hook_add(unicorn.UC_HOOK_CODE,p2)
c.timer_enable=True; c._stop_reason=""
st2=c.run(entry=pc0, max_ins=c.ins+30_000_000)
print("")
print("继续跑: stop=%s ticks=%d"%(st2["stop_reason"],st2["timer_ticks"]))
for a in sorted(T,key=lambda x:T[x]): print("   %-20s 0x%08X  %d"%(T[a],a,hh[a]))
print("槽66 state=%s  cur=0x%08X ready=0x%08X"%(st66(),rd(0x409F6820) or 0,rd(0x409F6824) or 0))
