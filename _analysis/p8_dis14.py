from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        out.append("  %08X  %-8s %-8s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if len(out)>=n: break
    return "\n".join(out)
print("=== 0x022EC270 .. 0x022EC2A0 (pabt / dabt / undef vectors) ===")
print(dis(0x022EC270, 12))
print()
print("=== 0x022EC140 .. 0x022EC210 ===")
print(dis(0x022EC140, 52))
print()
print("=== 0x02151D10 .. 0x02151D40 ===")
print(dis(0x02151D10, 12))
print()
print("=== 0x02000040 .. 0x02000084 (IRQ entry) ===")
print(dis(0x02000040, 17))
