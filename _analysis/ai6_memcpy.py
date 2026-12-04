import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
recmap=collections.Counter(); samples=[]
lo=[None,None]; hi=[None,None]
n=[0]
def on(uc,addr,size,user):
    r0=uc.reg_read(UC_ARM_REG_R0); r1=uc.reg_read(UC_ARM_REG_R1)
    n[0]+=1
    recmap[(r0&0xFF000000, r1&0xFF000000)]+=1
    if len(samples)<8: samples.append((c.ins,r0,r1))
    for i,v in ((0,r0),(1,r1)):
        if lo[i] is None or v<lo[i]: lo[i]=v
        if hi[i] is None or v>hi[i]: hi[i]=v
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x027128BC,end=0x027128BC)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("memcpy inner-store hits: %d" % n[0])
print("dest range 0x%08X..0x%08X" % (lo[0],hi[0]))
print("src  range 0x%08X..0x%08X" % (lo[1],hi[1]))
print("(dest>>24, src>>24) histogram: %s" % {("0x%02X"%k[0],"0x%02X"%k[1]):v for k,v in recmap.most_common(8)})
print("samples:")
for s in samples: print("   ins=%d dest=0x%08X src=0x%08X" % s)
