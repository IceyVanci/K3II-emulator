
"""低内存窗口已扩到 16 KiB：不再用试验台补页，直接跑 LV 链。"""
import sys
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
cpsr=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2000000):
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    st=c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    rej=None
    try:
        for r in reversed(list(c.journal.records)):
            if "reject" in str(r.reason): rej=(r.pc,r.addr,r.kind); break
    except Exception: pass
    return o["ok"], st["stop_reason"], uc.reg_read(UC_ARM_REG_PC), rej
ok1,st1,pc1,rej1=call(0x02662C04,[LVS],limit=500000)
print("绑定 0x02662C04: 返回=%s stop=%s pc=0x%08X 缺失=%s"%(ok1,st1,pc1,rej1))
ok2,st2,pc2,rej2=call(0x02672CE0,[LVS,0],limit=3000000)
print("构造 0x02672CE0: 返回=%s stop=%s pc=0x%08X 缺失=%s"%(ok2,st2,pc2,rej2))
ok3,st3,pc3,rej3=call(0x02673390,[LVS],limit=5_000_000)
print("LV 初始化 0x02673390: 返回=%s stop=%s pc=0x%08X 缺失=%s"%(ok3,st3,pc3,rej3))
