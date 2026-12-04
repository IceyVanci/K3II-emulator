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
reads=collections.Counter()
def onr(ucx,acc,addr,size,val,user): reads[addr]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr,begin=0x40000000,end=0x41FFFFFF)
c.resume(c.ins+3_000_000)
print("top 20 most-read DRAM addresses while slot 66 spins:")
for addr,n in reads.most_common(20):
    v=u32(uc,addr)
    print("   0x%08X  x%-7d value=0x%08X" % (addr,n,v))
