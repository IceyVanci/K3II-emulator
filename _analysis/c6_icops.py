
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
VT=[0x02122A08,0x02122A58,0x02122AA8,0x02122AB8,0x02122B08,0x02122B40,0x02122B78,0x02122BE4,0x02122C24,0x02122C90,0x02122C28,0x02122C98]
hit={}
def run(n):
    c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
    def on(uc,a,s,u):
        if 0x02122A00 <= a <= 0x02122CA0:
            hit[a]=hit.get(a,0)+1
    c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x02122A00,end=0x02122CA0)
    c.run(max_ins=n)
    # also read the bytes at each vtable entry to confirm they are code
    return c
for n in (20_000_000, 1_140_000_000):
    hit.clear()
    c=run(n)
    print("reach=%-12d ins=%d  IC-ops PCs hit=%d" % (n,c.ins,len(hit)))
    for a in sorted(hit)[:40]:
        print("   %08X  x%d" % (a,hit[a]))
