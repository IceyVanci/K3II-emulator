
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
c,_=S.restore(img, SNAP, mode="strict", with_devices=True)
uc=c.mu
EM=0x409F80F8; OB3=0x409F81E8
def u8(a): return uc.mem_read(a,1)[0]
print("注入前: EMTsk状态=0x%02X  对象3状态=0x%02X  对象3链=0x%08X/0x%08X" % (
    u8(EM+0x3B), u8(OB3+0x3B),
    int.from_bytes(bytes(uc.mem_read(OB3,4)),"little"),
    int.from_bytes(bytes(uc.mem_read(OB3+4,4)),"little")))
rec=[]
def onw(ac,access,address,size,value,user):
    if len(rec)<60:
        rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, value if value is not None else -1))
h1=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=EM,end=EM+0xF0)
h2=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=OB3,end=OB3+0xF0)
uc.reg_write(UC_ARM_REG_CPSR, uc.reg_read(UC_ARM_REG_CPSR) & ~0x80)
c.raise_irq(144)
for _ in range(3):
    c.resume(min(c.ins+300_000, 1_140_900_000))
    if c._stop_reason != "max-instructions": break
c.mu.hook_del(h1); c.mu.hook_del(h2)
print("注入后: EMTsk状态=0x%02X  对象3状态=0x%02X  对象3链=0x%08X/0x%08X  停因=%s" % (
    u8(EM+0x3B), u8(OB3+0x3B),
    int.from_bytes(bytes(uc.mem_read(OB3,4)),"little"),
    int.from_bytes(bytes(uc.mem_read(OB3+4,4)),"little"), c._stop_reason))
print()
print("EMTsk TCB / 对象3 表项的写共 %d 次:" % len(rec))
for t in rec:
    print("  ins=%-12d pc=0x%08X addr=0x%08X val=0x%08X" % t)
