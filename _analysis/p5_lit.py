import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, arm
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000; END = BASE + len(img)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
PC = arm.ARM_REG_PC

def in_ranges(v):
    return (0x30000000 <= v < 0x40000000) or (0xD0000000 <= v < 0xE0000000)

sites = {}
movwt = []
CH = 0x10000
pend = {}
for start in range(BASE, END, CH):
    blk = img[start-BASE: start-BASE+CH]
    for i in md.disasm(blk, start):
        m = i.mnemonic; ops = i.operands
        if m in ("ldr","ldrt","ldrb","ldrh","ldrsb","ldrsh") and len(ops)==2 and ops[0].type==1 and ops[1].type==3 and ops[1].mem.base==PC:
            tgt = (i.address + 8 + ops[1].mem.disp) & 0xFFFFFFFF
            if BASE <= tgt < END-3:
                v = struct.unpack_from("<I", img, tgt-BASE)[0]
                if in_ranges(v):
                    sites[i.address] = (ops[0].reg, v, tgt, i.mnemonic)
        elif m in ("movw","movt") and len(ops)==2 and ops[1].type==2:
            imm = ops[1].imm & 0xFFFF; r = ops[0].reg
            if m=="movw": pend[r] = (imm, i.address)
            elif r in pend:
                lo,a = pend.pop(r); val=(imm<<16)|lo
                if in_ranges(val): movwt.append((i.address, r, val))

print("ldr-literal sites -> in-range value : %d" % len(sites))
print("movw/movt sites  -> in-range value : %d" % len(movwt))
vals={}
for s,(r,v,t,mn) in sites.items(): vals.setdefault(v,[]).append((s,r,t))
print("distinct values: %d" % len(vals))
print()
print("=== TOP 40 by ldr-literal site count ===")
for v,lst in sorted(vals.items(), key=lambda kv:-len(kv[1]))[:40]:
    print("  0x%08X  sites=%3d  %s" % (v, len(lst), " ".join("%08X"%s for s,r,t in lst[:8])))
print()
print("=== all distinct values ascending ===")
for v in sorted(vals):
    print("  0x%08X x%-3d  %s" % (v, len(vals[v]), " ".join("%08X"%s for s,r,t in vals[v][:10])))
print()
print("=== movw/movt hits ===")
for a,r,val in movwt: print("  0x%08X r%d = 0x%08X" % (a,r,val))
