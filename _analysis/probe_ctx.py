
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.run(max_ins=713850)
CTX = 0x404A45AC
b = bytes(cpu.mu.mem_read(CTX, 0x80))
print("ctx @0x%08X:" % CTX)
for i in range(0, 0x80, 16):
    chunk = b[i:i+16]
    print("  +%03X  %s  | %s" % (i, chunk.hex(" "), "".join(chr(c) if 32<=c<127 else "." for c in chunk)))
print()
for k in range(0, 6):
    off = k*20
    print("  class %d: flag byte @+0x%02X = 0x%02X  words: %s" % (
        k, off, b[off],
        " ".join("%08X" % struct.unpack_from("<I", b, off+j)[0] for j in range(0,20,4))))
