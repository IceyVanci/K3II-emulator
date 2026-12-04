
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for v in (0x0273D15C, 0x0273D188, 0x0273D128):
    pat = struct.pack("<I", v)
    i=-1; hits=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hits.append(BASE+i)
    print("%08X literal=%d %s" % (v, len(hits), ["%08X"%h for h in hits[:5]]))
# movw 低半字
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_IMM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True; md.skipdata=True
want = {0xD15C, 0xD188, 0xD128, 0x0273}
hits = []
for ins in md.disasm(img, BASE):
    if ins.id == 0: continue
    if ins.mnemonic in ("movw","movt") and len(ins.operands) >= 2 and ins.operands[1].type == CS_OP_IMM:
        k = ins.operands[1].imm & 0xFFFF
        if k in want:
            hits.append((ins.mnemonic, hex(k), ins.address))
print("movw/movt hits:", len(hits))
for h in hits[:12]: print("   %s #%s @%08X" % h)
