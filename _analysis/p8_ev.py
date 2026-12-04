
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x409F8008; STRIDE=0xF0; N=120
def watch(c):
    rec=[]
    def onw(uc,access,address,size,value,user):
        off=(address-BASE) % STRIDE
        if 0x3F<=off<0x40:
            rec.append((c.ins, uc.reg_read(UC_ARM_REG_PC), address, value if value is not None else -1))
    h=c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw,begin=BASE+0x3F,end=BASE+(N-1)*STRIDE+0x40)
    return rec,h
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
rec,h=watch(c)
c.run(max_ins=2_000_000)
c.mu.hook_del(h)
print("启动阶段写任务事件字节: %d 次" % len(rec))
for t in rec[:40]:
    print("  ins=%-10d pc=0x%08X addr=0x%08X val=0x%X" % t)
print()
c2,_=S.restore(img, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
rec2,h2=watch(c2)
c2.mu.reg_write(UC_ARM_REG_CPSR, c2.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
c2.raise_irq(144)
for _ in range(2):
    c2.resume(min(c2.ins+200_000, 1_140_400_000))
    if c2._stop_reason != "max-instructions": break
c2.mu.hook_del(h2)
print("注入 IRQ144 后写任务事件字节: %d 次" % len(rec2))
for t in rec2[:40]:
    print("  ins=%-12d pc=0x%08X addr=0x%08X val=0x%X" % t)
