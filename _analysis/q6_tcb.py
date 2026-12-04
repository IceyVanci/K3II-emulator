
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"])

def dump(a, n, tag):
    print("--- %s 0x%08X ---" % (tag, a))
    for k in range(0, n, 16):
        try:
            b = bytes(cpu.mu.mem_read(a+k, 16))
        except Exception:
            print("   (unmapped)"); break
        print("   %08X: %s  |%s|" % (a+k, " ".join("%02x" % x for x in b),
              "".join(chr(x) if 32 <= x < 127 else "." for x in b)))

dump(0x409F6820, 0x40, "per-cpu block")
dump(0x409F8000, 0x60, "block A (task 0x409F8008)")
dump(0x409F80F0, 0x60, "block B (task 0x409F80F8)")

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n, tag=""):
    print("--- %s 0x%08X ---" % (tag, start))
    off = start - BASE
    for i in md.disasm(img[off:off+n*4], start):
        print("  %08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
dis(0x021366C0, 26, "scheduler dequeue")
dis(0x02151940, 22, "+0x08 writer")
dis(0x021519E0, 20, "+0x00 writer / idle entry")
