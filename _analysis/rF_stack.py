
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
blset = {}
for off in range(0, N - 4, 4):
    w = int.from_bytes(img[off:off+4], "little")
    op = w & 0x0F000000
    if op not in (0x0B000000, 0x0A000000):
        continue
    d = w & 0xFFFFFF
    if d & 0x800000: d -= 0x1000000
    a = BASE + off
    blset[a] = ((a + 8) + d*4) & 0xFFFFFFFF

c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
done = {"v": False}
def on_w(uc, access, address, size, value, user):
    if done["v"]:
        return
    off = address & 0xFFF
    if 0x30080000 <= address < 0x30081000 and 0x54 <= off < 0x56:
        ch = value & 0xFF
        if ch == ord("["):
            sp = uc.reg_read(UC_ARM_REG_SP)
            lr = uc.reg_read(UC_ARM_REG_LR)
            print("first '[' at ins=%d  sp=0x%08X lr=0x%08X" % (c.ins, sp, lr))
            chain = []
            for k in range(0, 0x400, 4):
                try:
                    v = int.from_bytes(uc.mem_read(sp + k, 4), "little")
                except Exception:
                    break
                if (v - 4) in blset:
                    chain.append((sp + k - sp, v, blset[v - 4]))
            for o, v, t in chain[:14]:
                print("   [sp+0x%03X] return 0x%08X <- from bl to 0x%08X" % (o, v, t))
            done["v"] = True
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
s = c.run(max_ins=20000000)
print("done:", done["v"], "console", s["console_chars"])
