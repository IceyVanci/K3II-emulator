import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
LO,HI=0x20A00000,0x20D00000
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
addrs=collections.Counter(); sizes=collections.Counter(); pcs=collections.Counter()
rec=[]
def onw(ucx,access,address,size,value,user):
    addrs[address]+=1; sizes[size]+=1; pcs[ucx.reg_read(UC_ARM_REG_PC)]+=1
    if len(rec)<12: rec.append((c.ins, ucx.reg_read(UC_ARM_REG_PC), address, size, value))
h=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=LO,end=HI)
c.resume(c.ins+20_000_000)
uc.hook_del(h)
print("writes to 0x20A00000..0x20D00000 in 20M instructions from boot checkpoint: %d" % sum(addrs.values()))
print("distinct addresses: %d" % len(addrs))
print("size distribution: %s" % dict(sizes))
print("writer PCs: %s" % {hex(k):v for k,v in pcs.most_common(5)})
if addrs:
    lo=min(addrs); hi=max(addrs)
    print("address range: 0x%08X .. 0x%08X  (%.2f MB span)" % (lo,hi,(hi-lo)/1048576))
print("first writes:")
for t in rec: print("   ins=%d pc=0x%08X addr=0x%08X size=%d val=0x%X" % t)
