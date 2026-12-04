from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[start-BASE:start-BASE+n*4], start))
print("=== 0x0256D0E0..0x0256D1C0 (called from SD class 0x0275AA90) ===")
print(dis(0x0256D0E0, 56))
print()
print("=== 0x0256D980..0x0256DA40 (no-timeout poll) ===")
print(dis(0x0256D980, 48))
