
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
CAND=[0x404B07CC,0x40B2F900,0x4030832C,0x40A135AC,0x40A0DD60]
def trial(handle):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    if handle is not None:
        uc.mem_write(0x40308020, handle.to_bytes(4,"little"))
    STK=0x0F001000; SENT=0x0F000FE0
    uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
    saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
    uc.reg_write(UC_ARM_REG_R0,2); uc.reg_write(UC_ARM_REG_R1,1)
    uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
    st={"v":False}
    def on(ucx,a,s,u):
        if a==SENT and not st["v"]: st["v"]=True; ucx.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
    c._probing=True
    try: uc.emu_start(0x0213EBA4,0,0,200000)
    finally:
        c._probing=False; uc.hook_del(h)
    for r,v in saved.items(): uc.reg_write(r,v)
    pcs=set()
    def onc(ucx,a,s,u): pcs.add(a)
    h2=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
    c.resume(c.ins+1_000_000)
    uc.hook_del(h2)
    states=[uc.mem_read(0x409F8008+n*0xF0+0x3B,1)[0] for n in range(29)]
    disp=len([p for p in pcs if 0x02660000<=p<0x02680000])
    return len(pcs), states, uc.reg_read(UC_ARM_REG_PC), disp
print("%-12s %-12s %-10s %-10s %s" % ("句柄值","不同PC数","运行中","等待中","PC"))
for h in [None]+CAND:
    n,st,pc,disp=trial(h)
    print("%-12s %-12d %-10d %-10d 0x%08X  显示区PC=%d" % (
        ("不注入" if h is None else "0x%08X"%h), n, st.count(0), st.count(2), pc, disp), flush=True)
