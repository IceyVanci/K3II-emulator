
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
STK=0x0F001000; SENT=0x0F000FE0
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
print("调用前: 当前任务*0x409F6824=0x%08X  EMTsk状态=0x%02X" % (
    u32(0x409F6824), uc.mem_read(0x409F80F8+0x3B,1)[0]))
uc.mem_map(0x0F000000,0x2000); uc.mem_write(SENT,(0xEAFFFFFE).to_bytes(4,"little"))
hit=[]; rec=[]
def on_h(ucx,a,s,u):
    hit.append((c.ins,a))
def onw(ucx,access,address,size,value,user):
    if len(rec)<40: rec.append((c.ins, ucx.reg_read(UC_ARM_REG_PC), address, value if value is not None else -1))
h0=uc.hook_add(unicorn.UC_HOOK_CODE,on_h,begin=0x0213F068,end=0x0213F068)
h1=uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=0x40000000,end=0x42000000)
saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR)}
uc.reg_write(UC_ARM_REG_R0,2); uc.reg_write(UC_ARM_REG_R1,1)
uc.reg_write(UC_ARM_REG_LR,SENT); uc.reg_write(UC_ARM_REG_SP,STK)
stop={"v":False}
def on_s(ucx,a,s,u):
    if a==SENT and not stop["v"]:
        stop["v"]=True; ucx.emu_stop()
h2=uc.hook_add(unicorn.UC_HOOK_CODE,on_s,begin=SENT,end=SENT)
c._probing=True
try: uc.emu_start(0x0213EBA4,0,0,200000)
finally:
    c._probing=False
    for h in (h0,h1,h2): uc.hook_del(h)
for r,v in saved.items(): uc.reg_write(r,v)
print("set_event 执行中 0x0213F068(唤醒助手) 命中: %s" % ([hex(x[1]) for x in hit] or "没有"))
print("set_event 期间的 DRAM 写 %d 次:" % len(rec))
for t in rec[:25]:
    print("   ins=%-12d pc=0x%08X addr=0x%08X val=0x%08X" % t)
print()
print("调用后: EMTsk状态=0x%02X  EMTsk+0x3F=0x%02X  TCB+0x00=0x%08X +0x04=0x%08X" % (
    uc.mem_read(0x409F80F8+0x3B,1)[0], uc.mem_read(0x409F80F8+0x3F,1)[0],
    u32(0x409F80F8), u32(0x409F80FC)))
