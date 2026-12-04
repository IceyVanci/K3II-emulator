
import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.run(max_ins=6000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)), "little")
    except Exception: return None
ptr = u32(0x404A7A8C)
vals = collections.Counter()
for i in range(0x20, 0x400):
    vals[u32(ptr + i*4)] += 1
print("distinct handlers in IRQ slots 0x20..0x3FF:", len(vals))
for v, n in vals.most_common(10):
    print("   %s x%d" % ("0x%08X"%v if v is not None else "None", n))
print()
print("=== default IRQ handler 0x02151BAC ===")
print(dis(0x02151BAC, 26))
