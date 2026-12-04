import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
NAMES=("blk30014","dsp-exc2")
R=[(d.base,d.base+d.size-1,d.name) for d in c.router.devices if d.name in NAMES]
recs=collections.defaultdict(list)
def mk(n,base):
    def on(uc,access,address,size,value,user):
        off=address-base
        if access==unicorn.UC_MEM_WRITE:
            recs[(n,off)].append((c.ins,uc.reg_read(UC_ARM_REG_PC),value,size))
        else:
            recs[(n,off)].append((c.ins,uc.reg_read(UC_ARM_REG_PC),None,size))
    return on
for lo,hi,n in R:
    c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,mk(n,lo),begin=lo,end=hi)
    c.mu.hook_add(unicorn.UC_HOOK_MEM_READ,mk(n,lo),begin=lo,end=hi)
c.run(max_ins=1_140_000_000)
for n in NAMES:
    ks=sorted([(k[1],v) for k,v in recs.items() if k[0]==n])
    print("=== %s : %d distinct offsets touched ===" % (n,len(ks)))
    for off,v in ks:
        print("   +0x%-4X x%-4d first: pc=0x%08X val=%s size=%d" % (off,len(v),v[0][1],(hex(v[0][2]) if v[0][2] is not None else "R"),v[0][3]))
