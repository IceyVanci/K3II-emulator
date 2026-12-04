# -*- coding: utf-8 -*-
"""s1b_lit: print printable-ASCII literals loaded by PC-relative LDR inside a code range."""
import sys, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_IMM, CS_OP_REG
from capstone.arm import ARM_INS_LDR, ARM_INS_ADR, ARM_OP_MEM
IMG = "_analysis/p0_image.bin"; BASE = 0x02000000
data = open(IMG, "rb").read(); N = len(data)
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
def printable(addr):
    if not (BASE <= addr < BASE + N):
        return None
    o = addr - BASE
    s = data[o:o+96]
    end = s.find(b"\x00")
    if end >= 4:
        s = s[:end]
    try:
        t = s.decode("ascii")
    except Exception:
        return None
    if len(t) < 4:
        return None
    if sum(1 for c in t if 32 <= ord(c) < 127) < len(t) - 1:
        return None
    return t
lo = int(sys.argv[1], 0); hi = int(sys.argv[2], 0)
a = lo
while a < hi:
    ins = list(md.disasm(data[a-BASE:a-BASE+4], a))
    if not ins:
        a += 4; continue
    i = ins[0]
    if i.id in (ARM_INS_LDR, ARM_INS_ADR) and len(i.operands) >= 2:
        op = i.operands[1]
        tgt = None
        if i.id == ARM_INS_ADR and op.type == CS_OP_IMM:
            tgt = op.imm
        elif op.type == ARM_OP_MEM and op.mem.base == 15:
            tgt = i.address + 8 + op.mem.disp
        if tgt is not None:
            if BASE <= tgt < BASE + N:
                w = struct.unpack_from("<I", data, tgt - BASE)[0]
                s = printable(w)
                if s:
                    print("  0x%08X (lit 0x%08X) -> 0x%08X  %r" % (i.address, tgt, w, s))
    a += 4