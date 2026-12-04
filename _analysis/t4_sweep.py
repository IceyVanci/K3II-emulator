
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
LO,HI=0x40308000,0x4030832C
STK=0x0F001000; SENT=0x0F000FE0
def trial(tid):
    c,_=S.restore(img, SNAP, mode="strict", with_devices=True)
    uc=c.mu
    uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
    saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
    uc.reg_write(UC_ARM_REG_R0,tid); uc.reg_write(UC_ARM_REG_R1,1)
    uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
    st={"v":False}
    def on(ucx,a,s,u):
        if a==SENT and not st["v"]: st["v"]=True; ucx.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
    c._probing=True
    rv=None
    try: uc.emu_start(0x0213EBA4,0,0,200000)
    finally:
        c._probing=False; uc.hook_del(h)
    rv=uc.reg_read(UC_ARM_REG_R0)
    for r,v in saved.items(): uc.reg_write(r,v)
    wr=[]
    def onw(ucx,access,address,size,value,user):
        if len(wr)<20: wr.append((address, ucx.reg_read(UC_ARM_REG_PC), value))
    h2=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=LO,end=HI)
    pcs=set()
    def onc(ucx,a,s,u): pcs.add(a)
    h3=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
    c.resume(c.ins+400_000)
    uc.hook_del(h2); uc.hook_del(h3)
    states=[uc.mem_read(0x409F8008+n*0xF0+0x3B,1)[0] for n in range(29)]
    return rv, len(pcs), len(wr), wr, states
print("%-4s %-8s %-9s %-8s %s" % ("任务","返回值","不同PC","段内写","状态分布"))
for tid in range(3,30):
    rv,n,wn,wr,states=trial(tid)
    print("%-4d 0x%08X %-9d %-8d 0=%d 1=%d 2=%d 8=%d%s" % (
        tid, rv, n, wn, states.count(0), states.count(1), states.count(2), states.count(8),
        ("   <<< 写了段内地址 "+ ", ".join("0x%08X"%x[0] for x in wr[:4])) if wr else ""), flush=True)
