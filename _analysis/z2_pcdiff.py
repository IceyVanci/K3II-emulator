
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
IDLE=0x02151A30; STK=0x0F001000
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def run(wake):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    uc.mem_map(0x0F000000,0x2000)
    if wake:
        for n in range(2,29):
            a=BASE+n*STRIDE
            if uc.mem_read(a+0x3B,1)[0]!=2: continue
            d=u32(uc,a+0x40)
            if not (0x02000000<=d<0x03100000): continue
            saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
            uc.reg_write(UC_ARM_REG_R0,a); uc.reg_write(UC_ARM_REG_R1,u32(uc,d))
            uc.reg_write(UC_ARM_REG_LR,IDLE); uc.reg_write(UC_ARM_REG_SP,STK)
            hit={"v":False}
            def on(ucx,a_,s,u):
                if a_==IDLE and not hit["v"]: hit["v"]=True; ucx.emu_stop()
            h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=IDLE,end=IDLE)
            c._probing=True
            try: uc.emu_start(0x0213F068,0,0,200000)
            finally:
                c._probing=False; uc.hook_del(h)
            for r,v in saved.items(): uc.reg_write(r,v)
    pcs=set()
    def onc(ucx,addr,s,u): pcs.add(addr)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
    c.resume(c.ins+3_000_000)
    uc.hook_del(h)
    return pcs, c
b,cb=run(False)
w,cw=run(True)
new=sorted(w-b)
print("基线 PC %d，唤醒 PC %d，新增 %d 个" % (len(b),len(w),len(new)))
print()
for p in new[:60]:
    print("   0x%08X" % p)
