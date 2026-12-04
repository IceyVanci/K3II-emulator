
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0; Q=0x40308E20
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def w32(uc,a,v): uc.mem_write(a, v.to_bytes(4,"little"))
def trial(slot, set_cur):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    a=BASE+slot*STRIDE
    desc=u32(uc,a+0x40); mask=u32(uc,desc)
    uc.mem_write(a+0x3B, bytes([1]))
    w32(uc,a+0x00,Q); w32(uc,a+0x04,Q); w32(uc,Q,a); w32(uc,Q+4,a)
    p50=u32(uc,a+0x50)
    if 0x40000000<=p50<0xC0000000: w32(uc,p50,mask)
    if set_cur: w32(uc,0x409F6824,a)
    pcs=set()
    def onc(ucx,addr,s,u): pcs.add(addr)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
    c.resume(c.ins+2_000_000)
    uc.hook_del(h)
    st=[uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(29)]
    code=sorted(p for p in pcs if 0x02000000<=p<0x03000000)
    return c, uc, pcs, st, code
for set_cur in (False, True):
    c,uc,pcs,st,code=trial(2,set_cur)
    print("set_cur=%s -> PC=0x%08X stop=%s 不同PC=%d 状态=%s" % (
        set_cur, uc.reg_read(UC_ARM_REG_PC), c._stop_reason, len(pcs),
        " ".join("%02X"%s for s in st)))
    print("        运行=%d 就绪=%d 等待=%d 终止=%d" % (st.count(0),st.count(1),st.count(2),st.count(8)))
