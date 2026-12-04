import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0; IDLE=0x02151A30; STK=0x0F001000
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
uc.mem_map(0x0F000000,0x2000)
a=TB+66*STR; d=u32(uc,a+0x40)
saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
uc.reg_write(UC_ARM_REG_R0,a); uc.reg_write(UC_ARM_REG_R1,u32(uc,d))
uc.reg_write(UC_ARM_REG_LR,IDLE); uc.reg_write(UC_ARM_REG_SP,STK)
hit={"v":False}
def on(ucx,ad,s,u):
    if ad==IDLE and not hit["v"]: hit["v"]=True; ucx.emu_stop()
h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=IDLE,end=IDLE)
c._probing=True
try: uc.emu_start(0x0213F068,0,0,200000)
finally:
    c._probing=False; uc.hook_del(h)
for r,v in saved.items(): uc.reg_write(r,v)
hot=collections.Counter()
def onp(ucx,ad,s,u): hot[ad]+=1
hp=uc.hook_add(unicorn.UC_HOOK_CODE,onp,begin=0x02700000,end=0x0272FFFF)
c.resume(c.ins+5_000_000)
uc.hook_del(hp)
print("top 20 hottest PCs in 0x0270-0x0272 after waking slot 66 (5M window):")
for pc,n in hot.most_common(20):
    print("   0x%08X  x%d" % (pc,n))
