
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
cap = []
def on_code(uc, a, s, u):
    if a == 0x026F0B54 and len(cap) < 3:
        r8 = uc.reg_read(UC_ARM_REG_R8)
        vt = rd(r8)
        fn = rd(vt + 0xC) if vt else None
        cap.append((c.ins, r8, vt, fn))
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
c.run(max_ins=30_000_000)
print("virtual call at 0x026F0B54:")
for x in cap:
    print("   ins=%d obj=0x%08X vtable=0x%08X method=0x%08X" % (x[0], x[1] or 0, x[2] or 0, x[3] or 0))
print()
s = 0x029E6100
try:
    b = bytes(c.mu.mem_read(s, 64))
    print("string at 0x029E6100:", repr(b.split(b'\x00')[0]))
except Exception as e:
    print("read failed", e)
print("image bytes there:", img[s-BASE:s-BASE+48])
