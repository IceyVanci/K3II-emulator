import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
CH=0x40000
REGIONS=[0x02000000+i*CH for i in range((0x03000000-0x02000000)//CH)]
def run(bits, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if bits:
        cur=int.from_bytes(bytes(uc.mem_read(0xD0002054,4)),"little")
        uc.mem_write(0xD0002054,(cur|bits).to_bytes(4,"little"))
    cnt=collections.Counter()
    for base in REGIONS:
        def mk(b):
            def on(ucx,a,s,u): cnt[b]+=1
            return on
        uc.hook_add(unicorn.UC_HOOK_CODE,mk(base),begin=base,end=base+CH-1)
    c.resume(c.ins+ins)
    st77=uc.mem_read(0x409F8008+77*0xF0+0x3B,1)[0]
    return sum(cnt.values()), cnt, st77
base_tot,_,st0=run(0)
print("baseline total code hits in 20M = %d, slot77 state=0x%02X" % (base_tot,st0), flush=True)
print("%8s %12s %10s %6s %8s" % ("bit","total hits","ratio","state","top region"))
for bit in (1,2,4,8,0x10,0x20,0x40,0x80,0x100):
    tot,cnt,st=run(bit)
    top=cnt.most_common(1)[0][0] if cnt else 0
    print("  0x%04X %12d %10.2f 0x%02X   0x%08X" % (bit,tot,tot/base_tot if base_tot else 0,st,top), flush=True)
