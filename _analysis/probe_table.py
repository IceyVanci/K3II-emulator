
import sys, struct, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=6000000)
print("ins", st["instructions"], st["stop_reason"])

def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)), "little")
    except Exception: return None

base_var = 0x404A7A8C
ptr = u32(base_var)
print("table base var [0x%08X] = %s" % (base_var, "0x%08X"%ptr if ptr is not None else "unmapped"))
if ptr:
    nz = []
    for i in range(0, 0x400):
        v = u32(ptr + i*4)
        if v:
            nz.append((i, v))
    print("non-zero entries:", len(nz))
    print("first 40:")
    for i, v in nz[:40]:
        print("   [%03X] = %08X" % (i, v))
    print("IRQ slots 0x20..0x3F:")
    for i in range(0x20, 0x40):
        v = u32(ptr + i*4)
        print("   [%03X] = %s" % (i, "0x%08X"%v if v is not None else "unmapped"))
