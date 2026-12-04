import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
LVS=0x40BBDCB8; A=LVS+0xAC8C; B=LVS+0xACAD; C=LVS+0xD258
def run(setflags, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if setflags:
        uc.mem_write(B, b"\x01"); uc.mem_write(C, b"\x01")
    started=[0]; worked=[0]
    uc.hook_add(unicorn.UC_HOOK_CODE,lambda u,a,s,us: started.__setitem__(0,started[0]+1),begin=0x02714F54,end=0x02714F54)
    uc.hook_add(unicorn.UC_HOOK_CODE,lambda u,a,s,us: worked.__setitem__(0,worked[0]+1),begin=0x0272AE9C,end=0x0272AE9C)
    n0=len(c.journal.records)
    c.enable_tracking()
    c.resume(c.ins+ins)
    recs=c.journal.records[n0:]
    dev=[r for r in recs if r.region not in ("irq","svc","UNMAPPED")]
    return len(c.dirty_pages), started[0], worked[0], len(dev), uc
d0,s0,w0,v0,_=run(False)
d1,s1,w1,v1,uc=run(True)
print("baseline : dirty=%d  start-work calls=%d  image-job calls=%d  device accesses=%d" % (d0,s0,w0,v0))
print("flags B,C: dirty=%d  start-work calls=%d  image-job calls=%d  device accesses=%d" % (d1,s1,w1,v1))
print("flag C after run = 0x%02X" % uc.mem_read(C,1)[0])
