
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0
Q=0x40308E20
def u32(uc,a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def w32(uc,a,v): uc.mem_write(a, v.to_bytes(4,"little"))
c,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
slot=2
a=BASE+slot*STRIDE
desc=u32(uc,a+0x40)
mask=u32(uc,desc)
print("槽 %d TCB=0x%08X 描述符=0x%08X 掩码=0x%X 状态=0x%02X" % (
    slot,a,desc,mask,uc.mem_read(a+0x3B,1)[0]))
print("唤醒前就绪队列头 0x%08X 尾 0x%08X" % (u32(uc,Q), u32(uc,Q+4)))
# 复刻观察到的内核唤醒写序列（EMTsk 那次实测的六步）
uc.mem_write(a+0x3B, bytes([1]))          # 状态 -> 就绪
w32(uc, a+0x00, Q); w32(uc, a+0x04, Q)   # TCB 链 <- 队列
w32(uc, Q, a); w32(uc, Q+4, a)           # 队列 <- TCB
p50=u32(uc,a+0x50)
if 0x40000000<=p50<0xC0000000:
    w32(uc, p50, mask)                    # *(TCB+0x50) = 标志
print("唤醒后队列头 0x%08X 尾 0x%08X 状态=0x%02X" % (u32(uc,Q), u32(uc,Q+4), uc.mem_read(a+0x3B,1)[0]))
pcs=set()
def onc(ucx,a_,s,u): pcs.add(a_)
h=uc.hook_add(unicorn.UC_HOOK_CODE,onc)
c.resume(c.ins+2_000_000)
uc.hook_del(h)
states=[uc.mem_read(BASE+n*STRIDE+0x3B,1)[0] for n in range(29)]
code=sorted(p for p in pcs if 0x02000000<=p<0x03000000)
print()
print("跑 200 万条: PC=0x%08X stop=%s 不同PC=%d 范围 0x%08X..0x%08X" % (
    uc.reg_read(UC_ARM_REG_PC), c._stop_reason, len(pcs),
    code[0] if code else 0, code[-1] if code else 0))
print("状态:", " ".join("%02X"%s for s in states))
print("运行=%d 就绪=%d 等待=%d 终止=%d" % (states.count(0),states.count(1),states.count(2),states.count(8)))
print("显示区 PC:", len([p for p in code if 0x02660000<=p<0x02680000]))
