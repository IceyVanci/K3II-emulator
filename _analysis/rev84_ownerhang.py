
"""owner 初始化 0x024F1790 挂在哪：记录最后 200 个不同 PC。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,
                               UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall, SCRATCH_BASE, STACK_TOP, ensure_scratch
STUB=SCRATCH_BASE+0x0FF0
OWNER=SCRATCH_BASE+0x2000
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
ensure_scratch(uc)
try: uc.mem_read(OWNER,4)
except Exception: uc.mem_map(OWNER,0x1000)
uc.mem_write(OWNER,b"\x00"*0x400)
cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
SEQ=[]
def onc(uc_,address,size,user):
    SEQ.append((c.ins,address,uc_.reg_read(UC_ARM_REG_LR)))
    if len(SEQ)>20000: SEQ.pop(0)
h=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STACK_TOP)
uc.reg_write(UC_ARM_REG_R0,OWNER)
c.max_ins=c.ins+8_000_000; c._stop_reason=""
try: c.run(entry=0x024F1790,max_ins=c.max_ins)
except Exception as e: print("异常:",repr(e)[:80])
uc.hook_del(h)
print("执行 %d 条后停止（上限 800 万）"%(c.ins-1140000000))
print("记录到 %d 条指令踪迹"%len(SEQ))
print("")
print("=== 最后 40 个不同 PC（按出现顺序）===")
seen=[]
for ins,pc,lr in reversed(SEQ):
    if pc not in seen:
        seen.append(pc)
    if len(seen)>=40: break
for pc in reversed(seen):
    print("   0x%08X"%pc)
print("")
print("=== 最后 10 条（ins, pc, lr）===")
for ins,pc,lr in SEQ[-10:]:
    print("   ins=%-12d pc=0x%08X lr=0x%08X"%(ins,pc,lr))
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
print("")
print("owner 对象前 12 字:", [ "0x%08X"%(u32(OWNER+i) or 0) for i in range(0,0x30,4)])
