
import sys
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
uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
def call_fn(pc, args):
    saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
    for i,v in enumerate(args): uc.reg_write(UC_ARM_REG_R0+i, v)
    uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
    st={"v":False}
    def on(ucx,a_,s,u):
        if a_==SENT and not st["v"]: st["v"]=True; ucx.emu_stop()
    h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
    c._probing=True
    try: uc.emu_start(pc,0,0,200000)
    finally:
        c._probing=False; uc.hook_del(h)
    for r,v in saved.items(): uc.reg_write(r,v)
print("唤醒前状态:", " ".join("%02X"%uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(29)))
woke=[]
for n in range(2,29):
    a=BASE+n*STRIDE
    if uc.mem_read(a+0x3B,1)[0]!=2: continue
    desc=u32(a+0x40)
    mask=None
    if 0x02000000<=desc<0x03100000: mask=u32(desc)
    if mask is None: continue
    call_fn(0x0213F068,(a,mask))
    st=uc.mem_read(a+0x3B,1)[0]
    if st!=2: woke.append((n,hex(mask),st))
print("唤醒后状态:", " ".join("%02X"%uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(29)))
print()
print("被唤醒的:", woke if woke else "(无)")
