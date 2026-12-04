import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
LO,HI=0x20A00000,0x20D00000
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
srcs=collections.Counter(); samples=[]; n=[0]
def on(uc,addr,size,user):
    r0=uc.reg_read(UC_ARM_REG_R0)
    if not (LO<=r0<HI): return
    r1=uc.reg_read(UC_ARM_REG_R1)
    n[0]+=1; srcs[r1>>20]+=1
    if len(samples)<10: samples.append((c.ins,r0,r1,uc.reg_read(UC_ARM_REG_LR)))
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x027128BC,end=0x027128BC)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("memcpy stores INTO 0x20A00000 block: %d" % n[0])
print("src page histogram: %s" % {"0x%05X"%(k<<20):v for k,v in srcs.most_common(8)})
print("samples:")
for s in samples: print("   ins=%d dest=0x%08X src=0x%08X lr=0x%08X" % s)
