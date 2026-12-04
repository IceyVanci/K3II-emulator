
import sys, time, collections
sys.path.insert(0, ".")
import unicorn
from unicorn import UC_MEM_WRITE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ring = collections.deque(maxlen=400)
hit = {"v": False}
def on_code(uc, a, s, u):
    ring.append(a)
def on_w(uc, access, address, size, value, user):
    if not hit["v"] and address == 0x409F8043 and size == 1 and value == 8 and c.ins > 1_000_000_000:
        hit["v"] = True
        uc.emu_stop()
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
c.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
t0 = time.time()
s = c.run(max_ins=2_000_000_000)
print("elapsed %.1fs ins=%d hit=%s" % (time.time()-t0, s["instructions"], hit["v"]))
print("last 100 PCs before the TCB reset:")
seq = list(ring)
for a in seq[-100:]:
    off = a - BASE
    txt = ""
    try:
        for i in md.disasm(img[off:off+4], a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception:
        pass
    print("  %08X  %s" % (a, txt))
