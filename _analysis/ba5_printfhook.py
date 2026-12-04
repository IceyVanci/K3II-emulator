import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
hits=[]
def on(u,a,s,us):
    lr=u.reg_read(UC_ARM_REG_LR); r0=u.reg_read(UC_ARM_REG_R0); r1=u.reg_read(UC_ARM_REG_R1)
    try: s1=bytes(u.mem_read(r1,32)).split(b"\x00")[0]
    except Exception: s1=b"?"
    hits.append((c.ins,lr,r0,r1,s1))
c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x027073EC,end=0x027073EC)
c.run(max_ins=1_140_000_000)
print("printf-wrapper calls: %d" % len(hits))
for ins,lr,r0,r1,s1 in hits[:30]:
    print("   ins=%-12d caller=0x%08X r0=0x%08X fmt@0x%08X %r" % (ins,lr,r0,r1,s1))
