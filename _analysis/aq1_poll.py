import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
R=[(d.base,d.base+d.size-1,d.name) for d in c.router.devices]
def dname(a):
    for lo,hi,n in R:
        if lo<=a<=hi: return n,a-lo
    return None,None
reads=collections.Counter(); pcs=collections.defaultdict(collections.Counter)
def onr(uc,access,address,size,value,user):
    n,off=dname(address)
    if n is None: return
    reads[(n,off)]+=1
    pcs[(n,off)][uc.reg_read(UC_ARM_REG_PC)]+=1
for lo,hi,n in R:
    try: c.mu.hook_add(unicorn.UC_HOOK_MEM_READ,onr,begin=lo,end=hi)
    except Exception: pass
c.resume(c.ins+50_000_000)
print("total distinct (device,offset) read: %d" % len(reads))
print("top 25 most-polled device offsets in 50M from checkpoint:")
for (n,off),cnt in reads.most_common(25):
    top=pcs[(n,off)].most_common(1)[0]
    print("   %-12s +0x%-5X x%-6d  from pc=0x%08X" % (n,off,cnt,top[0]))
