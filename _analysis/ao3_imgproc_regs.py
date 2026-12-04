import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
R=[(d.base,d.base+d.size-1,d.name) for d in c.router.devices if d.name in ("imgproc0","imgproc1")]
regs=collections.defaultdict(list)
def mk(name):
    def onw(uc,access,address,size,value,user):
        off=address-[b for b,h,n in R if n==name][0]
        if len(regs[(name,off)])<6: regs[(name,off)].append((c.ins,uc.reg_read(UC_ARM_REG_PC),value,size))
    return onw
for lo,hi,n in R:
    c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,mk(n),begin=lo,end=hi)
c.run(max_ins=1_140_000_000)
for name in ("imgproc0","imgproc1"):
    rs=sorted([(off,v) for (n,off),v in regs.items() if n==name])
    print("=== %s : %d distinct offsets written ===" % (name,len(rs)))
    for off,v in rs:
        print("   +0x%-5X  first: val=0x%-8X size=%d  pc=0x%08X" % (off,v[0][2],v[0][3],v[0][1]))
