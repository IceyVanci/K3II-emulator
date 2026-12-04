import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0; IDLE=0x02151A30; STK=0x0F001000
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def run(wake, setflag, ins=10_000_000):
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
    flagaddr=0x40BBDA68+0x44
    print("   flag @0x%08X before = 0x%02X" % (flagaddr, uc.mem_read(flagaddr,1)[0]))
    if setflag:
        cnt={"n":0}
        def onf(ucx,ad,s,u):
            if cnt["n"]<1:
                cnt["n"]+=1
                ucx.mem_write(flagaddr, b"\x01")
        uc.hook_add(unicorn.UC_HOOK_CODE,onf,begin=0x02714DFC,end=0x02714DFC)
    c.enable_tracking()
    c.resume(c.ins+ins)
    return set(c.dirty_pages), uc, flagaddr
for label,wake,sf in (("baseline",False,False),("wake66",True,False),("wake66+flag",True,True)):
    d,uc,fa=run(wake,sf)
    print("%-14s dirty pages = %d" % (label,len(d)))
