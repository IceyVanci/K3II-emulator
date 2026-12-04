
import sys, time
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
start, end = 0x022ED46C, 0x022ED74C
off = start - BASE
seq, last_getter = [], None
for i in md.disasm(img[off:off + (end - start)], start):
    if i.mnemonic == "bl" and i.op_str.startswith("#0x"):
        last_getter = int(i.op_str[1:], 16)
    elif i.mnemonic == "blx" and i.op_str.strip() == "r2":
        seq.append((i.address, i.address + 4, last_getter))
print("blx r2 sites:", len(seq))
ret_map = {r: g for _, r, g in seq}
out = []
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
def on_code(uc, a, s, u):
    if a in ret_map:
        out.append((ret_map[a], uc.reg_read(UC_ARM_REG_R0)))
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
t0 = time.time()
st = c.run(max_ins=1_140_000_000)
print("elapsed %.1fs ins=%d steps observed: %d" % (time.time()-t0, st["instructions"], len(out)))
print("step  getter       return")
for k, (g, r0) in enumerate(out):
    print("  %2d  0x%08X   0x%08X %s" % (k, g or 0, r0, "<= NEGATIVE" if r0 & 0x80000000 else ""))
