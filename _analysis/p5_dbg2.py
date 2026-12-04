import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
print("PC const:", arm.ARM_REG_PC, md.reg_name(arm.ARM_REG_PC))
print("names 10..15:", [md.reg_name(x) for x in range(10,16)])
