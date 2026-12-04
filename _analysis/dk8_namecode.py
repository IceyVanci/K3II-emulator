
"""dk8: 反汇编 CSwitchTestMode 区，找 PC 相对加载「开关名串」的点，并打印上下文。"""
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None
def cstr(a):
    o = a - BASE
    s = data[o:o+24].split(b"\x00")[0]
    return s.decode("ascii", "replace")

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
START, END = 0x0285C000, 0x0285FE00
ins_list = []
addr = START
while addr < END:
    got = False
    for ins in md.disasm(data[addr-BASE:addr-BASE+4], addr):
        ins_list.append((addr, ins.mnemonic, ins.op_str))
        got = True
    if not got:
        ins_list.append((addr, ".word", "0x%08X" % (rd32(addr) or 0)))
    addr += 4
idx = {a: i for i, (a, _, _) in enumerate(ins_list)}

# 找出所有 ldr rX,[pc,#imm] 且字面量指向名串区
targets = []
for i, (a, m, o) in enumerate(ins_list):
    if m == "ldr" and "[pc," in o:
        try:
            imm = int(o[o.find("#")+1:].rstrip("]"), 0)
        except Exception:
            continue
        lit = a + 8 + imm
        v = rd32(lit)
        if v is not None and 0x0285F000 <= v < 0x0285F900:
            targets.append((i, a, lit, v, cstr(v)))
print("name-loads:", len(targets))
for i, a, lit, v, s in targets:
    print("%08X  lit=%08X -> %08X  %r" % (a, lit, v, s))
print()
print("=== 第一个/最后一个 name-load 的上下文 ===")
if targets:
    lo = max(0, targets[0][0]-30); hi = min(len(ins_list), targets[0][0]+10)
    for i in range(lo, hi):
        a, m, o = ins_list[i]
        print("%08X  %-10s %s" % (a, m, o))
