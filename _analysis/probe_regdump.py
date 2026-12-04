
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.run(max_ins=4000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
base = 0x4030897C
print("registry @0x%08X:" % base)
for i in range(0, 0x20, 4):
    print("   +%02X = %s" % (i, "0x%08X"%u32(base+i) if u32(base+i) is not None else "unmapped"))
print()
# 顺着可能是指针的字段走
for i in range(0, 0x20, 4):
    v = u32(base+i)
    if v and 0x40000000 <= v < 0xC0000000:
        print("  [base+%02X] = 0x%08X ->" % (i, v))
        for j in range(0, 0x20, 4):
            w = u32(v+j)
            print("      +%02X = %s" % (j, "0x%08X"%w if w is not None else "unmapped"))
