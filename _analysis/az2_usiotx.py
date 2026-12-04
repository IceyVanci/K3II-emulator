import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
BASE=0x30080000
tx=[]
def onw(u,a,ad,s,v,us):
    off=ad-BASE
    if off==0x54: tx.append((c.ins, u.reg_read(UC_ARM_REG_PC), v, s))
c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=BASE,end=BASE+0xFFF)
c.run(max_ins=1_140_000_000)
print("TX bytes to usio+0x54: %d" % len(tx))
chars="".join(chr(v & 0xFF) if 32<=(v & 0xFF)<127 else "." for _,_,v,_ in tx)
print("as text: %r" % chars)
print("raw low bytes: %s" % [hex(v & 0xFFFF) for _,_,v,_ in tx[:80]])
