import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0; IDLE=0x02151A30; STK=0x0F001000
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def run(wake, ins=20_000_000):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if wake:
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
    c.enable_tracking()
    c.resume(c.ins+ins)
    return set(c.dirty_pages)
b=run(False); w=run(True)
print("dirty pages baseline=%d  wake66=%d" % (len(b),len(w)))
new=sorted(w-b)
print("pages dirtied ONLY when slot 66 woken: %d" % len(new))
runs=[]
cur=None
for p in new:
    if cur and p==cur[1]+1: cur[1]=p
    else:
        if cur: runs.append(tuple(cur))
        cur=[p,p]
if cur: runs.append(tuple(cur))
print("contiguous runs:")
for lo,hi in runs[:20]:
    print("   0x%08X..0x%08X  %d pages (%d KB)" % (lo<<12,(hi<<12)+0xFFF,hi-lo+1,(hi-lo+1)*4))
