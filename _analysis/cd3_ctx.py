
"""抓 0x212BCE0 / 0x212BC90 在 LV 初始化里看到的内核上下文状态。"""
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
    return o["ok"], st["stop_reason"]
call(0x02662C04,[LVS],limit=500000); call(0x02672CE0,[LVS,0],limit=3000000)
ctxlog=collections.Counter(); reslog=collections.Counter()
def p(uc,address,size,user):
    if address==0x0212BCF0:   # ldrsb r4,[r0,#8] 在 0x212BCE0 里
        ptr=uc.reg_read(UC_ARM_REG_R0)
        try:
            b=int.from_bytes(bytes(uc.mem_read(ptr+8,1)),"little",signed=True)
            w0=int.from_bytes(bytes(uc.mem_read(ptr,4)),"little")
        except Exception:
            b=None; w0=None
        ctxlog[(ptr,b,w0)]+=1
    if address==0x0212BCA4:   # ldr r0,[r0] 在 0x212BC90 里
        reslog["bc90_hit"]+=1
h=uc.hook_add(unicorn.UC_HOOK_CODE,p)
uc.mem_write(LVS+0x97A3, b"\x00")
ok,st=call(0x02673390,[LVS],limit=6_000_000)
uc.hook_del(h)
print("LV 初始化 stop=%s"%st)
print("=== 0x212BCE0 看到的上下文 ===")
for (ptr,b,w0),n in ctxlog.most_common(6):
    print("   ctx=0x%08X  byte[+8]=%s  [+0]=0x%08X  x%d"%(ptr,b, w0 or 0, n))
print("0x212BC90 命中次数 = %d"%reslog["bc90_hit"])
