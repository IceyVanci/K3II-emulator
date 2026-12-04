import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
samples=[]
lo=[None,None]; hi=[None,None]
n=[0]
first_ins=[None]
def on(uc,addr,size,user):
    r1=uc.reg_read(UC_ARM_REG_R1); r2=uc.reg_read(UC_ARM_REG_R2)
    n[0]+=1
    if first_ins[0] is None: first_ins[0]=c.ins
    if len(samples)<6: samples.append((c.ins,uc.reg_read(UC_ARM_REG_PC),r1,r2))
    for i,v in ((0,r1),(1,r2)):
        if v is not None:
            if lo[i] is None or v<lo[i]: lo[i]=v
            if hi[i] is None or v>hi[i]: hi[i]=v
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x024DD37C,end=0x024DD37C)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("NEON store site hits: %d, first ins=%s" % (n[0],first_ins[0]))
print("dest r1 range: 0x%08X..0x%08X" % (lo[0],hi[0]) if lo[0] else "dest none")
print("src  r2 range: 0x%08X..0x%08X" % (lo[1],hi[1]) if lo[1] else "src none")
print("samples:")
for s in samples: print("   ins=%d pc=0x%08X r1=0x%08X r2=0x%08X" % s)
