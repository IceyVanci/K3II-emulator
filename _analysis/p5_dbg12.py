from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start, n):
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[start-BASE:start-BASE+n*4], start))
print("=== function around ADR 0x0272F178 (uses 'cmd13 failed! in isdio cmd %04x') ===")
print(dis(0x0272F170, 34))
print()
print("=== around 0x0275AADC (uses 'SendExtCSD_MMC Error!') ===")
print(dis(0x0275AA90, 40))
