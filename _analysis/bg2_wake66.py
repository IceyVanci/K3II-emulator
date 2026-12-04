
"""用内核自己的「让任务就绪」原语 0x0213F068(TCB, flags) 唤醒显示任务（槽 66）。

依据（本轮反汇编）：
  0x0213F068  push {r4,r5,r6,lr} ; r5=r1(flags) ; r4=r0(TCB)
              bl 0x02139D88(<runtime>, TCB+0x68)     ; 从某链表摘除
              若 TCB->next != TCB 则 unlink
              state = byte[TCB+0x3B]
              state != 2 → byte[TCB+0x3B] = 4 (就绪) ; *[TCB+0x50] = flags
              state == 2 → 先 call 0x021365E0(TCB) 再同上

前置检查（上文已实测）：槽 66 的 TCB 0x409FBDE8 与事件对象 0x40A02528 构成
两节点环形等待链表（event.next/pref = TCB，TCB.next/prev = event）。
"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TCB66=0x409FBDE8; EV66=0x40A02528; DISP=0x40BBDA60
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
def state(): return rd(TCB66+0x3B,1)
print("初始: state=%s  TCB.next=0x%08X TCB.prev=0x%08X  EV.next=0x%08X EV.prev=0x%08X"%(
    state(),rd(TCB66),rd(TCB66+4),rd(EV66),rd(EV66+4)))
print("TCB+0x50 = 0x%08X (flags 目标指针)"%(rd(TCB66+0x50) or 0))
print("byte[disp+0x44] = %s"%(rd(DISP+0x44,1)))
uc.mem_write(DISP+0x44, b"\x01")
print("已置 byte[disp+0x44] = 1")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR, cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
uc.reg_write(UC_ARM_REG_R0, TCB66); uc.reg_write(UC_ARM_REG_R1, 0)
ret={"ok":False}
def probe(uc,address,size,user):
    if address==STUB: ret["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,probe)
c.max_ins=c.ins+300_000; c._stop_reason=""
n0=len(c.journal.records)
st=c.run(entry=0x0213F068, max_ins=c.max_ins)
print("")
print("唤醒调用: ret=%s stop=%s pc=0x%08X journal+%d"%(ret["ok"],st["stop_reason"],uc.reg_read(UC_ARM_REG_PC),len(c.journal.records)-n0))
for r in c.journal.records[n0:n0+8]:
    print("   pc=0x%08X %s addr=0x%08X val=0x%08X %s %s"%(r.pc,r.kind,r.addr,r.value,r.region,r.reason))
print("调用后 state=%s  TCB.next=0x%08X TCB.prev=0x%08X"%(state(),rd(TCB66) or 0,rd(TCB66+4) or 0))
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
T={0x02714E1C:"slot66 main",0x02714E24:"slot66 body",0x02714F54:"start-work",
   0x02714F18:"arm",0x02139934:"tick ISR(对照)"}
hh={k:0 for k in T}
def p2(uc,address,size,user):
    if address in hh: hh[address]+=1
h2=uc.hook_add(unicorn.UC_HOOK_CODE,p2)
c.timer_enable=True; c._stop_reason=""
st2=c.run(entry=pc0, max_ins=c.ins+40_000_000)
print("")
print("继续跑 %d 条: stop=%s ticks=%d"%(40_000_000,st2["stop_reason"],st2["timer_ticks"]))
for a in sorted(T,key=lambda x:T[x]): print("   %-20s 0x%08X  %d"%(T[a],a,hh[a]))
print("槽66 state=%s cur=0x%08X ready=0x%08X"%(state(),rd(0x409F6820) or 0,rd(0x409F6824) or 0))
