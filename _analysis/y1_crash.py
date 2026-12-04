
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
STK=0x0F001000; SENT=0x0F000FE0
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
a=BASE+2*STRIDE
d=u32(a+0x40)
saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
uc.reg_write(UC_ARM_REG_R0,a); uc.reg_write(UC_ARM_REG_R1,u32(d))
uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
st={"v":False}
def on(ucx,a_,s,u):
    if a_==SENT and not st["v"]: st["v"]=True; ucx.emu_stop()
h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
c._probing=True
try: uc.emu_start(0x0213F068,0,0,200000)
finally:
    c._probing=False; uc.hook_del(h)
for r,v in saved.items(): uc.reg_write(r,v)
ring=collections.deque(maxlen=80)
def onc(ucx,a_,s,u):
    ring.append((c.ins,a_,ucx.reg_read(UC_ARM_REG_CPSR)))
h2=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
try:
    c.resume(c.ins+3000)
except Exception as e:
    print("异常:", e)
uc.hook_del(h2)
print("结束: ins=%d PC=0x%08X stop=%s" % (c.ins, uc.reg_read(UC_ARM_REG_PC), c._stop_reason))
print()
print("崩溃前最后 40 条:")
for ins,pc,cpsr in list(ring)[-40:]:
    print("   ins=%-12d pc=0x%08X cpsr=0x%08X" % (ins,pc,cpsr))
