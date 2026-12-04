import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
CH=0x40000
REGIONS=[0x02000000+i*CH for i in range((0x03000000-0x02000000)//CH)]
def run(setbit, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if setbit:
        cur=int.from_bytes(bytes(uc.mem_read(0xD0002054,4)),"little")
        uc.mem_write(0xD0002054,(cur|setbit).to_bytes(4,"little"))
    cnt=collections.Counter()
    for base in REGIONS:
        def mk(b):
            def on(ucx,a,s,u): cnt[b]+=1
            return on
        uc.hook_add(unicorn.UC_HOOK_CODE,mk(base),begin=base,end=base+CH-1)
    c.resume(c.ins+ins)
    return cnt
b=run(0); w=run(2)
rows=[(base,b[base],w[base]) for base in REGIONS]
print("%10s %10s %10s %9s" % ("region","baseline","bit1 set","delta"))
for base,x,y in rows:
    if x or y:
        print("  0x%08X %10d %10d %+9d" % (base,x,y,y-x))
