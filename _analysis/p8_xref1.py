import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_IMM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
targets = {
    0x0273D09C: "printDspUndef",
    0x0273D0BC: "printDspPrefetch",
    0x0273D0DC: "printDspDataAbort",
    0x0273D024: "dspAck",
    0x027073EC: "printf",
    0x0273D1B4: "x1b4",
    0x0273D1D4: "x1d4",
}
want = set(targets)
hits = {t: [] for t in want}
for ins in md.disasm(img, BASE):
    if ins.id == 0: continue
    if ins.mnemonic in ("bl", "blx") and ins.operands and ins.operands[0].type == CS_OP_IMM:
        t = ins.operands[0].imm & 0xFFFFFFFF
        if t in want:
            hits[t].append(ins.address)
for t in sorted(want):
    print("%-18s 0x%08X  callers=%d  %s" % (targets[t], t, len(hits[t]), ["0x%08X"%h for h in hits[t][:12]]))
print()
# literal pointers to the wrappers (function-pointer tables)
for t in sorted(want):
    pat = struct.pack("<I", t)
    i=-1; hs=[]
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        hs.append(BASE+i)
    print("literal 0x%08X (%s): %d  %s" % (t, targets[t], len(hs), ["0x%08X"%h for h in hs[:12]]))
