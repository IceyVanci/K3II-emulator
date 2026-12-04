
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
desc={}
plan=[]
for n in range(29):
    a=BASE+n*STRIDE
    st=uc.mem_read(a+0x3B,1)[0]
    wq=u32(a+0x40)
    if st==2 and 0x02000000<=wq<0x03000000:
        mask=u32(wq)
        desc[mask]=desc.get(mask,0)+1
        plan.append((n+1, mask))
print("等待描述符首字（掩码）分布:", {hex(k):v for k,v in desc.items()})
print()
print("计划唤醒:", [(tid, hex(m)) for tid,m in plan][:32])
uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
def call_setevent(tid, bit_index):
    saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
    uc.reg_write(UC_ARM_REG_R0,tid); uc.reg_write(UC_ARM_REG_R1,bit_index)
    uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
    st={"v":False}
    def on(ucx,a_,s,u):
        if a_==SENT and not st["v"]: st["v"]=True; ucx.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
    c._probing=True
    try: uc.emu_start(0x0213EBA4,0,0,200000)
    finally:
        c._probing=False; uc.hook_del(h)
    rv=uc.reg_read(UC_ARM_REG_R0)
    for r,v in saved.items(): uc.reg_write(r,v)
    return rv
done=[]
for tid,mask in plan:
    bit=(mask.bit_length())   # mask = 1<<(bit-1) -> bit = bit_length
    rv=call_setevent(tid, bit)
    done.append((tid,bit,rv))
print("调用结果:", [(t,b,hex(r)) for t,b,r in done])
states=[uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(29)]
print("唤醒后状态:", " ".join("%02X"%s for s in states))
print("  运行=%d 就绪=%d 等待=%d 终止=%d" % (states.count(0),states.count(1),states.count(2),states.count(8)))
