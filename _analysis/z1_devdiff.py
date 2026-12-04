
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
IDLE=0x02151A30; STK=0x0F001000
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")

def run(wake):
    c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    uc.mem_map(0x0F000000,0x2000)
    if wake:
        for n in range(2,29):
            a=BASE+n*STRIDE
            if uc.mem_read(a+0x3B,1)[0]!=2: continue
            d=u32(uc,a+0x40)
            if not (0x02000000<=d<0x03100000): continue
            saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
            uc.reg_write(UC_ARM_REG_R0,a); uc.reg_write(UC_ARM_REG_R1,u32(uc,d))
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
    n0=len(c.journal.records)
    c.resume(c.ins+3_000_000)
    recs=c.journal.records[n0:]
    reads=set(); writes=set()
    for r in recs:
        if r.kind=="R": reads.add((r.addr, r.pc))
        elif r.kind=="W": writes.add((r.addr, r.pc))
    return reads, writes, c

b_r,b_w,cb=run(False)
w_r,w_w,cw=run(True)
print("基线: 设备读 %d 个不同 (addr,pc)，写 %d 个" % (len(b_r),len(b_w)))
print("唤醒: 设备读 %d 个不同 (addr,pc)，写 %d 个" % (len(w_r),len(w_w)))
new_r=sorted(w_r-b_r); new_w=sorted(w_w-b_w)
print()
print("唤醒后**新增**的设备读 %d 个:" % len(new_r))
for addr,pc in new_r[:40]:
    print("   addr=0x%08X  pc=0x%08X" % (addr,pc))
print()
print("唤醒后**新增**的设备写 %d 个:" % len(new_w))
for addr,pc in new_w[:25]:
    print("   addr=0x%08X  pc=0x%08X" % (addr,pc))
