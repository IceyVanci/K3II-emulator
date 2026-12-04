import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_IMM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True; md.skipdata = True
# 1) literal words in the DSP windows
VALS = [0x30012000, 0xD0002000, 0xD0002044, 0xD0002010, 0xD0002020, 0xD0001000]
for v in VALS:
    pat = struct.pack("<I", v); i=-1; hs=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hs.append(BASE+i)
    print("literal %08X : %d  %s" % (v, len(hs), ["0x%08X"%x for x in hs[:10]]))
print()
# 2) movw/movt building 0x3001 or 0xD000
hits=[]
for ins in md.disasm(img, BASE):
    if ins.id == 0: continue
    if ins.mnemonic in ("movw","movt") and len(ins.operands) >= 2 and ins.operands[1].type == CS_OP_IMM:
        k = ins.operands[1].imm & 0xFFFF
        if k in (0x2000, 0x12000 & 0xFFFF, 0xD000, 0x3001, 0x30012 & 0xFFFF):
            hits.append((ins.mnemonic, hex(k), ins.address))
print("movw/movt candidates:", len(hits))
for h in hits[:20]: print("   %s %s @0x%08X" % h)
