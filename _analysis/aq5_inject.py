import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
PLO,PHI=0x02560000,0x02562FFF
def run(setbit, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if setbit:
        dev=[d for d in c.router.devices if d.name=="gpio"][0]
        cur=int.from_bytes(bytes(uc.mem_read(0xD0002054,4)),"little")
        uc.mem_write(0xD0002054,(cur|setbit).to_bytes(4,"little"))
    n=[0]
    def on(ucx,a,s,u): n[0]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=PLO,end=PHI)
    c.resume(c.ins+ins)
    uc.hook_del(h)
    return n[0]
b=run(0); w2=run(2); w8=run(8)
print("hits in slot-77 module 0x02560000..0x02562FFF over 20M:")
print("   baseline (bit 1 clear): %d" % b)
print("   gpio+0x54 |= 0x2      : %d" % w2)
print("   gpio+0x54 |= 0x8      : %d" % w8)
