import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
seen=[]
def on(uc,a,s,us):
    r0=uc.reg_read(UC_ARM_REG_R0)
    if len(seen)<10: seen.append((c.ins,r0))
c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x026657FC,end=0x026657FC)
c.run(max_ins=1_140_000_000)
print("0x026657FC entered %d times" % len(seen))
for ins,r0 in seen: print("   ins=%d lvs_obj=0x%08X" % (ins,r0))
