
import sys, json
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
sites = []
for i in md.disasm(img[off:end-start], start):
    if i.mnemonic == "bl" and i.op_str.startswith("#0x"):
        sites.append((i.address, int(i.op_str[1:], 16)))
ret = {s + 4: t for s, t in sites}

c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
got = []
def on_code(uc, a, s, u):
    if a in ret:
        got.append((a, ret[a], uc.reg_read(UC_ARM_REG_R0)))
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=30_000_000)
print("ran ins=%d, return sites hit: %d" % (s["instructions"], len(got)))

def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
print()
print("order  getter      -> object   vptr       class name")
seen = set()
k = 0
for a, tgt, r0 in got:
    if (tgt, r0) in seen:
        continue
    seen.add((tgt, r0))
    vptr = rd(r0) if r0 and 0x40000000 <= r0 < 0x41000000 else None
    name = ""
    if vptr and 0x02000000 <= vptr < 0x03010000:
        ti = rd(vptr - 4)
        if ti and 0x02000000 <= ti < 0x03010000:
            np = rd(ti + 4)
            if np and 0x02000000 <= np < 0x03010000:
                try:
                    name = bytes(c.mu.mem_read(np, 64)).split(b"\x00")[0].decode("latin-1", "replace")
                except Exception:
                    name = "?"
    print("%5d  0x%08X  0x%08X  0x%08X  %s" % (k, tgt, r0 or 0, vptr or 0, name))
    k += 1
