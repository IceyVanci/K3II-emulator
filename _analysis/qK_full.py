
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"])
A = 0x409F8008
print("INIT TCB 0x%08X full dump (0xF0 bytes):" % A)
for k in range(0, 0xF0, 16):
    a = A + k
    b = bytes(cpu.mu.mem_read(a, 16))
    vals = [int.from_bytes(b[i:i+4], "little") for i in range(0, 16, 4)]
    print("  +%03X %08X: %s   %s" % (k, a, " ".join("%08X" % v for v in vals),
          "|" + "".join(chr(x) if 32 <= x < 127 else "." for x in b) + "|"))
print()
B = 0x409F80F8
print("EMTsk TCB 0x%08X selected fields:" % B)
for off in (0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x3B, 0x40, 0x4C, 0x50, 0x68, 0x6C):
    v = int.from_bytes(cpu.mu.mem_read(B + off, 4), "little")
    print("   +0x%02X = 0x%08X" % (off, v))
