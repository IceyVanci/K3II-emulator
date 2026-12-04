
import sys
sys.path.insert(0,".")
from capstone import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(img, S.read("_checkpoints/woken.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def name_of(tcb):
    b=bytes(uc.mem_read(tcb+0x1C,8))
    return "".join(chr(x) for x in b if 32<=x<127) or "(无名)"
print("woken 检查点：")
print("  当前任务 *0x409F6824 = 0x%08X -> %s" % (u32(0x409F6824), name_of(u32(0x409F6824)) if u32(0x409F6824) else "-"))
print("  PC = 0x%08X" % uc.reg_read(15+2 if False else 15))
from unicorn.arm_const import UC_ARM_REG_PC
print("  PC = 0x%08X" % uc.reg_read(UC_ARM_REG_PC))
print("  EMTsk TCB+0x00 = 0x%08X (0x40308E20 表示在就绪队列)" % u32(0x409F80F8))
print("  就绪队列头 0x40308E20 = 0x%08X  0x40308E24 = 0x%08X" % (u32(0x40308E20), u32(0x40308E24)))
print("  0x40308020 = 0x%08X" % u32(0x40308020))
