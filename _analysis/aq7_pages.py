import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
PAGES=[0x02560000,0x02129000,0x0212C000,0x0270C000,0x02151000,0x024D9000,0x02545000,0x026FEA50&~0xFFF]
def run(setbit, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if setbit:
        cur=int.from_bytes(bytes(uc.mem_read(0xD0002054,4)),"little")
        uc.mem_write(0xD0002054,(cur|setbit).to_bytes(4,"little"))
    cnt=collections.Counter()
    def mk(pg):
        def on(ucx,a,s,u): cnt[pg]+=1
        return on
    for pg in PAGES:
        uc.hook_add(unicorn.UC_HOOK_CODE,mk(pg),begin=pg,end=pg+0xFFF)
    c.resume(c.ins+ins)
    return cnt
b=run(0); w=run(2)
print("page-range hit counts over 20M (reliable metric):")
print("%12s %10s %10s %8s" % ("page","baseline","bit1 set","ratio"))
for pg in PAGES:
    r=(w[pg]/b[pg]) if b[pg] else 0.0
    print("  0x%08X %10d %10d %8.2f" % (pg,b[pg],w[pg],r))
