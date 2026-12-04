
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
reads = []
def h(uc, access, address, size, value, user):
    if 0x30012000 <= address < 0x30013000:
        try:
            v = int.from_bytes(bytes(uc.mem_read(address, size)), "little")
        except Exception:
            v = -1
        reads.append((cpu.ins, address - 0x30012000, v, uc.reg_read(A.UC_ARM_REG_PC)))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, h)
st = cpu.run(max_ins=2000000)
print("ins=%d stop=%s console=%d" % (st["instructions"], st["stop_reason"], st["console_chars"]))
c = collections.Counter()
for ins, off, v, pc in reads:
    c[(off, v)] += 1
print("0x30012000 reads (off, value) top:")
for (off, v), n in c.most_common(12):
    print("   off=0x%03X val=0x%08X  n=%d" % (off, v & 0xFFFFFFFF, n))
print("last 8 reads:")
for ins, off, v, pc in reads[-8:]:
    print("   ins=%-8d off=0x%03X val=0x%08X pc=%08X" % (ins, off, v & 0xFFFFFFFF, pc))
