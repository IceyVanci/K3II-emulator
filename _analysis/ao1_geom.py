import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
VAL={320:"320",240:"240",480:"480",272:"272",640:"640",368:"368",512:"512",720:"720",800:"800",1024:"1024",0x1E0:"0x1E0",0x280:"0x280",0x2D0:"0x2D0",0x100:"0x100"}
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
R=[(d.base,d.base+d.size-1,d.name) for d in c.router.devices]
def dname(a):
    for lo,hi,n in R:
        if lo<=a<=hi: return n,a-lo
    return None,None
hits=collections.Counter(); samples=[]
def onw(uc,access,address,size,value,user):
    if value is None or value not in VAL: return
    n,off=dname(address)
    if n is None: return
    hits[(n,off,value)]+=1
    if len(samples)<60: samples.append((c.ins, uc.reg_read(UC_ARM_REG_PC), n, off, value, size))
for lo,hi,n in R:
    try: c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=lo,end=hi)
    except Exception: pass
c.run(max_ins=1_140_000_000)
print("geometry-like device writes: %d distinct (device,offset,value)" % len(hits))
for (n,off,v),cnt in hits.most_common(30):
    print("   %-12s +0x%-5X val=%-6d (0x%X)  x%d" % (n,off,v,v,cnt))
