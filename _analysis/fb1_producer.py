
"""逐个唤醒成像相关任务，看谁会给 LV 等的同步对象 0x40A02B28 发信号。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
EV=0x40A02B28
def probe(slot, n=6_000_000):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    def u8(a):
        try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
        except Exception: return None
    TB=0x409F8008+slot*0xF0
    STUB=0x0F000FF0; STK=0x0F0007F0
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    # 唤醒
    done={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    uc.reg_write(UC_ARM_REG_R0,TB); uc.reg_write(UC_ARM_REG_R1,0)
    c.max_ins=c.ins+300_000; c._stop_reason=""
    c.run(entry=0x0213F068, max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    W=collections.Counter()
    def onw(uc,access,address,size,value,user):
        if EV<=address<EV+0x20:
            W[(address,value,uc.reg_read(UC_ARM_REG_PC))]+=1
    uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
    c.timer_enable=True; c._stop_reason=""
    try: st=c.run(entry=pc0, max_ins=c.ins+n)
    except Exception: pass
    return done["ok"], sum(W.values()), W, u8(TB+0x3B)
CANDS=[17,18,19,20,21,22,23,24,62,70,72,73,75,76,77,79,80,81]
print("逐个唤醒成像相关任务，监视 0x40A02B28 的写：")
for s in CANDS:
    ok,tot,W,state=probe(s)
    mark="  <<< 有信号！" if tot>2 else ""
    print("   槽%-3d 唤醒=%s 该对象写=%d 状态=%s%s"%(s,ok,tot,state,mark))
    if tot>2:
        for (a,v,pcv),n in W.most_common(5):
            print("        0x%08X <- 0x%08X pc=0x%08X x%d"%(a,v,pcv,n))
