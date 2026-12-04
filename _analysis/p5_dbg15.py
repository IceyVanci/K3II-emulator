from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[start-BASE:start-BASE+n*4], start))
print("=== WFI site 0x022EC400..0x022EC470 ===")
print(dis(0x022EC400, 28))
print()
print("=== 0x02151A10..0x02151A30 (last executed) ===")
print(dis(0x02151A10, 8))
print()
print("=== MBR/FAT dump labels 0x0271F1E8..0x0271F2A0 ===")
print(dis(0x0271F1E8, 46))
