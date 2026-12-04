import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
hits=[]
def on(u,a,s,us):
    lr=u.reg_read(UC_ARM_REG_LR); r0=u.reg_read(UC_ARM_REG_R0)
    try: s0=bytes(u.mem_read(r0,24)).split(b"\x00")[0]
    except Exception: s0=b"?"
    hits.append((c.ins,lr,r0,s0))
c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x027073A4,end=0x027073A4)
c.run(max_ins=1_140_000_000)
print("puts calls: %d" % len(hits))
for ins,lr,r0,s0 in hits[:40]:
    print("   ins=%-12d caller=0x%08X str@0x%08X %r" % (ins,lr,r0,s0))
