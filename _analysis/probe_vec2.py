
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
base = 0x02000000
def w(off): return struct.unpack_from("<I", img, off)[0]

print("--- vector table words 0x02000000..0x02000040 ---")
for i in range(0, 0x40, 4):
    v = w(i)
    extra = ""
    if (v & 0x0FFF0000) == 0x059F0000:   # LDR pc,[pc,#imm]
        imm = v & 0xFFF
        extra = "-> LDR pc,[%08X]" % (base + i + 8 + imm)
    elif (v >> 24) == 0xEA:
        off = v & 0xFFFFFF
        if off & 0x800000: off -= 0x1000000
        extra = "-> B %08X" % (base + i + 8 + off*4)
    elif v == 0xE320F000 or v == 0xE1A00000:
        extra = "-> NOP"
    print("%08X: %08X  %s" % (base+i, v, extra))

print()
print("--- literal targets for first 5 vectors ---")
for i in [0,4,8,12,16,0x1C]:
    v = w(i)
    if (v & 0x0FFF0000) == 0x059F0000:
        a = base + i + 8 + (v & 0xFFF)
        print("vec[%02X] -> literal @%08X = %08X" % (i, a, w(a - base)))

print()
print("--- search CP15 c12 writes (VBAR) ---")
hits = []
for off in range(0, len(img)-4, 4):
    v = w(off)
    if (v & 0xFFFFFFF0) == 0xEE0C0F10:
        hits.append((base+off, v, "MCR p15,c12,c0,0 Rt=%d" % ((v>>12)&15)))
    if (v & 0xFFFFFFF0) == 0xEE1C0F10:
        hits.append((base+off, v, "MRC p15,c12,c0,0 Rt=%d" % ((v>>12)&15)))
print("count", len(hits))
for h in hits[:40]: print("  %08X  %08X  %s" % h)

print()
print("--- Thumb search for same (BX-relative hard) skipped ---")
print()
print("--- occurrences of 0xFFFF0000 as literal ---")
pat = struct.pack("<I", 0xFFFF0000)
i = -1; n = 0
while True:
    i = img.find(pat, i+1)
    if i < 0: break
    n += 1
    if n <= 20: print("  literal @%08X" % (base+i))
print("total", n)
