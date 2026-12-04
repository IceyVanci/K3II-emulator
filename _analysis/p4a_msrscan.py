
import sys, struct
sys.path.insert(0, ".")
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000

def rot(v, r):
    r = (r & 15) * 2
    return ((v >> r) | (v << (32 - r))) & 0xFFFFFFFF if r else v

hits = []
for off in range(0, len(img) - 4, 4):
    w = struct.unpack_from("<I", img, off)[0]
    if (w & 0xFFFFF000) == 0xE321F000:          # msr cpsr_c, #imm
        imm = rot(w & 0xFF, (w >> 8) & 0xF)
        hits.append((BASE + off, "cpsr_c", imm, w))
    elif (w & 0xFFFFF000) == 0xE12FF000:        # msr cpsr_fsxc, #imm
        imm = rot(w & 0xFF, (w >> 8) & 0xF)
        hits.append((BASE + off, "fsxc", imm, w))
print("MSR-immediate instructions found: %d" % len(hits))
for a, kind, imm, w in hits:
    print("   %08X  msr %-7s #%08X  %s F=%d I=%d mode=%02X" % (
        a, kind, imm, "%08X"%w, (imm>>6)&1, (imm>>7)&1, imm & 0x1f))
