
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
cpu = Cpu(img, mode="strict", with_devices=True)
ring = collections.deque(maxlen=1600)
def on_code(uc, address, size, user):
    ring.append((cpu.ins, address))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "ring", len(ring))

# 找 0x0213EEAC（退出例程里的 list_del）在环里的位置
pos = None
for i, (ins, a) in enumerate(ring):
    if a == 0x0213EEAC:
        pos = i
print("0x0213EEAC at ring index", pos, "of", len(ring))
start = max(0, (pos or 0) - 220)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
print("--- executed PCs leading into the exit ---")
for ins, a in list(ring)[start:(pos or 0) + 6]:
    off = a - BASE
    txt = ""
    try:
        for i in md.disasm(img[off:off+4], a):
            txt = "%s %s" % (i.mnemonic, i.op_str)
    except Exception:
        pass
    print("  ins=%-9d %08X  %s" % (ins, a, txt))
