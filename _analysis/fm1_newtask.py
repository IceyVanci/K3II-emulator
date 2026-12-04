
"""LV 从入口启动后，有没有创建新任务/新对象？"""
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
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def snap_tcb():
    out=[]
    for n in range(90):
        a=0x409F8008+n*0xF0
        out.append((u32(a+0x24) or 0, u32(a+0x0C) or 0))
    return out
before=snap_tcb()
TB=0x409F8008+68*0xF0
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2_000_000):
    done={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args):
        uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
call(0x02662C04,[LVS],500_000)
sp=u32(TB+0xE0)
uc.mem_write(sp,((LVS+0x14)&0xFFFFFFFF).to_bytes(4,"little"))
uc.mem_write(sp+0x54,(0x026743B0).to_bytes(4,"little"))
call(0x0213F068,[TB,0],300_000)
c.timer_enable=True; c._stop_reason=""
try: st=c.run(entry=pc0, max_ins=c.ins+15_000_000)
except Exception as e: print("异常",e)
after=snap_tcb()
diff=[(n,before[n],after[n]) for n in range(90) if before[n]!=after[n]]
print("TCB 表变化：%d 个槽"%len(diff))
for n,b,a in diff[:10]:
    print("   槽%-3d 前=%s 后=%s"%(n,b,a))
# 统计配置槽数
print("配置槽数：前=%d 后=%d"%(sum(1 for e,_ in before if e), sum(1 for e,_ in after if e)))
