import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
def dis(start, n):
    out=[]
    for i in md.disasm(img[start-BASE: start-BASE+n*4], start):
        tgt = ""
        for op in i.operands:
            if op.type == 2:  # ARM_OP_IMM
                tgt = "  ; =0x%08X" % (op.imm & 0xFFFFFFFF)
        # compute pc-relative literal / branch target
        extra = ""
        m = i.mnemonic
        if m in ("bl","b","beq","bne","blt","bgt","bls","bhi","bcs","bcc","bmi","bpl","bvs","bvc"):
            if "#" in i.op_str:
                extra = ""
        out.append("  %08X  %-8s %-8s %s%s%s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str, tgt, extra))
        if len(out)>=n: break
    return "\n".join(out)
print("=== 0x0273D030 .. 0x0273D100 (wrappers) ===")
print(dis(0x0273D030, 52))
print()
print("=== 0x0273D1B0 .. 0x0273D2A0 ===")
print(dis(0x0273D1B0, 60))
