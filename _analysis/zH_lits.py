
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4], "little")
print("channel destination getters:")
for g in range(0x025BA874, 0x025BA8C0, 4):
    lit = g + 8 + W(g) & 0xFFFFFFFF
    # 重新按指令编码算：ldr r0,[pc,#imm]
    import struct
    ins = W(g)
    if (ins & 0xFFFFF000) != 0xE59F0000:
        continue
    imm = ins & 0xFFF
    la = (g + 8 + imm) & 0xFFFFFFFF
    print("   0x%08X -> literal at 0x%08X = 0x%08X" % (g, la, W(la)))
