from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    off=start-BASE
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[off:off+n*4], start))
print("=== 0x02030060 (sites loading 0x300120xx) ===")
print(dis(0x02030060, 44))
print()
print("=== 0x0273D000 (blk3001 access point 0x0273D02C) ===")
print(dis(0x0273D000, 30))
