import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
NAMES=("hdmi","codecbus","blk30014","dsp-exc2","dsp-exc","imgproc1")
R=[(d.base,d.base+d.size-1,d.name) for d in c.router.devices if d.name in NAMES]
recs=collections.defaultdict(list)
def mk(name):
    def onw(uc,access,address,size,value,user):
        if len(recs[name])<200: recs[name].append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, value, size))
    return onw
for lo,hi,n in R:
    c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,mk(n),begin=lo,end=hi)
c.run(max_ins=1_140_000_000)
for name in NAMES:
    rs=recs.get(name,[])
    print("=== %s : %d writes (capped) ===" % (name,len(rs)))
    for ins,pc,addr,val,size in rs[:40]:
        print("   ins=%-12d pc=0x%08X addr=0x%08X val=0x%X size=%d" % (ins,pc,addr,val,size))
