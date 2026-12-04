import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
LO,HI=0x20A00000,0x20D00000
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
addrs=collections.Counter(); sizes=collections.Counter(); pcs=collections.Counter(); insr=[]
rec=[]
def onw(ucx,access,address,size,value,user):
    addrs[address]+=1; sizes[size]+=1; pcs[ucx.reg_read(UC_ARM_REG_PC)]+=1
    insr.append(c.ins)
    if len(rec)<10: rec.append((c.ins, ucx.reg_read(UC_ARM_REG_PC), address, size, value))
h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=LO,end=HI)
c.run(max_ins=60_000_000)
c.mu.hook_del(h)
print("writes in first 60M instructions: %d" % sum(addrs.values()))
print("distinct addresses: %d, size dist: %s" % (len(addrs), dict(sizes)))
print("writer PCs: %s" % {hex(k):v for k,v in pcs.most_common(6)})
if addrs:
    lo=min(addrs); hi=max(addrs)
    print("range 0x%08X..0x%08X span %.2f MB" % (lo,hi,(hi-lo)/1048576))
    print("first ins=%d last ins=%d" % (min(insr),max(insr)))
print("samples:")
for t in rec: print("   ins=%d pc=0x%08X addr=0x%08X size=%d val=0x%X" % t)
