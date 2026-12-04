
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
ev = []
def h(uc, access, address, size, value, user):
    if address == 0xF810010C and len(ev) < 8:
        try:
            v = int.from_bytes(bytes(uc.mem_read(address, 4)), "little")
        except Exception:
            v = -1
        ev.append((cpu.ins, v, uc.reg_read(A.UC_ARM_REG_PC)))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, h)
st = cpu.run(max_ins=2000000)
print("ins=%d taken=%d" % (st["instructions"], st["irq"]["taken"]))
for ins, v, pc in ev:
    print("   读 0xF810010C @ins=%d -> 0x%08X (pc=%08X)" % (ins, v & 0xFFFFFFFF, pc))
