
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
STK=0x0F001000; SENT=0x0F000FE0
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
EM=0x409F80F8
def em_state(): return uc.mem_read(EM+0x3B,1)[0]
print("注入前 EMTsk 状态 = 0x%02X" % em_state())
try:
    uc.mem_map(0x0F000000,0x2000)
except Exception: pass
uc.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,"little"))   # b .
saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC,UC_ARM_REG_CPSR)}
uc.reg_write(UC_ARM_REG_R0, 2)        # 任务 id = 2 (EMTsk)
uc.reg_write(UC_ARM_REG_R1, 1)        # 事件位下标 = 1
uc.reg_write(UC_ARM_REG_LR, SENT)
uc.reg_write(UC_ARM_REG_SP, STK)
hit={"v":False}
def on(ucx,a,s,u):
    if a==SENT and not hit["v"]:
        hit["v"]=True; ucx.emu_stop()
h=uc.hook_add(unicorn.UC_HOOK_CODE,on,begin=SENT,end=SENT)
c._probing=True
try:
    uc.emu_start(0x0213EBA4, 0, 0, 200000)
finally:
    c._probing=False
    uc.hook_del(h)
print("set_event 返回 r0=0x%08X（0 通常表示成功），命中哨兵=%s，PC=0x%08X" % (
    uc.reg_read(UC_ARM_REG_R0), hit["v"], uc.reg_read(UC_ARM_REG_PC)))
print("注入后 EMTsk 状态 = 0x%02X  CPSR=0x%08X" % (em_state(), uc.reg_read(UC_ARM_REG_CPSR)))
print("EMTsk TCB+0x3F = 0x%02X" % uc.mem_read(EM+0x3F,1)[0])
# 恢复寄存器后继续正常跑，看 EMTsk 会不会被执行
for r,v in saved.items(): uc.reg_write(r,v)
n0=c.ins
c.resume(c.ins+50_000)
print("继续跑 %d 条后：EMTsk 状态=0x%02X  PC=0x%08X  stop=%s" % (
    c.ins-n0, em_state(), uc.reg_read(UC_ARM_REG_PC), c._stop_reason))
