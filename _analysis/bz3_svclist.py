
"""LV 初始化期间的内核服务调用清单（类别 + 返回值）。"""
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
try: uc.mem_map(0x00001000,0x3000)
except Exception: pass
STUB=0x0F000FF0; STK=0x0F000F00
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
cpsr=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=3000000):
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
    return o["ok"], st["stop_reason"]
call(0x02662C04,[LVS]); call(0x02672CE0,[LVS,0])
pend={}; res=collections.Counter()
def p(uc,address,size,user):
    if address==0x02544CB8: pend["r1"]=uc.reg_read(UC_ARM_REG_R1)
    elif address==0x02544CBC:
        r1=pend.pop("r1",None)
        if r1 is not None: res[(r1>>16 & 0xFFFF, uc.reg_read(UC_ARM_REG_R0))]+=1
h=uc.hook_add(unicorn.UC_HOOK_CODE,p)
uc.mem_write(LVS+0x97A3, b"\x00")
ok,st=call(0x02673390,[LVS],limit=20_000_000)
uc.hook_del(h)
print("LV 初始化 stop=%s"%st)
print("%-8s %-12s %s"%("服务类","返回","次数"))
for (cl,r0),n in res.most_common(15):
    print("0x%04X   0x%08X   %d"%(cl,r0,n))
