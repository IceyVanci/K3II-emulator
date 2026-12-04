
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
for a, note in ((0x0212ED08, "error const @0x0212E9C4"),
                (0x0212ED00, "const @0x0212E9D8 (no free list)"),
                (0x0212ED0C, "const @0x0212EA0C"),
                (0x0212E958, "sb @0x0212E954")):
    print("  %08X = %08X   (%s)" % (a, W(a), note))
print()
# 0x0212E954 ldr sb,[pc,#0x39c] -> 0x0212E954+8+0x39c
print("  sb literal @%08X = %08X" % (0x0212E954+8+0x39c, W(0x0212E954+8+0x39c)))
print("  err literal @%08X = %08X" % (0x0212E948+8+0x3b0, W(0x0212E948+8+0x3b0)))
