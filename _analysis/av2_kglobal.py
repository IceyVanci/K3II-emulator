import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
LO,HI=0x40308000,0x40308340
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
wr=collections.Counter(); rd=collections.Counter(); wpc=collections.defaultdict(set)
def onw(uc,access,address,size,value,user):
    wr[address]+=1; wpc[address].add(uc.reg_read(UC_ARM_REG_PC))
def onr(uc,access,address,size,value,user): rd[address]+=1
c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=LO,end=HI)
c.mu.hook_add(unicorn.UC_HOOK_MEM_READ,onr,begin=LO,end=HI)
c.run(max_ins=1_140_000_000)
print("boot complete: writes into 0x40308000..0x4030833F by address:")
for a in sorted(wr):
    print("   0x%08X  W x%-4d  R x%-6d  writers=%s" % (a,wr[a],rd.get(a,0),[hex(x) for x in sorted(wpc[a])[:4]]))
print("")
print("addresses READ but NEVER written:")
for a in sorted(rd):
    if a not in wr:
        print("   0x%08X  R x%d" % (a,rd[a]))
print("")
print("0x40308020: W=%d R=%d" % (wr.get(0x40308020,0), rd.get(0x40308020,0)))
