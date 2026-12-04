import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
def run(setbit, ins=5_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if setbit:
        cur=int.from_bytes(bytes(uc.mem_read(0xD0002054,4)),"little")
        uc.mem_write(0xD0002054,(cur|setbit).to_bytes(4,"little"))
    cnt=collections.Counter(); last=[0]
    def on(ucx,a,s,u):
        cnt[a>>24]+=1; last[0]=a
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on)
    c.resume(c.ins+ins)
    uc.hook_del(h)
    return cnt, last[0], c
for sb in (0,2):
    cnt,last,c=run(sb)
    tot=sum(cnt.values())
    print("setbit=%d : total hooked instrs=%d, final PC=0x%08X" % (sb,tot,last))
    print("   by top byte: %s" % {"0x%02X"%k:v for k,v in cnt.most_common(8)})
