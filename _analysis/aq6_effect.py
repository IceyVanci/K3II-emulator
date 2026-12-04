import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0
def run(setbit, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if setbit:
        dev=[d for d in c.router.devices if d.name=="gpio"][0]
        cur=int.from_bytes(bytes(uc.mem_read(0xD0002054,4)),"little")
        uc.mem_write(0xD0002054,(cur|setbit).to_bytes(4,"little"))
    seen=set()
    def on(ucx,a,s,u):
        if len(seen)<4000: seen.add(a)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on)
    c.resume(c.ins+ins)
    uc.hook_del(h)
    st77=uc.mem_read(TB+77*STR+0x3B,1)[0]
    return seen, st77, c
b,stb,_=run(0)
w,stw,c=run(2)
new=sorted(w-b)
print("slot 77 state: baseline=0x%02X  with bit set=0x%02X" % (stb,stw))
print("PC sets: baseline=%d  bit-set=%d  only-in-bitset=%d" % (len(b),len(w),len(new)))
print("first 20 only-in-bitset PCs: %s" % [hex(x) for x in new[:20]])
gone=sorted(b-w)
print("first 10 PCs that disappear: %s" % [hex(x) for x in gone[:10]])
