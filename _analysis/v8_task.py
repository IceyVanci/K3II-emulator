
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
pcs = collections.Counter()
state = {"cur": 0}
def on_code(uc, a, s, u):
    if 30_000_000 <= c.ins <= 31_000_000:
        try:
            cur = int.from_bytes(uc.mem_read(0x409F6820, 4), "little")
        except Exception:
            cur = 0
        if cur:
            pcs[a] += 1
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=31_000_000)
print("ins=%d console=%d  distinct PCs while a task is current: %d" % (
    s["instructions"], s["console_chars"], len(pcs)))
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for a, n in pcs.most_common(25):
    off = a - BASE
    txt = ""
    try:
        for i in md.disasm(img[off:off+4], a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception:
        pass
    print("   0x%08X x%-4d %s" % (a, n, txt))
