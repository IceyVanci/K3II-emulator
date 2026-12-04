
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
STK=0x0F001000; SENT=0x0F000FE0
uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
uc.reg_write(UC_ARM_REG_R0,2); uc.reg_write(UC_ARM_REG_R1,1)
uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
hit={"v":False}
def on(ucx,a,s,u):
    if a==SENT and not hit["v"]:
        hit["v"]=True; ucx.emu_stop()
h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
c._probing=True
try: uc.emu_start(0x0213EBA4,0,0,200000)
finally:
    c._probing=False; uc.hook_del(h)
for r,v in saved.items(): uc.reg_write(r,v)
seq=[]
def onc(ucx,a,s,u):
    if len(seq)<400: seq.append((c.ins,a))
h2=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
c.resume(c.ins+120_000)
uc.hook_del(h2)
print("唤醒后前 120000 条指令的执行序列（前 60 条）:")
for ins,pc in seq[:60]:
    print("   %-12d 0x%08X" % (ins,pc))
em=[x for x in seq if 0x02614400<=x[1]<0x0261C000]
print()
print("落在 EMTsk 自己代码区(0x02614400-0x0261C000) 的指令数: %d" % len(em))
if em:
    print("首次进入 EMTsk 代码: ins=%d pc=0x%08X" % em[0])
    print("PC 范围: 0x%08X .. 0x%08X" % (min(p for _,p in em), max(p for _,p in em)))
