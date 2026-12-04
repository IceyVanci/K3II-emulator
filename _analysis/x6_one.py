
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
STK=0x0F001000; SENT=0x0F000FE0
def trial(slot):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
    a=BASE+slot*STRIDE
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
    pcs=set()
    def onc(ucx,a_,s,u): pcs.add(a_)
    h2=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
    c.resume(c.ins+5_000_000)
    uc.hook_del(h2)
    states=[uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(29)]
    return len(pcs), states, uc.reg_read(UC_ARM_REG_PC), c._stop_reason, c.ins-1_140_000_000
print("%-4s %-8s %-9s %-10s %-9s %s" % ("槽","不同PC","运行","等待","实际跑","停止原因/PC"))
for slot in range(2,8):
    n,st,pc,reason,delta=trial(slot)
    print("%-4d %-8d %-9d %-10d %-9d %s PC=0x%08X" % (
        slot,n,st.count(0),st.count(2),delta,reason or "(空)",pc), flush=True)
