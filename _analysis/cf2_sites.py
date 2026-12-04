
"""在 LV 运行中给所有加载 0xFFE70000 的指令下钩子，看哪一条真的被执行。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
LVS=0x41800000
SITES=[0x021280D0,0x0212810C,0x0212AA5C,0x0212C028,0x0212C118,0x0212CC98,0x0212D88C,
       0x0212E9C4,0x0212FD48,0x0212FF98,0x021313F4,0x021315EC,0x02132114,0x0213221C,
       0x0213231C,0x021323CC,0x021324F0,0x02132730,0x021329D8,0x02132CB8,0x02132DB0,
       0x021343B4,0x02135904,0x02135B20,0x02135D40,0x02137884,0x02137938,0x021379EC,
       0x02137AC4,0x02137BDC,0x02137CBC,0x02137D98,0x02137EA4,0x02137F9C,0x0213808C,
       0x0213E14C,0x0213E4C0,0x0213E594,0x0213E9D4,0x0213EAE8,0x0213EDC0,0x0213EE68,
       0x0213EF58,0x02144494,0x021453B8]
SITES+= [0x02615814,0x02615A10,0x02615B38,0x02615D30,0x02615E80,0x02615F44,0x02616008,0x02616254]
SS=set(SITES)
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
STUB=0x0F000FF0; STK=0x0F000F00
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS, b"\x00"*0x10000)
base=uc.reg_read(UC_ARM_REG_CPSR)
def call(entry,args=(),limit=2000000):
    o={"ok":False}
    def p0(uc,address,size,user):
        if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,base|0x80)
    uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    st=c.run(entry=entry, max_ins=c.max_ins)
    uc.hook_del(h)
    return o["ok"], st["stop_reason"]
call(0x02662C04,[LVS],limit=500000); call(0x02672CE0,[LVS,0],limit=3000000)
uc.mem_write(LVS+0x97A3, b"\x00")
H=collections.Counter()
def p(uc,address,size,user):
    if address in SS: H[address]+=1
h=uc.hook_add(unicorn.UC_HOOK_CODE,p)
call(0x02673390,[LVS],limit=4_000_000)
uc.hook_del(h)
print("被执行的 0xFFE70000 加载点：")
for a,n in H.most_common(10):
    print("   0x%08X  x%d"%(a,n))
if not H: print("   （一个都没执行）")
