
import struct
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import *
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def u32(a): return struct.unpack_from("<I", img, a-BASE)[0]
def find(w):
    pat = struct.pack("<I", w); idx=0; out=[]
    while True:
        i = img.find(pat, idx)
        if i < 0: break
        out.append(BASE+i); idx=i+1
    return out
print("occurrences of candidate codes in image:")
for w in (0x804D0400, 0x80044D00, 0x804D0000, 0x804E0200, 0x804F0200):
    h = find(w)
    print("  %08X : %d  %s" % (w, len(h), " ".join("%08X"%x for x in h[:8])))
print()
print("literals near the alloc wrappers:")
for a in range(0x0272CEF8, 0x0272CF60, 4):
    v = u32(a)
    if (v & 0xFF000000) == 0x80000000 or (v >> 16) == 0x804D or (v >> 16)==0x804E or (v>>16)==0x804F:
        print("  [%08X] = %08X" % (a, v))
print()
print("CPU model matrix: msr cpsr_c,#0x13 from 0x1D3")
for name, model in (("cortex-a9", UC_CPU_ARM_CORTEX_A9), ("cortex-a15", UC_CPU_ARM_CORTEX_A15),
                    ("cortex-a7", UC_CPU_ARM_CORTEX_A7), ("cortex-a8", UC_CPU_ARM_CORTEX_A8)):
    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    try: mu.ctl_set_cpu_model(model)
    except Exception as e:
        print("  %-11s model unavailable (%s)" % (name, e)); continue
    mu.mem_map(0x10000,0x1000)
    mu.mem_write(0x10000, struct.pack("<II", 0xE321F013, 0xE1A00000))
    mu.reg_write(UC_ARM_REG_CPSR, 0x000001D3)
    mu.emu_start(0x10000, 0x10008)
    got = mu.reg_read(UC_ARM_REG_CPSR)
    print("  %-11s -> %08X  (F=%d; ARM ARM expects 0x113, F=0)" % (name, got, (got>>6)&1))
