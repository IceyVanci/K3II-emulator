
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
ev = []
def h(uc, access, address, size, value, user):
    if 0xF8101100 <= address <= 0xF8101120 and 0xF8100000 + 0x1100 <= address < 0xF8100000 + 0x1120:
        ev.append((cpu.ins, address - 0xF8100000, value))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, h)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for ins, off, val in ev:
    mark = "  <-- bit27" if val == 0x08000000 else ""
    print("   ins=%-8d off=0x%04X val=%08X%s" % (ins, off, val, mark))
