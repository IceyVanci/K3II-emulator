
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
marks = []
def h(uc, access, address, size, value, user):
    if 0x30080050 <= address < 0x30080060 and size == 2 and uc.reg_read(A.UC_ARM_REG_PC) == 0x0270738C:
        marks.append((cpu.ins, value & 0xFF))
cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, h)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s console=%d" % (st["instructions"], st["stop_reason"], st["console_chars"]))
print("console:", repr(st["console"]))
print("--- TX timeline (ins, char) ---")
for ins, ch in marks[:80]:
    c = chr(ch) if 32 <= ch < 127 else "\\x%02x" % ch
    print("   %8d  %02X  %s" % (ins, ch, c))
print("total chars:", len(marks))
