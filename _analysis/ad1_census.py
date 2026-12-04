import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
LO=0x40A01808; N=210; STR=0x20; HI=LO+N*STR
vals=collections.defaultdict(set)
writers=collections.defaultdict(collections.Counter)
total=[0]
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
def onw(uc,access,address,size,value,user):
    off=(address-LO)%STR
    if off!=0x1C: return
    idx=(address-LO)//STR
    total[0]+=1
    if value is not None:
        vals[idx].add(value)
        writers[idx][uc.reg_read(UC_ARM_REG_PC)]+=1
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=LO,end=HI)
c.run(max_ins=1_140_000_000)
c.mu.hook_del(h)
print("total writes to +0x1C of the 210-entry table: %d" % total[0])
print("entries ever written: %d / %d" % (len(vals),N))
print("")
print("idx  addr        values written                 count  top writer")
for idx in sorted(vals):
    e=LO+idx*STR
    vs=sorted(vals[idx])
    top=writers[idx].most_common(1)[0]
    print("%3d  0x%08X  %-30s %-6d 0x%08X x%d" % (idx,e,",".join("0x%X"%v for v in vs[:8]),sum(writers[idx].values()),top[0],top[1]))
print("")
never=[i for i in range(N) if i not in vals]
print("entries NEVER written: %d" % len(never))
