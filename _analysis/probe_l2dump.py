
import sys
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
cpu.run(max_ins=680000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
tb = u32(0x02152224)
print("2nd-level table base = 0x%08X" % tb)
rows = []
for i in range(0, 0x40):
    e = tb + i*64
    h = u32(e + 0x0C); sp = u32(e + 0x10)
    if h:
        rows.append((i, h, sp))
print("entries with handler:", len(rows))
for i, h, sp in rows:
    print("   [%03X] irq=%-3d handler=0x%08X stack=0x%08X" % (i, i-0x20, h, sp))
print()
print("=== handler for irq 5 (0x02153518) ===")
print(dis(0x02153518, 30))
