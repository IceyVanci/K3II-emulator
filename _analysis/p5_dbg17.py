from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start,n):
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[start-BASE:start-BASE+n*4], start))
print("=== 0x0272F0C0..0x0272F180 (user of 'host : cmd %04x seq ...') ===")
print(dis(0x0272F0C0, 48))
print()
print("=== 0x0272EE00..0x0272EEA0 (resp/response strings) ===")
print(dis(0x0272EE10, 40))
