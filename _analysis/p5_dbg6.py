from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    off=start-BASE
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[off:off+n*4], start))
print("=== 0x020B6990 thunk family ===")
print(dis(0x020B6990, 40))
print()
print("=== 0x02030D00 ===")
print(dis(0x02030D00, 26))
