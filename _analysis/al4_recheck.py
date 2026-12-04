import sys
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
PLO,PHI=0x02510000,0x02510FFF
def run(inject, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if inject:
        for i in range(210):
            uc.mem_write(0x40A01808+i*0x20+0x1C,(0xFFFFFFFF).to_bytes(4,"little"))
    hits=[0]
    def on(ucx,a,s,u): hits[0]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=PLO,end=PHI)
    c.resume(c.ins+ins)
    uc.hook_del(h)
    return hits[0]
print("page 0x02510000 hits, no injection : %d" % run(False))
print("page 0x02510000 hits, all injected: %d" % run(True))
