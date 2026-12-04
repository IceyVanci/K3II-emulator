import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
TB=0x409F8008; STR=0xF0; IDLE=0x02151A30; STK=0x0F001000
CH=0x40000
REG=[0x02000000+i*CH for i in range((0x03000000-0x02000000)//CH)]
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
    cnt=collections.Counter()
    for b in REG:
        def mk(bb):
            def on(ucx,ad,s,u): cnt[bb]+=1
            return on
        uc.hook_add(unicorn.UC_HOOK_CODE,mk(b),begin=b,end=b+CH-1)
    c.resume(c.ins+ins)
    return cnt
b=run(False); w=run(True)
print("%10s %10s %10s %10s" % ("region","baseline","wake66","delta"))
for r in REG:
    d=w[r]-b[r]
    if abs(d)>3000:
        print("  0x%08X %10d %10d %+10d" % (r,b[r],w[r],d))
