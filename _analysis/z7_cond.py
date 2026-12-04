
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
IDLE=0x02151A30; STK=0x0F001000
OBJ=0x40A027E8; COND=OBJ+0x1C; MASK=0x60B
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def trial(set_cond):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    uc.mem_map(0x0F000000,0x2000)
    a=BASE+2*STRIDE
    d=u32(uc,a+0x40); mask=u32(uc,d)
    if set_cond:
        uc.mem_write(COND,(u32(uc,COND)|MASK).to_bytes(4,"little"))
    saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
    uc.reg_write(UC_ARM_REG_R0,a); uc.reg_write(UC_ARM_REG_R1,mask)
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
    pcs=collections.Counter()
    def onc(ucx,addr,s,u): pcs[addr]+=1
    h=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
    c.resume(c.ins+3_000_000)
    uc.hook_del(h)
    st=[uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(29)]
    return pcs, st, uc
for sc in (False, True):
    pcs,st,uc=trial(sc)
    code=sorted(p for p in pcs if 0x02000000<=p<0x03000000)
    print("set_cond=%s -> 不同PC=%d 运行=%d 就绪=%d 等待=%d 范围 0x%08X..0x%08X 条件字=0x%08X" % (
        sc, len(pcs), st.count(0), st.count(1), st.count(2),
        code[0] if code else 0, code[-1] if code else 0, u32(uc,COND)), flush=True)
