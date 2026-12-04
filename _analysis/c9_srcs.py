
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
en=[]; cfg=[]
def on(uc,a,s,u):
    if a==0x02122A10:
        en.append(uc.reg_read(UC_ARM_REG_R5))
    elif a==0x02122B88:
        cfg.append((uc.reg_read(UC_ARM_REG_R5), uc.reg_read(UC_ARM_REG_R6)))
c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x02122A10,end=0x02122B88)
c.run(max_ins=20_000_000)
print("enabled  count=%d" % len(en))
print("  irqs:", " ".join(str(x) for x in sorted(en)))
print("config   count=%d" % len(cfg))
d={}
for irq,v in cfg: d[irq]=v
print("  irq:value pairs:", " ".join("%d:0x%02X"%(k,d[k]) for k in sorted(d)))
