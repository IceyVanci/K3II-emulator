
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
ev = []
def h(uc, access, address, size, value, user):
    if address in (0xF8100600, 0xF8100604, 0xF8100608, 0xF810060C):
        ev.append((cpu.ins, address, value))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, h)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for ins, addr, val in ev:
    print("   ins=%-8d off=0x%03X val=%08X" % (ins, addr - 0xF8100000, val))
