import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
def devrange():
    out=[]
    for d in c.router.devices:
        out.append((d.base, d.base+d.size-1, d.name))
    return out
R=devrange()
def dname(a):
    for lo,hi,n in R:
        if lo<=a<=hi: return n, a-lo
    return None,None
hits=[]
def onw(uc,access,address,size,value,user):
    if value is None: return
    if not (0x40000000 <= value < 0x42000000): return
    n,off=dname(address)
    if n is None: return
    if len(hits)<400: hits.append((c.ins, uc.reg_read(UC_ARM_REG_PC), n, off, value, size))
for lo,hi,n in R:
    try: c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=lo,end=hi)
    except Exception: pass
c.run(max_ins=1_140_000_000)
print("device writes whose value looks like a DRAM pointer: %d (capped) " % len(hits))
agg=collections.Counter((n,off) for _,_,n,off,_,_ in hits)
for (n,off),cnt in agg.most_common(25):
    ex=[h for h in hits if h[2]==n and h[3]==off][0]
    print("   %-12s +0x%-5X  x%-4d  first value=0x%08X at pc=0x%08X ins=%d" % (n,off,cnt,ex[4],ex[1],ex[0]))
